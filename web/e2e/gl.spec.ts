import { existsSync, readFileSync } from 'node:fs';
import { expect, type Page, test } from '@playwright/test';
import type { GlobeMap } from '../src/gl/map';
import { project } from '../src/gl/view';

declare global {
  interface Window {
    atlasMaps: Set<GlobeMap>;
  }
}

// A small made-up release with the mask the pipeline computes for it
// (pipeline/tests/test_terrain_tiles.py).
const file = (path: string) => new URL(`../../shared/gl-case/${path}`, import.meta.url);
const EXPECTED = JSON.parse(readFileSync(file('expected.json')).toString()) as { land: string[]; classes: string[] };
const TILE = 10;

// Software rendering takes up to seconds per frame with every layer on, so the map
// stays small and each test shows only the layers it needs.
test.use({ viewport: { width: 760, height: 380 } });

test.beforeEach(async ({ page }) => {
  await page.route('**/data/gl-case/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/data/gl-case/', '');
    if (!existsSync(file(path))) return route.fulfill({ status: 404 });
    return route.fulfill({
      contentType: path.endsWith('.json') ? 'application/json' : 'image/webp',
      body: readFileSync(file(path)),
    });
  });
});

/** Wait until the map has drawn everything it asked for. */
async function settled(page: Page, testId = 'gl-view'): Promise<void> {
  await expect(page.getByTestId(testId).locator('canvas')).toHaveAttribute('data-idle', 'true', { timeout: 15_000 });
}

async function open(page: Page, query = ''): Promise<void> {
  await page.goto(`/?r=gl-case${query}`);
  await settled(page);
}

const params = (page: Page) => new URL(page.url()).searchParams;
/** The map without the text over it, whose edges the browser may draw slightly differently each time. */
const picture = (page: Page) => page.getByTestId('gl-view').locator('canvas').screenshot({ style: '.credits { visibility: hidden }' });

/** The middle colour of a small square around a point of the map, from a screenshot. */
async function colourAt(page: Page, x: number, y: number): Promise<number[]> {
  const box = (await page.getByTestId('gl-view').boundingBox())!;
  const shot = await page.screenshot({ clip: { x: box.x + x - 1, y: box.y + y - 1, width: 3, height: 3 } });
  return page.evaluate(async (data) => {
    const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${data}`)).blob());
    const context = new OffscreenCanvas(3, 3).getContext('2d')!;
    context.drawImage(image, 0, 0);
    return [...context.getImageData(1, 1, 1, 1).data].slice(0, 3);
  }, shot.toString('base64'));
}

/** Make the browser drop the map's graphics context and give it back. */
async function loseContext(page: Page): Promise<void> {
  await page.evaluate(async () => {
    const canvas = document.querySelector('canvas')!;
    const lost = canvas.getContext('webgl2')!.getExtension('WEBGL_lose_context')!;
    const gone = new Promise((resolve) => canvas.addEventListener('webglcontextlost', resolve, { once: true }));
    lost.loseContext();
    await gone;
    await new Promise((resolve) => setTimeout(resolve, 50));
    lost.restoreContext();
  });
}

test('the shader computes the same land mask and classes as the pipeline, from tiles of two terrain sets', async ({ page }) => {
  await open(page, '&layers=');
  const wrong: string[] = [];
  for (let row = 0; row < EXPECTED.land.length / TILE; row++) {
    for (let column = 0; column < EXPECTED.land[0]!.length / TILE; column++) {
      const mask = await page.evaluate(async ([r, c]) => {
        const [map] = window.atlasMaps;
        return [...(await map!.readMask({
          kind: 'coast', grid: '/data/gl-case/model/21ka/surface.webp', terrain: '/data/gl-case/terrain/other.json',
          colour: '#000000', floatingIsSea: true,
        }, 1, r!, c!))];
      }, [row, column]);
      for (let i = 0; i < TILE * TILE; i++) {
        const [y, x] = [row * TILE + Math.floor(i / TILE), column * TILE + (i % TILE)];
        const land = EXPECTED.land[y]![x]!;
        if (land !== '?' && land !== (mask[i * 2]! > 127 ? '1' : '0')) wrong.push(`land at ${y}, ${x}`);
        if (EXPECTED.classes[y]![x] !== String(mask[i * 2 + 1])) wrong.push(`class at ${y}, ${x}`);
      }
    }
  }
  expect(wrong).toEqual([]);
});

test('each layer, variant, date and projection changes the picture, and errors stay away', async ({ page }) => {
  test.slow();
  // The map redraws for every tile that arrives, so in software a lower map is much faster.
  await page.setViewportSize({ width: 760, height: 200 });
  const problems: string[] = [];
  page.on('console', (message) => ['error', 'warning'].includes(message.type()) && problems.push(message.text()));
  page.on('pageerror', (error) => problems.push(error.message));
  const queries = [
    '&layers=', '&layers=terrain', '&layers=terrain&var=terrain:bedrock', '&layers=coastline', '&layers=ice',
    '&layers=ice&var=ice:thickness', '&layers=terrain,ice', '&layers=terrain&t=1950', '&layers=terrain&mode=flat',
  ];
  const seen = new Set<string>();
  for (const query of queries) {
    await open(page, query);
    seen.add((await picture(page)).toString('base64'));
  }
  expect(seen.size).toBe(queries.length);
  expect(problems.filter((text) => !text.includes('GPU stall due to ReadPixels'))).toEqual([]);
});

test('a date change shows the new slice without moving the map', async ({ page }) => {
  await open(page, '&t=-19999&layers=terrain');
  await expect(page.getByTestId('layer-status-terrain')).toContainText('21 ka BP');
  const before = await picture(page);
  const date = page.getByLabel('Date', { exact: true }).first();
  await date.fill('1900 CE');
  await date.press('Enter');
  await expect(page.getByTestId('layer-status-terrain')).toContainText('1950 CE');
  await expect.poll(async () => (await picture(page)).equals(before)).toBe(false);
  expect(params(page).get('lat')).toBe('30');
});

test('dragging, scrolling and keys move the map, and the link follows', async ({ page }) => {
  await open(page, '&lat=10&lon=20&h=12000000&layers=');
  const box = (await page.getByTestId('gl-view').boundingBox())!;
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 100, y + 60, { steps: 5 });
  await page.mouse.up();
  await expect.poll(() => Number(params(page).get('lon'))).toBeLessThan(15);
  expect(Number(params(page).get('lat'))).toBeGreaterThan(12);
  // A drag is not a click.
  expect(params(page).has('p')).toBe(false);

  await page.mouse.wheel(0, -300);
  await expect.poll(() => Number(params(page).get('h'))).toBeLessThan(9_000_000);

  const lon = Number(params(page).get('lon'));
  await page.getByTestId('gl-view').locator('canvas').focus();
  await page.keyboard.press('ArrowRight');
  await expect.poll(() => Number(params(page).get('lon'))).toBeGreaterThan(lon);
});

for (const mode of ['globe', 'flat'] as const) {
  test(`a click inspects the place under the pointer on the ${mode}, and marks it`, async ({ page }) => {
    await open(page, `&lat=40&lon=-100&h=9000000&layers=&mode=${mode}`);
    const box = (await page.getByTestId('gl-view').boundingBox())!;
    const [x, y] = [Math.round(box.width / 2 + 130), Math.round(box.height / 2 - 90)];
    await page.mouse.click(box.x + x, box.y + y);
    await expect(page.getByTestId('inspector')).toBeVisible();
    const [lat, lon] = params(page).get('p')!.split(',').map(Number);
    expect(lat).toBeGreaterThan(42);
    expect(lon).toBeGreaterThan(-98);
    // The GPU places the marker from that latitude and longitude, so it lands back under the pointer.
    await page.mouse.move(0, 0);
    await expect.poll(async () => colourAt(page, x, y)).toEqual([255, 90, 54]);
  });
}

test('compare shows two dates and moves both maps together', async ({ page }) => {
  await open(page, '&t=-19999&t2=1950&layers=terrain');
  await settled(page, 'gl-view-compare');
  await expect(page.locator('.view-label')).toHaveText(['20,000 BCE', '1950 CE']);
  const box = (await page.getByTestId('gl-view').boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 80, box.y + box.height / 2, { steps: 3 });
  // While the button is still down, the other map is already there.
  const [left, right] = await page.evaluate(() => [...window.atlasMaps].map((map) => map.view.camera));
  expect(left!.lon).toBeLessThan(-3);
  expect(right).toEqual(left);
  await page.mouse.up();
});

test('the map returns after the browser drops the graphics context', async ({ page }) => {
  await open(page, '&layers=terrain,ice');
  const before = await picture(page);
  await loseContext(page);
  await settled(page);
  expect((await picture(page)).equals(before)).toBe(true);
});

test('a missing slice says so and keeps the rest of the map', async ({ page }) => {
  await page.route('**/data/gl-case/model/21ka/ice-thickness.webp', (route) => route.fulfill({ status: 404 }));
  await page.goto('/?r=gl-case&t=-19999&layers=terrain,ice&var=ice:thickness');
  await expect(page.getByRole('alert')).toContainText('ice-thickness.webp failed with 404');
  await page.getByRole('checkbox', { name: 'Ice and glaciers' }).uncheck();
  await expect(page.getByRole('alert')).toHaveCount(0);
  await settled(page);
});

// The made-up world of pipeline/tests/made_up_world.py: Red in the west and Blue in the
// east until 1900, an island with a hole, and land beyond 50 E that is no area.
const SEA = [29, 42, 54];
const RED = [224, 112, 96];
const BLUE = [96, 128, 224];
const states = (colour: number[]) => colour.map((v, i) => v * 0.8 + SEA[i]! * 0.2);

/** Check the colour the map shows at a place. */
async function expectColour(page: Page, lat: number, lon: number, colour: number[]): Promise<void> {
  const view = await page.evaluate(() => [...window.atlasMaps][0]!.view);
  const { x, y } = project(view, { lat, lon })!;
  const worst = async () => Math.max(...(await colourAt(page, Math.round(x), Math.round(y))).map((v, i) => Math.abs(v - colour[i]!)));
  await expect.poll(worst, { message: `colour at ${lat}, ${lon}` }).toBeLessThanOrEqual(3);
}

for (const mode of ['globe', 'flat'] as const) {
  test(`areas show their owners' colours on the ${mode}, and a new date changes them`, async ({ page }) => {
    await open(page, `&t=1700&lat=5&lon=30&h=15000000&layers=states&mode=${mode}`);
    await expect(page.getByTestId('layer-status-states')).toContainText('Latest border change: 1648 CE');
    // Places away from the lines the map draws every 30 degrees.
    for (const [lat, lon, colour] of [
      [15, -5, states(RED)], [15, 25, states(BLUE)], [20, 65, SEA], [-20, 20, SEA],
    ] as const) await expectColour(page, lat, lon, [...colour]);

    const date = page.getByLabel('Date', { exact: true }).first();
    await date.fill('1900 CE');
    await date.press('Enter');
    await expectColour(page, 15, -5, states(BLUE));
    await date.fill('3000 BCE');
    await date.press('Enter');
    await expectColour(page, 15, -5, SEA);

    // The island and the hole in it.
    await open(page, `&t=1700&lat=-20&lon=105&h=6000000&layers=states&mode=${mode}`);
    await expectColour(page, -20, 103, states(BLUE));
    await expectColour(page, -20, 110, SEA);
  });
}

test('the inspector and the text view say who holds a place', async ({ page }) => {
  await open(page, '&t=1650&lat=20&lon=30&layers=states&p=20,30');
  const reading = page.getByTestId('inspector');
  await expect(reading).toContainText('Held by Old Blue');
  await expect(reading).toContainText('Blue takes the east.');
  await page.getByRole('button', { name: 'Text' }).click();
  await expect(page.getByTestId('text-view')).toContainText('Old Blue');
  await expect(page.getByTestId('text-view')).toContainText('Red');
});

test('states return after the browser drops the graphics context', async ({ page }) => {
  await open(page, '&t=1700&lat=5&lon=40&h=15000000&layers=states,inland_water&mode=flat');
  const before = await picture(page);
  await loseContext(page);
  await settled(page);
  expect((await picture(page)).equals(before)).toBe(true);
});
