// The atlas's map of states and peoples against World at War's own code, in every year.
//
// It needs World at War's build and a release derived from it:
//   uv run atlas derive world-at-war        (in pipeline/)
//   ATLAS_RELEASE_DIR=../data/web/dev pnpm test worldAtWar

import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { type NameFile, Names } from '../names/names';
import { type People, Peoples } from './peoples';
import { type ChangeFile, endOf, inPeriod, polityName, type RegionIndex, shows, Timeline } from './timeline';
import type { RegionFile } from './topology';
import { OTHER_PLACE_NAMES, placesOf } from '../search/places';
import { AREA_LOOKS, INKS, MARKERS } from '../wars/looks';
import { commanderStops, countryStops, type StepLine, type Stop } from '../wars/stories';
import type { Commander, War, WarEntry } from '../wars/wars';

const SOURCE = resolve(import.meta.dirname, '../../../world-at-war');
const read = <T>(...path: string[]) => JSON.parse(readFileSync(resolve(...path), 'utf8')) as T;
/* eslint-disable @typescript-eslint/no-explicit-any -- World at War's modules have no types. */
const module = (name: string): Promise<any> => import(/* @vite-ignore */ `${SOURCE}/site/${name}`);

const [FIRST, LAST] = [-2999, 2026];
const YEARS = Array.from({ length: LAST - FIRST + 1 }, (_, i) => FIRST + i);

it('counts years before 1 as World at War does', async () => {
  const { yearNumber, yearAt } = await module('dates.js');
  const { era } = read<{ era: { astronomical: number; year: number; era: string }[] }>(SOURCE, '../shared/chronology-cases.json');
  for (const { astronomical, year, era: name } of era) {
    const written = name === 'BCE' ? -year : year;
    expect([yearNumber(written), yearAt(astronomical)]).toEqual([astronomical, written]);
  }
});

it('has a look for every ink, marker and area of World at War', async () => {
  const lists = await module('lists.js');
  expect(Object.keys(INKS)).toEqual(lists.INKS);
  expect(Object.keys(MARKERS)).toEqual(lists.MARKER_KINDS);
  expect(Object.keys(AREA_LOOKS).sort()).toEqual(Object.keys(lists.AREA_STYLES).sort());
});

const release = process.env.ATLAS_RELEASE_DIR;

describe.skipIf(!release)('every year from 3000 BCE to today', async () => {
  if (!release) return;
  const built = <T>(name: string) => read<T>(SOURCE, 'dist/data', name);
  const index = read<RegionIndex>(release, 'world-at-war/index.json');
  const regions = read<RegionFile>(release, index.regions);
  const peoples = new Peoples(read<People[]>(release, index.peoples));
  const names = new Names(read<NameFile>(release, index.names));
  const timeline = new Timeline(index, async (path) => read<ChangeFile>(release, path));

  const [{ mapAt, polityName: nameAt }, { BorderTimeline }, { capOf, vecRings }, { endOfKey, keyOfYear, yearAt }] =
    await Promise.all(['map-at-date.js', 'border-timeline.js', 'globe.js', 'dates.js'].map(module));
  const [B, labels, P] = [built<any>('borders.json'), built<any>('labels.json'), built<any>('peoples.json')];
  const borders = BorderTimeline.fromBuckets({
    polities: B.polities, atoms: regions.atoms.length, keys: B.keys, buckets: B.buckets.borders,
    load: async (bucket: string) => built(`borders/${bucket}.json`),
  });
  const data = {
    borders, polities: B.polities, capitalTimeline: labels.capitalTimeline, labels: labels.labels, lines: P.lines, water: labels.water, marshes: labels.marshes,
    peoples: P.peoples.map((p: any) => ({ ...p, ranges: p.ranges.map((r: any) => ({ ...r, cap: capOf(vecRings(r.rings)) })) })),
  };
  /** World at War's map at the end of a year. */
  const theirs = async (year: number) => {
    const key = endOfKey(keyOfYear(yearAt(year)));
    await borders.ready(key);
    return { key, map: mapAt(data, { key }) };
  };
  /** The years in which the two differ. */
  const differing = async (same: (year: number, key: string, map: any) => boolean | Promise<boolean>) => {
    const years: number[] = [];
    for (const year of YEARS) {
      const { key, map } = await theirs(year);
      if (!(await same(year, key, map))) years.push(year);
    }
    return years;
  };
  const equal = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

  it('gives every area the same owner, with the same name', { timeout: 120_000 }, async () => {
    expect(await differing(async (year, key, map) => {
      const owners = (await timeline.owners(year))!;
      return owners.length === map.owners.length && owners.every((owner, atom) => owner === map.owners[atom])
        && [...new Set(owners)].every((n) => n < 0 || polityName(index.polities[n]!, endOf(year)) === nameAt(B.polities[n], key));
    })).toEqual([]);
  });

  it('shows the same dated water, marshes and treaty lines', { timeout: 120_000 }, async () => {
    const dated = labels.water.length;
    // The atlas has its own land where content/shores/ draws it, and hides World at War's deltas there: they never show.
    const hidden = regions.marshes.filter(({ w }) => index.water[w]!.length === 0);
    expect([...new Set(hidden.map(({ kind }) => kind))]).toEqual(['delta']);
    const own = new Set(hidden.map(({ rings }) => JSON.stringify(rings)));
    expect(await differing((year, _key, map) =>
      equal(index.water.slice(0, dated).map((periods) => shows(endOf(year), periods)), map.water)
      && equal(regions.marshes.filter(({ w }) => shows(endOf(year), index.water[w]!)).map(({ kind, rings }) => [kind, rings]),
        map.marshes.filter((m: any) => !own.has(JSON.stringify(m.rings))).map((m: any) => [m.kind, m.rings]))
      && equal(index.treaty_lines.filter(({ periods }) => periods.some((p) => inPeriod(endOf(year), p))).map(({ name }) => name),
        map.lines.map((line: any) => line.name)))).toEqual([]);
  });

  const capitalNames = (date: number) => names.capitalsAt(date).map(({ name, at, polity }) => [name, at, polity]);
  const theirCapitals = (map: any) => map.seats.map((i: number) => labels.capitals[i]).map((c: any) => [c.name, c.ll, c.owner]);
  const labelNames = (date: number) => names.labelsAt(date).map(({ text, at }) => [text, at]);
  const theirLabels = (map: any) => labels.labels.filter((_: any, i: number) => map.labels[i]).map((l: any) => [l.t, l.ll]);

  it('names the same capitals, regions and seas', { timeout: 120_000 }, async () => {
    expect(await differing((year, _key, map) =>
      equal(capitalNames(endOf(year)), theirCapitals(map)) && equal(labelNames(endOf(year)), theirLabels(map)))).toEqual([]);
  });

  it('shows the same peoples and migrations', { timeout: 120_000 }, async () => {
    // Two peoples of almost the same size may come in either order.
    const names = (list: { name: string; shape: unknown }[]) => list.map(({ name, shape }) => name + JSON.stringify(shape)).sort();
    expect(await differing((year, _key, map) => {
      const { marks, moves } = peoples.at(endOf(year));
      return equal(names(marks.map(({ people, range }) => ({ name: people.name, shape: range.rings }))),
        names(map.peoples.map(({ p, r }: any) => ({ name: p.name, shape: r.rings }))))
        && equal(moves.map(({ people, path }) => [people.name, path]), map.moves.map(({ p, m }: any) => [p.name, m.path]));
    })).toEqual([]);
  });

  it('knows other names only of places that are there', () => {
    const there = new Set(placesOf(read<NameFile>(release, index.names)).map(({ name }) => name));
    expect(Object.keys(OTHER_PLACE_NAMES).filter((name) => !there.has(name))).toEqual([]);
  });

  it('tells the story of every country and commander in the same order', async () => {
    const { countrySteps, commanderSteps } = await module('lenses.js');
    const [wars, lines] = [read<WarEntry[]>(release, index.wars), read<StepLine[][]>(release, index.steps)];
    const details = Object.assign({}, ...B.buckets.catalogue.map((bucket: string) => built(`catalogue/${bucket}.json`)));
    const theirWars = built<any[]>('wars.json').map((war) => ({ ...war, ...details[war.id] }));
    const order = (stops: Stop[]) => stops.map((stop) => ('trip' in stop ? `trip ${stop.trip}` : `${wars[stop.war]!.id} ${stop.step}`));
    const theirOrder = (stops: any[]) => stops.map(({ w, s, trip }) => (trip === undefined ? `${w} ${s}` : `trip ${trip}`));
    expect(Object.keys(index.countries).length).toBeGreaterThan(200);
    for (const code of Object.keys(index.countries)) expect(order(countryStops(wars, lines, code)), code).toEqual(theirOrder(countrySteps(theirWars, code)));
    for (const { id } of index.commanders) {
      const { trips } = read<Commander>(release, `world-at-war/commanders/${id}.json`);
      const theirs = built<any>(`commanders/${id}.json`).trips.map(({ when }: any) => ({ w: when }));
      expect(order(commanderStops(wars, lines, id, trips)), id).toEqual(theirOrder(commanderSteps(theirWars, id, theirs)));
    }
  });

  it('shows every step of every war with the same borders, water, peoples and names', { timeout: 300_000 }, async () => {
    const differing = { owners: [] as string[], names: [] as string[], water: [] as string[], peoples: [] as string[], capitals: [] as string[] };
    let steps = 0;
    for (const { id } of read<WarEntry[]>(release, index.wars)) {
      const ours = read<War>(release, `world-at-war/wars/${id}.json`);
      const original = built<any>(`wars/${id}.json`);
      expect(ours.steps.length).toBe(original.steps.length);
      for (const [i, step] of ours.steps.entries()) {
        steps++;
        const { borders: key, when } = original.steps[i];
        await borders.ready(key);
        const map = mapAt(data, { key });
        const where = `${id} ${i + 1} ${key}`;
        const owners = (await timeline.owners(step.border_date, step.change))!;
        if (!owners.every((owner, atom) => owner === map.owners[atom])) differing.owners.push(where);
        if (!ours.sides.flatMap((side) => side.polities).every((n) => polityName(index.polities[n]!, step.name_date) === nameAt(B.polities[n], when))) differing.names.push(where);
        if (!equal(index.water.slice(0, labels.water.length).map((periods) => shows(step.border_date, periods)), map.water)) differing.water.push(where);
        if (!equal(capitalNames(step.border_date), theirCapitals(map)) || !equal(labelNames(step.border_date), theirLabels(map))) differing.capitals.push(where);
        const { marks, moves } = peoples.at(step.border_date);
        const names = (list: string[]) => list.sort().join();
        if (names(marks.map((m) => m.people.name)) !== names(map.peoples.map(({ p }: any) => p.name))
          || names(moves.map((m) => m.people.name)) !== names(map.moves.map(({ p }: any) => p.name))) differing.peoples.push(where);
      }
    }
    expect(steps).toBeGreaterThan(6000);
    expect(differing).toEqual({ owners: [], names: [], water: [], peoples: [], capitals: [] });
  });
});
