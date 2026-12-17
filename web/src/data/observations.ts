// Point observations (sea-level records of GAPSLIP and Hibbert et al.) and how a reconstruction compares with them.

import { useEffect, useState } from 'react';
import { dataUrl, type ObservationSet } from './catalogue';

export type ObservationType = 'index' | 'marine_limiting' | 'terrestrial_limiting';

export interface ModelComparison {
  /** Model relative sea level in metres, or null outside the model's time range. */
  rsl: number | null;
  /** Model minus observed, for index points. */
  residual: number | null;
  consistent: boolean | null;
  /** The model has ice in the cells around the site, so the comparison says little. */
  near_ice: boolean;
}

export interface Observation {
  id: string;
  lat: number;
  lon: number;
  sample_code: string;
  location: string;
  age_bp: number;
  age_uncertainty: number;
  /** The provider's Dating_Method, or null when the record could not be matched to one. */
  dating_method: string | null;
  /** The CE year age_bp counts from, from the observation set. */
  epoch: number;
  /** The observation set's credit and licence, such as "GAPSLIP V2.1, Gowan 2023 (CC BY-SA 4.0), changed". */
  attribution: string;
  /** True when the provider does not document the epoch for this record's dating method. */
  epoch_assumed: boolean;
  /** Astronomical year. */
  year: number;
  type: ObservationType;
  rsl: number;
  rsl_upper: number;
  rsl_lower: number;
  models: Record<string, ModelComparison>;
}

/** Observations count as current within this many years of the selected date. */
export const OBSERVATION_WINDOW_YEARS = 500;

/** How far from the inspected point the inspector lists observations. */
export const NEARBY_KM = 100;

export function current(observations: readonly Observation[], year: number): Observation[] {
  return observations.filter((o) => Math.abs(o.year - year) <= OBSERVATION_WINDOW_YEARS);
}

/** Great-circle distance in kilometres. */
export function distanceKm(a: { lat: number; lon: number }, b: { lat: number; lon: number }): number {
  const rad = Math.PI / 180;
  const dLat = (b.lat - a.lat) * rad;
  const dLon = (b.lon - a.lon) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371.0088 * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function nearby(observations: readonly Observation[], point: { lat: number; lon: number }, year: number): Observation[] {
  return current(observations, year)
    .map((o) => ({ o, d: distanceKm(point, o) }))
    .filter(({ d }) => d <= NEARBY_KM)
    .sort((a, b) => a.d - b.d)
    .map(({ o }) => o);
}

interface Feature {
  geometry: { coordinates: [number, number] };
  properties: Omit<Observation, 'lat' | 'lon' | 'epoch' | 'attribution'>;
}

export function parseObservations(geojson: { features: Feature[] }, set: Pick<ObservationSet, 'epoch' | 'attribution'>): Observation[] {
  return geojson.features.map(({ geometry, properties }) => ({
    ...properties,
    epoch: set.epoch,
    attribution: set.attribution,
    lon: geometry.coordinates[0],
    lat: geometry.coordinates[1],
  }));
}

/** The credits of the sets the listed observations come from, each once. */
export function sourcesOf(observations: readonly Observation[]): string[] {
  return [...new Set(observations.map((o) => o.attribution))];
}

/** Load the GeoJSON of every given observation set once per release, as one list. A set that fails to load is left out. */
export function useObservations(release: string, sets: readonly ObservationSet[]): Observation[] {
  const [observations, setObservations] = useState<Observation[]>([]);
  const key = sets.map((s) => s.path).join(' ');
  useEffect(() => {
    setObservations([]);
    if (sets.length === 0) return;
    let live = true;
    Promise.all(sets.map((set) =>
      fetch(dataUrl(release, set.path))
        .then((response) => (response.ok ? response.json() : Promise.reject(new Error(String(response.status)))))
        .then((geojson) => parseObservations(geojson, set))
        .catch(() => [] as Observation[]),
    )).then((lists) => live && setObservations(lists.flat()));
    return () => {
      live = false;
    };
    // The paths stand for the sets, which a new catalogue object repeats.
  }, [release, key]);
  return observations;
}
