import { expect, type Page, test } from '@playwright/test';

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
  await expect(page.getByTestId('text-view')).toContainText('9,700 BCE');
  await expect(page.getByTestId('text-view')).toContainText('33.9000° S, 151.2000° E');
  expect(errors).toEqual([]);
});
