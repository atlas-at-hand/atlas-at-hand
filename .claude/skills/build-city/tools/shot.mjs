// PORT=… node shot.mjs <out.png> <width>x<height> "lat=…&lon=…&h=…&tilt=…&turn=…&t=<year>" …
// One picture per view: out-0.png, out-1.png and so on.
import { launch, listen, open } from './atlas.mjs';

const [out, size, ...views] = process.argv.slice(2);
const [width, height] = size.split('x').map(Number);
const browser = await launch();
const page = await browser.newPage({ viewport: { width, height } });
listen(page);
for (const [i, view] of views.entries()) {
  await open(page, view);
  await page.screenshot({ path: out.replace('.png', `-${i}.png`) });
}
await browser.close();
