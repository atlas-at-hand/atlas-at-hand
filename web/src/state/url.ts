// Share links: the query string holds location, date, layers, view and release.
// Decoding never throws. A missing or invalid parameter falls back to the default.

import {
  clampYear,
  DEFAULT_STATE,
  LAYERS,
  type LayerId,
  type MapState,
  normalizeCamera,
  normalizePoint,
  type Story,
  STORY_KINDS,
  type Variant,
  type VariantLayer,
  VARIANTS,
  VIEW_MODES,
  type ViewMode,
} from './mapState';

const RELEASE = /^[a-z0-9][a-z0-9._-]*$/;
/** The id of a war or a commander becomes part of a path, and a country's is its ISO code. */
const STORY = { war: /^[a-z0-9][a-z0-9-]*$/, commander: /^[a-z0-9][a-z0-9-]*$/, country: /^[a-z]{2}$/, happening: /^[a-z0-9][a-z0-9-]*$/ };

export function encodeState(state: MapState): string {
  const { lat, lon, height, tilt, heading } = state.camera;
  const params = new URLSearchParams({
    lat: String(lat),
    lon: String(lon),
    h: String(height),
    t: String(state.year),
    layers: state.layers.join(','),
    mode: state.mode,
    r: state.release,
  });
  // Optional parameters appear only when set, so ordinary links stay short.
  if (tilt) params.set('tilt', String(tilt));
  if (heading) params.set('turn', String(heading));
  if (state.compareYear !== null) params.set('t2', String(state.compareYear));
  if (state.reconstruction !== null) params.set('rec', state.reconstruction);
  const variants = Object.entries(state.variants).map(([layer, variant]) => `${layer}:${variant}`);
  if (variants.length) params.set('var', variants.join(','));
  if (state.inspect) params.set('p', `${state.inspect.lat},${state.inspect.lon}`);
  // Steps count from 1 in links, as on the page.
  if (state.story) {
    params.set(state.story.kind, state.story.id);
    if (state.story.step !== null) params.set('step', String(state.story.step + 1));
  }
  return params.toString();
}

function decodeVariants(raw: string | null): MapState['variants'] {
  const variants: MapState['variants'] = {};
  for (const pair of raw?.split(',') ?? []) {
    const [layer, variant] = pair.split(':');
    // Only own keys: `constructor` or `__proto__` would otherwise reach Object.prototype.
    if (layer === undefined || !Object.hasOwn(VARIANTS, layer)) continue;
    const allowed: readonly string[] = VARIANTS[layer as VariantLayer];
    if (allowed.includes(variant ?? '')) variants[layer as VariantLayer] = variant as Variant;
  }
  return variants;
}

function decodeStory(params: URLSearchParams): Story | null {
  const kind = STORY_KINDS.find((name) => params.has(name));
  const id = kind && params.get(kind)!;
  if (!id || !STORY[kind].test(id)) return null;
  const step = params.get('step') ?? '';
  // A war and a happening have no page of their own, so they start at their first step.
  return { kind, id, step: /^[1-9]\d{0,3}$/.test(step) ? Number(step) - 1 : kind === 'war' || kind === 'happening' ? 0 : null };
}

/** Whether a link names a story but no place, so that the map has to find the place. */
export function lacksPlace(search: string): boolean {
  const params = new URLSearchParams(search);
  return decodeStory(params) !== null && !['lat', 'lon', 'h'].some((name) => params.has(name));
}

function decodePoint(raw: string | null): MapState['inspect'] {
  const [lat, lon] = (raw ?? '').split(',').map((part) => (part.trim() === '' ? NaN : Number(part)));
  return Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat!) <= 90
    ? normalizePoint({ lat: lat!, lon: lon! })
    : null;
}

export function decodeState(search: string, defaults: MapState = DEFAULT_STATE): MapState {
  const params = new URLSearchParams(search);
  const number = (key: string, fallback: number) => {
    const raw = params.get(key);
    const value = raw === null || raw.trim() === '' ? NaN : Number(raw);
    return Number.isFinite(value) ? value : fallback;
  };

  const layersParam = params.get('layers');
  const layers =
    layersParam === null
      ? defaults.layers
      : LAYERS.filter((id) => layersParam.split(',').includes(id));

  const mode = params.get('mode');
  const release = params.get('r');

  return {
    camera: normalizeCamera({
      lat: number('lat', defaults.camera.lat),
      lon: number('lon', defaults.camera.lon),
      height: number('h', defaults.camera.height),
      tilt: number('tilt', 0),
      heading: number('turn', 0),
    }),
    year: clampYear(number('t', defaults.year)),
    layers: layers as LayerId[],
    mode: VIEW_MODES.includes(mode as ViewMode) ? (mode as ViewMode) : defaults.mode,
    release: release !== null && RELEASE.test(release) ? release : defaults.release,
    reconstruction: params.get('rec') !== null && RELEASE.test(params.get('rec')!) ? params.get('rec') : defaults.reconstruction,
    variants: params.has('var') ? decodeVariants(params.get('var')) : defaults.variants,
    inspect: params.has('p') ? decodePoint(params.get('p')) : defaults.inspect,
    compareYear: params.has('t2') && Number.isFinite(number('t2', NaN)) ? clampYear(number('t2', 0)) : defaults.compareYear,
    story: STORY_KINDS.some((kind) => params.has(kind)) ? decodeStory(params) : defaults.story,
  };
}
