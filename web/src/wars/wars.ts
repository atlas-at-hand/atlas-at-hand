// Wars told step by step, from a release's wars.json and wars/<id>.json
// (pipeline/src/atlas/derivations/world_at_war.py). The words are those of
// world-at-war/GLOSSARY.md.

import { polityName, type Polity } from '../regions/timeline';
import { AREA_LOOKS, areaPattern, type AreaStyle, changePattern, type Ink, type MarkerKind, type Pattern } from './looks';

type Point = [lon: number, lat: number];

/** A war in the list of wars. Years are astronomical. */
export interface WarEntry {
  id: string;
  name: string;
  start: number;
  /** Null while it goes on. */
  end: number | null;
  /** How many steps tell it. A war without any has only a summary. */
  steps: number;
  /** Which of its years are approximate: the start, the end or both. */
  circa?: 's' | 'e' | 'se';
  /** The ISO codes of today's countries it concerned. */
  countries: string[];
  /** Ids of the commanders whose stories it belongs to. */
  commanders?: string[];
}

export interface Side {
  id: string;
  name: string;
  ink: Ink;
  /** Numbers of its polities in the release's index. */
  polities: number[];
  /** What the legend says of its arrows and of its markers. */
  moves: string | null;
  success: string | null;
}

export interface Marker {
  kind: MarkerKind;
  /** The side whose success it was, or 'none'. */
  side: string;
  name: string;
  date: string;
  text: string;
  ll: Point;
  /** Where its name goes: right, left, top or bottom. */
  lp: 'r' | 'l' | 't' | 'b';
}

export interface Arrow {
  side: string;
  /** When it is drawn, in order from 1. Arrows of one phase move together. */
  phase?: number;
  line: Point[];
  label?: string;
  /** Where the label goes. */
  lab?: Point;
}

/** Ground a step marks: modern regions, shapes of its own, or front lines. */
export interface StepArea {
  style: AreaStyle;
  side?: string;
  label?: string;
  /** Numbers of areas in regions.json. */
  atoms: number[];
  rings?: Point[][];
  lines?: Point[][];
}

/** Land that passed from one holder to another in a war. -1 is none. */
export interface LandChange {
  side: string;
  atoms: number[];
  from: number;
  to: number;
  /** The side it was taken from, where the map shows no holder. */
  lost?: string;
}

export type StepLink = { text: string } & ({ url: string } | { war: string; step: number });

export interface Step {
  title: string;
  /** As the source writes it. */
  date: string;
  /** The step's own date, which decides names, and the date of the borders it shows (regions/timeline.ts). */
  name_date: number;
  border_date: number;
  /** The last border change it shows. Changes within one year have numbers of their own. */
  change: number;
  body: string[];
  facts: [label: string, value: string][];
  link: StepLink | null;
  /** Its middle, width and height: degrees and kilometres. */
  view: [lon: number, lat: number, width: number, height: number];
  markers: Marker[];
  arrows: Arrow[];
  areas: StepArea[];
  /** Other words for the legend in this step, by side. */
  side_names: Record<string, string>;
  move_names: Record<string, string>;
  /** A page of its own about a battle. */
  battle?: { name: string; url: string };
  /** On the last step: the land that changed hands, whose old holders go by their names in `before`. */
  outcome?: { before: number; changes: LandChange[] };
  /** On a commander's trip: the way they went. */
  journey?: Leg[];
}

/** A part of a journey gone one way. */
export interface Leg {
  by: 'land' | 'sea' | 'river' | 'air';
  line: Point[];
}

/** What a leg went over or through, which says how it is drawn. */
export const WAYS = ['land', 'water', 'air'] as const;
export type Way = (typeof WAYS)[number];

export const wayOf = ({ by }: Leg): Way => (by === 'land' || by === 'air' ? by : 'water');

/** A commander's own file. Their trips are steps without sides. */
export interface Commander {
  id: string;
  name: string;
  summary: string;
  notes: string[];
  sources: War['sources'];
  trips: Step[];
}

export interface War extends Omit<WarEntry, 'steps'> {
  summary: string;
  sides: Side[];
  notes: string[];
  sources: { title: string; url?: string }[];
  steps: Step[];
}

/** The wars fought in a year, in the order of the list. */
export function warsIn(wars: readonly WarEntry[], year: number): WarEntry[] {
  return wars.filter(({ start, end }) => start <= year && (end === null || year <= end));
}

export const sideOf = (war: War, id: string | undefined): Side | undefined => war.sides.find((side) => side.id === id);
export const inkOf = (war: War, id: string | undefined): Ink => sideOf(war, id)?.ink ?? 'none';

/** Ground to draw over the map, with how it looks. */
export interface Ground {
  atoms: number[];
  rings: Point[][];
  lines: Point[][];
  pattern: Pattern;
}

/** Everything a step marks on the ground, the first at the bottom. */
export function groundOf(war: War, step: Step): Ground[] {
  return [
    ...step.areas.map(({ atoms, rings = [], lines = [], ...area }) => ({ atoms, rings, lines, pattern: patternOf(war, area) })),
    ...(step.outcome?.changes ?? []).map(({ atoms, side }, i) => ({ atoms, rings: [], lines: [], pattern: changePattern(inkOf(war, side), i) })),
  ];
}

function patternOf(war: War, { style, side }: Pick<StepArea, 'style' | 'side'>): Pattern {
  return areaPattern(style, inkOf(war, side), war.sides.findIndex((s) => s.id === side));
}

/** A line of the legend. */
export type LegendLine = { text: string } & (
  | { kind: 'fill'; colour: string }
  | { kind: 'ground'; pattern: Pattern; line: boolean }
  | { kind: 'arrow' | 'marker'; ink: Ink }
  | { kind: 'journey'; way: Way }
);

/** Words the legend falls back on where the war gives none. */
export interface LegendWords {
  area: (style: AreaStyle, side: string) => string;
  moves: (side: string | null) => string;
  success: (side: string | null) => string;
  change: (from: string, to: string) => string;
  journey: (way: Way) => string;
}

/** More changes of land than this would hide the rest of the legend. */
const MOST_CHANGES = 8;

/** What the colours and signs of a step mean. `owners` says which of the sides' polities are on the map. */
export function legendOf(war: War, step: Step, polities: readonly Polity[], owners: Int16Array | null, words: LegendWords): LegendLine[] {
  const lines: LegendLine[] = [];
  const name = (polity: number, date = step.name_date) => (polities[polity] ? polityName(polities[polity]!, date) : undefined);
  const held = new Set(owners);
  for (const polity of new Set(war.sides.flatMap((side) => side.polities))) {
    if (held.has(polity)) lines.push({ kind: 'fill', colour: polities[polity]!.colour, text: name(polity)! });
  }
  for (const area of step.areas) {
    lines.push({
      kind: 'ground', pattern: patternOf(war, area), line: AREA_LOOKS[area.style].line === true,
      text: area.label ?? words.area(area.style, sideOf(war, area.side)?.name ?? ''),
    });
  }
  (step.outcome?.changes ?? []).slice(0, MOST_CHANGES).forEach((change, i) => {
    const to = name(change.to) ?? '';
    // The old holder by its name before the war, unless the new one goes by it now:
    // then the side that lost the land.
    const loser = war.sides.find((side) => side.polities.includes(change.from) && !side.polities.includes(change.to));
    const from = change.lost
      ? sideOf(war, change.lost)?.name
      : [name(change.from, step.outcome!.before), name(change.from), loser?.name].find((n) => n && n !== to);
    lines.push({ kind: 'ground', pattern: changePattern(inkOf(war, change.side), i), line: false, text: words.change(from ?? to, to) });
  });
  for (const id of new Set(step.arrows.map((arrow) => arrow.side))) {
    const side = sideOf(war, id);
    lines.push({ kind: 'arrow', ink: side?.ink ?? 'none', text: step.move_names[id] ?? side?.moves ?? words.moves(side?.name ?? null) });
  }
  // A treaty and a toll are nobody's success.
  for (const id of new Set(step.markers.filter(({ kind }) => kind !== 'treaty' && kind !== 'toll').map((marker) => marker.side))) {
    const side = sideOf(war, id);
    lines.push({ kind: 'marker', ink: side?.ink ?? 'none', text: step.side_names[id] ?? side?.success ?? words.success(side?.name ?? null) });
  }
  for (const way of WAYS) {
    if (step.journey?.some((leg) => wayOf(leg) === way)) lines.push({ kind: 'journey', way, text: words.journey(way) });
  }
  const seen = new Set<string>();
  return lines.filter((line) => {
    const key = JSON.stringify(line);
    return !seen.has(key) && seen.add(key);
  });
}
