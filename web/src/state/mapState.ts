// Map state lives here, independent of any renderer. Cesium and the text view
// read it and request changes through the store.

export const LAYERS = [
  'terrain',
  'coastline',
  'ice',
  'inland_water',
  'biome',
  'landscape_change',
] as const;
export type LayerId = (typeof LAYERS)[number];

export const VIEW_MODES = ['globe', 'flat', 'text'] as const;
export type ViewMode = (typeof VIEW_MODES)[number];

/** Camera position in degrees and metres above the ellipsoid. */
export interface Camera {
  lon: number;
  lat: number;
  height: number;
}

export interface MapState {
  camera: Camera;
  /** Astronomical year. */
  year: number;
  layers: LayerId[];
  mode: ViewMode;
  /** Release the data comes from, so a shared link shows the same data. */
  release: string;
}

/** 20,000 BCE. */
export const MIN_YEAR = -19999;
export const MAX_YEAR = new Date().getFullYear();

const MIN_HEIGHT = 100;
const MAX_HEIGHT = 50_000_000;

export const DEFAULT_STATE: MapState = {
  camera: { lon: 0, lat: 30, height: 20_000_000 },
  year: MIN_YEAR,
  layers: ['terrain', 'coastline', 'ice'],
  mode: 'globe',
  release: 'dev',
};

/** Round to about 10 m, wrap longitude to [-180, 180), and clamp latitude and height. */
export function normalizeCamera({ lon, lat, height }: Camera): Camera {
  // Round before wrapping, or 179.99999 would round to 180 after the wrap.
  const wrapped = ((((round(lon, 4) + 180) % 360) + 360) % 360) - 180;
  return {
    lon: round(wrapped, 4),
    lat: round(Math.min(90, Math.max(-90, lat)), 4),
    height: Math.round(Math.min(MAX_HEIGHT, Math.max(MIN_HEIGHT, height))),
  };
}

export function clampYear(year: number): number {
  return Math.min(MAX_YEAR, Math.max(MIN_YEAR, Math.round(year)));
}

function round(value: number, digits: number): number {
  const factor = 10 ** digits;
  // Adding 0 turns -0 into 0, so it never shows up in a URL.
  return Math.round(value * factor) / factor + 0;
}
