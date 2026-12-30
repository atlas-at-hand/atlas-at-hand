import { beforeEach, expect, it, vi } from 'vitest';
import type { ActiveLayer, Product } from './catalogue';

const values = new Map<string, number | null>();
const read = (url: string) => {
  if (!values.has(url)) throw new Error(`unexpected ${url}`);
  return Promise.resolve(values.get(url)!);
};
vi.mock('./sample', () => ({ sampleAt: read, interpolateAt: read }));
const { readLayer } = await import('./inspect');

const entry = (product: Partial<Product>): ActiveLayer => ({
  layer: 'terrain',
  product: product as Product,
  snapshot: { year: 0, original_date: '0', original_unit: 'ka BP', grid: '', values: 'change.tif', classes: 'classes.tif' },
});
const elevation = { values: { quantity: 'elevation' as const, classes: [], base: ['own.tif', 'shared.tif'], change: true } };
const land = { values: { ...elevation.values, quantity: 'surface_class' as const }, floating_is_sea: true };

beforeEach(() => {
  values.clear();
  values.set('/data/r/change.tif', -120).set('/data/r/classes.tif', 1).set('/data/r/shared.tif', 150).set('/data/r/own.tif', null);
});

it('adds the change to the shared base where the set has no value of its own', async () => {
  expect(await readLayer('r', entry(elevation), 0, 0)).toMatchObject({ value: 30, base: 150, failed: false });
});

it('prefers the base of the set itself', async () => {
  values.set('/data/r/own.tif', -500);
  expect(await readLayer('r', entry(elevation), 0, 0)).toMatchObject({ value: -620, base: -500 });
});

it('says land above sea level, and sea under floating ice', async () => {
  expect(await readLayer('r', entry(land), 0, 0)).toMatchObject({ value: 1, base: null });
  values.set('/data/r/classes.tif', 3);
  expect(await readLayer('r', entry(land), 0, 0)).toMatchObject({ value: 0 });
});

it('reports a failed read', async () => {
  values.delete('/data/r/change.tif');
  expect(await readLayer('r', entry(elevation), 0, 0)).toMatchObject({ value: null, failed: true });
});

it('takes land and water from the shores of the date, where they count', async () => {
  const [wet, dry, faint] = [{ distance: -900, counts: 1 }, { distance: 900, counts: 1 }, { distance: -900, counts: 0.2 }];
  expect((await readLayer('r', entry(elevation), 0, 0, wet))!.value).toBeCloseTo(-3.6);
  const ice = { ...entry({ values: { quantity: 'surface_class', classes: [], base: [], change: false } }), layer: 'ice' as const };
  for (const [stored, shore, told] of [[1, wet, 0], [0, dry, 1], [1, faint, 1], [2, wet, 2], [1, { ...wet, inland: true }, 1]] as const) {
    values.set('/data/r/change.tif', stored);
    expect(await readLayer('r', ice, 0, 0, shore)).toMatchObject({ value: told });
  }
});
