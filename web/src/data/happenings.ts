// The release's battles, events and voyages: the list of them, and one with everything it tells.

import type { Camera } from '../state/mapState';
import { fitBox, limitCamera, type View } from '../gl/view';
import type { Happening, HappeningEntry, HappeningView } from '../happenings/happenings';
import { dataUrl, type VectorSet } from './catalogue';
import { loadFile, useFile } from './files';

const urlOf = (release: string, set: VectorSet, id: string) => dataUrl(release, set.index.replace(/index\.json$/, `${id}.json`));

export const loadHappening = (release: string, set: VectorSet, id: string) => loadFile<Happening>(urlOf(release, set, id));

export function useHappenings(release: string, set: VectorSet | undefined, id: string | null, onError: (error: unknown) => void): { entries: HappeningEntry[] | null; happening: Happening | null } {
  const entries = useFile<HappeningEntry[]>(set ? dataUrl(release, set.index) : null, onError);
  // A link may name one that is not there.
  const known = id !== null && (entries?.some((entry) => entry.id === id) ?? false);
  return { entries, happening: useFile<Happening>(set && known ? urlOf(release, set, id) : null, onError) };
}

/** The camera for a view of a happening, above the lowest `covered` pixels of the map. */
export function cameraFor(shown: HappeningView, { viewport, projection }: Pick<View, 'viewport' | 'projection'>, covered = 0): Camera {
  const [lon, lat] = shown.at;
  if ('size' in shown) return fitBox(viewport, projection, { lon, lat }, ...shown.size, covered);
  // The heights are chosen on a wide screen. A narrow one goes up until as much fits across it.
  const narrow = Math.max(1, Math.min(1.6, (viewport.height / viewport.width) ** 0.5));
  return limitCamera({ lon, lat, height: shown.height * narrow, tilt: shown.tilt, heading: shown.heading });
}
