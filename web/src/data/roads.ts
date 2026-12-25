// The roads of a release for the map and for the inspector.

import { useMemo } from 'react';
import type { RoadScene } from '../gl/roadLayer';
import { type Leg, legsAround, type NearLeg, type ModernRoad, type NearRoad, type OldWay, type Road, type RoadIndex, roadsAround, type Route, touches } from '../roads/roads';
import { type Catalogue, dataUrl, type VectorSet } from './catalogue';
import { useFile, useFiles } from './files';
import type { LayerId } from '../state/mapState';

/** The release's sets of roads and trade routes, of the layers that are on. */
export function roadsOf(catalogue: Catalogue | null, layers: readonly LayerId[]): VectorSet[] {
  // Later networks lie over earlier ones, and the trade routes over them all.
  return (catalogue?.vectors ?? []).filter(({ layer }) => (layer === 'roads' || layer === 'routes') && layers.includes(layer))
    .sort((a, b) => Number(a.layer === 'routes') - Number(b.layer === 'routes') || a.first_year - b.first_year);
}

/** Whether a set covers a year. */
export const covers = ({ first_year, last_year }: Pick<VectorSet, 'first_year' | 'last_year'>, year: number): boolean =>
  year >= first_year && year <= (last_year ?? Infinity);

/** Each set's index, loaded when one of the years needs it. Null until then. Trade routes are listed at any date. */
export function useRoads(release: string, sets: readonly VectorSet[], years: readonly (number | null)[], onError: (error: unknown) => void): (RoadIndex | null)[] {
  return useFiles<RoadIndex>(sets.map((set) => (set.layer === 'routes' || years.some((year) => year !== null && covers(set, year)) ? dataUrl(release, set.index) : null)), onError);
}

/** What the map shows of them in a year. `focus` is the number of a trade route that matters more than the others. */
export function useRoadScenes(release: string, sets: readonly VectorSet[], indexes: readonly (RoadIndex | null)[], year: number | null, focus: number | null): RoadScene[] {
  return useMemo(
    () => sets.flatMap((set, i) => {
      const index = indexes[i];
      if (!index || year === null || !covers(set, year)) return [];
      return [{ index, url: (path: string) => dataUrl(release, path), year, colour: set.legend[0]?.colour ?? '#000000', routes: set.layer === 'routes', focus }];
    }),
    // The indexes stay the same once they have loaded.
    [release, sets, indexes.map((index) => index?.far).join(), year, focus],
  );
}

/** The trade routes of a release, loaded once their layer is on. */
export function useRoutes(release: string, sets: readonly VectorSet[], indexes: readonly (RoadIndex | null)[], onError: (error: unknown) => void): Route[] | null {
  const path = indexes.find((index, i) => index?.routes && sets[i]?.layer === 'routes')?.routes;
  return useFile<Route[]>(path ? dataUrl(release, path) : null, onError);
}

/** How far from a point the inspector looks for roads, in kilometres. */
export const ROADS_KM = 5;

/** Lines on trade routes run between far stops, so the inspector looks further for them. */
export const ROUTES_KM = 25;

type At = { lat: number; lon: number } | null;

/** The rows of some indexes that may come near a point. Null while they load. */
export function useNear<Row>(release: string, indexes: readonly RoadIndex[], point: At, km: number, onError: (error: unknown) => void): { parts: number; rows: Row[] }[] | null {
  const key = indexes.map(({ far }) => far).join();
  const boxes = useMemo(
    () => (point ? indexes.flatMap(({ boxes, parts }) => boxes.filter(({ box }) => touches(box, point, km)).map(({ path }) => ({ path, parts: parts.near }))) : []),
    [key, point, km],
  );
  const files = useFiles<Row[]>(boxes.map(({ path }) => dataUrl(release, path)), onError);
  const ready = files.every((file) => file !== null);
  // The files stay the same once they have loaded.
  return useMemo(() => (ready && point ? boxes.map(({ parts }, i) => ({ parts, rows: files[i]! })) : null), [ready, point, boxes]);
}

/** The roads near a point in a year, the nearest first. Null while they load. */
export function useRoadsHere(release: string, indexes: readonly RoadIndex[], point: At, year: number, onError: (error: unknown) => void): Road[] | null {
  const near = useNear<NearRoad | ModernRoad | OldWay>(release, indexes, point, ROADS_KM, onError);
  return useMemo(
    () => (near && point ? near.flatMap(({ parts, rows }) => roadsAround(rows, parts, point, year, ROADS_KM)).sort((a, b) => a.km - b.km) : null),
    [near, point, year],
  );
}

/** The legs of trade routes near a point in a year, the nearest first and one for each route. Null while they load. */
export function useLegsHere(release: string, indexes: readonly RoadIndex[], point: At, year: number, onError: (error: unknown) => void): Leg[] | null {
  const near = useNear<NearLeg>(release, indexes, point, ROUTES_KM, onError);
  return useMemo(() => {
    if (!near || !point) return null;
    const legs = near.flatMap(({ parts, rows }) => legsAround(rows, parts, point, year, ROUTES_KM)).sort((a, b) => a.km - b.km);
    return legs.filter(({ route }, i) => legs.findIndex((leg) => leg.route === route) === i);
  }, [near, point, year]);
}
