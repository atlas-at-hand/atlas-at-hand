// Values at an inspected point for the layers on screen.

import { useEffect, useState } from 'react';
import { type ActiveLayer, dataUrl, FLOATING_ICE } from './catalogue';
import { interpolateAt, sampleAt } from './sample';
import { type Shore, shored } from './shores';

/** The classes for water, in the ice layer, the coastline and the landscape, and for land in the first two. */
const [WATER, LAND] = [0, 1];

export interface Reading {
  entry: ActiveLayer;
  /** Null where the raster has no data at the point. */
  value: number | null;
  /** The modern base the anomaly method started from, for elevation layers. */
  base: number | null;
  failed: boolean;
}

export async function readLayer(release: string, entry: ActiveLayer, lat: number, lon: number, shore: Shore | null = null): Promise<Reading | null> {
  const { product, snapshot } = entry;
  if (!snapshot.values) return null;
  try {
    const url = dataUrl(release, snapshot.values);
    const bases = (product.values?.base ?? []).map((path) => dataUrl(release, path));
    if (!product.values?.change) {
      const [value, base] = await Promise.all([sampleAt(url, lat, lon), firstValue(bases, lat, lon)]);
      return { entry, value: value === null || !shore || shore.counts <= 0.5 ? value : besides(entry.layer, value, shore), base, failed: false };
    }
    const [change, base, surface] = await Promise.all([
      interpolateAt(url, lat, lon),
      firstValue(bases, lat, lon),
      snapshot.classes ? sampleAt(dataUrl(release, snapshot.classes), lat, lon) : null,
    ]);
    const height = change === null || base === null ? null : shored(base + change, shore);
    if (product.values.quantity !== 'surface_class') return { entry, value: height, base, failed: false };
    // Land or sea, with the rule the map draws the coastline by.
    const floating = product.floating_is_sea && surface === FLOATING_ICE;
    return { entry, value: height === null ? null : Number(height > 0 && !floating), base: null, failed: false };
  } catch {
    return { entry, value: null, base: null, failed: true };
  }
}

/** A class of a map without the shores of the date, put right by them: whether its place is land, though not whether it has ice. */
function besides(layer: ActiveLayer['layer'], value: number, { distance, inland }: Shore): number {
  const land = distance > 0;
  // The ice layer's class for water is the ocean, which a lake is not.
  if (layer === 'ice' && inland) return value;
  if (layer === 'ice' || layer === 'coastline') return value > LAND ? value : land ? LAND : WATER;
  return layer === 'biome' && !land ? WATER : value;
}

async function firstValue(urls: string[], lat: number, lon: number): Promise<number | null> {
  for (const url of urls) {
    const value = await sampleAt(url, lat, lon);
    if (value !== null) return value;
  }
  return null;
}

const NONE = () => Promise.resolve(null);

/** Read every entry at the point. Readings arrive together once all have loaded. */
export function useReadings(
  release: string,
  entries: readonly ActiveLayer[],
  point: { lat: number; lon: number } | null,
  /** The shore near the point at the date of an entry, where the release has shores of its own. Keep it between renders. */
  shoreOf: (entry: ActiveLayer) => Promise<Shore | null> = NONE,
): Map<ActiveLayer, Reading> | null {
  const [readings, setReadings] = useState<Map<ActiveLayer, Reading> | null>(null);
  useEffect(() => {
    if (!point) return setReadings(null);
    let current = true;
    setReadings(null);
    Promise.all(entries.map(async (entry) => readLayer(release, entry, point.lat, point.lon, await shoreOf(entry).catch(() => null)))).then((results) => {
      if (!current) return;
      setReadings(new Map(results.flatMap((r) => (r ? [[r.entry, r] as const] : []))));
    });
    return () => {
      current = false;
    };
  }, [release, entries, point, shoreOf]);
  return readings;
}
