// States, borders and inland water at a date: the release's vector sets, their
// border timeline, and what the map and the inspector show from them.

import { useEffect, useMemo, useState } from 'react';
import type { RegionScene } from '../gl/regionLayer';
import type { NameScene } from '../names/nameLayer';
import { type NameFile, Names } from '../names/names';
import { type People, Peoples, peoplesAround } from '../regions/peoples';
import { regionsAt } from '../regions/regions';
import { type Change, type Polity, polityName, type RegionIndex, shows, Timeline, yearOf } from '../regions/timeline';
import type { LayerId } from '../state/mapState';
import { groundOf, type Step, type War } from '../wars/wars';
import { type Catalogue, dataUrl, type VectorSet } from './catalogue';

/** What the map shows: a year as it stood at its end, or a step of a war as it stood after a border change. */
export interface Moment {
  /** For a year, its end (regions/timeline.ts). */
  date: number;
  change?: number;
  /** The polities that matter. The others are paler. */
  focus?: ReadonlySet<number>;
  step?: { war: War; step: Step };
}

export async function json<T>(url: string): Promise<T> {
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

/** The release's names, loaded when that layer is on. */
export function useNames(
  release: string,
  sets: readonly VectorSet[],
  timeline: Timeline | null,
  onError: (error: unknown) => void,
): Names | null {
  const path = timeline && sets.some((set) => set.layer === 'names') ? dataUrl(release, timeline.index.names) : null;
  const [loaded, setLoaded] = useState<{ path: string; names: Names } | null>(null);
  const there = loaded?.path === path;
  useEffect(() => {
    if (!path || there) return;
    let current = true;
    json<NameFile>(path).then((file) => current && setLoaded({ path, names: new Names(file) }), (error) => current && onError(error));
    return () => {
      current = false;
    };
  }, [path, there, onError]);
  return there ? loaded!.names : null;
}

/** The date that decides what states are called and which capitals they have: a step's own. */
export const nameDate = ({ date, step }: Moment) => step?.step.name_date ?? date;

/** The names for what the map shows of states and peoples. */
export function useNameScene(timeline: Timeline | null, names: Names | null, scene: RegionScene | null, moment: Moment | null): NameScene | null {
  return useMemo(() => {
    if (!timeline || !names || !scene || !moment) return null;
    const date = nameDate(moment);
    return {
      regions: scene.regions, polities: timeline.index.polities, date,
      owners: scene.states?.owners ?? null,
      focus: moment.focus ?? null,
      peoples: scene.peoples?.marks ?? null,
      labels: names.labelsAt(moment.date),
      capitals: names.capitalsAt(date),
      natural: scene.natural,
    };
  }, [timeline, names, scene, moment]);
}

/** Lakes over the landscape, close to the colour of its shallow sea. */
const NATURAL_LAKE = '#2f5f7d';

/**
 * What the map shows for a moment, or null for nothing. While one loads, the one
 * before it stays, as the terrain layers do, and `loading` is true. `moment` is the one shown.
 */
export function useRegionScene(
  release: string,
  sets: readonly VectorSet[],
  timeline: Timeline | null,
  peoples: Peoples | null,
  moment: Moment | null,
  coasts: boolean,
  natural: boolean,
  onError: (error: unknown) => void,
): { scene: RegionScene | null; moment: Moment | null; loading: boolean } {
  const states = sets.find((set) => set.layer === 'states');
  const water = sets.find((set) => set.layer === 'inland_water');
  const peopled = sets.some((set) => set.layer === 'peoples');
  const mapped = sets.some((set) => moment !== null && (set.layer !== 'wars' || moment.step) && moment.date >= set.first_year);
  const [owners, setOwners] = useState<{ timeline: Timeline; moment: Moment; list: Int16Array | null } | null>(null);
  const wanted = timeline && mapped ? moment : null;
  useEffect(() => {
    if (!timeline || wanted === null) return;
    let current = true;
    timeline.owners(wanted.date, wanted.change).then((list) => current && setOwners({ timeline, moment: wanted, list }), (error) => current && onError(error));
    return () => {
      current = false;
    };
  }, [timeline, wanted, onError]);

  const colours = useMemo(() => timeline?.index.polities.map((p) => p.colour) ?? [], [timeline]);
  const muted = useMemo(() => timeline?.index.polities.map((p) => p.muted) ?? [], [timeline]);
  const shown = owners?.timeline === timeline ? owners : null;
  const treaties = shown && states ? shown.timeline.index.treaty_lines.filter((line) => shows(shown.moment.date, line.periods)) : [];
  // The same lines give the same list, so the map keeps what it has.
  const treatyKey = treaties.map((line) => line.name).join('|');
  const treatyLines = useMemo(() => treaties, [timeline, treatyKey]);
  const living = (peopled && shown && peoples?.at(shown.moment.date)) || null;
  const told = shown?.moment.step;
  const ground = useMemo(() => {
    if (!told) return null;
    const [lon, lat] = told.step.view;
    return { grounds: groundOf(told.war, told.step), anchor: { lat, lon } };
  }, [told]);
  const scene = useMemo(() => {
    if (!mapped || !timeline || !shown) return null;
    const ink = (set: VectorSet, label: string) => set.legend.find((entry) => entry.label === label)?.colour ?? '#000000';
    return {
      regions: regionsAt(dataUrl(release, timeline.index.regions)),
      states: states && shown.list
        ? { owners: shown.list, colours, muted, focus: shown.moment.focus ?? null, borders: ink(states, 'Border') }
        : null,
      water: water
        ? {
            entries: timeline.index.water.map((periods) => shows(shown.moment.date, periods)),
            river: ink(water, 'River'),
            lake: natural ? NATURAL_LAKE : ink(water, 'Lake'),
            marsh: ink(water, 'Marsh or delta'),
          }
        : null,
      treatyLines,
      peoples: living,
      coasts,
      natural,
      ground,
    };
  }, [release, mapped, timeline, shown, states, water, colours, muted, treatyLines, living, coasts, natural, ground]);
  return { scene, moment: shown?.moment ?? null, loading: mapped && (!timeline || shown?.moment !== moment || (peopled && !peoples)) };
}

/** The peoples the source shows around a place at each date, the smallest first. */
export function peoplesHere(peoples: Peoples, { lat, lon }: { lat: number; lon: number }, dates: readonly number[]) {
  return dates.map((date) => ({ year: yearOf(date), here: peoplesAround(peoples.at(date).marks, lat, lon) }));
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

export async function holdingAt(release: string, timeline: Timeline, lat: number, lon: number, date: number, change?: number): Promise<Holding> {
  const atom = await regionsAt(dataUrl(release, timeline.index.regions)).atomAt(lat, lon);
  const owners = atom < 0 ? null : await timeline.owners(date, change);
  if (!owners) return { year: yearOf(date), area: atom >= 0, polity: null, since: null };
  const polity = timeline.index.polities[owners[atom]!];
  return {
    year: yearOf(date),
    area: true,
    polity: polity ? { polity, name: polityName(polity, date) } : null,
    since: await timeline.lastChange(atom, date, change),
  };
}

/** The holders of a place in each moment the source covers. Null while they load or with nothing to look up. */
export function useHoldings(
  release: string,
  timeline: Timeline | null,
  point: { lat: number; lon: number } | null,
  moments: readonly Moment[],
): Holding[] | 'failed' | null {
  const [holdings, setHoldings] = useState<Holding[] | 'failed' | null>(null);
  const key = moments.map(({ date, change }) => `${date}:${change ?? ''}`).join(',');
  useEffect(() => {
    setHoldings(null);
    if (!timeline || !point || key === '') return;
    let current = true;
    Promise.all(key.split(',').map((moment) => {
      const [date, change] = moment.split(':') as [string, string];
      return holdingAt(release, timeline, point.lat, point.lon, Number(date), change === '' ? undefined : Number(change));
    })).then(
      (found) => current && setHoldings(found),
      () => current && setHoldings('failed'),
    );
    return () => {
      current = false;
    };
  }, [release, timeline, point, key]);
  return holdings;
}

/** The polities that hold land, by name. */
export function useHolders(timeline: Timeline | null, { date, change }: Moment): string[] {
  const [names, setNames] = useState<string[]>([]);
  useEffect(() => {
    let current = true;
    if (!timeline) setNames([]);
    else {
      timeline.owners(date, change).then(
        (owners) => {
          const held = [...new Set(owners ?? [])].flatMap((owner) => timeline.index.polities[owner] ?? []);
          if (current) setNames(held.map((polity) => polityName(polity, date)).sort((a, b) => a.localeCompare(b)));
        },
        () => current && setNames([]),
      );
    }
    return () => {
      current = false;
    };
  }, [timeline, date, change]);
  return names;
}
