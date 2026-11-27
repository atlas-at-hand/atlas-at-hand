// Values at an inspected point for the layers on screen.

import { useEffect, useState } from 'react';
import { type ActiveLayer, dataUrl } from './catalogue';
import { sampleAt } from './sample';

export interface Reading {
  entry: ActiveLayer;
  /** Null where the raster has no data at the point. */
  value: number | null;
  /** The modern base the anomaly method started from, for elevation layers. */
  base: number | null;
  failed: boolean;
}

export async function readLayer(release: string, entry: ActiveLayer, lat: number, lon: number): Promise<Reading | null> {
  const { product, snapshot } = entry;
  if (!snapshot.values) return null;
  try {
    const [value, base] = await Promise.all([
      sampleAt(dataUrl(release, snapshot.values), lat, lon),
      product.values?.base ? sampleAt(dataUrl(release, product.values.base), lat, lon) : Promise.resolve(null),
    ]);
    return { entry, value, base, failed: false };
  } catch {
    return { entry, value: null, base: null, failed: true };
  }
}

/** Read every entry at the point. Readings arrive together once all have loaded. */
export function useReadings(
  release: string,
  entries: readonly ActiveLayer[],
  point: { lat: number; lon: number } | null,
): Map<ActiveLayer, Reading> | null {
  const [readings, setReadings] = useState<Map<ActiveLayer, Reading> | null>(null);
  useEffect(() => {
    if (!point) return setReadings(null);
    let current = true;
    setReadings(null);
    Promise.all(entries.map((entry) => readLayer(release, entry, point.lat, point.lon))).then((results) => {
      if (!current) return;
      setReadings(new Map(results.flatMap((r) => (r ? [[r.entry, r] as const] : []))));
    });
    return () => {
      current = false;
    };
  }, [release, entries, point]);
  return readings;
}
