// Point observations (GAPSLIP sea-level records) and how a reconstruction compares with them.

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

export type Agreement = 'within' | 'too_high' | 'too_low' | 'near_ice' | 'no_model';

/** Whether the model agrees with an observation, and if not, which way it is off. */
export function agreement(observation: Observation, reconstructionId: string): Agreement {
  const model = observation.models[reconstructionId];
  if (!model || model.rsl === null || model.consistent === null) return 'no_model';
  if (model.near_ice) return 'near_ice';
  if (model.consistent) return 'within';
  return model.rsl > observation.rsl ? 'too_high' : 'too_low';
}

export const AGREEMENT_COLOURS: Record<Agreement, string> = {
  within: '#1b9e77',
  too_high: '#3b6fd1',
  too_low: '#e07b1a',
  near_ice: '#9b7fc2',
  no_model: '#9aa5b1',
};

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
  properties: Omit<Observation, 'lat' | 'lon' | 'epoch'>;
}

export function parseObservations(geojson: { features: Feature[] }, epoch: number): Observation[] {
  return geojson.features.map(({ geometry, properties }) => ({
    ...properties,
    epoch,
    lon: geometry.coordinates[0],
    lat: geometry.coordinates[1],
  }));
}

/** Load an observation set's GeoJSON once per release. */
export function useObservations(release: string, set: ObservationSet | undefined): Observation[] {
  const [observations, setObservations] = useState<Observation[]>([]);
  const path = set?.path;
  const epoch = set?.epoch;
  useEffect(() => {
    setObservations([]);
    if (!path || epoch === undefined) return;
    let live = true;
    fetch(dataUrl(release, path))
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error(String(response.status)))))
      .then((geojson) => live && setObservations(parseObservations(geojson, epoch)))
      .catch(() => live && setObservations([]));
    return () => {
      live = false;
    };
  }, [release, path, epoch]);
  return observations;
}
