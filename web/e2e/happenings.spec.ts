import { existsSync, readFileSync } from 'node:fs';
import { expect, type Page, test } from '@playwright/test';

// A made-up event in the made-up town of city.spec.ts, added to the shared case.
const file = (path: string) => new URL(`../../shared/gl-case/${path}`, import.meta.url);
const at = [12.4853, 41.8925];
const entry = { id: 'a-meeting', name: 'A meeting', kind: 'event', summary: 'Two people meet.', years: [100, 100], at, checked: false, city: 'rome' };
const view = { at, height: 700, tilt: 50, heading: 0 };
const story = {
  ...entry, day: 1757584, from: 0, until: 800, clock: true, view,
  sides: [{ id: 'one', name: 'The guests', ink: 'red' }],
  units: [{ id: 'crowd', side: 'one', name: 'Guests', type: 'crowd', looks: 'crowd', size: [40, 40], track: [{ m: 500, at }] }],
  people: [{ id: 'ann', side: 'one', name: 'Ann Host', role: 'She invites them', track: [{ m: 0, at: [at[0]! + 0.001, at[1]] }, { m: 720, at }], events: [] }],
  places: [], notes: ['All of it is made up.'], sources: [],
  moments: [
    { m: 600, title: 'The wait', view, body: ['Ann waits.'] },
    { m: 720, title: 'The meeting', view: { ...view, height: 500 }, body: ['They meet.'], doubt: 'Nobody wrote it down.' },
  ],
};

test.use({ viewport: { width: 900, height: 600 } });

test.beforeEach(async ({ page }) => {
  await page.route('**/data/gl-case/**', (route) => {
    const path = new URL(route.request().url()).pathname.replace('/data/gl-case/', '');
    if (path === 'happenings/index.json') return route.fulfill({ json: [{ ...entry, moments: 2 }] });
    if (path === 'happenings/a-meeting.json') return route.fulfill({ json: story });
    if (path === 'battlefields/index.json') return route.fulfill({ json: {} });
    if (!existsSync(file(path))) return route.fulfill({ status: 404 });
    if (path === 'catalogue.json') {
      const catalogue = JSON.parse(readFileSync(file(path), 'utf8'));
      const names = catalogue.vectors.find(({ layer }: { layer: string }) => layer === 'names');
      catalogue.vectors.push({ ...names, id: 'happenings', layer: 'happenings', title: 'Happenings', index: 'happenings/index.json', first_year: 100, last_year: 100 });
      catalogue.vectors.unshift({ ...names, id: 'battlefields', layer: 'happenings', title: 'Battlefields', index: 'battlefields/index.json', first_year: 100, last_year: 100 });
      return route.fulfill({ json: catalogue });
    }
    const type = path.endsWith('.json') ? 'application/json' : path.endsWith('.webp') ? 'image/webp' : 'application/octet-stream';
    return route.fulfill({ contentType: type, body: readFileSync(file(path)) });
  });
});

// Without a graphics card each frame of the landscape takes seconds on CI, and the address follows once the map rests.
const SOFTWARE = { timeout: 60_000 };
const step = (page: Page) => new URL(page.url()).searchParams.get('step');

test('a story opens from its city, plays, and closes again', async ({ page }) => {
  test.slow();
  const problems: string[] = [];
  page.on('pageerror', (error) => problems.push(error.message));
  await page.goto(`/?r=gl-case&lat=41.8925&lon=12.4853&h=2000&t=200&layers=names,cities,happenings`);
  await page.getByRole('button', { name: 'A meeting' }).click();
  const panel = page.getByTestId('happening');
  await expect(panel.getByRole('heading', { name: 'The wait' })).toBeVisible();
  await expect(page).toHaveURL(/t=100&.*happening=a-meeting/);

  // On to the next moment with the keys, and back with the button.
  await page.keyboard.press('ArrowRight');
  await expect(panel.getByText('Nobody wrote it down.')).toBeVisible();
  await panel.getByRole('button', { name: 'Previous' }).click();
  await expect(panel.getByText('Ann waits.')).toBeVisible();

  const player = page.getByTestId('player');
  const time = await player.locator('.time').textContent();
  await player.getByRole('button', { name: 'Play', exact: true }).click();
  await expect(player.locator('.time')).not.toHaveText(time!);
  await player.getByRole('button', { name: 'Pause' }).click();

  await panel.getByRole('button', { name: 'Ann Host' }).click();
  await expect(page.getByTestId('actor').getByText('She invites them.')).toBeVisible();
  await panel.getByRole('button', { name: 'Back to the map' }).click();
  await expect(player).toBeHidden();
  expect(step(page)).toBeNull();
  expect(problems).toEqual([]);
});

test('a battle has its ground, and the camera goes back up from it', async ({ page }) => {
  test.slow();
  const problems: string[] = [];
  page.on('pageerror', (error) => problems.push(error.message));
  const middle = [4.41, 50.68];
  const ground = {
    center: middle, box: [[-3000, -2000], [3000, 2000]], ground: 'stubble', interval: 5, contours: [], relief: 'made up',
    areas: [{ kind: 'woods', rings: [[-900, -900, 900, -900, 900, 900, -900, 900]] }], features: [{ kind: 'road', name: 'The road', lines: [[-3000, 0, 3000, 0]] }],
  };
  const near = { at: middle, height: 2500, tilt: 0, heading: 0 };
  const battle = { ...story, id: 'a-battle', kind: 'battle', city: undefined, at: middle, view: near, moments: story.moments.map((moment) => ({ ...moment, view: near })) };
  await page.route('**/happenings/index.json', (route) => route.fulfill({ json: [{ ...entry, id: 'a-battle', kind: 'battle', city: undefined, at: middle, moments: 2 }] }));
  await page.route('**/happenings/a-battle.json', (route) => route.fulfill({ json: battle }));
  await page.route('**/battlefields/index.json', (route) => route.fulfill({ json: { 'a-battle': { center: ground.center, box: ground.box } } }));
  await page.route('**/battlefields/a-battle.json', (route) => route.fulfill({ json: ground }));
  await page.goto('/?r=gl-case&happening=a-battle&step=1');
  await expect.poll(() => Number(new URL(page.url()).searchParams.get('h') ?? Infinity), SOFTWARE).toBeLessThan(3000);
  // The middle of the map is a wood, and the canvas holds it.
  const green = () => page.locator('canvas.ground').evaluate((canvas: HTMLCanvasElement) => {
    const [r, g, b, a] = canvas.getContext('2d')!.getImageData(canvas.width / 2 + 60, canvas.height / 2 + 60, 1, 1).data;
    return a! > 200 && g! > r! && g! > b!;
  });
  await expect.poll(green, SOFTWARE).toBe(true);
  await page.getByTestId('happening').getByRole('button', { name: 'Back to the map' }).click();
  await expect.poll(() => Number(new URL(page.url()).searchParams.get('h')), SOFTWARE).toBeGreaterThanOrEqual(59_999);
  expect(problems).toEqual([]);
});

test('a link opens a story at its moment', async ({ page }) => {
  test.slow();
  await page.goto('/?r=gl-case&happening=a-meeting&step=2');
  await expect(page.getByTestId('happening').getByRole('heading', { name: 'The meeting' })).toBeVisible();
  await expect(page.getByTestId('player').locator('.time')).toContainText('12:00');
  await expect.poll(() => Number(new URL(page.url()).searchParams.get('h') ?? Infinity), SOFTWARE).toBeLessThan(1000);
});
