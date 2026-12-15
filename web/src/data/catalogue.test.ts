import { describe, expect, it } from 'vitest';
import {
  activeLayers,
  alternatives,
  type Catalogue,
  gridLayers,
  hasGrids,
  nearestSnapshot,
  type Product,
  reconstructions,
  type Snapshot,
  snapshotAsset,
} from './catalogue';

const snap = (year: number): Snapshot => ({ year, original_date: '', original_unit: 'ka BP', image: `${year}.png` });

const DEFAULT_VARIANT: Partial<Record<Product['layer'], string>> = { terrain: 'surface', ice: 'extent' };

const product = (id: string, layer: Product['layer'], years: number[], reconstruction = 'test'): Product => ({
  id,
  layer,
  variant: DEFAULT_VARIANT[layer] ?? 'default',
  reconstruction: reconstruction.toUpperCase(),
  reconstruction_id: reconstruction,
  source_id: 'test',
  evidence_class: 'reconstruction',
  method: 'test',
  spatial_resolution_m: null,
  uncertainty: { state: 'unknown' },
  epoch: 1950,
  epoch_assumed: true,
  attribution: 'Test',
  citation: 'Test',
  publishable: false,
  rectangle: [-180, -90, 180, 90],
  legend: [],
  snapshots: years.map(snap),
});

describe('nearestSnapshot', () => {
  const snapshots = [snap(-19050), snap(-18550), snap(1950)];

  it('picks the closest snapshot', () => {
    expect(nearestSnapshot(snapshots, -19999)?.year).toBe(-19050);
    expect(nearestSnapshot(snapshots, -18700)?.year).toBe(-18550);
    expect(nearestSnapshot(snapshots, 2026)?.year).toBe(1950);
  });

  it('breaks ties toward the older snapshot', () => {
    expect(nearestSnapshot(snapshots, -18800)?.year).toBe(-19050);
  });

  it('returns null without snapshots', () => {
    expect(nearestSnapshot([], 0)).toBeNull();
  });
});

describe('activeLayers', () => {
  const catalogue: Catalogue = {
    release: 'dev',
    generated_at: '2026-11-26T00:00:00Z',
    products: [
      product('ice', 'ice', [-19050]),
      { ...product('thick', 'ice', [-19050]), variant: 'thickness' },
      product('land', 'coastline', [-19050, 1950]),
      product('land-b', 'coastline', [-18000], 'other'),
    ],
  };
  const select = (layers: Product['layer'][], year: number, extra = {}) =>
    activeLayers(catalogue, { layers, year, reconstruction: null, variants: {}, ...extra });

  it('returns selected layers in drawing order with their snapshot', () => {
    expect(select(['ice', 'coastline', 'biome'], 1900).map((a) => [a.layer, a.snapshot.year])).toEqual([
      ['coastline', 1950],
      ['ice', -19050],
    ]);
  });

  it('picks the chosen variant and the preferred reconstruction', () => {
    const active = select(['ice', 'coastline'], 0, { variants: { ice: 'thickness' }, reconstruction: 'other' });
    expect(active.map((a) => a.product.id)).toEqual(['land-b', 'thick']);
  });

  it('falls back to the first reconstruction that has the layer', () => {
    expect(select(['ice'], 0, { reconstruction: 'other' })[0]?.product.id).toBe('ice');
  });

  it('lists the other reconstructions as alternatives', () => {
    const [coast] = select(['coastline'], -19000);
    expect(alternatives(catalogue, coast!, -19000).map((a) => [a.product.id, a.snapshot.year])).toEqual([['land-b', -18000]]);
    expect(reconstructions(catalogue)).toEqual([
      { id: 'test', name: 'TEST' },
      { id: 'other', name: 'OTHER' },
    ]);
  });

  it('is empty without a catalogue', () => {
    expect(activeLayers(null, { layers: ['ice'], year: 0, reconstruction: null, variants: {} })).toEqual([]);
  });
});

describe('snapshotAsset', () => {
  it('resolves a single image under the release', () => {
    const p = product('p', 'ice', [1950]);
    expect(snapshotAsset('dev', p, p.snapshots[0]!)).toEqual({ kind: 'image', url: '/data/dev/1950.png' });
  });

  it('resolves a tile template with the product max level', () => {
    const p = { ...product('t', 'terrain', []), max_level: 4 };
    const tiled: Snapshot = { year: 1950, original_date: '0', original_unit: 'ka BP', tiles: 't/0ka/{z}/{x}/{y}.webp' };
    expect(snapshotAsset('dev', p, tiled)).toEqual({ kind: 'tiles', url: '/data/dev/t/0ka/{z}/{x}/{y}.webp', maxLevel: 4 });
  });

  it('returns null for a snapshot with no pixels', () => {
    const p = product('p', 'ice', []);
    expect(snapshotAsset('dev', p, { year: 0, original_date: '', original_unit: '' })).toBeNull();
  });
});

describe('gridLayers', () => {
  const grid = (p: Product, extra: Partial<Product>): Product => ({
    ...p,
    ...extra,
    snapshots: p.snapshots.map(({ image: _, ...s }) => ({ ...s, grid: `${p.id}.webp` })),
  });
  const terrain = grid(product('t', 'terrain', [0]), { terrain: 'terrain/a.json', ramp: [[0, '#000000'], [0, '#ffffff']] });
  const coast = grid(product('c', 'coastline', [0]), {
    terrain: 'terrain/a.json',
    floating_is_sea: true,
    legend: [{ label: 'Coastline', colour: '#123456' }],
  });
  const ice = grid(product('i', 'ice', [0]), {
    legend: [{ label: 'Floating', colour: '#0000ff' }, { label: 'Grounded', colour: '#eeeeee' }],
    values: { quantity: 'surface_class', classes: [{ value: 2, label: 'Grounded' }, { value: 3, label: 'Floating' }] },
  });
  const active = (...products: Product[]) => products.map((p) => ({ layer: p.layer, product: p, snapshot: p.snapshots[0]! }));

  it('describes each layer for the renderer, with full URLs', () => {
    expect(gridLayers('gl', active(terrain, coast, ice))).toEqual([
      { kind: 'relief', grid: '/data/gl/t.webp', terrain: '/data/gl/terrain/a.json', ramp: terrain.ramp },
      { kind: 'coast', grid: '/data/gl/c.webp', terrain: '/data/gl/terrain/a.json', colour: '#123456', floatingIsSea: true },
      { kind: 'extent', grid: '/data/gl/i.webp', grounded: '#eeeeee', floating: '#0000ff' },
    ]);
  });

  it('leaves out layers drawn as images', () => {
    const drawn = product('t', 'terrain', [0]);
    expect(gridLayers('dev', active(drawn))).toEqual([]);
    expect(hasGrids({ release: 'dev', generated_at: '', products: [drawn] })).toBe(false);
    expect(hasGrids({ release: 'gl', generated_at: '', products: [terrain] })).toBe(true);
    expect(hasGrids(null)).toBe(false);
  });
});
