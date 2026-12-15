// The stories of countries and commanders: steps from many wars in the order of
// their dates, with a commander's trips between them. The rules are those of
// World at War's site/lenses.js, and worldAtWar.test.ts compares the two.

import type { Commander, Step, War, WarEntry } from './wars';

/** A step in a release's steps.json. The file has one list for each war of wars.json, in its order. */
export type StepLine = [
  title: string,
  /** As the source writes it. */
  written: string,
  date: number,
  /** Null where the step is about all the countries of its war. */
  countries: string[] | null,
  commanders: string[] | null,
];

/** A place in a story: a step of a war, or a trip, by their numbers in the files. */
export type Stop = { date: number } & ({ war: number; step: number } | { trip: number });

function stopsOf(wars: readonly WarEntry[], lines: readonly StepLine[][], takes: (war: WarEntry, line: StepLine) => boolean, trips: readonly Step[] = []): Stop[] {
  const stops: Stop[] = [
    ...wars.flatMap((entry, war) => (lines[war] ?? []).flatMap((line, step) => (takes(entry, line) ? [{ date: line[2], war, step }] : []))),
    ...trips.map(({ name_date }, trip) => ({ date: name_date, trip })),
  ];
  // Sorting keeps the order of equal dates: that of the wars, then the trips.
  return stops.sort((a, b) => a.date - b.date);
}

export const countryStops = (wars: readonly WarEntry[], lines: readonly StepLine[][], code: string): Stop[] =>
  stopsOf(wars, lines, (war, [, , , countries]) => war.countries.includes(code) && (countries === null || countries.includes(code)));

export const commanderStops = (wars: readonly WarEntry[], lines: readonly StepLine[][], id: string, trips: readonly Step[]): Stop[] =>
  stopsOf(wars, lines, (_, [, , , , commanders]) => commanders?.includes(id) ?? false, trips);

/** A line of the page of a country or a commander: a war with the number of its steps in the story, or a trip. */
export type Chapter = { /** The first stop in the story, if any. */ at: number | null } & ({ war: WarEntry; steps: number } | { trip: Step });

/** The wars that belong to a story and its trips, each from its first stop. Wars told only in short have none, and stand by their start. */
export function chaptersOf(wars: readonly WarEntry[], belongs: (war: WarEntry) => boolean, stops: readonly Stop[], trips: readonly Step[] = []): Chapter[] {
  const first = new Map<number, { at: number; steps: number }>();
  const chapters: (Chapter & { date: number })[] = [];
  stops.forEach((stop, at) => {
    if ('trip' in stop) return void chapters.push({ at, trip: trips[stop.trip]!, date: stop.date });
    const known = first.get(stop.war);
    if (known) known.steps++;
    else first.set(stop.war, { at, steps: 1 });
  });
  wars.forEach((war, i) => {
    const { at, steps } = first.get(i) ?? { at: null, steps: 0 };
    if (belongs(war)) chapters.push({ at, war, steps, date: at === null ? war.start : stops[at]!.date });
  });
  return chapters.sort((a, b) => a.date - b.date);
}

/** A commander's trips in the form of a war, so that both are shown the same way. */
export const tripsOf = ({ id, name, summary, notes, sources, trips }: Commander): War => ({
  id, name, summary, notes, sources, steps: trips, sides: [], countries: [], start: 0, end: 0,
});
