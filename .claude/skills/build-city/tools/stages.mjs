// PORT=… node stages.mjs <city> <folder>
// A picture of every stage of a derived city, from the stage's own view: t-00.png and so on.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { DATA, launch, listen, open } from './atlas.mjs';

const [city, folder] = process.argv.slice(2);
const { stages } = JSON.parse(readFileSync(path.join(DATA, 'web', process.env.RELEASE ?? 'dev', city, 'index.json')));
const browser = await launch();
const page = await browser.newPage({ viewport: { width: 900, height: 520 } });
listen(page);
for (const [i, { year, view: { at, height, tilt, heading } }] of stages.entries()) {
  await open(page, `lat=${at[0]}&lon=${at[1]}&h=${height}&tilt=${tilt}&turn=${heading}&t=${year}`);
  await page.screenshot({ path: path.join(folder, `t-${String(i).padStart(2, '0')}.png`), clip: { x: 300, y: 0, width: 600, height: 365 } });
}
await browser.close();
console.log(stages.map(({ year }, i) => `${i}:${year}`).join(' '));
