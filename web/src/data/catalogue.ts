// The raster catalogue written by the pipeline (pipeline/src/atlas/catalogue.py).
// Keep these types in step with the Python models.

import { useEffect, useState } from 'react';
import type { GridLayer } from '../gl/map';
import { LAYERS, type LayerId, type MapState, MAX_YEAR, variantOf } from '../state/mapState';
import { holderOf, learnHolders } from './shared';

export type EvidenceClass = 'observation' | 'reconstruction' | 'derived_estimate';

export interface Snapshot {
  /** Astronomical year. */
  year: number;
  original_date: string;
  original_unit: string;
  // Paths are relative to the release directory.
  /** Numbers for the renderer: height change, ice thickness or share of sea ice, and surface classes. */
  grid: string;
  /** For the landscape: what grew where the picture shows later farmland, its opacity how much it replaces. */
  wild?: string | null;
  /** For the landscape: how far the picture's opacity falls short of full where reservoirs begin, and where they are whole. */
  dams?: [number, number] | null;
  /** A Cloud Optimized GeoTIFF with the snapshot's values, for inspecting a point. */
  values?: string | null;
  /** A raster of surface classes, for products that need it besides `values`. */
  classes?: string | null;
}

export interface Values {
  quantity: 'elevation' | 'surface_class' | 'thickness';
  units?: string | null;
  classes: { value: number; label: string }[];
  /** Rasters of the modern base the anomaly method started from. The first with a value at a point holds. */
  base?: string[];
  /** True when the snapshots hold only the change since present, to be added to the base. */
  change?: boolean;
}

export interface Product {
  id: string;
  layer: LayerId;
  variant: string;
  reconstruction: string;
  reconstruction_id: string;
  source_id: string;
  evidence_class: EvidenceClass;
  method: string;
  spatial_resolution_m: number | null;
  uncertainty: { state: 'quantified' | 'qualitative' | 'unknown'; text?: string | null };
  epoch: number;
  epoch_assumed: boolean;
  attribution: string;
  citation: string;
  publishable: boolean;
  /** West, south, east, north in degrees. */
  rectangle: [number, number, number, number];
  legend: { label: string; colour: string }[];
  values?: Values | null;
  /** Index of the modern terrain to add the grid to. */
  terrain?: string | null;
  /** Index of the satellite picture to add the grid, a change in colour, to. */
  picture?: string | null;
  /** Metres and colour. Two stops at 0 split sea from land. */
  ramp?: [number, string][];
  /** The model gives the top of ice shelves, so they count as sea whatever their height. */
  floating_is_sea?: boolean;
  snapshots: Snapshot[];
}

export interface ResidualSummary {
  reconstruction: string;
  reconstruction_id: string;
  index_points: number;
  rms_m: number | null;
  median_abs_m: number | null;
  within_band: number | null;
  limiting_points: number;
  limiting_consistent: number | null;
  /** Records next to the model's ice, left out of the figures above. */
  near_ice: number;
}

/** Dated point observations in a GeoJSON file, with residuals per reconstruction. */
export interface ObservationSet {
  id: string;
  layer: LayerId;
  title: string;
  source_id: string;
  evidence_class: 'observation';
  method: string;
  epoch: number;
  epoch_assumed: boolean;
  attribution: string;
  citation: string;
  /** The terms its GeoJSON is published under. Missing in older releases. */
  licence?: string | null;
  publishable: boolean;
  path: string;
  count: number;
  summaries: ResidualSummary[];
}

/** Areas and lines that stay put, with the dates that change how they look. */
export interface VectorSet {
  id: string;
  layer: LayerId;
  title: string;
  source_id: string;
  evidence_class: EvidenceClass;
  method: string;
  uncertainty: { state: 'quantified' | 'qualitative' | 'unknown'; text?: string | null };
  attribution: string;
  citation: string;
  publishable: boolean;
  /** The astronomical year the data begins. Before it the layer is unmapped. */
  first_year: number;
  /** The last year it covers. Missing or null runs to today. */
  last_year?: number | null;
  legend: { label: string; colour: string }[];
  /** The index that src/regions/timeline.ts reads. */
  index: string;
}

export interface Catalogue {
  release: string;
  generated_at: string;
  products: Product[];
  observations?: ObservationSet[];
  vectors?: VectorSet[];
}

/** Where the releases lie: the dev server's /data/ unless the build names another place, such as the published bucket. */
const DATA = (import.meta.env.VITE_DATA_URL ?? '/data').replace(/\/$/, '');

/** Published releases share files. One on the dev server holds all of its own. */
const SHARES = import.meta.env.VITE_DATA_URL !== undefined;

/** The address of a release's file. Where the file lies is known once the release's catalogue has loaded. */
export function dataUrl(release: string, relativePath: string): string {
  return `${DATA}/${holderOf(release, relativePath)}/${relativePath}`;
}

/** Load a release's catalogue. Returns null when the release has none. */
export async function loadCatalogue(release: string): Promise<Catalogue | null> {
  const [response] = await Promise.all([
    fetch(`${DATA}/${release}/catalogue.json`),
    SHARES && learnHolders(release, `${DATA}/${release}/shared.json`),
  ]);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`catalogue request failed with ${response.status}`);
  const catalogue = (await response.json()) as Catalogue;
  if (!Array.isArray(catalogue.products)) throw new Error('catalogue has no products list');
  return catalogue;
}

export type CatalogueStatus = 'loading' | 'ready' | 'missing' | 'error';

export function useCatalogue(release: string): { catalogue: Catalogue | null; status: CatalogueStatus } {
  const [state, setState] = useState<{ catalogue: Catalogue | null; status: CatalogueStatus }>({
    catalogue: null,
    status: 'loading',
  });
  useEffect(() => {
    let current = true;
    setState({ catalogue: null, status: 'loading' });
    loadCatalogue(release).then(
      (catalogue) => current && setState({ catalogue, status: catalogue ? 'ready' : 'missing' }),
      () => current && setState({ catalogue: null, status: 'error' }),
    );
    return () => {
      current = false;
    };
  }, [release]);
  return state;
}

/** A layer's product and the snapshot shown for the selected year. */
export interface ActiveLayer {
  layer: LayerId;
  product: Product;
  snapshot: Snapshot;
}

/**
 * The snapshot closest to the year. Ties go to the older snapshot. A layer
 * between native snapshots shows the nearest one, labelled with its own date.
 */
export function nearestSnapshot(snapshots: readonly Snapshot[], year: number): Snapshot | null {
  let best: Snapshot | null = null;
  for (const snapshot of snapshots) {
    const distance = Math.abs(snapshot.year - year);
    if (best === null || distance < Math.abs(best.year - year)) best = snapshot;
    else if (distance === Math.abs(best.year - year) && snapshot.year < best.year) best = snapshot;
  }
  return best;
}

export type Selection = Pick<MapState, 'layers' | 'reconstruction' | 'variants'> & { year: number };

/** The products for a layer and variant, in catalogue order. */
export function productsFor(catalogue: Catalogue, layer: LayerId, variant: string): Product[] {
  return catalogue.products.filter((p) => p.layer === layer && p.variant === variant);
}

/**
 * One product per selected layer, in drawing order (LAYERS order): the chosen
 * variant from the preferred reconstruction, or from the first reconstruction
 * that has it.
 */
export function activeLayers(catalogue: Catalogue | null, selection: Selection): ActiveLayer[] {
  if (!catalogue) return [];
  return LAYERS.filter((layer) => selection.layers.includes(layer)).flatMap((layer) => {
    const candidates = productsFor(catalogue, layer, variantOf(layer, selection.variants));
    const product = candidates.find((p) => p.reconstruction_id === selection.reconstruction) ?? candidates[0];
    const snapshot = product && nearestSnapshot(product.snapshots, selection.year);
    return product && snapshot ? [{ layer, product, snapshot }] : [];
  });
}

/** The same layer and variant from every other reconstruction, so their disagreement can be shown. */
export function alternatives(catalogue: Catalogue, entry: ActiveLayer, year: number): ActiveLayer[] {
  return productsFor(catalogue, entry.layer, entry.product.variant)
    .filter((p) => p.reconstruction_id !== entry.product.reconstruction_id)
    .flatMap((product) => {
      const snapshot = nearestSnapshot(product.snapshots, year);
      return snapshot ? [{ layer: entry.layer, product, snapshot }] : [];
    });
}

/** The reconstructions to choose between, in order of first appearance. Sea ice and the landscape have one source whatever the choice. */
export function reconstructions(catalogue: Catalogue | null): { id: string; name: string }[] {
  const seen = new Map<string, string>();
  for (const p of catalogue?.products ?? []) if ((p.layer === 'terrain' || p.layer === 'ice' || p.layer === 'coastline') && !seen.has(p.reconstruction_id)) seen.set(p.reconstruction_id, p.reconstruction);
  return [...seen].map(([id, name]) => ({ id, name }));
}

/** Variants of a layer that the catalogue has data for. */
export function availableVariants(catalogue: Catalogue | null, layer: LayerId): string[] {
  return [...new Set((catalogue?.products ?? []).filter((p) => p.layer === layer).map((p) => p.variant))];
}

/** Surface classes, as in pipeline/src/atlas/surface.py. */
export const GROUNDED_ICE = 2;
export const FLOATING_ICE = 3;

/**
 * The years over which the satellite picture of today's ice takes the place of the ice colour in the landscape,
 * as the ice sheets of ICE-7G_NA and PaleoMIST come close to today's. Before, the picture would draw today's
 * coasts on the larger sheets, as Greenland's on the ice that reached its shelf.
 */
export const TODAYS_ICE: readonly [number, number] = [-9000, -5000];

/** The terrain of the date that the landscape lies on, whether or not its own layer is on. */
export function groundOf(catalogue: Catalogue | null, selection: Selection): ActiveLayer | null {
  if (!selection.layers.includes('biome')) return null;
  return activeLayers(catalogue, { ...selection, layers: ['terrain'], variants: {} })[0] ?? null;
}

/**
 * What the renderer draws for the active layers, bottom first. `ground` is what the landscape
 * lies on. Height colours take the landscape's place when both are on.
 */
export function gridLayers(release: string, active: readonly ActiveLayer[], ground: ActiveLayer | null = null): GridLayer[] {
  const url = (path: string) => dataUrl(release, path);
  const landscape = ground !== null && !active.some(({ layer }) => layer === 'terrain');
  return active.flatMap(({ layer, product, snapshot }): GridLayer[] => {
    if (layer === 'biome') {
      const present = ground && nearestSnapshot(ground.product.snapshots, MAX_YEAR);
      if (!landscape || !ground.product.terrain || !present || !product.picture || !snapshot.wild) return [];
      return [{
        kind: 'landscape', grid: url(ground.snapshot.grid), terrain: url(ground.product.terrain), picture: url(product.picture),
        change: url(snapshot.grid), wild: url(snapshot.wild), dams: snapshot.dams ?? [0, 0], present: url(present.grid), iced: active.some((a) => a.layer === 'ice' && a.product.variant === 'extent'),
        todays: Math.min(1, Math.max(0, (ground.snapshot.year - TODAYS_ICE[0]) / (TODAYS_ICE[1] - TODAYS_ICE[0]))),
      }];
    }
    // The landscape draws the ice itself.
    if (landscape && layer === 'ice' && product.variant === 'extent') return [];
    const grid = dataUrl(release, snapshot.grid);
    const terrain = product.terrain ? dataUrl(release, product.terrain) : null;
    if (layer === 'terrain' && terrain) {
      return [{ kind: 'relief', grid, terrain, ramp: product.ramp ?? [], floatingIsSea: product.floating_is_sea ?? false }];
    }
    if (layer === 'coastline' && terrain) {
      const colour = product.legend[0]?.colour ?? '#000000';
      return [{ kind: 'coast', grid, terrain, colour, floatingIsSea: product.floating_is_sea ?? false }];
    }
    if (layer === 'sea_ice') return [{ kind: 'seaIce', grid, colour: product.legend[0]?.colour ?? '#ffffff' }];
    if (layer !== 'ice') return [];
    if (product.values?.quantity === 'thickness') return [{ kind: 'thickness', grid, ramp: product.ramp ?? [] }];
    // The legend names the classes, so its colours are found by the classes' labels.
    const colourOf = (value: number) => {
      const label = product.values?.classes.find((c) => c.value === value)?.label;
      return product.legend.find((entry) => entry.label === label)?.colour ?? '#ffffff';
    };
    return [{ kind: 'extent', grid, grounded: colourOf(GROUNDED_ICE), floating: colourOf(FLOATING_ICE) }];
  });
}
