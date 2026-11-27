import { readFileSync } from 'node:fs';
import { expect, type Page, test } from '@playwright/test';

const CATALOGUE = readFileSync(new URL('./fixtures/catalogue.json', import.meta.url), 'utf8');
// A 1 x 1 transparent PNG.
const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=',
  'base64',
);

// Serve a fixed catalogue so the tests do not depend on the local data directory.
test.beforeEach(async ({ page }) => {
  await page.route('**/data/dev/catalogue.json', (route) =>
    route.fulfill({ contentType: 'application/json', body: CATALOGUE }),
  );
  await page.route('**/data/dev/fixture/**', (route) =>
    route.fulfill({ contentType: 'image/png', body: PNG }),
  );
});

/** Collect console errors, uncaught exceptions and failed requests on the page. */
function watchForErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on('console', (msg) => msg.type() === 'error' && errors.push(`console: ${msg.text()}`));
  page.on('pageerror', (error) => errors.push(`exception: ${error.message}`));
  page.on('response', (res) => res.status() >= 400 && errors.push(`${res.status()} ${res.url()}`));
  return errors;
}

const params = (page: Page) => new URL(page.url()).searchParams;

test('globe renders and state survives a reload', async ({ page }) => {
  const errors = watchForErrors(page);
  await page.goto('/?lat=60&lon=18&h=8000000&t=-19999&layers=ice&mode=globe&r=dev');

  await expect(page.getByTestId('cesium-view').locator('canvas')).toBeVisible();
  await expect(page.getByLabel('Date', { exact: true }).first()).toHaveValue('20,000 BCE');
  await expect(page.getByLabel('Ice and glaciers')).toBeChecked();
  await expect(page.getByLabel('Coastlines and sea level')).not.toBeChecked();

  await page.getByLabel('Coastlines and sea level').check();
  await expect.poll(() => params(page).get('layers')).toBe('coastline,ice');
  await expect(page.getByTestId('layer-status-coastline')).toBeVisible();

  await page.reload();
  await expect(page.getByLabel('Coastlines and sea level')).toBeChecked();
  expect(errors).toEqual([]);
});

test('date entry, coordinate search and view modes update the link', async ({ page }) => {
  const errors = watchForErrors(page);
  await page.goto('/');

  const date = page.getByLabel('Date', { exact: true }).first();
  await date.fill('9700 BCE');
  await date.press('Enter');
  await expect.poll(() => params(page).get('t')).toBe('-9699');

  await date.fill('9700');
  await date.press('Enter');
  await expect(page.getByText('Enter a year with BCE or CE')).toBeVisible();
  expect(params(page).get('t')).toBe('-9699');

  const search = page.getByLabel('Search');
  await search.fill('33.9S 151.2E');
  await search.press('Enter');
  await expect.poll(() => params(page).get('lat')).toBe('-33.9');
  expect(params(page).get('lon')).toBe('151.2');

  await page.getByRole('button', { name: 'Flat map' }).click();
  await expect(page.getByTestId('cesium-view').locator('canvas')).toBeVisible();
  expect(params(page).get('mode')).toBe('flat');

  await page.getByRole('button', { name: 'Text' }).click();
  await expect(page.getByTestId('text-view')).toContainText('9700 BCE');
  await expect(page.getByTestId('text-view')).toContainText('33.9000° S, 151.2000° E');
  expect(errors).toEqual([]);
});

test('layers show the nearest snapshot with its own date', async ({ page }) => {
  const errors = watchForErrors(page);
  const images: string[] = [];
  page.on('request', (req) => req.url().endsWith('.png') && images.push(new URL(req.url()).pathname));
  await page.goto('/?t=-19999&layers=coastline&mode=globe');

  const status = page.getByTestId('layer-status-coastline');
  await expect(status).toContainText('Shown: 19,051 BCE');
  await expect(status).toContainText('21 ka BP, counting present as 1950 (assumed)');
  await expect(status).toContainText('Internal only');
  await expect.poll(() => images).toContain('/data/dev/fixture/21ka/land.png');

  const date = page.getByLabel('Date', { exact: true }).first();
  await date.fill('1900 CE');
  await date.press('Enter');
  await expect(status).toContainText('Shown: 1950 CE');
  await expect.poll(() => images).toContain('/data/dev/fixture/0ka/land.png');

  await page.getByRole('button', { name: 'Text' }).click();
  const text = page.getByTestId('text-view');
  await expect(text).toContainText('Published reconstruction: Fixture reconstruction');
  await expect(text).toContainText('19 km');
  await expect(text).toContainText('Unknown. The source reports none.');
  expect(errors).toEqual([]);
});

test('tiled terrain requests tiles for the nearest snapshot', async ({ page }) => {
  const errors = watchForErrors(page);
  const tiles: string[] = [];
  page.on('request', (req) => req.url().includes('/terrain/') && tiles.push(new URL(req.url()).pathname));
  await page.goto('/?t=-19999&layers=terrain&mode=flat');

  await expect(page.getByTestId('layer-status-terrain')).toContainText('21 ka BP');
  await expect.poll(() => tiles.length).toBeGreaterThan(0);
  // Every request follows the {z}/{x}/{y} template of the 21 ka snapshot and stays within max_level.
  for (const tile of tiles) {
    const match = tile.match(/^\/data\/dev\/fixture\/21ka\/terrain\/(\d+)\/(\d+)\/(\d+)\.png$/);
    expect(match, tile).not.toBeNull();
    expect(Number(match![1])).toBeLessThanOrEqual(1);
  }
  expect(errors).toEqual([]);
});
