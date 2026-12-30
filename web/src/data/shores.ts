// The shores of regions through time, from the files that pipeline/src/atlas/derivations/shores.py describes.

import { useMemo } from 'react';
import { degreesAway, type ShoreScene } from '../gl/shoreImages';
import type { RoadScene } from '../gl/roadLayer';
import type { RoadIndex } from '../roads/roads';
import { type Catalogue, dataUrl, type VectorSet } from './catalogue';
import { useFiles } from './files';
import { loadImage } from '../gl/device';

const METRES_A_DEGREE = 111_190;
const CELLS = 250;

export interface ShoreIndex {
  name: string;
  box: readonly [west: number, south: number, east: number, north: number];
  /** Cells of its images to a degree. Files from before inland seas came leave it out. */
  cells?: number;
  /** Whether it holds seas and lakes far from the ocean alone. */
  inland?: boolean;
  note: string;
  sources: string[];
  /** In order of time. */
  frames: { year: number; path: string }[];
  /** The index of its river arms. */
  rivers: string;
}

export const isShores = ({ source_id }: Pick<VectorSet, 'source_id'>): boolean => source_id === 'shores';

/** The release's regions with shores of their own. */
export const shoresOf = (catalogue: Catalogue | null): VectorSet[] => catalogue?.vectors?.filter(isShores) ?? [];

/** The frames around a year, and how far it lies from the first to the second. */
export function framesAt(frames: ShoreIndex['frames'], year: number): { before: string; after: string; turn: number } | null {
  if (frames.length === 0) return null;
  const next = frames.findIndex((frame) => frame.year > year);
  if (next === 0) return { before: frames[0]!.path, after: frames[0]!.path, turn: 0 };
  if (next < 0) return { before: frames.at(-1)!.path, after: frames.at(-1)!.path, turn: 0 };
  const [a, b] = [frames[next - 1]!, frames[next]!];
  return { before: a.path, after: b.path, turn: (year - a.year) / (b.year - a.year) };
}

export interface Shores {
  set: VectorSet;
  index: ShoreIndex;
  rivers: RoadIndex | null;
}

/** The regions of a release with shores of their own, each once loaded. */
export function useShores(release: string, catalogue: Catalogue | null, onError: (error: unknown) => void): { shores: Shores[]; loading: boolean } {
  const sets = useMemo(() => shoresOf(catalogue), [catalogue]);
  const indexes = useFiles<ShoreIndex>(sets.map((set) => dataUrl(release, set.index)), onError);
  const rivers = useFiles<RoadIndex>(indexes.map((index) => index && dataUrl(release, index.rivers)), onError);
  // The list stays the same one until another file has loaded.
  const loaded = [...indexes, ...rivers].filter((file) => file !== null).length;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  return useMemo(() => ({ shores: sets.flatMap((set, i) => (indexes[i] ? [{ set, index: indexes[i], rivers: rivers[i] ?? null }] : [])), loading: loaded < 2 * sets.length }), [sets, release, loaded]);
}

/** The regions that a map of any shape may show from here, to name their sources. A leaning camera sees further. */
export function inSight(shores: readonly Shores[], camera: { lat: number; lon: number; height: number; tilt?: number }): Shores[] {
  const reach = (camera.height / METRES_A_DEGREE) * (camera.tilt ? 5 : 2.5);
  return shores.filter(({ index }) => degreesAway(index.box, camera) <= reach);
}

export function useShoreScenes(release: string, shores: readonly Shores[], year: number | null): readonly ShoreScene[] {
  return useMemo(() => shores.flatMap(({ index }) => {
    const around = year === null ? null : framesAt(index.frames, year);
    return around ? [{ box: index.box, cells: index.cells ?? CELLS, inland: index.inland ?? false, before: dataUrl(release, around.before), after: dataUrl(release, around.after), turn: around.turn }] : [];
  }), [release, shores, year]);
}

/** The roads of a year with the river arms below them. */
export function useWithRivers(release: string, shores: readonly Shores[], year: number | null, shown: boolean, roads: readonly RoadScene[]): readonly RoadScene[] {
  return useMemo(() => {
    if (year === null || !shown) return roads;
    const arms = shores.flatMap(({ set, rivers }) => (rivers
      ? [{ index: rivers, url: (path: string) => dataUrl(release, path), year, colour: set.legend[0]?.colour ?? '#3f8fc4', routes: false, water: true, focus: null }]
      : []));
    return arms.length > 0 ? [...arms, ...roads] : roads;
  }, [release, shores, year, shown, roads]);
}

/** The shore as seen from a place: metres to it, above 0 on land, and how far it counts, from 0 to 1. */
export interface Shore {
  distance: number;
  counts: number;
  /** Whether its water is a lake or a sea far from the ocean. */
  inland?: boolean;
}

/** A height with the shores of its time, as the map draws it (`elevation` in gl/shaders.ts). */
export function shored(height: number, shore: Shore | null): number {
  if (!shore) return height;
  const slope = shore.distance * 0.004;
  return height + ((slope > 0 ? Math.max(height, Math.min(slope, 2)) : Math.min(height, Math.max(slope, -4))) - height) * shore.counts;
}

/** The shore at a place in a year, from the frames around it. Null outside the region. */
export async function shoreAt(release: string, { index }: Shores, year: number, place: { lat: number; lon: number }): Promise<Shore | null> {
  const around = holds(index.box, place) ? framesAt(index.frames, year) : null;
  if (!around) return null;
  const [a, b] = await Promise.all([around.before, around.after].map(async (path) => {
    const image = await loadImage(dataUrl(release, path));
    const [west, south, east, north] = index.box;
    const x = Math.floor(((place.lon - west) / (east - west)) * image.width), y = Math.floor(((north - place.lat) / (north - south)) * image.height);
    const paper = new OffscreenCanvas(1, 1).getContext('2d')!;
    paper.drawImage(image, -x, -y);
    image.close();
    const [high, low, counts] = paper.getImageData(0, 0, 1, 1).data;
    return { distance: high! * 256 + low! - 32768, counts: counts! / 255 };
  }));
  const mean = (key: 'distance' | 'counts') => a![key] * (1 - around.turn) + b![key] * around.turn;
  return { distance: mean('distance'), counts: mean('counts'), inland: index.inland ?? false };
}

/** Whether a place lies in the region. */
export const holds = ([west, south, east, north]: ShoreIndex['box'], { lat, lon }: { lat: number; lon: number }): boolean =>
  lon > west && lon < east && lat > south && lat < north;
