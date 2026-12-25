// States, borders and inland water at a date: the release's vector sets, their
// border timeline, and what the map and the inspector show from them.

import { useCallback, useEffect, useMemo, useState } from 'react';
import type { RegionScene } from '../gl/regionLayer';
import type { NameScene } from '../names/nameLayer';
import { type NameFile, Names } from '../names/names';
import { darkInk, darkPeople, darkPolity, richPolity } from '../regions/mapColours';
import { type People, Peoples, peoplesAround } from '../regions/peoples';
import { regionsAt } from '../regions/regions';
import { type Change, type Polity, polityName, type RegionIndex, shows, Timeline, yearOf } from '../regions/timeline';
import type { LayerId } from '../state/mapState';
import { darkPattern } from '../wars/looks';
import { groundOf, type Step, type War } from '../wars/wars';
import { type Catalogue, dataUrl, type VectorSet } from './catalogue';
import { json, useFile } from './files';
import { covers } from './roads';
import { isShores } from './shores';

/** What the map shows: a year as it stood at its end, or a step of a war as it stood after a border change. */
export interface Moment {
  /** For a year, its end (regions/timeline.ts). */
  date: number;
  change?: number;
  /** The polities that matter. The others are paler. */
  focus?: ReadonlySet<number>;
  step?: { war: War; step: Step };
}

/** Layers whose sets have files of their own kind, read elsewhere. */
const APART: readonly string[] = ['cities', 'roads', 'routes', 'happenings'];

/** The peoples before written history, in a file of their own beside World at War's. */
export const EARLY_PEOPLES = 'early-peoples';

/** The vector sets of the layers that are on. They share one index, but for that of the early peoples. */
export function activeVectors(catalogue: Catalogue | null, layers: readonly LayerId[]): VectorSet[] {
  return (catalogue?.vectors ?? []).filter((set) => !APART.includes(set.layer) && !isShores(set) && layers.includes(set.layer));
}

/** The release's timeline, loaded when a date needs it. The sets of a release share one. */
export function useTimeline(
  release: string,
  sets: readonly VectorSet[],
  years: readonly (number | null)[],
  onError: (error: unknown) => void,
): Timeline | null {
  // The early peoples are drawn on the same areas, so they need it too.
  const needed = sets.some((set) => years.some((year) => year !== null && year >= set.first_year));
  const shared = needed && sets.find((set) => set.id !== EARLY_PEOPLES);
  const path = shared ? dataUrl(release, shared.index) : null;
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

/** The release's peoples, loaded when that layer is on and a date needs them. Without the early ones if only those fail. */
export function usePeoples(
  release: string,
  sets: readonly VectorSet[],
  timeline: Timeline | null,
  years: readonly (number | null)[],
  dark: boolean,
  onError: (error: unknown) => void,
): Peoples | null {
  const on = sets.filter((set) => set.layer === 'peoples');
  const early = on.find((set) => set.id === EARLY_PEOPLES);
  const file = useFile<People[]>(timeline && on.length > 0 ? dataUrl(release, timeline.index.peoples) : null, onError);
  // Once a date has asked for the early peoples they stay, so that moving on does not load them again.
  const path = early ? dataUrl(release, early.index) : null;
  const [asked, setAsked] = useState<string | null>(null);
  const [lost, setLost] = useState<string | null>(null);
  if (early && asked !== path && years.some((year) => year !== null && covers(early, year))) setAsked(path);
  const wanted = path !== null && asked === path;
  const before = useFile<People[]>(wanted ? path : null, useCallback((error: unknown) => {
    setLost(path);
    onError(error);
  }, [path, onError]));
  const waiting = wanted && !before && lost !== path;
  return useMemo(() => {
    if (!file || waiting) return null;
    const all = [...(before ?? []), ...file];
    return new Peoples(dark ? all.map(darkPeople) : all);
  }, [file, waiting, before, dark]);
}

/** The release's names, loaded when that layer is on. */
export function useNames(
  release: string,
  sets: readonly VectorSet[],
  timeline: Timeline | null,
  onError: (error: unknown) => void,
): Names | null {
  const wanted = timeline && sets.some((set) => set.layer === 'names');
  const file = useFile<NameFile>(wanted ? dataUrl(release, timeline.index.names) : null, onError);
  return useMemo(() => file && new Names(file), [file]);
}

/** The names for what the map shows of states and peoples. Those of regions and seas, whose shapes were others in the ice age,
 *  show from the year `from`. */
export function useNameScene(timeline: Timeline | null, names: Names | null, from: number, scene: RegionScene | null, moment: Moment | null): NameScene | null {
  return useMemo(() => {
    if (!timeline || !names || !scene || !moment) return null;
    const { date } = moment;
    return {
      regions: scene.regions, polities: timeline.index.polities, date,
      owners: scene.states?.owners ?? null,
      focus: moment.focus ?? null,
      peoples: scene.peoples?.marks ?? null,
      labels: date >= from ? names.labelsAt(date) : [],
      capitals: names.capitalsAt(date),
      onDark: scene.natural || scene.dark,
    };
  }, [timeline, names, from, scene, moment]);
}

/** The release's polities, in the colours of the theme. */
export function usePolities(timeline: Timeline | null, dark: boolean): Polity[] {
  return useMemo(() => {
    const polities = timeline?.index.polities ?? [];
    return dark ? polities.map(darkPolity) : polities;
  }, [timeline, dark]);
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
  dark: boolean,
  onError: (error: unknown) => void,
): { scene: RegionScene | null; moment: Moment | null; loading: boolean } {
  const states = sets.find((set) => set.layer === 'states');
  // Today's rivers and lakes are not those of the ice age.
  const water = sets.find((set) => set.layer === 'inland_water' && moment !== null && moment.date >= set.first_year);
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

  const themed = usePolities(timeline, dark);
  const polities = useMemo(() => (natural && !dark ? themed.map(richPolity) : themed), [themed, natural, dark]);
  const colours = useMemo(() => polities.map((p) => p.colour), [polities]);
  const muted = useMemo(() => polities.map((p) => p.muted), [polities]);
  const shown = owners?.timeline === timeline ? owners : null;
  const treaties = shown && states ? shown.timeline.index.treaty_lines.filter((line) => shows(shown.moment.date, line.periods)) : [];
  // The same lines give the same list, so the map keeps what it has.
  const treatyKey = treaties.map((line) => line.name).join('|');
  const treatyLines = useMemo(
    () => (dark ? treaties.map(({ lines, inks: [one, two] }) => ({ lines, inks: [darkInk(one), darkInk(two)] as [string, string] })) : treaties),
    [timeline, treatyKey, dark],
  );
  const living = (peopled && shown && peoples?.at(shown.moment.date)) || null;
  const told = shown?.moment.step;
  const ground = useMemo(() => {
    if (!told) return null;
    const [lon, lat] = told.step.view;
    const grounds = groundOf(told.war, told.step);
    return { grounds: dark ? grounds.map((g) => ({ ...g, pattern: darkPattern(g.pattern) })) : grounds, anchor: { lat, lon } };
  }, [told, dark]);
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
      dark,
      ground,
    };
  }, [release, mapped, timeline, shown, states, water, colours, muted, treatyLines, living, coasts, natural, dark, ground]);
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
