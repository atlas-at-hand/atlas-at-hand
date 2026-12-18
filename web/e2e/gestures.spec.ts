import { existsSync, readFileSync } from 'node:fs';
import { expect, type Page, test } from '@playwright/test';

// Touches on a phone, in the made-up town of city.spec.ts. Only Chromium can send several fingers at once (through
// the DevTools protocol), so the other browsers skip these.
const file = (path: string) => new URL(`../../shared/gl-case/${path}`, import.meta.url);

test.beforeEach(async ({ page, browserName }) => {
  test.skip(browserName !== 'chromium', 'needs the DevTools protocol for touches');
  await page.route('**/data/gl-case/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/data/gl-case/', '');
    if (!existsSync(file(path))) return route.fulfill({ status: 404 });
    const type = path.endsWith('.json') ? 'application/json' : path.endsWith('.webp') ? 'image/webp' : 'application/octet-stream';
    return route.fulfill({ contentType: type, body: readFileSync(file(path)) });
  });
  // Lets a test lose the end of a touch, as phones sometimes do.
  await page.addInitScript(() => {
    const add = EventTarget.prototype.addEventListener;
    EventTarget.prototype.addEventListener = function (this: EventTarget, type: string, listener: EventListenerOrEventListenerObject | null, options?: boolean | AddEventListenerOptions) {
      if (!listener || (type !== 'pointerup' && type !== 'lostpointercapture')) return add.call(this, type, listener, options);
      const call = typeof listener === 'function' ? listener : (event: Event) => listener.handleEvent(event);
      return add.call(this, type, function (this: EventTarget, event: Event) {
        if (!(window as { loseTouches?: boolean }).loseTouches) call.call(this, event);
      }, options);
    };
  });
});

const canvas = (page: Page) => page.getByTestId('gl-view').locator('canvas').first();
/** The camera from the page's link, read in the page: Playwright's page.url() may miss a change made without navigating. */
const camera = (page: Page) => page.evaluate(() => {
  const link = new URLSearchParams(location.search);
  return Object.fromEntries(['h', 'turn', 'lat'].map((key) => [key, Number(link.get(key) ?? 0)]));
});

/** Fingers at these points, one list per step, from the first touch until all lift. */
async function touches(page: Page, steps: [number, number][][]): Promise<void> {
  const cdp = await page.context().newCDPSession(page);
  const box = (await canvas(page).boundingBox())!;
  const [x0, y0] = [box.x + box.width / 2, box.y + box.height / 2];
  let down = 0;
  for (const fingers of steps) {
    const touchPoints = fingers.map(([x, y], id) => ({ x: x0 + x, y: y0 + y, id }));
    await cdp.send('Input.dispatchTouchEvent', { type: fingers.length > down ? 'touchStart' : 'touchMove', touchPoints });
    down = fingers.length;
  }
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await cdp.detach();
}

async function open(page: Page): Promise<void> {
  await page.goto('/?r=gl-case&lat=41.8925&lon=12.4853&h=900&tilt=45&t=200');
  await expect(canvas(page)).toHaveAttribute('data-idle', 'true', { timeout: 20_000 });
}

const moving = (from: [number, number], step: [number, number], count = 20) =>
  Array.from({ length: count }, (_, i): [number, number] => [from[0] + step[0] * (i + 1), from[1] + step[1] * (i + 1)]);

test('two fingers pinch near a city while one of them stays still', async ({ page }) => {
  test.slow();
  await open(page);
  const still: [number, number] = [-60, 0];
  await touches(page, [[still], [still, [20, 0]], ...moving([20, 0], [5, 0]).map((p) => [still, p])]);
  await expect.poll(async () => (await camera(page)).h).toBeLessThan(800);
});

test('a drag after a touch whose end was lost moves the map without zooming or turning', async ({ page }) => {
  test.slow();
  await open(page);
  await page.evaluate(() => { (window as { loseTouches?: boolean }).loseTouches = true; });
  await touches(page, [[[80, -80]]]);
  await page.evaluate(() => { (window as { loseTouches?: boolean }).loseTouches = false; });
  const before = await camera(page);
  await touches(page, [[[0, 0]], ...moving([0, 0], [-3, 5]).map((p) => [p])]);
  await expect.poll(async () => (await camera(page)).lat).not.toBe(before.lat);
  expect(await camera(page)).toMatchObject({ h: before.h, turn: before.turn });
});
