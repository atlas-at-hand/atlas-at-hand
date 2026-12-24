import { useSyncExternalStore } from 'react';
import {
  type Camera,
  clampYear,
  type LayerId,
  LAYERS,
  type MapState,
  normalizeCamera,
  normalizePoint,
  type Story,
  type Variant,
  type VariantLayer,
  VARIANTS,
} from './mapState';
import { decodeState, encodeState, lacksPlace } from './url';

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
  /** Follow a story, at a step's year. */
  setStory(story: Story | null, year?: number): void;
  /** Take over another state as a whole. */
  restore(state: MapState): void;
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
    // Another date is not the step's any more. The page of a country or a commander has none.
    setYear: (year) => update({ ...state, year: clampYear(year), story: state.story?.step === null ? state.story : null }),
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
    setStory(story, year = state.year) {
      // Stories are told with the layer of wars, and a happening with its own, in a city where there is one.
      const needed: readonly LayerId[] = story === null ? [] : story.kind === 'happening' ? ['happenings', 'cities'] : ['wars'];
      const layers = LAYERS.filter((layer) => state.layers.includes(layer) || needed.includes(layer));
      update({ ...state, layers, story, year: clampYear(year) });
    },
    restore: update,
  };
}

/** The part of a state that the back button returns to when it changes. Steps are turned within one entry. */
const entryOf = ({ story }: MapState) => (story ? `${story.kind} ${story.id} ${story.step === null}` : '');

/** Browsers refuse an address that changes too often, as it would while the date is dragged. In milliseconds. */
const WRITE_APART = 250;

/** Keep the address in step with the store: a new story is a new entry in the history, and the back button leaves it. */
export function keepInAddress(store: MapStore, page: Window): void {
  let written = store.get();
  let timer = 0;
  let last = -Infinity;
  const write = (state: MapState, how: 'pushState' | 'replaceState') => {
    page.clearTimeout(timer);
    timer = 0;
    last = page.performance.now();
    page.history[how](null, '', `?${encodeState(state)}`);
  };
  store.subscribe(() => {
    const [before, now] = [written, store.get()];
    written = now;
    if (entryOf(before) !== entryOf(now)) {
      // The entry left behind keeps the last that was shown in it.
      if (timer) write(before, 'replaceState');
      write(now, 'pushState');
    } else if (page.performance.now() - last >= WRITE_APART) write(now, 'replaceState');
    else timer ||= page.setTimeout(() => write(store.get(), 'replaceState'), WRITE_APART);
  });
  page.addEventListener('pagehide', () => timer && write(store.get(), 'replaceState'));
  page.addEventListener('popstate', () => {
    page.clearTimeout(timer);
    timer = 0;
    written = decodeState(page.location.search);
    store.restore(written);
  });
}

/** True if the page was opened by a link to a story that names no place on the map. */
export const openedWithoutPlace = lacksPlace(window.location.search);

/** The app's store, initialised from the address. */
export const store = createMapStore(decodeState(window.location.search));
keepInAddress(store, window);

export function useMapState(): MapState {
  return useSyncExternalStore(store.subscribe, store.get);
}
