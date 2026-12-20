// The roads of a release for the map and for the inspector.

import { useMemo } from 'react';
import type { RoadScene } from '../gl/roadLayer';
import { type NearRoad, type Road, type RoadIndex, roadsAround, touches } from '../roads/roads';
import { type Catalogue, dataUrl, type VectorSet } from './catalogue';
import { useFile, useFiles } from './files';
import type { LayerId } from '../state/mapState';

/** The release's roads, if that layer is on. */
export function roadsOf(catalogue: Catalogue | null, layers: readonly LayerId[]): VectorSet | null {
  return (layers.includes('roads') && catalogue?.vectors?.find((set) => set.layer === 'roads')) || null;
}

/** Whether a set covers a year. */
export const covers = ({ first_year, last_year }: Pick<VectorSet, 'first_year' | 'last_year'>, year: number): boolean =>
  year >= first_year && year <= (last_year ?? Infinity);

/** The index of the roads, loaded when one of the years needs it. */
export function useRoads(release: string, set: VectorSet | null, years: readonly (number | null)[], onError: (error: unknown) => void): RoadIndex | null {
  const needed = set !== null && years.some((year) => year !== null && covers(set, year));
  return useFile<RoadIndex>(needed ? dataUrl(release, set.index) : null, onError);
}

/** What the map shows of them in a year. */
export function useRoadScene(release: string, set: VectorSet | null, index: RoadIndex | null, year: number | null): RoadScene | null {
  return useMemo(() => {
    if (!set || !index || year === null || !covers(set, year)) return null;
    return { index, url: (path) => dataUrl(release, path), year, colour: set.legend[0]?.colour ?? '#000000' };
  }, [release, set, index, year]);
}

/** How far from a point the inspector looks for roads, in kilometres. */
export const ROADS_KM = 5;

/** The roads near a point in a year. Null while they load. */
export function useRoadsHere(release: string, index: RoadIndex | null, point: { lat: number; lon: number } | null, year: number, onError: (error: unknown) => void): Road[] | null {
  const paths = useMemo(() => (index && point ? index.boxes.filter(({ box }) => touches(box, point, ROADS_KM)).map(({ path }) => path) : []), [index, point]);
  const files = useFiles<NearRoad[]>(paths.map((path) => dataUrl(release, path)), onError);
  const ready = files.every((file) => file !== null);
  // The files stay the same once they have loaded.
  return useMemo(
    () => (ready && index && point ? roadsAround(files.flatMap((file) => file ?? []), index.parts.near, point, year, ROADS_KM) : null),
    [ready, index, point, year, paths],
  );
}
