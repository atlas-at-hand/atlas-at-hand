// The release's battles, events and voyages: the list of them, and one with everything it tells.

import type { Camera } from '../state/mapState';
import { fitBox, limitCamera, setOpenGround, type View } from '../gl/view';
import type { Field, FieldIndex } from '../happenings/field/field';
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

/** Pixels at the top of the map that the player's bar covers. */
const BAR = 64;

/** The camera for a view of a happening, above the lowest `covered` pixels of the map and below the player's bar. */
export function cameraFor(shown: HappeningView, { viewport, projection }: Pick<View, 'viewport' | 'projection'>, covered = 0): Camera {
  const [lon, lat] = shown.at;
  if ('size' in shown) return fitBox(viewport, projection, { lon, lat }, ...shown.size, covered, BAR);
  // The heights are chosen on a wide screen. A narrow one goes up until as much fits across it.
  const narrow = Math.max(1, Math.min(1.6, (viewport.height / viewport.width) ** 0.5));
  return limitCamera({ lon, lat, height: shown.height * narrow, tilt: shown.tilt, heading: shown.heading });
}

/** The ground of a battle, and the shading of its relief. */
export interface Battlefield {
  field: Field;
  relief: ImageBitmap | null;
}

const reachOf = ([[x0, y0], [x1, y1]]: Field['box']) => Math.hypot(x1 - x0, y1 - y0) / 2;

/** Let the camera close to the ground of a happening, if one of the sets has it. Returns that set, or null. */
export async function openField(release: string, sets: readonly VectorSet[], id: string): Promise<VectorSet | null> {
  const indexes = await Promise.all(sets.map((set) => loadFile<FieldIndex>(dataUrl(release, set.index))));
  const at = indexes.findIndex((index) => id in index);
  const ground = indexes[at]?.[id];
  setOpenGround(ground ? { lon: ground.center[0], lat: ground.center[1], reach: reachOf(ground.box) } : null);
  return sets[at] ?? null;
}

export async function loadField(release: string, set: VectorSet, id: string): Promise<Battlefield> {
  const [field, relief] = await Promise.all([
    loadFile<Field>(urlOf(release, set, id)),
    // The field is worth showing without its shading.
    fetch(dataUrl(release, set.index.replace(/index\.json$/, `${id}.webp`))).then(async (answer) => (answer.ok ? createImageBitmap(await answer.blob()) : null)).catch(() => null),
  ]);
  return { field, relief };
}
