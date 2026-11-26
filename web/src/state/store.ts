import { useSyncExternalStore } from 'react';
import { type Camera, clampYear, type LayerId, LAYERS, type MapState, normalizeCamera } from './mapState';
import { decodeState, encodeState } from './url';

type Listener = () => void;

export interface MapStore {
  get(): MapState;
  subscribe(listener: Listener): () => void;
  setCamera(camera: Camera): void;
  setYear(year: number): void;
  toggleLayer(layer: LayerId): void;
  setMode(mode: MapState['mode']): void;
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
    setYear: (year) => update({ ...state, year: clampYear(year) }),
    toggleLayer(layer) {
      const on = new Set(state.layers);
      if (on.has(layer)) on.delete(layer);
      else on.add(layer);
      update({ ...state, layers: LAYERS.filter((id) => on.has(id)) });
    },
    setMode: (mode) => update({ ...state, mode }),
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
