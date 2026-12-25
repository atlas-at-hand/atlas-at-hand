import { readFileSync } from 'node:fs';
import { expect, type Page, test } from '@playwright/test';

const CATALOGUE = readFileSync(new URL('./fixtures/catalogue.json', import.meta.url), 'utf8');
// Terrain and a date's grid, borrowed from the renderer's test release (see gl.spec.ts).
const shared = (path: string) => readFileSync(new URL(`../../shared/gl-case/${path}`, import.meta.url));
const GRID = shared('model/21ka/surface.webp');

test.use({ viewport: { width: 760, height: 380 } });

// Serve a fixed catalogue so the tests do not depend on the local data directory.
test.beforeEach(async ({ page }) => {
  await page.route('**/data/dev/catalogue.json', (route) =>
    route.fulfill({ contentType: 'application/json', body: CATALOGUE }),
  );
  await page.route('**/data/dev/terrain/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/data/dev/', '');
    return route.fulfill({ contentType: path.endsWith('.json') ? 'application/json' : 'image/webp', body: shared(path) });
  });
  await page.route('**/data/dev/fixture/**', (route) => {
    const name = new URL(route.request().url()).pathname.split('/').pop()!;
    if (name.endsWith('.geojson')) {
      return route.fulfill({
        contentType: 'application/geo+json',
        body: readFileSync(new URL(`./fixtures/${name}`, import.meta.url)),
      });
    }
    if (!name.endsWith('.tif')) return route.fulfill({ contentType: 'image/webp', body: GRID });
    // GeoTIFF readers use range requests, so answer them as the data server does.
    const file = readFileSync(new URL(`./fixtures/${name}`, import.meta.url));
    const match = route.request().headers().range?.match(/^bytes=(\d+)-(\d*)$/);
    if (!match) return route.fulfill({ contentType: 'image/tiff', body: file });
    const start = Number(match[1]);
    const end = Math.min(match[2] ? Number(match[2]) : file.length - 1, file.length - 1);
    return route.fulfill({
      status: 206,
      contentType: 'image/tiff',
      headers: { 'Content-Range': `bytes ${start}-${end}/${file.length}`, 'Accept-Ranges': 'bytes' },
      body: file.subarray(start, end + 1),
    });
  });
});

/** Collect console errors, uncaught exceptions and failed requests on the page. */
function watchForErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on('console', (msg) => msg.type() === 'error' && errors.push(`console: ${msg.text()}`));
  // WebKit reports a request that a reload cuts off as a failed access check. The data here comes from the page's own
  // origin, so no real access check can fail.
  page.on('pageerror', (error) => /\/data\/.* due to access control checks\.$/.test(error.message) || errors.push(`exception: ${error.message}`));
  page.on('response', (res) => res.status() >= 400 && errors.push(`${res.status()} ${res.url()}`));
  return errors;
}

/** Reload once the map has come to rest: WebKit reports a fetch that the reload cuts off as an error of the page. */
async function reload(page: Page): Promise<void> {
  await expect(page.getByTestId('gl-view').locator('canvas')).toHaveAttribute('data-idle', 'true');
  await page.reload();
}

/** The list of layers is folded away. */
const openLayers = (page: Page) => page.locator('summary', { hasText: 'Layers' }).click();
/** A value in the page's link. Read from the page: Playwright's page.url() may miss a change made without navigating. */
const inLink = (page: Page, key: string) => page.evaluate((name) => new URLSearchParams(location.search).get(name), key);

test('globe renders and state survives a reload', async ({ page }) => {
  const errors = watchForErrors(page);
  await page.goto('/?lat=60&lon=18&h=8000000&t=-19999&layers=ice&mode=globe&r=dev');

  await expect(page.getByTestId('gl-view').locator('canvas')).toBeVisible();
  await expect(page.getByLabel('Date', { exact: true }).first()).toHaveValue('20,000 BCE');
  await expect(page.getByLabel('Ice and glaciers')).toBeChecked();
  await expect(page.getByLabel('Coastlines and sea level')).not.toBeChecked();

  await expect(page.getByLabel('Coastlines and sea level')).toBeHidden();
  await openLayers(page);
  await page.getByLabel('Coastlines and sea level').check();
  await expect.poll(() => inLink(page, 'layers')).toBe('coastline,ice');
  await expect(page.getByTestId('layer-status-coastline')).toBeVisible();

  await reload(page);
  await expect(page.getByLabel('Coastlines and sea level')).toBeChecked();
  expect(errors).toEqual([]);
});

test('date entry, coordinate search and view modes update the link', async ({ page }) => {
  const errors = watchForErrors(page);
  await page.goto('/');

  const date = page.getByLabel('Date', { exact: true }).first();
  await date.fill('9700 BCE');
  await date.press('Enter');
  await expect.poll(() => inLink(page, 't')).toBe('-9699');

  await date.fill('9700');
  await date.press('Enter');
  await expect(page.getByText('Enter a year with BCE or CE')).toBeVisible();
  expect(await inLink(page, 't')).toBe('-9699');

  const search = page.getByLabel('Search');
  await search.fill('33.9S 151.2E');
  await search.press('Enter');
  await expect.poll(() => inLink(page, 'lat')).toBe('-33.9');
  expect(await inLink(page, 'lon')).toBe('151.2');

  await page.getByRole('button', { name: 'Flat map' }).click();
  await expect(page.getByTestId('gl-view').locator('canvas')).toBeVisible();
  await expect.poll(() => inLink(page, 'mode')).toBe('flat');

  await page.getByRole('button', { name: 'Text' }).click();
  await expect(page.getByTestId('text-view')).toContainText('9700 BCE');
  await expect(page.getByTestId('text-view')).toContainText('33.9000° S, 151.2000° E');
  expect(errors).toEqual([]);
});

test('the dial turns through single years and the slider through all of them', async ({ page }) => {
  const errors = watchForErrors(page);
  await page.goto('/?t=1648');
  const date = page.getByLabel('Date', { exact: true }).first();
  const dial = page.getByRole('slider', { name: 'Date dial' });
  await expect(dial).toHaveAttribute('aria-valuetext', '1648 CE');

  await dial.press('ArrowRight');
  await expect(date).toHaveValue('1649 CE');
  await dial.press('PageDown');
  await expect(date).toHaveValue('1639 CE');

  // Dragged to the left, later years come up. Held still before it is let go, it does not run on.
  await dial.scrollIntoViewIfNeeded();
  // The dial is still turning from the last key, and a drag would start from where it has got to.
  await page.waitForTimeout(300);
  const { x, y, width } = (await dial.boundingBox())!;
  const perYear = ((width / 2 - 4) / Math.sin((40 * Math.PI) / 180) - 26) * ((80 * Math.PI) / 180) / 100;
  const [middle, rim] = [x + width / 2, y + 35];
  await page.mouse.move(middle, rim);
  await page.mouse.down();
  await page.mouse.move(middle - 10.2 * perYear, rim, { steps: 4 });
  await expect(date).toHaveValue('1649 CE');
  await page.waitForTimeout(100);
  await page.mouse.up();
  await expect.poll(() => inLink(page, 't')).toBe('1649');

  // The dial follows a year that was typed in, and goes by tens before 3000 BCE.
  await date.fill('12000 BCE');
  await date.press('Enter');
  await expect(dial).toHaveAttribute('aria-valuetext', '12,000 BCE');
  await dial.press('ArrowLeft');
  await expect(date).toHaveValue('12,010 BCE');

  const slider = page.getByRole('slider', { name: 'Date', exact: true });
  await slider.press('ArrowRight');
  await expect(date).toHaveValue('12,000 BCE');
  await slider.press('Home');
  await expect(date).toHaveValue('20,000 BCE');
  await expect(dial).toHaveAttribute('aria-valuetext', '20,000 BCE');
  expect(errors).toEqual([]);
});

test('dark mode follows the device until it is chosen, and the choice stays', async ({ page }) => {
  const errors = watchForErrors(page);
  const root = page.locator('html');
  await page.goto('/');
  await expect(root).toHaveAttribute('data-theme', 'light');
  await page.emulateMedia({ colorScheme: 'dark' });
  await expect(root).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('.panel')).toHaveCSS('background-color', 'rgb(22, 30, 39)');

  await page.getByRole('button', { name: 'Switch to light mode' }).click();
  await expect(root).toHaveAttribute('data-theme', 'light');
  await expect(page.locator('.panel')).toHaveCSS('background-color', 'rgb(255, 255, 255)');
  await reload(page);
  await expect(root).toHaveAttribute('data-theme', 'light');
  await page.getByRole('button', { name: 'Switch to dark mode' }).click();
  await page.emulateMedia({ colorScheme: 'light' });
  await reload(page);
  await expect(root).toHaveAttribute('data-theme', 'dark');
  expect(errors).toEqual([]);
});

test('layers show the nearest snapshot with its own date', async ({ page }) => {
  const errors = watchForErrors(page);
  const grids: string[] = [];
  page.on('request', (req) => req.url().includes('/fixture/') && grids.push(new URL(req.url()).pathname));
  await page.goto('/?t=-19999&layers=coastline&mode=globe');

  const status = page.getByTestId('layer-status-coastline');
  await expect(status).toContainText('Shown: 19,051 BCE');
  await expect(status).toContainText('21 ka BP, counting present as 1950 (assumed)');
  await expect(status).toContainText('Internal only');
  await expect.poll(() => grids).toContain('/data/dev/fixture/21ka/land.webp');
  expect(grids).not.toContain('/data/dev/fixture/0ka/land.webp');

  const date = page.getByLabel('Date', { exact: true }).first();
  await date.fill('1900 CE');
  await date.press('Enter');
  await expect(status).toContainText('Shown: 1950 CE');
  await expect.poll(() => grids).toContain('/data/dev/fixture/0ka/land.webp');

  await page.getByRole('button', { name: 'Text' }).click();
  const text = page.getByTestId('text-view');
  await expect(text).toContainText('Published reconstruction: Fixture reconstruction');
  await expect(text).toContainText('19 km');
  await expect(text).toContainText('Unknown. The source reports none.');
  expect(errors).toEqual([]);
});

test('every date shares the terrain, so a date change loads only its own grid', async ({ page }) => {
  const errors = watchForErrors(page);
  const requests: string[] = [];
  page.on('request', (req) => req.url().includes('/data/dev/') && requests.push(new URL(req.url()).pathname));
  const settled = () => expect(page.getByTestId('gl-view').locator('canvas')).toHaveAttribute('data-idle', 'true');
  await page.goto('/?t=-19999&layers=terrain&mode=flat');
  await expect.poll(() => requests).toContain('/data/dev/fixture/21ka/terrain.webp');
  await settled();

  requests.length = 0;
  const date = page.getByLabel('Date', { exact: true }).first();
  await date.fill('1900 CE');
  await date.press('Enter');
  await expect.poll(() => requests).toContain('/data/dev/fixture/0ka/terrain.webp');
  await settled();
  expect(requests).toEqual(['/data/dev/fixture/0ka/terrain.webp']);
  expect(errors).toEqual([]);
});

test('inspecting a point shows values, the anomaly split and the alternative', async ({ page }) => {
  const errors = watchForErrors(page);
  // The north-west fixture cell: terrain 1500 m on a 300 m base, grounded ice, and land in the alternative.
  await page.goto('/?t=-19999&layers=terrain,ice&mode=globe&p=45,-135');

  const terrain = page.getByTestId('reading-terrain');
  await expect(terrain).toContainText('1,500 m relative to the sea level of the shown date');
  await expect(terrain).toContainText('Modern GEBCO value 300 m, change since present +1,200 m');
  const ice = page.getByTestId('reading-ice');
  await expect(ice).toContainText('Grounded ice');
  await expect(ice).toContainText('Alternative reconstruction, 20.9 ka BP');
  await expect(ice).toContainText('Ice-free land');

  await page.getByRole('button', { name: 'Close' }).click();
  await expect(page.getByTestId('inspector')).toHaveCount(0);
  expect(await inLink(page, 'p')).toBeNull();
  expect(errors).toEqual([]);
});

test('variants and reconstructions switch the product and stay in the link', async ({ page }) => {
  const errors = watchForErrors(page);
  await page.goto('/?t=-19999&layers=terrain,ice&mode=globe');

  await openLayers(page);
  await page.getByRole('radio', { name: 'Bedrock beneath the ice' }).check();
  await expect.poll(() => inLink(page, 'var')).toBe('terrain:bedrock');
  await page.getByRole('radio', { name: 'Top surface' }).check();
  await expect.poll(() => inLink(page, 'var')).toBeNull();

  await page.getByLabel('Reconstruction').selectOption('alt');
  await expect.poll(() => inLink(page, 'rec')).toBe('alt');
  await expect(page.getByTestId('layer-status-ice')).toContainText('20.9 ka BP');
  // Terrain has no alternative product, so it keeps the first reconstruction.
  await expect(page.getByTestId('layer-status-terrain')).toContainText('21 ka BP');
  expect(errors).toEqual([]);
});

test('compare shows two synchronized views with their own dates', async ({ page }) => {
  const errors = watchForErrors(page);
  await page.goto('/?t=-19999&layers=coastline&mode=globe');
  await page.getByLabel('Compare with another date').check();

  await expect(page.getByTestId('gl-view-compare')).toBeVisible();
  await expect.poll(() => inLink(page, 't2')).toBe(String(new Date().getFullYear()));
  await expect(page.getByTestId('layer-compare-coastline')).toContainText('1950 CE');
  await expect(page.locator('.view-label')).toHaveText(['20,000 BCE', `${new Date().getFullYear()} CE`]);

  await page.getByLabel('Compare with another date').uncheck();
  await expect(page.getByTestId('gl-view-compare')).toHaveCount(0);
  expect(errors).toEqual([]);
});

test('the inspector lists sea-level observations near its point, with the coastline layer', async ({ page }) => {
  const errors = watchForErrors(page);
  await page.goto('/?t=-19999&layers=coastline&mode=flat&p=0,0');
  await expect(page.getByTestId('reading-observations')).toContainText('observed -120.0 m (-123.0 m to -117.0 m), model -118 m');
  await expect(page.getByTestId('reading-observations')).toContainText('Source: Fixture');

  await openLayers(page);
  await page.getByLabel('Coastlines and sea level').uncheck();
  await expect(page.getByTestId('reading-observations')).toHaveCount(0);
  expect(errors).toEqual([]);
});

test('roads show in their years, and a click says which', async ({ page }) => {
  const errors = watchForErrors(page);
  const files: Record<string, unknown> = {
    'catalogue.json': {
      ...JSON.parse(CATALOGUE),
      vectors: [{
        id: 'roads', layer: 'roads', title: 'Made-up roads', source_id: 'roads', evidence_class: 'derived_estimate', method: '', uncertainty: { state: 'unknown' },
        attribution: 'Nobody', citation: '', publishable: true, first_year: -311, last_year: 480, legend: [{ label: 'Roman road', colour: '#8c3b1f' }], index: 'roads/index.json',
      }],
    },
    'roads/index.json': { first_year: -311, last_year: 480, far: 'roads/far.json', parts: { far: 100, near: 100 }, boxes: [{ box: [0, 10, 20, 10], path: 'roads/near/0_10.json' }] },
    'roads/far.json': [[[0, -311, 480, [0, 1000, 2000, 0]]]],
    // One that people still use, one as releases up to 2026-12-25.5 have it, and a way that is only estimated.
    'roads/near/0_10.json': [
      [0, -311, 9999, [0, 1000, 2000, 0], 'Here-There', 'Via Media', -311, null, 'A book', 1750],
      [0, -311, 480, [0, 1000, 2000, 0], 'Here-Beyond', null, null, null, null, 1],
      [4, 50, 480, [0, 1000, 2000, 0], 'way'],
    ],
  };
  for (const [path, body] of Object.entries(files)) await page.route(`**/data/dev/${path}`, (route) => route.fulfill({ json: body }));
  const canvas = page.getByTestId('gl-view').locator('canvas');
  const picture = async (year: number) => {
    await page.goto(`/?t=${year}&lat=10&lon=10&h=800000&layers=roads`);
    await expect(canvas).toHaveAttribute('data-idle', 'true');
    return (await canvas.screenshot()).toString('base64');
  };
  const before = await picture(-400);
  const then = await picture(100);
  expect(then === before).toBe(false);
  await canvas.click();
  await expect(page.getByTestId('reading-roads')).toContainText('Here-There');
  await expect(page.getByTestId('reading-roads')).toContainText('Main road, course certain. Via Media. In the source from 312 BCE to an unknown date. Shown from about 312 BCE, and people still go this way. A modern road took about the same line around 1750 CE.');
  await expect(page.getByTestId('reading-roads')).toContainText('to about 480 CE, when a modern road probably took its place.');
  await expect(page.getByTestId('reading-roads')).toContainText('People probably went about this way from around 50 CE until a road was built around 480 CE.');
  await openLayers(page);
  await expect(page.getByTestId('layer-status-roads')).toContainText('Main roads are wider than secondary ones');
  await picture(500);
  await openLayers(page);
  await expect(page.getByTestId('layer-status-roads')).toContainText('Not mapped after 480 CE');
  expect(errors).toEqual([]);
});

test('trade routes can be chosen at any date and clicked', async ({ page }) => {
  const errors = watchForErrors(page);
  const set = {
    id: 'trade-routes-sea', layer: 'routes', title: 'Sea routes', source_id: 'trade-routes', evidence_class: 'derived_estimate', method: '', uncertainty: { state: 'unknown' },
    attribution: 'Nobody', citation: '', publishable: true, first_year: 1000, last_year: 1500, legend: [{ label: 'Sea route', colour: '#8fe3ff' }], index: 'routes/index.json',
  };
  const line = [0, 1000, 2000, 0];
  const files: Record<string, unknown> = {
    'catalogue.json': { ...JSON.parse(CATALOGUE), vectors: [set] },
    'routes/index.json': { first_year: 1000, last_year: 1500, far: 'routes/far.json', parts: { far: 100, near: 100 }, boxes: [{ box: [-180, -90, 180, 90], path: 'routes/near.json' }], routes: 'routes/routes.json' },
    'routes/far.json': [[[2, 1000, 1500, line, 0]]],
    'routes/near.json': [[2, 1000, 1500, line, 0, 'Eastward', 'sea']],
    'routes/routes.json': [{ id: 'made-up', name: 'Made-up lane', goods: ['salt', 'fish'], note: 'Ships carry salt.', sources: ['A book'], years: [1000, 1500], periods: [[1000, 1500]], box: [0, 10, 20, 10] }],
  };
  for (const [path, body] of Object.entries(files)) await page.route(`**/data/dev/${path}`, (route) => route.fulfill({ json: body }));
  const canvas = page.getByTestId('gl-view').locator('canvas');
  await page.goto('/?t=1800&lat=10&lon=10&h=800000&layers=routes');
  await page.getByTestId('route-picker').getByRole('combobox').fill('salt');
  await page.keyboard.press('Enter');
  await expect(page.getByTestId('route-panel')).toContainText('Ships carry salt.');
  await expect(page).toHaveURL(/t=1250/);
  await page.goto('/?t=1200&lat=10&lon=10&h=800000&layers=routes');
  await expect(canvas).toHaveAttribute('data-idle', 'true');
  await canvas.click();
  await expect(page.getByTestId('reading-routes')).toContainText('Made-up lane');
  await expect(page.getByTestId('reading-routes')).toContainText('Eastward. By sea, stops known, way between them estimated. 1000–1500 CE. Salt, fish.');
  expect(errors).toEqual([]);
});
