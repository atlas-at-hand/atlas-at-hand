import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import { formatSpan, formatWritten } from '../chronology';
import type { RegionIndex } from '../regions/timeline';
import { lifeYears } from '../views/words';
import { groundOf, legendOf, type LegendWords, type War, type WarEntry, warsIn } from './wars';

// The made-up world of the pipeline's tests (pipeline/tests/made_up_world.py).
const read = <T>(path: string) => JSON.parse(readFileSync(new URL(`../../../shared/gl-case/made-up-world/${path}`, import.meta.url), 'utf8')) as T;
const { polities } = read<RegionIndex>('index.json');
const war = read<War>('wars/island-war.json');
const [march, , outcome] = war.steps;

const words: LegendWords = {
  area: (style, side) => `${style} ${side}`.trim(),
  moves: (side) => `${side} moves`,
  success: (side) => `${side} success`,
  change: (from, to) => `${from} to ${to}`,
  journey: (way) => `by ${way}`,
};

it('lists the wars of a year, with those that go on', () => {
  const names = (year: number) => warsIn(read<WarEntry[]>('wars.json'), year).map(({ name }) => name);
  expect([-480, -479, 1647, 1648, 1649].map(names)).toEqual([[], ['Old feud'], ['Old feud'], ['Island War', 'Old feud'], ['Old feud']]);
});

it('draws a step with the ink and the pattern of its sides', () => {
  const [occupied, gained, front] = groundOf(war, march!);
  expect(occupied).toMatchObject({ atoms: [1], pattern: { fill: { colour: '#ad322c', angle: 45 }, edge: { colour: '#ad322c' } } });
  expect(gained).toMatchObject({ atoms: [], pattern: { fill: { gap: 0 } } });
  expect(gained!.rings).toHaveLength(1);
  expect(front).toMatchObject({ rings: [], pattern: { edge: { colour: '#24579a', width: 3 } } });
  // The land that changed hands, in the winner's ink.
  expect(groundOf(war, outcome!)).toMatchObject([{ atoms: [2], pattern: { fill: { colour: '#24579a' }, edge: { width: 2 } } }]);
});

it('explains what is on the map, in the words of the war where it has them', () => {
  const text = (step: typeof march, owners: number[]) => legendOf(war, step!, polities, Int16Array.from(owners), words).map((line) => line.text);
  // Blue goes by its name of 1648, and a polity without land is left out.
  expect(text(march, [0, 1, -1])).toEqual(
    ['Red', 'Old Blue', 'occupied The Reds', 'A free zone', 'front The Blues', 'Red moves', 'The Blues moves', 'The Reds success'],
  );
  expect(text(outcome, [1, 1, 1])).toEqual(['Old Blue', 'The Reds to Old Blue']);
});

it('formats the years of a war, and the dates of its source', () => {
  const span = { today: 'today', circa: (date: string) => `c. ${date}` };
  expect([[1674, 1679], [1648, 1648], [-498, -448], [-2, 14], [1948, null]].map(([a, b]) => formatSpan(a!, b!, span)))
    .toEqual(['1674–1679 CE', '1648 CE', '499–449 BCE', '3 BCE–14 CE', '1948 CE–today']);
  expect(formatSpan(-2333, -2278, { ...span, approximate: [true, false] })).toBe('c. 2334–2279 BCE');
  expect(['1945-09-02', '1679-09', '-480', '-0480-08', 'c. -2334', '1679', 'Spring 1676', '1674–1675'].map((date) => formatWritten(date, { locale: 'en', ...span })))
    .toEqual(['2 September 1945', 'September 1679', '480 BCE', 'August 480 BCE', 'c. 2334 BCE', '1679', 'Spring 1676', '1674–1675']);
});

it('says which years of a life are estimates', () => {
  expect(lifeYears({ born: -229, died: -195, circa: 's' })).toBe('c. 230–196 BCE');
  expect(lifeYears({ born: 1441, died: 1493, circa: 'se' })).toBe('c. 1441–c. 1493 CE');
  // As in releases that do not say.
  expect(lifeYears({ born: 1769, died: 1821 })).toBe('1769–1821 CE');
});
