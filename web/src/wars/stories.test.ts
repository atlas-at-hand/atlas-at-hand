import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import type { RegionIndex } from '../regions/timeline';
import { entriesOf, find, fold } from '../search/search';
import { chaptersOf, commanderStops, countryStops, type StepLine } from './stories';
import type { Commander, WarEntry } from './wars';

// The made-up world of the pipeline's tests (pipeline/tests/made_up_world.py).
const read = <T>(path: string) => JSON.parse(readFileSync(new URL(`../../../shared/gl-case/made-up-world/${path}`, import.meta.url), 'utf8')) as T;
const index = read<RegionIndex>('index.json');
const [wars, steps] = [read<WarEntry[]>('wars.json'), read<StepLine[][]>('steps.json')];
const { trips } = read<Commander>('commanders/general-rust.json');

it("gathers a country's steps, with those that name no country", () => {
  expect(countryStops(wars, steps, 'no').map((stop) => 'step' in stop && stop.step)).toEqual([0, 1, 2]);
  // The second step is about Norway alone.
  expect(countryStops(wars, steps, 'se').map((stop) => 'step' in stop && stop.step)).toEqual([0, 2]);
  expect(countryStops(wars, steps, 'va')).toEqual([]);
});

it("puts a commander's trips between the steps they took part in", () => {
  const stops = commanderStops(wars, steps, 'general-rust', trips);
  expect(stops.map((stop) => ('trip' in stop ? 'trip' : stop.step))).toEqual([0, 'trip', 2]);
  const chapters = chaptersOf(wars, (war) => war.commanders?.includes('general-rust') ?? false, stops, trips);
  expect(chapters).toMatchObject([{ at: 0, steps: 2, war: { id: 'island-war' } }, { at: 1, trip: { title: 'The way home' } }]);
});

it('lists a war that is told only in short, without a stop', () => {
  const chapters = chaptersOf(wars, (war) => war.countries.includes('se'), countryStops(wars, steps, 'se'));
  expect(chapters.map((chapter) => [chapter.at, 'war' in chapter && chapter.war.id])).toEqual([[null, 'old-feud'], [0, 'island-war']]);
});

const entries = entriesOf({ ...index, wars, steps }, (code) => ({ se: 'Sweden', no: 'Norway', va: 'Côte d’Azur' })[code]!);
const names = (query: string) => find(entries, query).flatMap((group) => group.entries.map(({ name }) => name));

it('finds names by the start of their words, in any order and without accents', () => {
  expect(fold('Côte d’Azur, 2nd')).toBe(' cote dazur 2nd');
  expect(names('cote')).toEqual(['Côte d’Azur']);
  expect(names('war isl')).toEqual(['Island War']);
  expect(names('rust')).toEqual(['General Rust']);
  expect(names('land')).toEqual([]);
  // What starts with the query comes before what has it further in.
  expect(names('blue')).toEqual(['Blue sails', 'The island is Blue']);
});

it('lists commanders and countries before anything is typed', () => {
  expect(find(entries, '').map(({ group }) => group)).toEqual(['commanders', 'countries']);
  expect(names(' ')).toEqual(['General Rust', 'Côte d’Azur', 'Norway', 'Sweden']);
});
