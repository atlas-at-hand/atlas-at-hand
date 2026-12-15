// States, borders and inland water at a date: the release's vector sets, their
// border timeline, and what the map and the inspector show from them.

import { useEffect, useMemo, useState } from 'react';
import type { RegionScene } from '../gl/regionLayer';
import { type People, Peoples, peoplesAround } from '../regions/peoples';
import { regionsAt } from '../regions/regions';
import { type Change, type Polity, polityName, type RegionIndex, shows, Timeline } from '../regions/timeline';
import type { LayerId } from '../state/mapState';
import { type Catalogue, dataUrl, type VectorSet } from './catalogue';

async function json<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} failed with ${response.status}`);
  return (await response.json()) as T;
}

/** The vector sets of the layers that are on. */
export function activeVectors(catalogue: Catalogue | null, layers: readonly LayerId[]): VectorSet[] {
  return (catalogue?.vectors ?? []).filter((set) => layers.includes(set.layer));
}

/** The release's timeline, loaded when a date needs it. The sets of a release share one. */
export function useTimeline(
  release: string,
  sets: readonly VectorSet[],
  years: readonly (number | null)[],
  onError: (error: unknown) => void,
): Timeline | null {
  const needed = sets.find((set) => years.some((year) => year !== null && year >= set.first_year));
  const path = needed ? dataUrl(release, needed.index) : null;
  const [loaded, setLoaded] = useState<{ path: string; timeline: Timeline } | null>(null);
  useEffect(() => {
    if (!path) return;
    let current = true;
    json<RegionIndex>(path).then(
      (index) => current && setLoaded({ path, timeline: new Timeline(index, (file) => json(dataUrl(release, file))) }),
      (error) => current && onError(error),
    );
    return () => {
      current = false;
    };
  }, [release, path, onError]);
  return loaded?.path === path ? loaded.timeline : null;
}

/** The release's peoples, loaded when that layer is on and a date needs them. */
export function usePeoples(
  release: string,
  sets: readonly VectorSet[],
  timeline: Timeline | null,
  onError: (error: unknown) => void,
): Peoples | null {
  const path = timeline && sets.some((set) => set.layer === 'peoples') ? dataUrl(release, timeline.index.peoples) : null;
  const [loaded, setLoaded] = useState<{ path: string; peoples: Peoples } | null>(null);
  // Kept while the layer is off, so turning it on again is instant.
  const there = loaded?.path === path;
  useEffect(() => {
    if (!path || there) return;
    let current = true;
    json<People[]>(path).then((peoples) => current && setLoaded({ path, peoples: new Peoples(peoples) }), (error) => current && onError(error));
    return () => {
      current = false;
    };
  }, [path, there, onError]);
  return there ? loaded!.peoples : null;
}

/**
 * What the map shows for a year, or null for nothing. While a year loads, the one
 * before it stays, as the terrain layers do, and `loading` is true.
 */
export function useRegionScene(
  release: string,
  sets: readonly VectorSet[],
  timeline: Timeline | null,
  peoples: Peoples | null,
  year: number | null,
  coasts: boolean,
  onError: (error: unknown) => void,
): { scene: RegionScene | null; loading: boolean } {
  const states = sets.find((set) => set.layer === 'states');
  const water = sets.find((set) => set.layer === 'inland_water');
  const peopled = sets.some((set) => set.layer === 'peoples');
  const mapped = sets.some((set) => year !== null && year >= set.first_year);
  const [owners, setOwners] = useState<{ timeline: Timeline; year: number; list: Int16Array | null } | null>(null);
  const wanted = timeline && mapped ? year : null;
  useEffect(() => {
    if (!timeline || wanted === null) return;
    let current = true;
    timeline.owners(wanted).then((list) => current && setOwners({ timeline, year: wanted, list }), (error) => current && onError(error));
    return () => {
      current = false;
    };
  }, [timeline, wanted, onError]);

  const colours = useMemo(() => timeline?.index.polities.map((p) => p.colour) ?? [], [timeline]);
  const shown = owners?.timeline === timeline ? owners : null;
  const treaties = shown && states ? shown.timeline.index.treaty_lines.filter((line) => shows(shown.year, line.periods)) : [];
  // The same lines give the same list, so the map keeps what it has.
  const treatyKey = treaties.map((line) => line.name).join('|');
  const treatyLines = useMemo(() => treaties, [timeline, treatyKey]);
  const living = (peopled && shown && peoples?.at(shown.year)) || null;
  const scene = useMemo(() => {
    if (!mapped || !timeline || !shown) return null;
    const ink = (set: VectorSet, label: string) => set.legend.find((entry) => entry.label === label)?.colour ?? '#000000';
    return {
      regions: regionsAt(dataUrl(release, timeline.index.regions)),
      states: states && shown.list ? { owners: shown.list, colours, borders: ink(states, 'Border') } : null,
      water: water
        ? {
            entries: timeline.index.water.map((periods) => shows(shown.year, periods)),
            river: ink(water, 'River'),
            lake: ink(water, 'Lake'),
            marsh: ink(water, 'Marsh or delta'),
          }
        : null,
      treatyLines,
      peoples: living,
      coasts,
    };
  }, [release, mapped, timeline, shown, states, water, colours, treatyLines, living, coasts]);
  return { scene, loading: mapped && (!timeline || shown?.year !== year || (peopled && !peoples)) };
}

/** The peoples the source shows around a place in each year, the smallest first. */
export function peoplesHere(peoples: Peoples, { lat, lon }: { lat: number; lon: number }, years: readonly number[]) {
  return years.map((year) => ({ year, here: peoplesAround(peoples.at(year).marks, lat, lon) }));
}

/** Who holds a place in a year. */
export interface Holding {
  year: number;
  /** False in the sea, and on land that is no area of the source. */
  area: boolean;
  polity: { polity: Polity; name: string } | null;
  /** The change that gave the place its holder, with its year. */
  since: { year: number; change: Change } | null;
}

export async function holdingAt(release: string, timeline: Timeline, lat: number, lon: number, year: number): Promise<Holding> {
  const atom = await regionsAt(dataUrl(release, timeline.index.regions)).atomAt(lat, lon);
  const owners = atom < 0 ? null : await timeline.owners(year);
  if (!owners) return { year, area: atom >= 0, polity: null, since: null };
  const polity = timeline.index.polities[owners[atom]!];
  return {
    year,
    area: true,
    polity: polity ? { polity, name: polityName(polity, year) } : null,
    since: await timeline.lastChange(atom, year),
  };
}

/** The holders of a place in each year the source covers. Null while they load or with nothing to look up. */
export function useHoldings(
  release: string,
  timeline: Timeline | null,
  point: { lat: number; lon: number } | null,
  years: readonly number[],
): Holding[] | 'failed' | null {
  const [holdings, setHoldings] = useState<Holding[] | 'failed' | null>(null);
  const key = years.join(',');
  useEffect(() => {
    setHoldings(null);
    if (!timeline || !point || key === '') return;
    let current = true;
    Promise.all(key.split(',').map((year) => holdingAt(release, timeline, point.lat, point.lon, Number(year)))).then(
      (found) => current && setHoldings(found),
      () => current && setHoldings('failed'),
    );
    return () => {
      current = false;
    };
  }, [release, timeline, point, key]);
  return holdings;
}

/** The polities that hold land in a year, by name. */
export function useHolders(timeline: Timeline | null, year: number): string[] {
  const [names, setNames] = useState<string[]>([]);
  useEffect(() => {
    let current = true;
    if (!timeline) setNames([]);
    else {
      timeline.owners(year).then(
        (owners) => {
          const held = [...new Set(owners ?? [])].flatMap((owner) => timeline.index.polities[owner] ?? []);
          if (current) setNames(held.map((polity) => polityName(polity, year)).sort((a, b) => a.localeCompare(b)));
        },
        () => current && setNames([]),
      );
    }
    return () => {
      current = false;
    };
  }, [timeline, year]);
  return names;
}
