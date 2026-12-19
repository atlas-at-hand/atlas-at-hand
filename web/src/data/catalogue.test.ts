import { describe, expect, it } from 'vitest';
import {
  activeLayers,
  alternatives,
  type Catalogue,
  gridLayers,
  groundOf,
  nearestSnapshot,
  type Product,
  reconstructions,
  type Snapshot,
} from './catalogue';

const snap = (year: number): Snapshot => ({ year, original_date: '', original_unit: 'ka BP', grid: `${year}.webp` });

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

describe('gridLayers', () => {
  const grid = (p: Product, extra: Partial<Product>): Product => ({
    ...p,
    ...extra,
    snapshots: p.snapshots.map((s) => ({ ...s, grid: `${p.id}.webp` })),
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

  it('gives the renderer the sea ice with its colour', () => {
    const seaIce = grid(product('s', 'sea_ice', [0]), { legend: [{ label: 'Sea ice all year', colour: '#ddeeff' }] });
    expect(gridLayers('dev', active(seaIce))).toEqual([{ kind: 'seaIce', grid: '/data/dev/s.webp', colour: '#ddeeff' }]);
  });

  describe('the landscape', () => {
    const made = grid(product('b', 'biome', [0]), { picture: 'landscape/picture.json' });
    const picture = { ...made, snapshots: made.snapshots.map((s) => ({ ...s, wild: 'wild.webp', dams: [0.1, 0.5] as [number, number] })) };
    const dated = { ...terrain, snapshots: [{ ...snap(-19050), grid: 'old.webp' }, { ...snap(1950), grid: 'now.webp' }] };
    const catalogue: Catalogue = { release: 'dev', generated_at: '', products: [dated, picture, ice] };
    const ground = (layers: Product['layer'][]) => groundOf(catalogue, { layers, year: -19000, reconstruction: null, variants: {} });

    it('lies on the terrain of the date, though that layer is off', () => {
      expect(ground(['biome'])?.snapshot.grid).toBe('old.webp');
      expect(ground(['terrain'])).toBeNull();
    });

    it('draws the ice itself, and knows where it lies today', () => {
      expect(gridLayers('dev', active(picture, ice), ground(['biome', 'ice']))).toEqual([{
        kind: 'landscape', grid: '/data/dev/old.webp', terrain: '/data/dev/terrain/a.json', picture: '/data/dev/landscape/picture.json',
        change: '/data/dev/b.webp', wild: '/data/dev/wild.webp', dams: [0.1, 0.5], present: '/data/dev/now.webp', iced: true, todays: 0,
      }]);
    });

    it('shows the picture of the ice of today once the ice sheets are about as now', () => {
      const at = (year: number) => {
        const [layer] = gridLayers('dev', active(picture, ice), groundOf(catalogue, { layers: ['biome', 'ice'], year, reconstruction: null, variants: {} }));
        return layer?.kind === 'landscape' ? layer.todays : null;
      };
      expect([at(-19000), at(1950)]).toEqual([0, 1]);
    });

    it('gives way to the heights, with the ice as its own layer again', () => {
      expect(gridLayers('dev', active(picture, terrain, ice), ground(['biome', 'terrain', 'ice'])).map((l) => l.kind)).toEqual(['relief', 'extent']);
    });

    it('is not drawn without terrain to lie on', () => {
      expect(gridLayers('dev', active(picture), null)).toEqual([]);
    });
  });

  it('describes each layer for the renderer, with full URLs', () => {
    expect(gridLayers('dev', active(terrain, coast, ice))).toEqual([
      { kind: 'relief', grid: '/data/dev/t.webp', terrain: '/data/dev/terrain/a.json', ramp: terrain.ramp, floatingIsSea: false },
      { kind: 'coast', grid: '/data/dev/c.webp', terrain: '/data/dev/terrain/a.json', colour: '#123456', floatingIsSea: true },
      { kind: 'extent', grid: '/data/dev/i.webp', grounded: '#eeeeee', floating: '#0000ff' },
    ]);
  });
});
