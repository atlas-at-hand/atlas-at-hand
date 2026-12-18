import { existsSync, readFileSync } from 'node:fs';
import { expect, type Page, test } from '@playwright/test';
import type { GlobeMap } from '../src/gl/map';

declare global {
  interface Window {
    atlasMaps: Set<GlobeMap>;
  }
}

// The made-up town of pipeline/tests/made_up_city.py, at Rome's place: an arena from the year 80, houses from 100 BCE
// until 500 and blocks of flats from 1950.
const file = (path: string) => new URL(`../../shared/gl-case/${path}`, import.meta.url);

test.use({ viewport: { width: 900, height: 600 } });

test.beforeEach(async ({ page }) => {
  await page.route('**/data/gl-case/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/data/gl-case/', '');
    if (!existsSync(file(path))) return route.fulfill({ status: 404 });
    const type = path.endsWith('.json') ? 'application/json' : path.endsWith('.webp') ? 'image/webp' : 'application/octet-stream';
    return route.fulfill({ contentType: type, body: readFileSync(file(path)) });
  });
});

const HERE = '&lat=41.8925&lon=12.4853&layers=names,cities';
const canvas = (page: Page) => page.getByTestId('gl-view').locator('canvas').first();
const settled = (page: Page) => expect(canvas(page)).toHaveAttribute('data-idle', 'true', { timeout: 20_000 });
const params = (page: Page) => new URL(page.url()).searchParams;

async function open(page: Page, query: string): Promise<void> {
  await page.goto(`/?r=gl-case${query}`);
  await settled(page);
}

const picture = (page: Page) => canvas(page).screenshot({ style: '.credits, canvas.names, .camera-buttons { visibility: hidden }' });
const names = async (page: Page) => JSON.parse((await page.locator('canvas.names').getAttribute('data-names')) ?? '[]') as string[];

for (const mode of ['globe', 'flat']) {
  test(`a city shows what stood there in each year on the ${mode}, without errors`, async ({ page }) => {
    test.slow();
    const problems: string[] = [];
    page.on('console', (message) => ['error', 'warning'].includes(message.type()) && problems.push(message.text()));
    page.on('pageerror', (error) => problems.push(error.message));
    const seen = new Set<string>();
    // Fields, houses, houses and the arena, the arena in ruins, and flats beside it.
    for (const year of [-400, 50, 200, 1400, 2000]) {
      await open(page, `${HERE}&h=900&tilt=45&mode=${mode}&t=${year}`);
      seen.add((await picture(page)).toString('base64'));
    }
    expect(seen.size).toBe(5);
    expect(problems.filter((text) => !text.includes('GPU stall due to ReadPixels'))).toEqual([]);
  });
}

test('the way in leads to the city, its stages to other years, and its names to a card', async ({ page }) => {
  test.slow();
  await open(page, '&lat=45&lon=10&h=3000000&t=100&layers=names,cities');
  // The cities are a list to choose from, which typing filters.
  const cities = page.getByTestId('city-picker');
  await cities.getByRole('combobox', { name: 'Go to a city' }).fill('ROM');
  await cities.getByRole('option', { name: /^Rome/ }).click();
  const panel = page.getByTestId('city-panel');
  await expect(panel).toContainText('The arena opens', { timeout: 20_000 });
  await expect(panel).toContainText('Stage 2 of 3');
  await settled(page);
  expect(Number(params(page).get('tilt'))).toBe(58);
  // The hill beside it gives way to it from this far.
  await expect.poll(() => names(page)).toEqual(['First Arena']);

  await panel.getByRole('button', { name: 'Later', exact: true }).click();
  await expect(panel).toContainText('Blocks of flats');
  await expect(panel).toContainText('5,000 people, counted in 1950 CE');
  expect(params(page).get('t')).toBe('1950');
  await expect(panel.getByRole('button', { name: 'Later', exact: true })).toBeDisabled();
  await settled(page);

  // The arena lies in the middle of the view.
  await expect.poll(() => names(page)).toContain('Great Arena');
  const box = (await canvas(page).boundingBox())!;
  await canvas(page).click({ position: { x: box.width / 2 + 2, y: box.height / 2 + 2 } });
  const card = page.getByTestId('landmark');
  await expect(card).toContainText('A made-up arena.');
  await expect(card).toContainText('In 1950 CE it is a ruin.');
  await card.getByRole('button', { name: 'Close' }).click();
  await expect(card).toBeHidden();
});

test('the search finds a landmark and goes to a year when it stood', async ({ page }) => {
  test.slow();
  await open(page, '&lat=45&lon=10&h=3000000&t=-400&layers=names,cities');
  const search = page.getByRole('combobox', { name: 'Search' });
  await search.fill('great are');
  await expect(page.getByRole('option')).toHaveText([/^Great Arena/]);
  await search.press('Enter');
  await expect(page.getByTestId('landmark')).toContainText('First Arena', { timeout: 20_000 });
  expect(params(page).get('t')).toBe('81');
});

// The made-up port at Constantinople's place, where the sea lay 300 metres closer until 1500.
test('a city by the sea has its name and its shore of the time', async ({ page }) => {
  test.slow();
  const problems: string[] = [];
  page.on('console', (message) => ['error', 'warning'].includes(message.type()) && problems.push(message.text()));
  const seen = new Set<string>();
  // Sea in the east of the view, a mosque beside it, land instead of the sea, and then houses with a lesser mosque.
  for (const [year, name] of [[300, 'Byzantium'], [1480, 'Constantinople'], [1510, 'Constantinople'], [1940, 'Istanbul']] as const) {
    await open(page, `&lat=41.013&lon=28.957&layers=names,cities&h=900&tilt=45&t=${year}`);
    await expect(page.getByTestId('city-panel').getByRole('heading', { level: 2 })).toHaveText(name);
    seen.add((await picture(page)).toString('base64'));
  }
  expect(seen.size).toBe(4);
  expect(problems.filter((text) => !text.includes('GPU stall due to ReadPixels'))).toEqual([]);

  // Any of its names finds it.
  await page.getByRole('combobox', { name: 'Search' }).fill('constantinop');
  await expect(page.getByRole('option', { name: /^Istanbul/ })).toBeVisible();
});

test('the buttons and the keys lean and turn the view, and the link keeps it', async ({ page }) => {
  test.slow();
  await open(page, `${HERE}&h=900&t=200`);
  await page.getByRole('button', { name: 'Look from the side' }).click();
  await expect.poll(() => Number(params(page).get('tilt'))).toBeGreaterThan(40);
  await canvas(page).focus();
  await page.keyboard.press('Shift+ArrowRight');
  await expect.poll(() => Number(params(page).get('turn'))).not.toBe(0);
  await page.getByRole('button', { name: 'Turn north up' }).click();
  await expect.poll(() => params(page).has('turn')).toBe(false);
  await page.getByRole('button', { name: 'Look straight down' }).click();
  await expect.poll(() => params(page).has('tilt')).toBe(false);
});

test('the text view tells about the city', async ({ page }) => {
  await page.goto(`/?r=gl-case${HERE}&h=900&t=200&mode=text`);
  await expect(page.getByTestId('text-view')).toContainText('The arena opens');
  await expect(page.getByTestId('text-view')).toContainText('Great Arena');
});

test('the city returns after the browser drops the graphics context', async ({ page }) => {
  test.slow();
  await open(page, `${HERE}&h=900&tilt=45&t=200`);
  const before = await picture(page);
  await page.evaluate(async () => {
    const shown = document.querySelector<HTMLCanvasElement>('.gl-view canvas')!;
    const lost = shown.getContext('webgl2')!.getExtension('WEBGL_lose_context')!;
    const gone = new Promise((resolve) => shown.addEventListener('webglcontextlost', resolve, { once: true }));
    lost.loseContext();
    await gone;
    await new Promise((resolve) => setTimeout(resolve, 50));
    lost.restoreContext();
  });
  await settled(page);
  await expect.poll(async () => (await picture(page)).equals(before), { timeout: 15_000 }).toBe(true);
});
