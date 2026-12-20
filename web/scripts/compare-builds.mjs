// Pictures of the map from another commit and from the working tree, side by side, with how many pixels differ.
// For changes that should draw the same, such as shaders, buffers or the order of drawing.
//
//   node scripts/compare-builds.mjs [ref] [view ...]
//
// `ref` defaults to origin/main. A view is a link's query, such as 'lat=48.855&lon=2.35&h=2000&tilt=55&t=1400';
// without any, it shows states, peoples, marshes, a war and three cities. Each build is shown in Chromium as an
// iPhone 13 and in Firefox at 900 by 700. Pictures go to ATLAS_COMPARE_DIR (/tmp/atlas-compare), named
// <browser>-<view>-<ref or here>.png. Needs data/web/dev. Chromium draws with the GPU through EGL; set ATLAS_ANGLE
// to swiftshader on a machine without one.

import { execFileSync, spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { chromium, devices, firefox } from '@playwright/test';

const [ref = 'origin/main', ...asked] = process.argv.slice(2);
const VIEWS = asked.length ? asked : [
  'lat=48&lon=12&h=4000000&t=1500',
  'lat=50&lon=15&h=3000000&t=400',
  'lat=31&lon=47&h=700000&t=-2000',
  'war=napoleonic-wars&step=20',
  'lat=41.01&lon=28.98&h=3000&tilt=55&turn=-30&t=1600',
  'lat=48.855&lon=2.35&h=2000&tilt=55&turn=40&t=1400',
  'lat=48.855&lon=2.35&h=9000&t=1900',
  'lat=41.89&lon=12.48&h=1500&tilt=58&turn=-35&t=120',
];
const web = resolve(import.meta.dirname, '..');
const out = process.env.ATLAS_COMPARE_DIR ?? '/tmp/atlas-compare';
const PORT = 4196;
mkdirSync(out, { recursive: true });

const run = (command, args, cwd) => execFileSync(command, args, { cwd, stdio: ['ignore', 'ignore', 'inherit'] });

/** The other commit, built in a worktree of its own that shares this one's packages. */
function buildRef() {
  const tree = join(out, 'tree');
  if (existsSync(tree)) run('git', ['worktree', 'remove', '--force', tree], web);
  run('git', ['worktree', 'add', '--detach', tree, ref], web);
  symlinkSync(join(web, 'node_modules'), join(tree, 'web', 'node_modules'));
  run('npx', ['vite', 'build', '--outDir', join(out, 'dist-ref'), '--emptyOutDir'], join(tree, 'web'));
  run('git', ['worktree', 'remove', '--force', tree], web);
}

/** Serve a build from this worktree, whose Vite config serves data/web at /data/. Only one preview may run at a time. */
async function serve(dist) {
  const server = spawn('npx', ['vite', 'preview', '--outDir', dist, '--port', String(PORT), '--strictPort'], { cwd: web, stdio: 'ignore', detached: true });
  for (let i = 0; i < 100; i++) {
    if (await fetch(`http://localhost:${PORT}/`).then(() => true, () => false)) return () => process.kill(-server.pid);
    await new Promise((done) => setTimeout(done, 200));
  }
  process.kill(-server.pid);
  throw new Error(`the preview did not start on port ${PORT}; is another one running?`);
}

const BROWSERS = {
  chromium: () => chromium.launch({ channel: 'chromium', args: [`--use-angle=${process.env.ATLAS_ANGLE ?? 'gl-egl'}`, '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] })
    .then((browser) => browser.newContext(devices['iPhone 13'])),
  firefox: () => firefox.launch({ firefoxUserPrefs: { 'webgl.force-enabled': true } }).then((browser) => browser.newContext({ viewport: { width: 900, height: 700 } })),
};

async function shoot(name) {
  for (const [browser, open] of Object.entries(BROWSERS)) {
    const context = await open();
    const page = await context.newPage();
    page.on('pageerror', (error) => console.log(`${browser} ${name}: ${error.message}`));
    for (const [i, view] of VIEWS.entries()) {
      await page.goto(`http://localhost:${PORT}/?${view}`);
      await page.waitForSelector('.gl-view canvas[data-idle="true"]', { timeout: 90_000 });
      // Names are drawn once the map has come to rest.
      await page.waitForTimeout(1500);
      // The map and its names, without the panel, whose dial may still be moving.
      await page.locator('.gl-view').first().screenshot({ path: join(out, `${browser}-${i}-${name}.png`), style: '.credits, .camera-buttons { visibility: hidden }' });
    }
    await context.browser().close();
  }
}

/** Pixels that differ between two pictures, and by how much at most, counted in a page. */
async function differences() {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const rows = [];
  for (const kind of Object.keys(BROWSERS)) {
    for (const [i, view] of VIEWS.entries()) {
      const read = (name) => readFileSync(join(out, `${kind}-${i}-${name}.png`)).toString('base64');
      const [count, most] = await page.evaluate(async ([a, b]) => {
        const pixels = async (data) => {
          const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${data}`)).blob());
          const context = new OffscreenCanvas(image.width, image.height).getContext('2d');
          context.drawImage(image, 0, 0);
          return context.getImageData(0, 0, image.width, image.height).data;
        };
        const [x, y] = await Promise.all([pixels(a), pixels(b)]);
        if (x.length !== y.length) return [-1, -1];
        let [count, most] = [0, 0];
        for (let p = 0; p < x.length; p += 4) {
          const step = Math.max(Math.abs(x[p] - y[p]), Math.abs(x[p + 1] - y[p + 1]), Math.abs(x[p + 2] - y[p + 2]));
          if (step) count++;
          most = Math.max(most, step);
        }
        return [count, most];
      }, [read('ref'), read('here')]);
      rows.push(`${kind}\t${i}\t${count}\t${most}\t${view}`);
    }
  }
  await browser.close();
  return rows;
}

buildRef();
run('npx', ['vite', 'build', '--outDir', join(out, 'dist-here'), '--emptyOutDir'], web);
for (const name of ['ref', 'here']) {
  const stop = await serve(join(out, `dist-${name}`));
  try {
    await shoot(name);
  } finally {
    stop();
  }
}
const table = ['browser\tview\tpixels that differ\tlargest step of 255\tlink', ...await differences()].join('\n');
writeFileSync(join(out, 'differences.tsv'), `${table}\n`);
console.log(table);
rmSync(join(out, 'dist-ref'), { recursive: true });
rmSync(join(out, 'dist-here'), { recursive: true });
