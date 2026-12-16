// Frame times, long tasks and date changes of the real map at a phone's canvas size.
// Needs a release with grids and a running `pnpm preview`.
//
//   node scripts/measure-map.mjs [release] [CPU slowdown] [pixel ratio] [year]
//
// From 3000 BCE on (astronomical year -2999) it shows states, peoples, borders and inland water
// too, and measures frames while the date slider runs through several centuries and while
// six steps of the Second World War are followed.

import { chromium } from '@playwright/test';

const [release = 'dev', slowdown = '1', ratio = '2', year = '-18050'] = process.argv.slice(2);
const base = process.env.ATLAS_URL ?? 'http://localhost:4173';
const browser = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--ignore-gpu-blocklist'] });
// The map fills 60% of a phone held upright, so give the page a height that makes the map 412 x 915.
const page = await browser.newPage({ viewport: { width: 412, height: 1525 }, deviceScaleFactor: Number(ratio) });
if (slowdown !== '1') {
  const session = await page.context().newCDPSession(page);
  await session.send('Emulation.setCPUThrottlingRate', { rate: Number(slowdown) });
}
let bytes = 0;
page.on('response', async (response) => {
  const sizes = await response.request().sizes().catch(() => null);
  bytes += sizes?.responseBodySize ?? 0;
});
await page.addInitScript(() => {
  window.longTasks = [];
  new PerformanceObserver((list) => {
    for (const { startTime, duration } of list.getEntries()) window.longTasks.push([Math.round(startTime), Math.round(duration)]);
  }).observe({ type: 'longtask', buffered: true });
});
const idle = () => page.waitForFunction(() => [...(window.atlasMaps ?? [])][0]?.canvas.dataset.idle === 'true');
const layers = 'biome,ice,sea_ice,inland_water,states,peoples,names';
await page.goto(`${base}/?r=${release}&t=${year}&layers=${layers}`);
await idle();
await page.waitForTimeout(300);
const result = { canvas: await page.evaluate(() => { const c = document.querySelector('.gl-view canvas'); return [c.width, c.height]; }), firstLoadMB: bytes / 1e6 };
result.longTasksLoading = await page.evaluate(() => window.longTasks.splice(0));

const turn = (from, to, seconds) => page.evaluate(([from, to, seconds]) => new Promise((resolve) => {
  const [map] = window.atlasMaps;
  const frames = [];
  let [start, last] = [0, 0];
  const step = (now) => {
    if (last) frames.push(now - last);
    start ||= now;
    last = now;
    const part = Math.min(1, (now - start) / (seconds * 1000));
    map.setCamera(Object.fromEntries(['lat', 'lon', 'height'].map((k) => [k, from[k] + (to[k] - from[k]) * part])));
    if (part < 1) return requestAnimationFrame(step);
    frames.sort((a, b) => a - b);
    resolve({
      medianMs: +frames[frames.length >> 1].toFixed(1), p99Ms: +frames[Math.floor(frames.length * 0.99)].toFixed(1),
      late: frames.filter((f) => f > 25).length, frames: frames.length, longTasks: window.longTasks.splice(0),
    });
  };
  requestAnimationFrame(step);
}), [from, to, seconds]);
result.turning = await turn({ lat: 30, lon: 0, height: 2e7 }, { lat: 30, lon: 180, height: 2e7 }, 4);
result.zoomingInWhileTilesLoad = await turn({ lat: 50, lon: 5, height: 1.5e7 }, { lat: 59, lon: 18, height: 2e5 }, 4);
result.panningClose = await turn({ lat: 59, lon: 18, height: 4e5 }, { lat: 55, lon: -5, height: 4e5 }, 4);
await idle();

if (Number(year) >= -2999) {
  // A tenth of the slider back: some 750 years from 1700.
  result.slidingDate = await page.evaluate(() => new Promise((resolve) => {
    const slider = document.querySelector('input[type=range]');
    const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    const from = Number(slider.value);
    const frames = [];
    let [start, last] = [0, 0];
    const step = (now) => {
      if (last) frames.push(now - last);
      start ||= now;
      last = now;
      const part = Math.min(1, (now - start) / 4000);
      set.call(slider, String(from - 0.1 * part));
      slider.dispatchEvent(new Event('input', { bubbles: true }));
      if (part < 1) return requestAnimationFrame(step);
      frames.sort((a, b) => a - b);
      resolve({
        medianMs: +frames[frames.length >> 1].toFixed(1), p99Ms: +frames[Math.floor(frames.length * 0.99)].toFixed(1),
        late: frames.filter((f) => f > 25).length, frames: frames.length, longTasks: window.longTasks.splice(0),
      });
    };
    requestAnimationFrame(step);
  }));
}

if (Number(year) >= -2999) {
  // Six steps of the longest war, each with a flight to its view, its areas and its arrows.
  await page.goto(`${base}/?r=${release}&t=1942&layers=${layers},wars&war=second-world-war&step=20`);
  await page.waitForSelector('[data-testid=war-story] nav button');
  await idle();
  await page.evaluate(() => window.longTasks.splice(0));
  result.followingWar = await page.evaluate(() => new Promise((resolve) => {
    const frames = [];
    let [start, last, steps] = [0, 0, 0];
    const step = (now) => {
      if (last) frames.push(now - last);
      start ||= now;
      last = now;
      if (now - start >= steps * 2000 && steps < 6) {
        document.querySelector('[data-testid=war-story] nav button:last-of-type').click();
        steps++;
      }
      if (now - start < 12000) return requestAnimationFrame(step);
      frames.sort((a, b) => a - b);
      resolve({
        step: new URL(location.href).searchParams.get('step'),
        medianMs: +frames[frames.length >> 1].toFixed(1), p99Ms: +frames[Math.floor(frames.length * 0.99)].toFixed(1),
        late: frames.filter((f) => f > 25).length, frames: frames.length, longTasks: window.longTasks.splice(0),
      });
    };
    requestAnimationFrame(step);
  }));
}

// A date whose grid is already on the GPU must appear in the next frame.
if (Number(year) < -2999) result.dateChange = await page.evaluate(async () => {
  const [map] = window.atlasMaps;
  const now = map.wanted;
  const other = now.map((l) => ({ ...l, grid: l.grid.replace('/20ka/', '/12ka/') }));
  const shows = async (layers) => {
    const start = performance.now();
    let frames = 0;
    map.setLayers(layers);
    while (map.shown !== layers && map.shown[0]?.grid !== layers[0].grid) {
      await new Promise(requestAnimationFrame);
      frames++;
    }
    return { ms: +(performance.now() - start).toFixed(1), frames };
  };
  const first = await shows(other);
  await shows(now);
  return { fromNetwork: first, onGpu: await shows(other) };
});
console.log(JSON.stringify(result, null, 1));
await browser.close();
