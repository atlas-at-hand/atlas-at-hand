// PORT=… node phone.mjs <folder> <lat>,<lon>
// A phone in light and dark mode: close up today and in 1400, and from 14 and 60 km up. Files phone-0.png to phone-3.png.
import path from 'node:path';
import { devices, launch, listen, open } from './atlas.mjs';

const [folder, at] = process.argv.slice(2);
const [lat, lon] = at.split(',');
const browser = await launch();
const views = [['light', 'h=900&tilt=62&turn=100&t=2024'], ['dark', 'h=900&tilt=62&turn=100&t=1400'], ['dark', 'h=14000&t=1900'], ['light', 'h=60000&t=2024']];
for (const [i, [colorScheme, view]] of views.entries()) {
  const context = await browser.newContext({ ...devices['iPhone 14'], defaultBrowserType: undefined, colorScheme });
  const page = await context.newPage();
  listen(page);
  await open(page, `lat=${lat}&lon=${lon}&${view}`);
  await page.screenshot({ path: path.join(folder, `phone-${i}.png`) });
  await context.close();
}
await browser.close();
