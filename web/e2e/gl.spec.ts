import { existsSync, readFileSync } from 'node:fs';
import { expect, type Page, test } from '@playwright/test';
import type { GlobeMap } from '../src/gl/map';
import { project } from '../src/gl/view';
import { darkFill } from '../../world-at-war/site/colors.js';

declare global {
  interface Window {
    atlasMaps: Set<GlobeMap>;
  }
}

// A small made-up release with the mask the pipeline computes for it
// (pipeline/tests/test_terrain_tiles.py).
const file = (path: string) => new URL(`../../shared/gl-case/${path}`, import.meta.url);
const EXPECTED = JSON.parse(readFileSync(file('expected.json')).toString()) as { land: string[]; classes: string[]; low: string[] };
const TILE = 10;

// Software rendering takes up to seconds per frame with every layer on, so the map
// stays small and each test shows only the layers it needs.
test.use({ viewport: { width: 760, height: 380 } });

test.beforeEach(async ({ page }) => {
  await page.route('**/data/gl-case/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/data/gl-case/', '');
    if (!existsSync(file(path))) return route.fulfill({ status: 404 });
    return route.fulfill({
      contentType: path.endsWith('.json') ? 'application/json' : path.endsWith('.gz') ? 'application/gzip' : 'image/webp',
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
    const canvas = document.querySelector<HTMLCanvasElement>('.gl-view canvas')!;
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
    '&layers=ice&var=ice:thickness', '&layers=terrain,ice', '&layers=sea_ice', '&layers=biome', '&layers=biome,ice', '&layers=terrain&t=1950', '&layers=terrain&mode=flat',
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
  await page.locator('summary', { hasText: 'Layers' }).click();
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

/** The middle of the first 3 x 3 cells of the pipeline's mask at 21 ka that are all land (1) or sea (0), of some classes. */
function area(land: '0' | '1', classes: string, rows: [number, number], columns: [number, number] = [41, 79]): [number, number] {
  const cell = 180 / EXPECTED.land.length;
  for (let row = rows[0] + 1; row < rows[1] - 1; row++) {
    for (let column = columns[0] + 1; column < columns[1] - 1; column++) {
      const near = (lines: string[]) => lines.slice(row - 1, row + 2).map((line) => line.slice(column - 1, column + 2)).join('');
      if (near(EXPECTED.land) === land.repeat(9) && [...near(EXPECTED.classes)].every((c) => classes.includes(c))) {
        return [90 - (row + 0.5) * cell, (column + 0.5) * cell - 180];
      }
    }
  }
  throw new Error(`no area of ${land} with classes ${classes}`);
}

test('the landscape shows ground, sea and ice of the date', async ({ page }) => {
  await expectLandscape(page);
});

async function expectLandscape(page: Page): Promise<void> {
  test.slow();
  const at = async ([lat, lon]: [number, number], layers: string) => {
    await open(page, `&t=-19999&lat=${lat}&lon=${lon}&h=4000000&mode=flat&layers=${layers}`);
    const spot = project(await page.evaluate(() => [...window.atlasMaps][0]!.view), { lat, lon })!;
    const [red, green, blue] = await colourAt(page, Math.round(spot.x), Math.round(spot.y));
    return { red: red!, green: green!, blue: blue! };
  };
  // The picture is green here, and the date adds red (write_case in test_terrain_tiles.py).
  const west = await at(area('1', '1', [0, 28], [0, 39]), 'biome,ice');
  expect(west.red).toBeGreaterThan(west.green);
  expect(west.green).toBeGreaterThan(west.blue);
  const sea = await at(area('0', '0', [0, 28], [41, 59]), 'biome,ice');
  expect(sea.blue).toBeGreaterThan(sea.red + 30);
  // As low as the sea, but dry in the picture.
  const hollow = await at(area('0', '0', [0, 28], [61, 79]), 'biome,ice');
  expect(hollow.red).toBeGreaterThan(hollow.blue + 30);
  const glacier = area('1', '2', [0, 28], [0, 59]);
  const ice = await at(glacier, 'biome,ice');
  expect(Math.min(ice.red, ice.green, ice.blue)).toBeGreaterThan(150);
  expect(ice.blue).toBeGreaterThanOrEqual(ice.red);
  // Woods stand where the picture shows tan ground that was farmed later.
  const woods = await at(area('1', '1', [30, 39], [44, 58]), 'biome,ice');
  expect(woods.green).toBeGreaterThan(woods.red + 30);
  // Without the ice layer, what would be there without ice.
  const bare = await at(glacier, 'biome');
  expect(Math.min(bare.red, bare.green, bare.blue)).toBeLessThan(100);
}

test('a lake of the date covers the land below its level, and only then', async ({ page }) => {
  // Land in the corner that has a lake at 21 ka (write_case in test_terrain_tiles.py), away from the edges of its cells.
  const cells = [29, 30, 31, 32, 33, 34].flatMap((row) => [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((column) => ({ row, column })))
    .filter(({ row, column }) => [-1, 0, 1].every((i) => [-1, 0, 1].every((j) =>
      EXPECTED.land[row + i]![column + j] === '1' && EXPECTED.classes[row + i]![column + j] === '1')));
  const blue = async ({ row, column }: { row: number; column: number }, year: number) => {
    const [lat, lon] = [90 - (row + 0.5) * 4.5, (column + 0.5) * 4.5 - 180];
    await open(page, `&t=${year}&lat=${lat}&lon=${lon}&h=3000000&mode=flat&layers=biome`);
    const spot = project(await page.evaluate(() => [...window.atlasMaps][0]!.view), { lat, lon })!;
    const colour = await colourAt(page, Math.round(spot.x), Math.round(spot.y));
    return colour[2]! > colour[0]! + 30;
  };
  const wet = cells.find(({ row, column }) => EXPECTED.low[row]![column] === '1')!;
  expect(await blue(wet, -19999)).toBe(true);
  expect(await blue(wet, 1950)).toBe(false);
});

async function expectReservoirAfterItsDam(page: Page): Promise<void> {
  const [lat, lon] = area('1', '1', [0, 27], [15, 37]);
  const blue = async (year: number) => {
    await open(page, `&t=${year}&lat=${lat}&lon=${lon}&h=3000000&mode=flat&layers=biome`);
    const spot = project(await page.evaluate(() => [...window.atlasMaps][0]!.view), { lat, lon })!;
    const colour = await colourAt(page, Math.round(spot.x), Math.round(spot.y));
    return colour[2]! > colour[0]! + 20;
  };
  expect(await blue(-19999)).toBe(false);
  expect(await blue(1950)).toBe(true);
}

test('a reservoir shows only on dates after its dam', async ({ page }) => {
  await expectReservoirAfterItsDam(page);
});

test.describe('on a touch screen', () => {
  test.use({ hasTouch: true });

  test('the satellite picture stays compressed, with its dry land and the years of dams', async ({ page }) => {
    const compressed: string[] = [];
    page.on('request', (request) => void (request.url().endsWith('.astc.gz') && compressed.push(request.url())));
    await expectLandscape(page);
    await expectReservoirAfterItsDam(page);
    expect(compressed.length).toBeGreaterThan(0);
  });
});

test('sea ice covers the sea of the date and stops at its coast', async ({ page }) => {
  const ICE = [0xdf, 0xea, 0xf2];
  const under = (colour: number[]) => ICE.map((v, i) => v * 0.88 + colour[i]! * 0.12);
  // Class 3 is an ice shelf: sea to the mask, with its top above the water.
  const places = [area('0', '012', [6, 19]), area('1', '012', [4, 19]), area('0', '012', [21, 36])] as const;
  for (const [i, [lat, lon]] of places.entries()) {
    const at = `&t=-19999&lat=${lat}&lon=${lon}&h=5000000&mode=flat`;
    await open(page, `${at}&layers=terrain`);
    const spot = project(await page.evaluate(() => [...window.atlasMaps][0]!.view), { lat, lon })!;
    const bare = await colourAt(page, Math.round(spot.x), Math.round(spot.y));
    await open(page, `${at}&layers=terrain,sea_ice`);
    // Ice on the northern sea only, not on northern land or on the southern sea.
    await expectColour(page, lat, lon, i === 0 ? under(bare) : bare);
  }
  // Without terrain, the sea of the source itself.
  await open(page, '&t=-19999&lat=15&lon=-80&h=12000000&mode=flat&layers=sea_ice');
  await expectColour(page, 40, -70, under(SEA));
  await expectColour(page, 40, -110, SEA);
  await expectColour(page, -10, -70, SEA);
});

/** The names on the map, once they are the ones expected. */
const expectNames = (page: Page, names: string[]) =>
  expect.poll(async () => JSON.parse((await page.locator('canvas.names').getAttribute('data-names')) ?? '[]')).toEqual(names);

for (const mode of ['globe', 'flat'] as const) {
  test(`states, capitals, seas and peoples have names on the ${mode}, those of the date`, async ({ page }) => {
    await open(page, `&t=1600&lat=20&lon=8&h=4600000&layers=states,names&mode=${mode}`);
    // Red and Blue share Crimson, which has one ring.
    await expectNames(page, ['Red', 'Old Blue', 'Crimson', 'Azure']);
    const date = page.getByLabel('Date', { exact: true }).first();
    await date.fill('1400 CE');
    await date.press('Enter');
    await expectNames(page, ['Red', 'Old Blue', 'Rustburg', 'Azure']);
    await open(page, `&t=800&lat=-40&lon=-58&h=4000000&layers=peoples,names&mode=${mode}`);
    await expectNames(page, ['Large people', 'Small people']);
  });
}

test('a click on a capital says whose it is, and the layer goes off', async ({ page }) => {
  await open(page, '&t=1600&lat=20&lon=8&h=4600000&layers=states,names&mode=flat');
  await expectNames(page, ['Red', 'Old Blue', 'Crimson', 'Azure']);
  const view = await page.evaluate(() => [...window.atlasMaps][0]!.view);
  const { x, y } = project(view, { lat: 30, lon: -5 })!;
  // Beside the ring, not on it.
  await page.getByTestId('gl-view').locator('canvas').click({ position: { x: x + 6, y: y - 5 } });
  const reading = page.getByTestId('reading-names');
  await expect(reading).toContainText('Crimson · Capital of Red');
  await expect(reading).toContainText('Crimson · Summer seat of Old Blue');
  expect(params(page).get('p')).toBe('30,-5');
  await page.locator('summary', { hasText: 'Layers' }).click();
  await page.getByLabel('Names and capitals').uncheck();
  await expectNames(page, []);
  await page.getByLabel('Names and capitals').check();
  await page.getByRole('button', { name: 'Text' }).click();
  await expect(page.getByTestId('text-view')).toContainText('Azure (Old Blue); Crimson (Old Blue); Crimson (Red)');
});

test('names give way to the markers of a war', async ({ page }) => {
  const at = '&t=1648&lat=20&lon=8&h=4600000&mode=flat&layers=states,names';
  await open(page, at);
  await expectNames(page, ['Red', 'Old Blue', 'Midway', 'Crimson', 'Azure']);
  await open(page, `${at},wars&war=island-war&step=1`);
  await expect(page.getByRole('button', { name: 'Battle of the River, 3 March 1648' })).toBeVisible();
  await expectNames(page, ['Red', 'Old Blue', 'Crimson', 'Azure']);
});

test('the inspector and the text view say who holds a place', async ({ page }) => {
  await open(page, '&t=1650&lat=20&lon=30&layers=states&p=20,30');
  const reading = page.getByTestId('inspector');
  await expect(reading).toContainText('Held by Old Blue');
  await expect(reading).toContainText('Blue takes the east.');
  await page.getByRole('button', { name: 'Text' }).click();
  await expect(page.getByTestId('text-view')).toContainText('Old Blue');
  await expect(page.getByTestId('text-view')).toContainText('Red');
});

const PEOPLES = JSON.parse(readFileSync(file('made-up-world/peoples.json')).toString()) as { name: string; colour: string; ink: string }[];
const channels = (colour: string) => [1, 3, 5].map((i) => parseInt(colour.slice(i, i + 2), 16));
const people = (name: string) => PEOPLES.find((p) => p.name === name)!;

for (const mode of ['globe', 'flat'] as const) {
  test(`peoples show as soft marks on the ${mode}, a small one on top of a large one`, async ({ page }) => {
    const mark = (name: string) => channels(people(name).colour).map((v, i) => v * 0.5 + SEA[i]! * 0.5);
    await open(page, `&t=800&lat=-40&lon=-55&h=12000000&layers=peoples&mode=${mode}`);
    await expectColour(page, -40, -62, mark('Small people'));
    await expectColour(page, -28, -50, mark('Large people'));
    // The hole, and outside.
    await expectColour(page, -48, -78, SEA);
    await expectColour(page, -35, -25, SEA);
    const date = page.getByLabel('Date', { exact: true }).first();
    await date.fill('400 CE');
    await date.press('Enter');
    await expectColour(page, -40, -62, mark('Large people'));
    await date.fill('1500 CE');
    await date.press('Enter');
    await expectColour(page, -40, -62, SEA);
  });

  test(`a migration shows as chevrons to the right of its way on the ${mode}`, async ({ page }) => {
    await open(page, `&t=1050&lat=0&lon=-130&h=5000000&layers=peoples&mode=${mode}`);
    const ink = channels(people('Large people').ink);
    /** The rows of the pixels in the ink of the migration. The map's own lines are bluer. */
    const inkRows = async () => {
      const shot = (await picture(page)).toString('base64');
      return page.evaluate(async ([data, ink]) => {
        const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${data}`)).blob());
        const context = new OffscreenCanvas(image.width, image.height).getContext('2d')!;
        context.drawImage(image, 0, 0);
        const { data: pixels } = context.getImageData(0, 0, image.width, image.height);
        const rows: number[] = [];
        for (let i = 0; i < pixels.length; i += 4) {
          if (ink.every((v, k) => Math.abs(pixels[i + k]! - v) < 25)) rows.push(Math.floor(i / 4 / image.width));
        }
        return rows;
      }, [shot, ink] as const);
    };
    const view = await page.evaluate(() => [...window.atlasMaps][0]!.view);
    const equator = project(view, { lat: 0, lon: -130 })!.y;
    const rows = await inkRows();
    expect(rows.length).toBeGreaterThan(40);
    const middle = rows.reduce((a, b) => a + b, 0) / rows.length;
    expect(middle - equator).toBeGreaterThan(1.5);
    expect(middle - equator).toBeLessThan(6);
  });
}

test('marshes show in their time', async ({ page }) => {
  const at = (year: number) => open(page, `&t=${year}&lat=14&lon=40&h=700000&layers=inland_water&mode=flat`);
  await at(1799);
  const wet = await picture(page);
  await at(1800);
  expect((await picture(page)).equals(wet)).toBe(false);
});

test('the inspector and the text view name the peoples, and say when the source has none', async ({ page }) => {
  await open(page, '&t=1050&lat=-40&lon=-60&layers=peoples&p=-40,-60');
  const reading = page.getByTestId('reading-peoples');
  await expect(reading).toContainText('Small people, Large people');
  await expect(reading).toContainText('They live among the large people. Sources: A book');
  await expect(page.getByTestId('layer-status-peoples')).toContainText('migrations under way: Large people');
  await page.getByRole('button', { name: 'Text' }).click();
  await expect(page.getByTestId('text-view')).toContainText('Large people; Small people');
  await open(page, '&t=1050&lat=0&lon=0&layers=peoples&p=5,5');
  await expect(reading).toContainText('That does not mean nobody lived here');
});

test('dark mode gives states and peoples dark colours, and light mode gives the old ones back', async ({ page }) => {
  await open(page, '&t=1700&lat=5&lon=40&h=15000000&layers=states,inland_water,peoples&mode=flat');
  await expectColour(page, 15, 40, states(BLUE));
  const before = await picture(page);
  await page.getByRole('button', { name: 'Switch to dark mode' }).click();
  await expectColour(page, 15, 40, states(channels(darkFill('#6080e0'))));
  await settled(page);
  await page.getByRole('button', { name: 'Switch to light mode' }).click();
  await expectColour(page, 15, 40, states(BLUE));
  await settled(page);
  expect((await picture(page)).equals(before)).toBe(true);
});

test('states return after the browser drops the graphics context', async ({ page }) => {
  await open(page, '&t=1700&lat=5&lon=40&h=15000000&layers=states,inland_water,peoples&mode=flat');
  const before = await picture(page);
  await loseContext(page);
  await settled(page);
  expect((await picture(page)).equals(before)).toBe(true);
});

const over = (ground: number[], colour: number[], opacity: number) => ground.map((v, i) => v * (1 - opacity) + colour[i]! * opacity);
const RED_INK = channels('#ad322c');
const BLUE_INK = channels('#24579a');

/** How many pixels of a square around a place have each of the colours. */
async function countColours(page: Page, lat: number, lon: number, size: number, colours: number[][]): Promise<number[]> {
  const view = await page.evaluate(() => [...window.atlasMaps][0]!.view);
  const { x, y } = project(view, { lat, lon })!;
  const shot = (await picture(page)).toString('base64');
  return page.evaluate(async ([data, left, top, size, colours]) => {
    const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${data}`)).blob());
    const context = new OffscreenCanvas(size, size).getContext('2d')!;
    context.drawImage(image, -left, -top);
    const { data: pixels } = context.getImageData(0, 0, size, size);
    return colours.map((colour) => {
      let count = 0;
      for (let i = 0; i < pixels.length; i += 4) if (colour.every((v, k) => Math.abs(pixels[i + k]! - v) <= 4)) count++;
      return count;
    });
  }, [shot, Math.round(x - size / 2), Math.round(y - size / 2), size, colours] as const);
}

for (const mode of ['globe', 'flat'] as const) {
  test(`a step of a war shows its borders, areas and front on the ${mode}`, async ({ page }) => {
    await open(page, `&t=1648&lat=15&lon=10&h=15000000&layers=states,wars&war=island-war&step=1&mode=${mode}`);
    await expect(page.getByTestId('war-story')).toContainText('Red marches');
    await settled(page);
    // Red's own land, and land gained by an agreement, inside a ring of its own.
    await expectColour(page, 25, -5, states(RED));
    await expectColour(page, 13, -27, over(states(RED), channels('#efcd5f'), 0.82));
    // Blue's land under red stripes, with the land between them as it was.
    const [stripes, between] = await countColours(page, 22, 22, 30, [over(states(BLUE), RED_INK, 0.52), states(BLUE)]);
    expect(stripes).toBeGreaterThan(60);
    expect(between).toBeGreaterThan(300);
    const [front] = await countColours(page, 22, 30, 12, [BLUE_INK]);
    expect(front).toBeGreaterThan(15);
  });
}

test('the outcome shows the land that changed hands, on the day of the step', async ({ page }) => {
  const at = async (step: number) => {
    await open(page, `&t=1648&lat=-20&lon=105&h=6000000&layers=states,wars&war=island-war&step=${step}&mode=flat`);
    await expect(page.getByTestId('war-story')).toContainText(`Step ${step} of 3`);
    await settled(page);
  };
  // In March nobody holds the island yet, though Blue does at the end of the year.
  await at(1);
  await expectColour(page, -20, 103, SEA);
  await at(3);
  const [stripes, between] = await countColours(page, -20, 103, 24, [over(states(BLUE), BLUE_INK, 0.52), states(BLUE)]);
  expect(stripes).toBeGreaterThan(40);
  expect(between).toBeGreaterThan(150);
  const before = await picture(page);
  await loseContext(page);
  await settled(page);
  expect((await picture(page)).equals(before)).toBe(true);
});

test('a war opens from the list and is followed step by step, and the link keeps it', async ({ page }) => {
  await page.setViewportSize({ width: 900, height: 600 });
  await open(page, '&t=1648&layers=states,wars&mode=flat');
  const list = page.getByTestId('war-picker');
  const wars = list.getByRole('combobox', { name: 'War' });
  await expect(wars).toHaveAttribute('placeholder', '2 wars in 1648 CE');
  await wars.click();
  // The year's wars are listed. The others are found by typing.
  await expect(list.getByRole('group', { name: 'In 1648 CE' }).getByRole('option')).toHaveText([/^Island War/, /^Old feud/]);
  // Typing filters the list, and Enter takes the first that is left.
  await wars.fill('isl');
  await expect(list.getByRole('option')).toHaveText([/^Island War/]);
  await wars.press('Enter');
  const story = page.getByTestId('war-story');
  await expect(story).toContainText('Red crosses the river.');
  await expect(story).toContainText('General Rust');
  await settled(page);
  // The map went to the step's view, above the credits.
  await expect.poll(() => Number(params(page).get('lon'))).toBe(5);
  expect(Number(params(page).get('lat'))).toBeLessThan(22);

  const overlay = page.getByTestId('step-overlay');
  await expect(overlay.locator('.arrow')).toHaveCount(2);
  await overlay.getByRole('button', { name: 'Battle of the River, 3 March 1648' }).click();
  await expect(page.getByTestId('marker-card')).toContainText('Red won.');
  await page.keyboard.press('Escape');
  await expect(page.getByTestId('marker-card')).toHaveCount(0);

  await story.getByRole('button', { name: 'Next' }).click();
  await expect(story).toContainText('Blue sails');
  // The list of steps names the one shown, and jumps to another.
  const steps = story.getByTestId('step-picker').getByRole('combobox', { name: 'Jump to a step' });
  await expect(steps).toHaveValue(/^2\. Blue sails/);
  await steps.click();
  await expect(story.getByTestId('step-picker').getByRole('option')).toHaveCount(3);
  await story.getByTestId('step-picker').getByRole('option', { name: /^1\./ }).click();
  await expect(story).toContainText('Red crosses the river.');
  await story.getByRole('button', { name: 'Next' }).click();
  await expect(story).toContainText('Blue sails');
  await expect(story.getByRole('link', { name: /landing/i })).toHaveAttribute('href', 'https://example.org/landing');
  await expect.poll(() => Number(params(page).get('lon'))).toBe(110);
  await page.reload();
  await settled(page);
  await expect(story).toContainText('Step 2 of 3');
  expect([params(page).get('war'), params(page).get('step')]).toEqual(['island-war', '2']);

  // A new date leaves the war.
  const date = page.getByLabel('Date', { exact: true }).first();
  await date.fill('1700 CE');
  await date.press('Enter');
  await expect(story).toHaveCount(0);
  expect(params(page).has('war')).toBe(false);

  // A war without steps has its summary only.
  await wars.click();
  await list.getByRole('option', { name: /Old feud/ }).click();
  await expect(story).toContainText('They never liked each other.');
  await expect(overlay).toHaveCount(0);
  // The field names the war on the map, and leaves it.
  await expect(wars).toHaveValue('Old feud');
  await list.getByRole('button', { name: 'Leave Old feud' }).click();
  await expect(story).toHaveCount(0);
});

test('the search opens a country, and the back button leaves its story', async ({ page }) => {
  await page.setViewportSize({ width: 900, height: 600 });
  // Long before the first war, and with that layer off.
  await open(page, '&t=-9999&layers=ice&mode=flat');
  const search = page.getByRole('combobox', { name: 'Search' });
  await search.click();
  // Commanders and countries are listed before anything is typed.
  const options = page.getByRole('option');
  await expect(options).toHaveText([/^General Rust/, 'Norway', 'Sweden', 'Vatican City']);
  await search.fill('swed');
  await expect(options).toHaveText(['Sweden']);
  await search.press('Enter');
  const story = page.getByTestId('war-story');
  await expect(story.getByRole('heading', { name: 'Sweden' })).toBeVisible();
  const chapters = story.getByTestId('story-picker');
  await chapters.getByRole('combobox', { name: 'Wars' }).click();
  await expect(chapters.getByRole('option')).toHaveText([/^Old feud.*summary only/, /^Island War.*2 steps/]);
  await page.keyboard.press('Escape');
  await expect.poll(() => Number(params(page).get('lon'))).toBe(20);
  expect([params(page).get('country'), params(page).get('t'), params(page).has('step')]).toEqual(['se', '-9999', false]);

  await story.getByRole('button', { name: 'Follow the story, 2 steps' }).click();
  await expect(story).toContainText('Red marches');
  await expect.poll(() => params(page).get('t')).toBe('1648');
  // The war's second step is about Norway alone.
  await story.getByRole('button', { name: 'Next' }).click();
  await expect(story).toContainText('The island is Blue');
  await expect(story).toContainText('Step 2 of 2');
  // The view has come to rest.
  await expect.poll(() => Number(params(page).get('lon'))).toBe(110);

  await page.goBack();
  await expect(story.getByRole('heading', { name: 'Sweden' })).toBeVisible();
  await expect.poll(() => params(page).get('t')).toBe('-9999');
  await page.goBack();
  await expect(story).toHaveCount(0);
  await page.goForward();
  await page.goForward();
  await expect(story).toContainText('Step 2 of 2');
});

test('a link to a commander finds its place, and shows a journey between wars', async ({ page }) => {
  await open(page, '&commander=general-rust&step=2&layers=states,wars&mode=flat');
  const story = page.getByTestId('war-story');
  await expect(story).toContainText('The way home');
  await expect.poll(() => params(page).get('t')).toBe('1648');
  // By land, then back by sea.
  const journey = page.getByTestId('step-overlay').locator('.journey');
  await expect(journey.locator('.land')).toHaveCount(1);
  await expect(journey.locator('.water')).toHaveCount(1);
  await expect(journey.locator('circle')).toHaveCount(3);
  await expect(journey.locator('.water')).toHaveAttribute('d', /^M[\d.]+,[\d.]+C/);
  await expect(page.getByTestId('war-legend')).toContainText('The way by sea or river');
  // The map went to the step's view, about the middle of the journey.
  await expect.poll(() => Number(params(page).get('lon'))).toBe(0);

  await story.getByRole('button', { name: '‹ General Rust' }).click();
  await expect(story).toContainText('Rust led the Reds.');
  const chapters = story.getByTestId('story-picker');
  await chapters.getByRole('combobox', { name: 'Wars and journeys' }).click();
  await expect(chapters.getByRole('option')).toHaveText([/^Island War.*2 steps/, /^The way home.*journey between wars/]);
  // A journey opens from the list too.
  await chapters.getByRole('option', { name: /^The way home/ }).click();
  await expect(story).toContainText('The way home');
});

test('the search finds a step of a war, and says when there is nothing', async ({ page }) => {
  await open(page, '&t=1648&layers=wars&mode=flat');
  const search = page.getByRole('combobox', { name: 'Search' });
  await search.fill('xyz');
  await expect(page.getByText(/^Nothing found/)).toBeVisible();
  await search.fill('sails');
  await page.keyboard.press('ArrowDown');
  await expect(page.getByRole('option', { name: /Blue sails/ })).toHaveAttribute('aria-selected', 'true');
  await page.keyboard.press('Enter');
  await expect(page.getByTestId('war-story')).toContainText('Step 2 of 3');
});

test('the country and commander lists are there before the first war, and load when opened', async ({ page }) => {
  await page.setViewportSize({ width: 900, height: 600 });
  // Long before the timeline begins, so that nothing has loaded its index yet.
  await open(page, '&t=-9999&layers=states,wars&mode=flat');
  const countryList = page.getByTestId('country-picker');
  const countries = countryList.getByRole('combobox', { name: 'Country' });
  await expect(countries).toHaveAttribute('placeholder', 'All countries');
  await countries.click();
  await expect(countryList.getByRole('group', { name: 'Europe' }).getByRole('option')).toHaveText([/^Norway/, /^Sweden/, /^Vatican City/]);
  await expect(countries).toHaveAttribute('placeholder', 'All 3 countries');
  await page.keyboard.press('Escape');

  const commanderList = page.getByTestId('commander-picker');
  const commanders = commanderList.getByRole('combobox', { name: 'Commander' });
  await commanders.click();
  await commanderList.getByRole('option', { name: /General Rust/ }).click();
  await expect(page.getByTestId('war-story').getByRole('heading', { name: 'General Rust' })).toBeVisible();
  await expect(commanders).toHaveValue('General Rust');
});

test('a link to a story that is not there opens the map without it', async ({ page }) => {
  await open(page, '&t=1648&layers=wars&mode=flat&country=xx');
  await expect(page.getByTestId('war-picker')).toBeVisible();
  await expect.poll(() => params(page).has('country')).toBe(false);
});

test('a link to a step of a country whose wars are told only in short opens its page', async ({ page }) => {
  // Vatican City's only war has no steps, so the country has none either.
  await open(page, '&t=1648&mode=flat&country=va&step=1');
  const story = page.getByTestId('war-story');
  await expect(story.getByRole('heading', { name: 'Vatican City' })).toBeVisible();
  const chapters = story.getByTestId('story-picker');
  await chapters.getByRole('combobox', { name: 'Wars' }).click();
  await expect(chapters.getByRole('option')).toHaveText([/^Old feud.*summary only/]);
  await expect(story).not.toContainText('Loading the war');
});

test('a phone shows the credits behind a button', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 600 });
  await open(page, '&layers=ice&mode=flat');
  const credits = page.locator('.credits p');
  await expect(credits).toBeHidden();
  await page.getByRole('button', { name: 'Sources of the map' }).click();
  await expect(credits).toBeVisible();
  await page.setViewportSize({ width: 900, height: 600 });
  await expect(credits).toBeVisible();
});

test('the search goes to a state, and to its time if it was not there', async ({ page }) => {
  await open(page, '&t=1950&layers=ice&mode=flat');
  const search = page.getByRole('combobox', { name: 'Search' });
  await search.fill('red');
  await expect(page.getByRole('option').first()).toHaveText(/^Red480 BCE–1899 CE$/);
  await search.press('Enter');
  await expect.poll(() => params(page).get('t')).toBe('-479');
  // The middle of its land. The edge of the flat map keeps the view a little further south.
  await expect.poll(() => Number(params(page).get('lon'))).toBe(5);
  expect(params(page).get('layers')).toBe('ice,states,names');
});

test('the search goes to a town with a pin, and to a sea by its name', async ({ page }) => {
  await page.setViewportSize({ width: 900, height: 600 });
  await open(page, '&t=1600&layers=states&mode=flat');
  const search = page.getByRole('combobox', { name: 'Search' });
  await search.fill('crim');
  await expect(page.getByRole('option')).toHaveText([/^Crimson.*Capital of Red and 1 more$/]);
  await search.press('Enter');
  await expect.poll(() => params(page).get('lon')).toBe('-5');
  expect([params(page).get('lat'), params(page).get('p'), params(page).get('t')]).toEqual(['30', '30,-5', '1600']);
  await expect(page.getByTestId('inspector')).toContainText('Held by Red');

  await search.fill('middle');
  await expect(page.getByRole('option')).toHaveText([/^Middle Sea.*Water$/]);
  await search.press('Enter');
  await expect.poll(() => params(page).get('lat')).toBe('-10');
  // Its name needs the layer of names, which was off.
  await expect.poll(() => params(page).get('layers')).toBe('states,names');
  // The pin belonged to the town.
  expect(params(page).has('p')).toBe(false);
});
