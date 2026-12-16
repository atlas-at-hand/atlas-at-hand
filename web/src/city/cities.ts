// The cities the atlas shows close up, as they looked at each date.

export interface City {
  id: string;
  lat: number;
  lon: number;
  /** The camera can go down to the ground this far from the middle, in metres. */
  reach: number;
  /** Where the map flies to for the whole city: what it looks at, and from how far, how steep and which way. */
  home: { lat: number; lon: number; height: number; tilt: number; heading: number };
}

export const CITIES: readonly City[] = [
  {
    id: 'rome', lat: 41.8925, lon: 12.4853, reach: 13_000,
    home: { lat: 41.8925, lon: 12.4853, height: 3_200, tilt: 58, heading: -35 },
  },
];

/** Below this height, in metres, the panel and the names on the map are the city's. */
const CLOSE = 32_000;
const DEGREE = (6_371_008.8 * Math.PI) / 180;

/** The city that a camera looks at from close by. */
export function cityUnder({ lat, lon, height }: { lat: number; lon: number; height: number }): City | null {
  if (height > CLOSE) return null;
  return CITIES.find((city) => {
    const away = Math.hypot((lon - city.lon) * Math.cos((city.lat * Math.PI) / 180), lat - city.lat) * DEGREE;
    return away < city.reach * 1.2;
  }) ?? null;
}
