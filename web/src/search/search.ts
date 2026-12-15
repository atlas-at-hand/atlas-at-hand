// Finding countries, commanders, wars and steps of wars by name.

import type { CommanderEntry } from '../regions/timeline';
import type { Story } from '../state/mapState';
import type { StepLine } from '../wars/stories';
import type { WarEntry } from '../wars/wars';

/** Names readers may look for that differ from the ones shown. */
const OTHER_NAMES: Record<string, string> = {
  bo: 'Bolivia', ci: 'Ivory Coast', cv: 'Cape Verde', cz: 'Czech Republic', gb: 'UK Great Britain England Scotland Wales', cd: 'DR Congo Zaire',
  ir: 'Persia', kr: 'Korea', kp: 'Korea', lk: 'Ceylon', mk: 'Macedonia', mm: 'Burma', nl: 'Holland', ps: 'Palestine', sz: 'Swaziland',
  tl: 'East Timor', tr: 'Turkey', us: 'USA America', va: 'Holy See',
};

/** Small letters without accents, with one space before each word. */
export const fold = (text: string) =>
  ` ${text.normalize('NFD').replace(/\p{M}|['’]/gu, '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim()}`;

export interface Entry {
  group: 'commanders' | 'countries' | 'wars' | 'steps';
  name: string;
  story: Story;
  /** The war of the entry, or of the step. */
  war?: WarEntry;
  /** A step's date, as the source writes it. */
  written?: string;
  commander?: CommanderEntry;
  /** What the search reads. */
  folded: string;
}

export interface Index {
  countries: Record<string, unknown>;
  commanders: readonly CommanderEntry[];
  wars: readonly WarEntry[];
  steps: readonly StepLine[][];
}

/** Everything that can be found, in the order it is listed. */
export function entriesOf({ countries, commanders, wars, steps }: Index, countryName: (code: string) => string): Entry[] {
  return [
    ...commanders.map((commander): Entry => ({
      group: 'commanders', name: commander.name, commander, folded: fold(commander.name), story: { kind: 'commander', id: commander.id, step: null },
    })),
    ...Object.keys(countries).map((code): Entry => {
      const name = countryName(code);
      return { group: 'countries', name, folded: fold(`${name} ${OTHER_NAMES[code] ?? ''}`), story: { kind: 'country', id: code, step: null } };
    }).sort((a, b) => a.name.localeCompare(b.name)),
    ...wars.map((war): Entry => ({ group: 'wars', name: war.name, war, folded: fold(war.name), story: { kind: 'war', id: war.id, step: 0 } })),
    ...wars.flatMap((war, i) => (steps[i] ?? []).map(([name, written], step): Entry => (
      { group: 'steps', name, war, written, folded: fold(name), story: { kind: 'war', id: war.id, step } }
    ))),
  ];
}

/** The most of one group that are listed. */
const MOST = 20;

export interface Found {
  group: Entry['group'];
  entries: Entry[];
  /** How many more there are. */
  more: number;
}

/**
 * The entries with a word that starts with each word of the query, by group. Those whose
 * name starts with the query come first. An empty query lists all commanders and countries.
 */
export function find(entries: readonly Entry[], query: string): Found[] {
  const wanted = fold(query);
  const words = wanted.trim().split(' ').map((word) => ` ${word}`);
  const groups = new Map<Entry['group'], [first: Entry[], rest: Entry[]]>();
  for (const entry of entries) {
    if (wanted === ' ' ? entry.group === 'wars' || entry.group === 'steps' : !words.every((word) => entry.folded.includes(word))) continue;
    if (!groups.has(entry.group)) groups.set(entry.group, [[], []]);
    groups.get(entry.group)![entry.folded.startsWith(wanted) ? 0 : 1].push(entry);
  }
  return [...groups].map(([group, [first, rest]]) => {
    const all = [...first, ...rest];
    const shown = wanted === ' ' ? all : all.slice(0, MOST);
    return { group, entries: shown, more: all.length - shown.length };
  });
}
