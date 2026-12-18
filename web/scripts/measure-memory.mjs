// What the map holds on the GPU on a phone: every texture, buffer and renderbuffer, by its size in its own format and
// by the functions that made it, in five views. docs/memory.md has the numbers and what they lead to.
// Needs a release and a running preview of a build without minifying, so that the functions keep their names:
//
//   VITE_RELEASE=dev npx vite build --minify false && npx vite preview
//   node scripts/measure-memory.mjs
//
// The phone is an iPhone 13 in Chromium, so its coarse pointer makes the map keep a phone's caches (src/gl/phone.ts).
// The bytes are what the formats need. A browser may add copies of its own, which this does not see.

import { chromium, devices } from '@playwright/test';

const base = process.env.ATLAS_URL ?? 'http://localhost:4173';
const browser = await chromium.launch({ channel: 'chromium', args: ['--use-angle=gl-egl', '--ignore-gpu-blocklist'] });
const context = await browser.newContext({ ...devices['iPhone 13'] });

await context.addInitScript(() => {
  /** Bytes a texel or sample takes, by internal format. ASTC 6 x 6 takes 16 bytes per block of 6 x 6, EAC R11 8 per 4 x 4. */
  const SIZE = {
    0x8058: 4, 0x822f: 4, 0x822d: 2, 0x881a: 8, 0x81a6: 4, 0x8232: 2, 0x8238: 2, 0x8229: 1, 0x822b: 2, 0x8d48: 1, 0x88f0: 4,
    0x93b4: 16 / 36, 0x9270: 0.5,
  };
  const held = { texture: new Map(), buffer: new Map(), renderbuffer: new Map() };
  window.__held = held;
  const ids = new WeakMap();
  let next = 0;
  const id = (object) => (ids.has(object) ? ids.get(object) : (ids.set(object, ++next), next));
  const maker = () => (new Error().stack ?? '').split('\n').slice(3)
    .map((line) => (line.match(/at (?:new )?([\w$.]+)/) ?? [])[1])
    .filter((name) => name && !/^(Object|Array|Promise|async|gl2|http)/.test(name)).slice(0, 2).join(' < ');
  const bound = new WeakMap();
  const state = (gl) => (bound.has(gl) ? bound.get(gl) : (bound.set(gl, {}), bound.get(gl)));
  const gl2 = WebGL2RenderingContext.prototype;
  const watch = (name, before) => {
    const original = gl2[name];
    gl2[name] = function (...args) {
      try { before.call(this, ...args); } catch { /* Measuring must not break the map. */ }
      return original.apply(this, args);
    };
  };
  const mipmapped = (levels) => (levels > 1 ? 4 / 3 : 1);
  watch('bindTexture', function (target, texture) { state(this)[target] = texture; });
  watch('bindBuffer', function (target, buffer) { state(this)[`b${target}`] = buffer; });
  watch('bindRenderbuffer', function (_, renderbuffer) { state(this).renderbuffer = renderbuffer; });
  watch('texStorage2D', function (target, levels, format, width, height) {
    const texture = state(this)[target];
    if (texture) held.texture.set(id(texture), { bytes: width * height * (SIZE[format] ?? 4) * mipmapped(levels), kind: `${width}x${height} 0x${format.toString(16)}`, by: maker() });
  });
  watch('texStorage3D', function (target, levels, format, width, height, depth) {
    const texture = state(this)[target];
    if (texture) held.texture.set(id(texture), { bytes: width * height * depth * (SIZE[format] ?? 4) * mipmapped(levels), kind: `${width}x${height}x${depth} 0x${format.toString(16)}`, by: maker() });
  });
  watch('texImage2D', function (target, level, format, ...rest) {
    const texture = state(this)[target];
    if (!texture || level !== 0) return;
    const [width, height] = rest.length >= 6 ? rest : [rest[2].width, rest[2].height];
    held.texture.set(id(texture), { bytes: width * height * (SIZE[format] ?? 4), kind: `${width}x${height} 0x${format.toString(16)}`, by: maker() });
  });
  watch('deleteTexture', (texture) => texture && held.texture.delete(id(texture)));
  watch('bufferData', function (target, data) {
    const buffer = state(this)[`b${target}`];
    if (!buffer) return;
    const kind = target === 0x8893 ? `index ${8 * (data?.BYTES_PER_ELEMENT ?? 4)} bit` : 'vertices';
    held.buffer.set(id(buffer), { bytes: typeof data === 'number' ? data : data.byteLength, kind, by: maker() });
  });
  watch('deleteBuffer', (buffer) => buffer && held.buffer.delete(id(buffer)));
  watch('renderbufferStorage', function (_, format, width, height) {
    const renderbuffer = state(this).renderbuffer;
    if (renderbuffer) held.renderbuffer.set(id(renderbuffer), { bytes: width * height * (SIZE[format] ?? 4), kind: `${width}x${height} 0x${format.toString(16)}`, by: maker() });
  });
  watch('renderbufferStorageMultisample', function (_, samples, format, width, height) {
    const renderbuffer = state(this).renderbuffer;
    if (renderbuffer) held.renderbuffer.set(id(renderbuffer), { bytes: width * height * (SIZE[format] ?? 4) * samples, kind: `${width}x${height}x${samples} 0x${format.toString(16)}`, by: maker() });
  });
  watch('deleteRenderbuffer', (renderbuffer) => renderbuffer && held.renderbuffer.delete(id(renderbuffer)));
});

const page = await context.newPage();
page.on('pageerror', (error) => console.error(error.message));

/** Change the view the way the back button does, so that the page stays and keeps what it holds. */
async function go(params, wait) {
  await page.evaluate((params) => {
    const url = new URL(location.href);
    for (const [key, value] of Object.entries(params)) url.searchParams.set(key, String(value));
    history.replaceState(null, '', url);
    dispatchEvent(new PopStateEvent('popstate'));
  }, params);
  await page.waitForTimeout(wait);
}

async function report(label) {
  const held = await page.evaluate(() => Object.fromEntries(Object.entries(window.__held).map(([kind, map]) => [kind, [...map.values()]])));
  const mb = (bytes) => (bytes / 1e6).toFixed(1).padStart(6);
  const sum = (rows) => rows.reduce((total, row) => total + row.bytes, 0);
  console.log(`\n${label}: ${mb(sum(Object.values(held).flat()))} MB (textures ${mb(sum(held.texture))}, buffers ${mb(sum(held.buffer))}, renderbuffers ${mb(sum(held.renderbuffer))})`);
  for (const [kind, rows] of Object.entries(held)) {
    const groups = new Map();
    for (const row of rows) {
      const key = `${row.by}  ${kind === 'buffer' ? row.kind : row.kind.replace(/^\d+x\d+(x\d+)? /, '')}`;
      const group = groups.get(key) ?? { bytes: 0, count: 0, kind: row.kind };
      group.bytes += row.bytes;
      group.count++;
      groups.set(key, group);
    }
    for (const [key, group] of [...groups].sort((a, b) => b[1].bytes - a[1].bytes)) {
      if (group.bytes > 5e5) console.log(`  ${kind.padEnd(12)} ${mb(group.bytes)} MB ${String(group.count).padStart(4)}x  ${key}${kind === 'buffer' ? '' : `  (${group.kind})`}`);
    }
  }
}

await page.goto(`${base}/?t=1500`);
await page.waitForTimeout(14000);
for (const t of [-20000, -12000, -6000, -1000, 1200, 1900]) await go({ t }, 4000);
await report('The world, after six dates');
await go({ t: 1943 }, 10000);
await report('The world in 1943, with a war');
await go({ lat: 41.89, lon: 12.48, h: 1500, tilt: 58, turn: -35, t: 120 }, 16000);
await report('Rome close up in 120');
await go({ lat: 48.857, lon: 2.341, h: 12000, tilt: 50, turn: 0, t: 2000 }, 16000);
await report('Paris from 12 km in 2000');
await go({ lat: 41.01, lon: 28.97, h: 2500, tilt: 55, turn: 0, t: 1600 }, 16000);
await report('Constantinople in 1600');
await browser.close();
