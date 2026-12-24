// Map state lives here, independent of any renderer. The map and the text view
// read it and request changes through the store.

export const LAYERS = [
  'biome',
  'terrain',
  'sea_ice',
  'coastline',
  'ice',
  'inland_water',
  'landscape_change',
  'states',
  'peoples',
  'roads',
  'routes',
  'wars',
  'happenings',
  'names',
  'cities',
] as const;
export type LayerId = (typeof LAYERS)[number];
/** Layers for measuring and comparing, folded away in the panel. */
export const MEASURING: readonly LayerId[] = ['terrain', 'coastline', 'landscape_change'];

/**
 * Variants per layer, default first. pipeline/src/atlas/catalogue.py mirrors this.
 * Terrain is the top surface (grounded ice or ground) or the bedrock beneath the
 * ice; ice is its extent or its thickness.
 */
export const VARIANTS = {
  terrain: ['surface', 'bedrock'],
  ice: ['extent', 'thickness'],
} as const satisfies Partial<Record<LayerId, readonly string[]>>;
export type Variant = (typeof VARIANTS)[keyof typeof VARIANTS][number];
export type VariantLayer = keyof typeof VARIANTS;

/** The variant a layer shows. Layers without variants have only 'default'. */
export function variantOf(layer: LayerId, variants: MapState['variants']): string {
  if (!(layer in VARIANTS)) return 'default';
  return variants[layer as VariantLayer] ?? VARIANTS[layer as VariantLayer][0];
}

export const VIEW_MODES = ['globe', 'flat', 'text'] as const;
export type ViewMode = (typeof VIEW_MODES)[number];

/** Where the map looks, in degrees, and from how far away, in metres. */
export interface Camera {
  lon: number;
  lat: number;
  height: number;
  /** Degrees from looking straight down. Only close to the ground of a city (gl/view.ts). */
  tilt?: number;
  /** The compass direction that is up on the screen, in degrees from north. */
  heading?: number;
}

export const STORY_KINDS = ['war', 'country', 'commander', 'happening'] as const;

/**
 * What the reader follows: one war, the steps of many that a country or a commander was in, or a happening, which is a
 * battle, an event or a voyage told moment by moment.
 */
export interface Story {
  kind: (typeof STORY_KINDS)[number];
  id: string;
  /** Counted from 0. Null shows the page of the country or the commander. */
  step: number | null;
}

export interface MapState {
  camera: Camera;
  /** Astronomical year. */
  year: number;
  layers: LayerId[];
  mode: ViewMode;
  /** Release the data comes from, so a shared link shows the same data. */
  release: string;
  /** Preferred reconstruction id. Null shows the first available. */
  reconstruction: string | null;
  /** Non-default variants per layer. */
  variants: Partial<Record<VariantLayer, Variant>>;
  /** The point being inspected, in degrees. */
  inspect: { lat: number; lon: number } | null;
  /** Second date shown side by side, as an astronomical year. */
  compareYear: number | null;
  /** With a step open, the date is the step's. */
  story: Story | null;
}

/** 20,000 BCE. */
export const MIN_YEAR = -19999;
export const MAX_YEAR = new Date().getFullYear();

const MIN_HEIGHT = 100;
const MAX_HEIGHT = 50_000_000;

export const DEFAULT_STATE: MapState = {
  camera: { lon: 0, lat: 30, height: 20_000_000 },
  year: MIN_YEAR,
  layers: ['biome', 'sea_ice', 'ice', 'inland_water', 'states', 'peoples', 'roads', 'routes', 'wars', 'happenings', 'names', 'cities'],
  mode: 'globe',
  // A published build names its release; links can still ask for another with r=.
  release: import.meta.env.VITE_RELEASE ?? 'dev',
  reconstruction: null,
  variants: {},
  inspect: null,
  compareYear: null,
  story: null,
};

/** Round to about 10 m and wrap longitude, as for the camera. */
export function normalizePoint({ lat, lon }: { lat: number; lon: number }): { lat: number; lon: number } {
  const { lat: a, lon: o } = normalizeCamera({ lat, lon, height: CLOSE });
  return { lat: a, lon: o };
}

/** Below this height 10 m are pixels one can see, so the camera keeps more decimals. */
const CLOSE = 60_000;

/** Round to about 10 m, or 0.1 m close to the ground, wrap longitude to [-180, 180), and clamp latitude and height. */
export function normalizeCamera({ lon, lat, height, tilt = 0, heading = 0 }: Camera): Camera {
  const digits = height < CLOSE ? 6 : 4;
  // Round before wrapping, or 179.99999 would round to 180 after the wrap.
  const wrapped = ((((round(lon, digits) + 180) % 360) + 360) % 360) - 180;
  const [leaning, turned] = [round(Math.min(90, Math.max(0, tilt)), 1), round(((((heading + 180) % 360) + 360) % 360) - 180, 1)];
  return {
    lon: round(wrapped, digits),
    lat: round(Math.min(90, Math.max(-90, lat)), digits),
    height: Math.round(Math.min(MAX_HEIGHT, Math.max(MIN_HEIGHT, height))),
    ...(leaning && { tilt: leaning }),
    ...(turned && { heading: turned }),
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
