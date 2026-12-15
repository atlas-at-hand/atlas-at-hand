// Save the land mask and surface classes that the map's shader computes, for
// `python -m atlas.gl_check` to compare with the pipeline. Needs a release with
// grids and a running `pnpm preview` or `pnpm dev`.
//
//   node scripts/read-gl-masks.mjs [release] [year ...]

import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from '@playwright/test';

const [release = 'dev', ...years] = process.argv.slice(2);
const base = process.env.ATLAS_URL ?? 'http://localhost:4173';
const dataDir = process.env.ATLAS_DATA_DIR ?? fileURLToPath(new URL('../../data', import.meta.url));
// Tile level 1 has the pipeline's 2 arc-minute grid.
const LEVEL = 1;

// The machine's own GPU, not the software renderer the e2e tests use.
const browser = await chromium.launch({ channel: 'chromium', args: ['--use-angle=metal', '--ignore-gpu-blocklist'] });
const page = await browser.newPage();
await page.goto(`${base}/?r=${release}&layers=`);
await page.waitForFunction(() => [...(window.atlasMaps ?? [])][0]?.canvas.dataset.idle === 'true');
const catalogue = await (await fetch(`${base}/data/${release}/catalogue.json`)).json();

for (const product of catalogue.products.filter((p) => p.layer === 'coastline' && p.snapshots[0].grid)) {
  const out = path.join(dataDir, 'derived', 'gl-masks', product.reconstruction_id);
  mkdirSync(out, { recursive: true });
  for (const year of (years.length ? years : [-19050, -10050, -3050, 1950]).map(Number)) {
    const distance = (s) => Math.abs(s.year - year);
    const snapshot = product.snapshots.reduce((best, s) => (distance(s) < distance(best) ? s : best));
    const text = await page.evaluate(async ([release, product, snapshot, level]) => {
      const [map] = window.atlasMaps;
      const index = await (await fetch(`/data/${release}/${product.terrain}`)).json();
      const layer = {
        kind: 'coast', colour: '#000000', floatingIsSea: product.floating_is_sea,
        grid: `/data/${release}/${snapshot.grid}`, terrain: `/data/${release}/${product.terrain}`,
      };
      const { tile } = index;
      const rows = index.rows * 2 ** level;
      const width = 2 * rows * tile;
      // One byte per cell: bit 7 is land, the low bits are the class.
      const packed = new Uint8Array(width * rows * tile);
      for (let row = 0; row < rows; row++) {
        for (let column = 0; column < 2 * rows; column++) {
          const mask = await map.readMask(layer, level, row, column);
          for (let i = 0; i < tile * tile; i++) {
            const at = (row * tile + Math.floor(i / tile)) * width + column * tile + (i % tile);
            packed[at] = (mask[i * 2] & 128) | mask[i * 2 + 1];
          }
        }
      }
      const squeezed = new Blob([packed]).stream().pipeThrough(new CompressionStream('gzip'));
      const blob = await new Response(squeezed).blob();
      return new Promise((resolve) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(',')[1]);
        reader.readAsDataURL(blob);
      });
    }, [release, product, snapshot, LEVEL]);
    writeFileSync(path.join(out, `${snapshot.original_date}ka.gz`), Buffer.from(text, 'base64'));
    console.log(`${product.reconstruction}: ${snapshot.original_date} ka`);
  }
}
await browser.close();
