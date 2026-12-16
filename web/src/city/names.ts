// The names on the map of a city: its hills, quarters and landmarks in a year.

import { type CityIndex, nameIn, phaseAt, shownIn } from './model';

export interface CityName {
  /** A landmark's id, or null for a hill, a quarter or the river. */
  id: string | null;
  text: string;
  lat: number;
  lon: number;
  /** Metres above the sea. */
  altitude: number;
  kind: 'landmark' | 'hill' | 'quarter' | 'water';
  /** Shown while a pixel at its place covers at most this many metres, and at least `nearest`. */
  furthest: number;
  nearest: number;
}

/** By rank, the best known first. */
const LANDMARKS = [9, 2.6, 1.1];
const AREAS = { hill: [24, 0.35], quarter: [13, 0.35], water: [30, 0.35] } as const;

/** All names of a year, in the order in which they get room. */
export function cityNames({ landmarks, quarters }: CityIndex, year: number, first: string | null): CityName[] {
  const marks = landmarks.filter((landmark) => phaseAt(landmark, year)).map((landmark): CityName & { order: number } => ({
    id: landmark.id, text: nameIn(landmark, year), lat: landmark.lat, lon: landmark.lon, altitude: landmark.at[2] + landmark.top + 4, kind: 'landmark', nearest: 0,
    furthest: landmark.id === first ? Infinity : LANDMARKS[landmark.rank - 1] ?? LANDMARKS.at(-1)!,
    order: landmark.id === first ? 0 : landmark.rank,
  }));
  const areas = quarters.filter((quarter) => shownIn(year, quarter)).map(({ name, lat, lon, z, kind }): CityName & { order: number } => (
    { id: null, text: name, lat, lon, altitude: z + (kind === 'water' ? 2 : 22), kind, furthest: AREAS[kind][0], nearest: AREAS[kind][1], order: kind === 'quarter' ? 2.5 : 1.5 }
  ));
  return [...marks, ...areas].sort((a, b) => a.order - b.order).map(({ order: _, ...name }) => name);
}
