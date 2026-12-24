import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import { CITIES } from '../city/cities';
import type { NameFile } from '../names/names';
import type { RegionIndex } from '../regions/timeline';
import type { StepLine } from '../wars/stories';
import type { WarEntry } from '../wars/wars';
import { placesOf } from './places';
import { entriesOf, find, fold, type FoundState, type StateTime, yearFor } from './search';

// The made-up world of the pipeline's tests (pipeline/tests/made_up_world.py).
const read = <T>(path: string) => JSON.parse(readFileSync(new URL(`../../../shared/gl-case/made-up-world/${path}`, import.meta.url), 'utf8')) as T;
const index = read<RegionIndex>('index.json');
const [wars, steps] = [read<WarEntry[]>('wars.json'), read<StepLine[][]>('steps.json')];
const places = placesOf(read<NameFile>('names.json'));

it('knows the capitals of all times and the names on the map, each once', () => {
  expect(places.map(({ name, kind, period, polities }) => [name, kind, period, polities])).toEqual([
    ['Azure', 'capital', [null, null], [1]],
    // Two states shared it, in different roles.
    ['Crimson', 'capital', [null, null], [0, 1]],
    ['High Pass', 'pass', [1000, 1800], []],
    ['Middle Sea', 'sea', [null, null], []],
    ['Midway', 'region', [1648, 1649], []],
    ['Rustburg', 'capital', [null, null], [0]],
  ]);
});

it('takes capitals of one name for one place only where they lie close', () => {
  const capital = (at: [number, number], polity: number) => ({ name: 'York', at, polity });
  const file: NameFile = {
    labels: [],
    capitals: [capital([-1.08, 53.96], 0), capital([-1.1, 53.9], 1), capital([-79.38, 43.65], 2)],
    changes: [{ date: 800, added: [0], removed: [] }, { date: 900, added: [], removed: [0] }, { date: 1000, added: [1, 2], removed: [] }, { date: 1100, added: [0], removed: [1] }],
  };
  expect(placesOf(file).map(({ at, polities }) => [at, polities])).toEqual([[[-79.38, 43.65], [2]], [[-1.08, 53.96], [0, 1]]]);
});

const entries = entriesOf({ ...index, states: read<StateTime[]>('states.json'), places, wars, steps, cities: [], happenings: [] }, (code) => ({ se: 'Sweden', no: 'Norway', va: 'Côte d’Azur' })[code]!);
const names = (query: string) => find(entries, query).flatMap((group) => group.entries.map(({ name }) => name));

it('finds names by the start of their words, in any order and without accents', () => {
  expect(fold('Côte d’Azur, 2nd')).toBe(' cote dazur 2nd');
  expect(names('cote')).toEqual(['Côte d’Azur']);
  expect(names('war isl')).toEqual(['Island War']);
  expect(names('rust')).toEqual(['General Rust', 'Rustburg']);
  expect(names('land')).toEqual([]);
  expect(fold('Đại La, Łódź, Nukuʻalofa, Aydın')).toBe(' dai la lodz nukualofa aydin');
  // What starts with the query comes before what has it further in.
  expect(names('blue')).toEqual(['Blue', 'Old Blue', 'Blue sails', 'The island is Blue']);
});

it('lists commanders and countries before anything is typed', () => {
  expect(find(entries, '').map(({ group }) => group)).toEqual(['commanders', 'countries']);
  expect(names(' ')).toEqual(['General Rust', 'Côte d’Azur', 'Norway', 'Sweden']);
});

it('finds a state by each of its names, at the date on the map if it was there', () => {
  const [found] = find(entries, 'old blue')[0]!.entries;
  expect(found).toMatchObject({ group: 'states', name: 'Old Blue', to: { spans: [[14, 1699]], largest: 1648 } });
  const state = found!.to as FoundState;
  expect([-3000, 13, 14, 1500, 1699, 1700].map((year) => yearFor(state, year))).toEqual([1648, 1648, 14, 1500, 1699, 1648]);
});

it('finds a place by its name, and marks where it is', () => {
  expect(find(entries, 'rustb')).toMatchObject([{ group: 'places', entries: [{ name: 'Rustburg', to: { at: [0, 12] } }] }]);
});

it('keeps other names of landmarks only in files named after a city', () => {
  const ids: string[] = CITIES.map(({ id }) => id);
  expect(Object.keys(import.meta.glob('./landmarks/*.ts')).map((path) => path.replace(/^.*\/|\.ts$/g, '')).filter((id) => !ids.includes(id))).toEqual([]);
});
