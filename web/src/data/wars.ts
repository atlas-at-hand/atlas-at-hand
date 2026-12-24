// The release's wars and the stories through them: the lists, loaded when something
// needs them, and the files of single wars and commanders, loaded when a reader opens them.

import { useMemo } from 'react';
import type { Story } from '../state/mapState';
import { endOf, type RegionIndex } from '../regions/timeline';
import { type Chapter, chaptersOf, commanderStops, countryStops, type StepLine, type Stop, tripsOf } from '../wars/stories';
import type { Commander, Step, War, WarEntry } from '../wars/wars';
import { dataUrl } from './catalogue';
import { loadFile, useFile } from './files';
import type { Moment } from './vectors';

const warPath = (index: RegionIndex, id: string) => index.wars.replace(/\.json$/, `/${id}.json`);
const commanderPath = (index: RegionIndex, id: string) => index.wars.replace(/wars\.json$/, `commanders/${id}.json`);

/** A stop of a story as its list of steps names it: under its war, or under the commander for a trip. */
export interface StopName {
  group: string;
  title: string;
  /** As the source writes it. */
  date: string;
}

/** A story of a country or a commander, with what its page shows. */
export interface Lens {
  stops: Stop[];
  names: StopName[];
  chapters: Chapter[];
  commander: Commander | null;
}

type WarStory = Story & { kind: Exclude<Story['kind'], 'happening'> };
/** Whether a story runs through the steps of wars. */
export const isOfWars = (story: Story): story is WarStory => story.kind !== 'happening';

function lensOf({ kind, id }: Pick<WarStory, 'kind' | 'id'>, wars: WarEntry[], lines: StepLine[][], commander: Commander | null): Lens {
  const trips = commander?.trips ?? [];
  const stops = kind === 'country' ? countryStops(wars, lines, id) : commanderStops(wars, lines, id, trips);
  const belongs = (war: WarEntry) => (kind === 'country' ? war.countries : (war.commanders ?? [])).includes(id);
  const names = stops.map((stop): StopName => {
    if ('trip' in stop) return { group: commander!.name, title: trips[stop.trip]!.title, date: trips[stop.trip]!.date };
    const [title, date] = lines[stop.war]![stop.step]!;
    return { group: wars[stop.war]!.name, title, date };
  });
  return { stops, names, chapters: chaptersOf(wars, belongs, stops, trips), commander };
}

/** The stop a story is at. A link may name one that is not there. */
const stopAt = ({ stops }: Lens, step: number) => stops[Math.min(step, stops.length - 1)];

/** Load what a story needs to show its step. Null for a page, and for a war told only in short. */
export async function loadStep(release: string, index: RegionIndex, story: WarStory): Promise<Step | null> {
  const load = <T>(path: string) => loadFile<T>(dataUrl(release, path));
  if (story.kind === 'war') return (await load<War>(warPath(index, story.id))).steps[story.step ?? 0] ?? null;
  const [wars, lines, commander] = await Promise.all([
    load<WarEntry[]>(index.wars),
    load<StepLine[][]>(index.steps),
    story.kind === 'commander' ? load<Commander>(commanderPath(index, story.id)) : null,
  ]);
  if (story.step === null) return null;
  const stop = stopAt(lensOf(story, wars, lines, commander), story.step);
  if (!stop) return null;
  if ('trip' in stop) return commander!.trips[stop.trip]!;
  return (await load<War>(warPath(index, wars[stop.war]!.id))).steps[stop.step] ?? null;
}

/** What the page tells of a story. */
export interface Told {
  /** Null for a war's own story, and while it loads. */
  lens: Lens | null;
  /** The war of the step, or a commander's trips. Null while it loads, and on a page. */
  war: War | null;
  step: Step | null;
  /** The step's number in its war. */
  inWar: number;
  /** The step's number in the story, and how many there are. */
  at: number;
  total: number;
}

export function useStory(release: string, index: RegionIndex | null, story: WarStory | null, onError: (error: unknown) => void): Told {
  const file = (path: string | null) => (index && path !== null ? dataUrl(release, path) : null);
  const many = story !== null && story.kind !== 'war';
  const wars = useFile<WarEntry[]>(file(many && index ? index.wars : null), onError);
  const lines = useFile<StepLine[][]>(file(many && index ? index.steps : null), onError);
  const commander = useFile<Commander>(file(index && story?.kind === 'commander' ? commanderPath(index, story.id) : null), onError);
  const [kind, id] = [story?.kind, story?.id];
  const lens = useMemo(
    () => (many && wars && lines && (kind === 'country' || commander) ? lensOf({ kind: kind!, id: id! }, wars, lines, commander) : null),
    [many, kind, id, wars, lines, commander],
  );
  const stop = lens && story!.step !== null ? stopAt(lens, story!.step) : undefined;
  const warId = story?.kind === 'war' ? story.id : stop && 'war' in stop ? wars![stop.war]!.id : null;
  const loaded = useFile<War>(file(index && warId !== null ? warPath(index, warId) : null), onError);
  const trips = useMemo(() => commander && tripsOf(commander), [commander]);
  const war = stop && 'trip' in stop ? trips : loaded;
  const total = story?.kind === 'war' ? (war?.steps.length ?? 0) : (lens?.stops.length ?? 0);
  const at = Math.min(story?.step ?? 0, Math.max(0, total - 1));
  const inWar = stop ? ('trip' in stop ? stop.trip : stop.step) : at;
  return { lens, war, step: war?.steps[inWar] ?? null, inWar, at, total };
}

/**
 * Whether a story shows the page of its country or commander rather than a step. A link may name a step of a country
 * that has none, when all its wars are told only in short, and then the page shows.
 */
export const showsPage = (story: Story, { lens, total }: Told) => story.step === null || (lens !== null && total === 0);

/** What the map shows for a date, or for a step: the borders it names, with the war's sides in focus. */
export function useMoment(year: number, war: War | null, step: Step | null): Moment {
  return useMemo(() => {
    if (!war || !step) return { date: endOf(year) };
    // A trip has no sides, and then no state is paler than another.
    const focus = war.sides.length > 0 ? new Set(war.sides.flatMap((side) => side.polities)) : undefined;
    return { date: step.border_date, change: step.change, step: { war, step }, focus };
  }, [
    // With a step, its own date decides.
    step ? null : year, war, step,
  ]);
}
