// Share links: the query string holds location, date, layers, view and release.
// Decoding never throws. A missing or invalid parameter falls back to the default.

import {
  clampYear,
  DEFAULT_STATE,
  LAYERS,
  type LayerId,
  type MapState,
  normalizeCamera,
  VIEW_MODES,
  type ViewMode,
} from './mapState';

const RELEASE = /^[a-z0-9][a-z0-9._-]*$/;

export function encodeState(state: MapState): string {
  const { lat, lon, height } = state.camera;
  return new URLSearchParams({
    lat: String(lat),
    lon: String(lon),
    h: String(height),
    t: String(state.year),
    layers: state.layers.join(','),
    mode: state.mode,
    r: state.release,
  }).toString();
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
    }),
    year: clampYear(number('t', defaults.year)),
    layers: layers as LayerId[],
    mode: VIEW_MODES.includes(mode as ViewMode) ? (mode as ViewMode) : defaults.mode,
    release: release !== null && RELEASE.test(release) ? release : defaults.release,
  };
}
