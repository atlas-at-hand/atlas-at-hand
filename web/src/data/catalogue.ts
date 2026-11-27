// The raster catalogue written by the pipeline (pipeline/src/atlas/catalogue.py).
// Keep these types in step with the Python models.

import { useEffect, useState } from 'react';
import { LAYERS, type LayerId } from '../state/mapState';

export type EvidenceClass = 'observation' | 'reconstruction' | 'derived_estimate';

export interface Snapshot {
  /** Astronomical year. */
  year: number;
  original_date: string;
  original_unit: string;
  /** Paths relative to the release directory. A snapshot has one or the other. */
  image?: string | null;
  /** Tiles in Cesium's geographic tiling scheme, with {z}, {x} and {y} in the path. */
  tiles?: string | null;
}

export interface Product {
  id: string;
  layer: LayerId;
  reconstruction: string;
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
  /** Deepest tile level, for tiled snapshots. */
  max_level?: number | null;
  snapshots: Snapshot[];
}

export interface Catalogue {
  release: string;
  generated_at: string;
  products: Product[];
}

export function dataUrl(release: string, relativePath: string): string {
  return `/data/${release}/${relativePath}`;
}

/** Load a release's catalogue. Returns null when the release has none. */
export async function loadCatalogue(release: string): Promise<Catalogue | null> {
  const response = await fetch(dataUrl(release, 'catalogue.json'));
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

/**
 * The first product for each selected layer, in drawing order (LAYERS order).
 * Choosing between alternative reconstructions comes later.
 */
export function activeLayers(catalogue: Catalogue | null, layers: readonly LayerId[], year: number): ActiveLayer[] {
  if (!catalogue) return [];
  return LAYERS.filter((layer) => layers.includes(layer)).flatMap((layer) => {
    const product = catalogue.products.find((p) => p.layer === layer);
    const snapshot = product && nearestSnapshot(product.snapshots, year);
    return product && snapshot ? [{ layer, product, snapshot }] : [];
  });
}

/** Where a snapshot's pixels live: one image for the product rectangle, or a tile pyramid. */
export type SnapshotAsset =
  | { kind: 'image'; url: string }
  | { kind: 'tiles'; url: string; maxLevel: number };

export function snapshotAsset(release: string, product: Product, snapshot: Snapshot): SnapshotAsset | null {
  if (snapshot.tiles) {
    return { kind: 'tiles', url: dataUrl(release, snapshot.tiles), maxLevel: product.max_level ?? 0 };
  }
  if (snapshot.image) return { kind: 'image', url: dataUrl(release, snapshot.image) };
  return null;
}
