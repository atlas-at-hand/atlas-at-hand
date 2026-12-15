import { useSyncExternalStore } from 'react';
import {
  type Camera,
  clampYear,
  type LayerId,
  LAYERS,
  type MapState,
  normalizeCamera,
  normalizePoint,
  type Variant,
  type VariantLayer,
  VARIANTS,
} from './mapState';
import { decodeState, encodeState } from './url';

type Listener = () => void;

export interface MapStore {
  get(): MapState;
  subscribe(listener: Listener): () => void;
  setCamera(camera: Camera): void;
  setYear(year: number): void;
  toggleLayer(layer: LayerId): void;
  setMode(mode: MapState['mode']): void;
  setReconstruction(id: string | null): void;
  setVariant(layer: VariantLayer, variant: Variant): void;
  setInspect(point: { lat: number; lon: number } | null): void;
  setCompareYear(year: number | null): void;
  /** Follow a war, at a step's year. */
  setWar(war: MapState['war'], year?: number): void;
}

export function createMapStore(initial: MapState): MapStore {
  let state = initial;
  const listeners = new Set<Listener>();
  const update = (next: MapState) => {
    state = next;
    listeners.forEach((listener) => listener());
  };

  return {
    get: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    setCamera: (camera) => update({ ...state, camera: normalizeCamera(camera) }),
    // Another date is not the step's any more.
    setYear: (year) => update({ ...state, year: clampYear(year), war: null }),
    toggleLayer(layer) {
      const on = new Set(state.layers);
      if (on.has(layer)) on.delete(layer);
      else on.add(layer);
      update({ ...state, layers: LAYERS.filter((id) => on.has(id)) });
    },
    setMode: (mode) => update({ ...state, mode }),
    setReconstruction: (reconstruction) => update({ ...state, reconstruction }),
    setVariant(layer, variant) {
      const variants = { ...state.variants };
      // The default variant is left out, so links stay short.
      if (variant === VARIANTS[layer][0]) delete variants[layer];
      else variants[layer] = variant;
      update({ ...state, variants });
    },
    setInspect: (point) => update({ ...state, inspect: point && normalizePoint(point) }),
    setCompareYear: (year) => update({ ...state, compareYear: year === null ? null : clampYear(year) }),
    setWar: (war, year = state.year) => update({ ...state, war, year: clampYear(year) }),
  };
}

/** The app's store, initialised from the URL and written back to it on every change. */
export const store = createMapStore(decodeState(window.location.search));
store.subscribe(() => {
  window.history.replaceState(null, '', `?${encodeState(store.get())}`);
});

export function useMapState(): MapState {
  return useSyncExternalStore(store.subscribe, store.get);
}
