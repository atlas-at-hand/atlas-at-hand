// Opens every war, country and commander in the atlas and walks each of their steps with the panel's "next" button,
// as a reader would, and checks each step: no errors, the panel names the step, every marker and arrow is drawn and in
// view, and the map settles over the step's place.
//
//   ATLAS_DATA_DIR=<repo>/data npx vite preview --port 4310 --strictPort    (in web/, after pnpm build)
//   node scripts/sweep-stories.mjs [--url http://localhost:4310] [--release dev] [--kind war,country,commander]
//                                  [--only id,id] [--workers 24] [--out /tmp/sweep] [--shots 40]
//
// Writes <out>/steps.jsonl (one line per step), <out>/problems.tsv, and screenshots of the first problems of each kind
// plus a few steps without problems, in <out>/shots/. Chromium draws with the GPU through EGL (ATLAS_ANGLE overrides).
import { mkdirSync, writeFileSync, appendFileSync } from 'node:fs';
import path from 'node:path';
import { chromium } from '@playwright/test';

const args = Object.fromEntries(process.argv.slice(2).reduce((pairs, word, i, all) => (word.startsWith('--') ? [...pairs, [word.slice(2), all[i + 1]]] : pairs), []));
const URL_ = args.url ?? 'http://localhost:4310';
const RELEASE = args.release ?? 'dev';
const KINDS = (args.kind ?? 'war,country,commander').split(',');
const ONLY = args.only ? new Set(args.only.split(',')) : null;
const WORKERS = Number(args.workers ?? 24);
const OUT = args.out ?? '/tmp/sweep';
const SHOTS = Number(args.shots ?? 40);
const SETTLE = 30_000;
mkdirSync(path.join(OUT, 'shots'), { recursive: true });
writeFileSync(path.join(OUT, 'steps.jsonl'), '');

const get = async (file) => (await fetch(`${URL_}/data/${RELEASE}/world-at-war/${file}`)).json();
const [wars, index] = await Promise.all([get('wars.json'), get('index.json')]);
const warFiles = new Map();
const warOf = (id) => {
  if (!warFiles.has(id)) warFiles.set(id, get(`wars/${id}.json`).catch(() => null));
  return warFiles.get(id);
};

const jobs = [
  ...(KINDS.includes('war') ? wars.map((war) => ({ kind: 'war', id: war.id, steps: war.steps })) : []),
  ...(KINDS.includes('country') ? Object.keys(index.countries).map((id) => ({ kind: 'country', id })) : []),
  ...(KINDS.includes('commander') ? index.commanders.map((c) => ({ kind: 'commander', id: c.id })) : []),
].filter((job) => !ONLY || ONLY.has(job.id));
console.log(`${jobs.length} stories, ${WORKERS} at a time`);

// Chromium keeps at most 16 WebGL contexts and drops the oldest, so each browser has 4 pages.
const PER_BROWSER = 4;
const browsers = await Promise.all(Array.from({ length: Math.ceil(WORKERS / PER_BROWSER) }, () =>
  chromium.launch({ args: [`--use-angle=${process.env.ATLAS_ANGLE ?? 'gl-egl'}`, '--ignore-gpu-blocklist'] })));
let shots = 0;
const shotKinds = new Map();
let passShots = 0;
const problems = [];
let done = 0;
let stepCount = 0;

/** What the page shows now: the step's panel, its overlay, the camera, and whether the map is at rest. */
const look = (page) => page.evaluate(() => {
  const panel = document.querySelector('[data-testid="war-story"]');
  const map = document.querySelector('[data-testid="gl-view"]');
  const canvas = map?.querySelector('canvas');
  const box = map?.getBoundingClientRect();
  const inView = (el) => {
    if (!el || getComputedStyle(el).visibility === 'hidden') return false;
    const r = el.getBoundingClientRect();
    const [x, y] = [r.left + r.width / 2, r.top + r.height / 2];
    return x >= box.left && x <= box.right && y >= box.top && y <= box.bottom;
  };
  const markers = [...document.querySelectorAll('.step-overlay .marker')];
  const arrows = [...document.querySelectorAll('.step-overlay .arrows .arrow')];
  const link = new URLSearchParams(location.search);
  const position = panel?.querySelector('nav.steps span')?.textContent ?? '';
  const [at, total] = (position.match(/\d+/g) ?? []).map(Number);
  return {
    idle: canvas?.getAttribute('data-idle') === 'true',
    war: panel?.querySelector('h2')?.textContent ?? null,
    title: panel?.querySelector('h3')?.textContent ?? null,
    at: at ?? null,
    total: total ?? null,
    hints: [...(panel?.querySelectorAll('.hint') ?? [])].map((p) => p.textContent),
    markers: markers.length,
    markersInView: markers.filter(inView).length,
    markerNames: markers.filter((m) => !inView(m)).map((m) => m.getAttribute('aria-label')),
    arrows: arrows.length,
    arrowsDrawn: arrows.filter((g) => [...g.querySelectorAll('path')].some((p) => (p.getAttribute('d') ?? '').length > 4)).length,
    next: !!panel?.querySelector('nav.steps button:last-child:not([disabled])'),
    lat: Number(link.get('lat')),
    lon: Number(link.get('lon')),
    h: Number(link.get('h')),
    year: link.get('t'),
  };
});

async function settle(page, before) {
  const start = Date.now();
  let seen;
  let resting = null;
  while (Date.now() - start < SETTLE) {
    seen = await look(page);
    const moved = !before || seen.title !== before.title || seen.at !== before.at || seen.war !== before.war;
    // The panel changes before the map starts to fly, so the map counts as at rest only when it has stayed idle, in
    // the same place, for 400 ms.
    const same = resting && seen.lat === resting.lat && seen.lon === resting.lon && seen.h === resting.h;
    if (moved && seen.idle && same && Date.now() - resting.since >= 400) return { ...seen, ms: resting.since - start };
    if (!(moved && seen.idle && same)) resting = moved && seen.idle ? { ...seen, since: Date.now() } : null;
    await page.waitForTimeout(100);
  }
  return { ...seen, ms: Date.now() - start, timeout: true };
}

/** Degrees between two points on the globe. */
function apart(lat1, lon1, lat2, lon2) {
  const r = Math.PI / 180;
  const c = Math.sin(lat1 * r) * Math.sin(lat2 * r) + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.cos((lon1 - lon2) * r);
  return Math.acos(Math.min(1, Math.max(-1, c))) / r;
}

async function check(job, page, seen, errors, failed) {
  const found = [];
  if (errors.length) found.push(['page error', errors.join(' | ').slice(0, 300)]);
  if (failed.length) found.push(['failed request', failed.join(' ').slice(0, 300)]);
  if (seen.timeout) found.push(['no rest', `not idle or not moved after ${SETTLE} ms`]);
  if (!seen.war) found.push(['no panel', JSON.stringify(seen.hints)]);
  let expected = null;
  if (job.kind === 'war') {
    const war = await warOf(job.id);
    expected = war?.steps?.[seen.at - 1] ?? null;
    if (!war) found.push(['no war file', job.id]);
    else if (war.name !== seen.war) found.push(['wrong war name', `${seen.war} ≠ ${war.name}`]);
    if (expected && expected.title !== seen.title) found.push(['wrong step', `${seen.title} ≠ ${expected.title}`]);
    if (war && war.steps.length && seen.total !== war.steps.length) found.push(['wrong step count', `${seen.total} ≠ ${war.steps.length}`]);
  }
  if (seen.markers !== seen.markersInView) found.push(['marker out of view', seen.markerNames.join('; ').slice(0, 200)]);
  if (seen.arrows !== seen.arrowsDrawn) found.push(['arrow not drawn', `${seen.arrowsDrawn} of ${seen.arrows}`]);
  if (expected) {
    if (seen.markers !== expected.markers.length) found.push(['marker missing', `${seen.markers} of ${expected.markers.length}`]);
    if (seen.arrows !== expected.arrows.length) found.push(['arrow missing', `${seen.arrows} of ${expected.arrows.length}`]);
    const [lon, lat, width, height] = expected.view;
    const off = apart(seen.lat, seen.lon, lat, lon);
    // The step's own box in degrees, with room: the map fits its view to the markers and the panel, not to the middle.
    const room = 2 + 1.5 * Math.max(width, height) / 111;
    if (off > room) found.push(['camera elsewhere', `${off.toFixed(1)}° from the step's middle (room ${room.toFixed(1)}°)`]);
  }
  return found;
}

async function shoot(page, name) {
  await page.screenshot({ path: path.join(OUT, 'shots', `${name}.png`) }).catch(() => {});
}

async function run(job, browser) {
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  const errors = [], failed = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => (m.type() === 'error' || /WebGL|context lost/i.test(m.text())) && errors.push(m.text()));
  page.on('requestfailed', (r) => failed.push(r.url().replace(URL_, '')));
  page.on('response', (r) => r.status() >= 400 && failed.push(`${r.status()} ${r.url().replace(URL_, '')}`));
  const rows = [];
  try {
    await page.goto(`${URL_}/?r=${RELEASE}&${job.kind}=${job.id}${job.kind === 'war' ? '' : '&step=1'}`);
    let seen = await settle(page, null);
    for (let n = 0; n < 2000; n++) {
      const found = await check(job, page, seen, errors.splice(0), failed.splice(0));
      const row = { kind: job.kind, id: job.id, at: seen.at, total: seen.total, war: seen.war, title: seen.title, ms: seen.ms, markers: seen.markers, arrows: seen.arrows, found };
      rows.push(row);
      appendFileSync(path.join(OUT, 'steps.jsonl'), JSON.stringify(row) + '\n');
      stepCount++;
      const name = `${job.kind}-${job.id}-${seen.at ?? 0}`;
      for (const [cause] of found) {
        problems.push([job.kind, job.id, seen.at, cause, found.find(([c]) => c === cause)[1]]);
        const count = shotKinds.get(cause) ?? 0;
        if (count < 4 && shots < SHOTS) { shotKinds.set(cause, count + 1); shots++; await shoot(page, `bad-${cause.replace(/ /g, '-')}-${name}`); }
      }
      if (!found.length && passShots < 8 && Math.random() < 0.01) { passShots++; await shoot(page, `good-${name}`); }
      if (!seen.next) break;
      await page.locator('[data-testid="war-story"] nav.steps button').last().click();
      seen = await settle(page, seen);
    }
  } catch (error) {
    problems.push([job.kind, job.id, null, 'crash', String(error.message).slice(0, 300)]);
  }
  await context.close();
  done++;
  if (done % 50 === 0 || done === jobs.length) console.log(`${done}/${jobs.length} stories, ${stepCount} steps, ${problems.length} problems`);
  return rows;
}

const queue = [...jobs];
await Promise.all(Array.from({ length: WORKERS }, async (_, i) => {
  while (queue.length) await run(queue.shift(), browsers[Math.floor(i / PER_BROWSER)]);
}));
await Promise.all(browsers.map((browser) => browser.close()));

writeFileSync(path.join(OUT, 'problems.tsv'), ['kind\tid\tstep\tcause\tdetail', ...problems.map((p) => p.join('\t'))].join('\n') + '\n');
const byCause = new Map();
for (const [, , , cause] of problems) byCause.set(cause, (byCause.get(cause) ?? 0) + 1);
console.log(`${jobs.length} stories, ${stepCount} steps checked`);
for (const [cause, count] of [...byCause].sort((a, b) => b[1] - a[1])) console.log(`${count}\t${cause}`);
