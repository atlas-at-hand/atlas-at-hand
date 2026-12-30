// Battles, events and voyages, as atlas/derivations/happenings.py writes them: who took part, where each was at every
// minute, and the moments that tell the story. Minutes count from midnight at the start of the first day.

import type { Ink } from '../wars/looks';
import { isThere } from './field/field';

export type HappeningKind = 'battle' | 'siege' | 'sea-battle' | 'event' | 'voyage';
export const KINDS: readonly HappeningKind[] = ['event', 'battle', 'siege', 'sea-battle', 'voyage'];

/** What the lists and the search tell of a happening. */
export interface HappeningEntry {
  id: string;
  name: string;
  kind: HappeningKind;
  summary: string;
  /** Astronomical years. */
  years: [first: number, last: number];
  at: [lon: number, lat: number];
  moments: number;
  /** Whether somebody has compared it with its sources. */
  checked: boolean;
  /** The city of the atlas it took place in. */
  city?: string;
  /** The step of a war that it tells in full, counted from 0. */
  war?: string;
  step?: number;
  commanders?: string[];
}

type LonLat = [lon: number, lat: number];

/** What the map shows: a box in kilometres from straight above, or a camera that leans. */
export type HappeningView = { at: LonLat } & ({ size: [width: number, height: number] } | { height: number; tilt: number; heading: number });

export type UnitState = 'formed' | 'moving' | 'engaged' | 'routed' | 'disabled' | 'destroyed' | 'captured' | 'gone';

/** How a time is known, in a story whose times are `reported`: without `told` it is an estimate. */
export interface Timed {
  /** The time in the words of whoever gave it. */
  told?: string;
  /** Why the map shows it at another time. */
  moved?: string;
}

export interface UnitPoint extends Timed {
  m: number;
  at: LonLat;
  /** The corners of the way on to the next point, where it is not a straight line. */
  way?: LonLat[];
  /** A source tells of this way. In a story with `streets` or `hypothetical` ways any other is a guess. */
  sure?: true;
  /** Degrees from north. Without it a unit faces the way it goes. */
  facing?: number;
  /** Metres across its front, and from front to back. */
  width?: number;
  depth?: number;
  /** Formed if not given. */
  state?: UnitState;
  strength?: number;
  /** Inside a house, for as long as it stays there. */
  indoors?: true;
  note?: string;
  /** The side it goes over to. */
  side?: string;
}

export interface Unit {
  id: string;
  side: string;
  name: string;
  short?: string;
  /** False for a unit that gets no name on the map. */
  named?: false;
  type: string;
  looks: 'land' | 'crowd' | 'ship' | 'air' | 'rail' | 'fire' | 'floats' | 'wave' | 'flood' | 'smoke';
  size: [width: number, depth: number];
  echelon?: string;
  strength?: number;
  /** Of a crowd: how many figures it has, if not the usual number. */
  figures?: number;
  track: UnitPoint[];
  /** What became of it after the story. */
  later?: string;
}

export interface PersonPoint extends Timed {
  m: number;
  at?: LonLat;
  /** As with a unit. */
  way?: LonLat[];
  sure?: true;
  /** The unit the person moves with. */
  with?: string;
  indoors?: true;
  note?: string;
}

export interface PersonEvent extends Timed {
  m: number;
  kind: 'wounded' | 'killed' | 'captured' | 'command' | 'arrives' | 'leaves' | 'action';
  /** Somebody may leave without a word. */
  text?: string;
  at?: LonLat;
}

export interface Person {
  id: string;
  side: string;
  name: string;
  role?: string;
  commander?: string;
  track: PersonPoint[];
  events: PersonEvent[];
  /** What became of them after the story. */
  later?: string;
}

export interface Moment {
  m: number;
  title: string;
  view: HappeningView;
  /** The year in which the 3D city stands, if not the story's own. */
  cityYear?: number;
  body: string[];
  facts?: [label: string, value: string][];
  /** What no source tells, or where they disagree. */
  doubt?: string;
}

/** Something that is there from one minute to another, or all the while. `basis` says how that is known. */
interface Span {
  from?: number;
  until?: number;
  basis: string;
}

/** A wall or a trench that people built. */
export interface Work extends Span {
  id: string;
  side: string;
  name: string;
  kind: 'wall' | 'trench';
  /** Its corners, or the names of lines in the battle's own ground (field/field.ts). */
  at?: LonLat[];
  ground?: string[];
  /** Whether its place was measured. Any other is an estimate. */
  measured?: true;
}

/** Snow on the ground around a place, with a soft edge. */
export interface Snow extends Span {
  at: LonLat;
  /** Kilometres. */
  radius: number;
}

export interface Happening extends HappeningEntryWithoutCount {
  /** The Julian day number of the first day. */
  day: number;
  from: number;
  until: number;
  /** Whether the hours count. A voyage tells days. */
  clock: boolean;
  /** Nobody knows its days, only about which year it was. */
  days?: false;
  /** No source tells the ways between its places, other than those marked `sure`. */
  hypothetical?: true;
  /** Its people keep to the streets of a city. */
  streets?: true;
  /** Its times are those that people reported, or else marked as estimates. */
  reported?: true;
  /** Its groups stand for many people over a country and years, and lines from place to place would say nothing. */
  ways?: false;
  /** Snow lies on its 3D city, and ice on the water. */
  frozen?: true;
  view: HappeningView;
  sides: { id: string; name: string; ink: Ink }[];
  units: Unit[];
  people: Person[];
  places: { name: string; at: LonLat; text?: string }[];
  /** Releases before January 2027 have neither of these. */
  lines?: Work[];
  snow?: Snow[];
  moments: Moment[];
  notes: string[];
  sources: { title: string; url?: string }[];
}
type HappeningEntryWithoutCount = Omit<HappeningEntry, 'moments'>;

const RAD = Math.PI / 180;
const METRES = 111_195;
const wrap = (degrees: number) => ((((degrees + 180) % 360) + 360) % 360) - 180;

/** Whether a way that no source tells of is drawn dashed. */
export const guesses = ({ streets, hypothetical }: Pick<Happening, 'streets' | 'hypothetical'>) => streets === true || hypothetical === true;

/** Metres east and north from one place to another, for the short ways between two points of a track. */
export function away([lon, lat]: LonLat, [east, north]: LonLat): [x: number, y: number] {
  return [wrap(east - lon) * Math.cos(((lat + north) / 2) * RAD) * METRES, (north - lat) * METRES];
}

export const bearing = (from: LonLat, to: LonLat): number => {
  const [x, y] = away(from, to);
  return (Math.atan2(x, y) / RAD + 360) % 360;
};

const between = ([lon, lat]: LonLat, [east, north]: LonLat, part: number): LonLat => [wrap(lon + wrap(east - lon) * part), lat + (north - lat) * part];

/** The place at a part of a way from its beginning, and the direction in which the way goes there. */
function along(from: LonLat, way: readonly LonLat[] | undefined, to: LonLat, part: number): { at: LonLat; facing: number | null } {
  if (!way?.length) return { at: between(from, to, part), facing: null };
  const corners = [from, ...way, to];
  const lengths = corners.slice(1).map((corner, i) => Math.hypot(...away(corners[i]!, corner)));
  let left = lengths.reduce((sum, length) => sum + length, 0) * part;
  let i = 0;
  while (i < lengths.length - 1 && left >= lengths[i]!) left -= lengths[i++]!;
  return { at: between(corners[i]!, corners[i + 1]!, lengths[i] ? Math.min(1, left / lengths[i]!) : 0), facing: bearing(corners[i]!, corners[i + 1]!) };
}

/** The minutes at which a track turns: at its points, and at the corners of the ways between them. */
export function turnsOf(track: readonly { m: number; at?: LonLat; way?: LonLat[] }[]): number[] {
  return track.flatMap(({ m, at, way }, i) => {
    const next = track[i + 1];
    if (!at || !way?.length || !next?.at) return [m];
    const corners = [at, ...way, next.at];
    const lengths = corners.slice(1).map((corner, k) => Math.hypot(...away(corners[k]!, corner)));
    const whole = lengths.reduce((sum, length) => sum + length, 0) || 1;
    let gone = 0;
    return [m, ...lengths.slice(0, -1).map((length) => m + ((next.m - m) * (gone += length)) / whole)];
  });
}

/** Whether a track leads out of a town and its surroundings. */
export const goesFar = (track: readonly { at: LonLat }[]): boolean => track.some(({ at }) => Math.hypot(...away(track[0]!.at, at)) > 50_000);

/** A place on a way with its minute, and whether somebody told of the way on from it. */
export interface WayPoint {
  m: number;
  at: LonLat;
  sure?: true;
  /** It leaves the map here, and nobody knows of a way to the next point. */
  gone?: true;
}

/** The way of a track, round its corners, as points close enough to each other to bend with the globe. */
export function wayOf(track: readonly (WayPoint & { way?: LonLat[]; state?: UnitState })[]): WayPoint[] {
  const minutes = turnsOf(track);
  const turns = track.flatMap(({ at, way, sure, state }, i) => [at, ...(track[i + 1] ? (way ?? []) : [])].map((spot) => ({ at: spot, ...(sure && { sure }), ...(state === 'gone' && { gone: true as const }) }))).map((turn, i) => ({ m: minutes[i]!, ...turn }));
  return turns.flatMap((point, i) => {
    const next = turns[i + 1];
    if (!next || point.gone) return [point];
    const steps = Math.max(1, Math.ceil(Math.hypot(wrap(next.at[0] - point.at[0]), next.at[1] - point.at[1]) / 2));
    return Array.from({ length: steps }, (_, k) => ({ ...point, m: point.m + ((next.m - point.m) * k) / steps, at: between(point.at, next.at, k / steps) }));
  });
}
const same = (a: LonLat, b: LonLat) => a[0] === b[0] && a[1] === b[1];

/** The last point of a track at or before a minute, or -1 before the first. */
export function pointAt(track: readonly { m: number }[], minute: number): number {
  let [low, high] = [0, track.length];
  while (low < high) {
    const middle = (low + high) >> 1;
    if (track[middle]!.m <= minute) low = middle + 1;
    else high = middle;
  }
  return low - 1;
}

export interface Standing {
  at: LonLat;
  facing: number;
  width: number;
  depth: number;
  state: UnitState;
  moving: boolean;
  indoors: boolean;
  side: string;
  /** What the track last said of it. */
  note?: string;
}

/** The way a unit faces at a point of its track: as given, or the way it goes, or the way it came. */
function facingAt(track: readonly UnitPoint[], i: number): number {
  const point = track[i]!;
  if (point.facing !== undefined) return point.facing;
  const next = track.slice(i + 1).find(({ at }) => !same(at, point.at));
  if (next) return bearing(point.at, next.at);
  for (const last of track.slice(0, i).reverse()) {
    if (!same(last.at, point.at)) return bearing(last.at, point.at);
    // It has stood here since, turned as it was told.
    if (last.facing !== undefined) return last.facing;
  }
  return 0;
}

/** Where a unit stands at a minute, or null before it comes and once it is gone. */
export function unitAt({ track, size, side }: Pick<Unit, 'track' | 'size' | 'side'>, minute: number): Standing | null {
  const i = pointAt(track, minute);
  if (i < 0) return null;
  const [point, next] = [track[i]!, track[i + 1]];
  const state = point.state ?? 'formed';
  if (state === 'gone') return null;
  const part = next ? (minute - point.m) / (next.m - point.m) : 0;
  const mix = (a: number | undefined, b: number | undefined, or: number) => (a ?? or) + ((b ?? a ?? or) - (a ?? or)) * part;
  // Under way a unit faces where it goes, also where its track turns only at the next point.
  const going = next !== undefined && !same(point.at, next.at);
  const [from, to] = [facingAt(track, i), next ? facingAt(track, i + 1) : 0];
  const on = next && along(point.at, point.way, next.at, part);
  const last = <Key extends 'note' | 'side'>(key: Key) => {
    for (let k = i; k >= 0; k--) if (track[k]![key] !== undefined) return track[k]![key];
    return undefined;
  };
  return {
    at: on ? on.at : point.at,
    facing: on && on.facing !== null && point.facing === undefined ? on.facing : next ? (from + wrap(to - from) * (going && point.facing === undefined ? smooth(0.8, 1, part) : part) + 360) % 360 : from,
    width: mix(point.width, next?.width, size[0]),
    depth: mix(point.depth, next?.depth, size[1]),
    state,
    moving: going,
    indoors: point.indoors === true && !going,
    side: last('side') ?? side,
    note: last('note'),
  };
}

function smooth(from: number, to: number, value: number): number {
  const part = Math.min(1, Math.max(0, (value - from) / (to - from)));
  return part * part * (3 - 2 * part);
}

export interface PersonStanding {
  at: LonLat;
  /** The unit the person is with. */
  with: string | null;
  moving: boolean;
  indoors: boolean;
  /** What has happened to the person so far, such as a wound. */
  fate: PersonEvent | null;
  note?: string;
}

/** For how long the dead stay on the map, in minutes: a week. */
const REMAINS = 7 * 1440;

/**
 * Where a person is at a minute. With a unit the person goes where it goes, and between two places along the way of the track.
 * Whoever is killed stays where they fell, or on board their ship.
 */
export function personAt(person: Person, minute: number, units: ReadonlyMap<string, Unit>): PersonStanding | null {
  const i = pointAt(person.track, minute);
  if (i < 0) return null;
  const [point, next] = [person.track[i]!, person.track[i + 1]];
  // Whoever has left comes back with the next point of the track.
  if (person.events.some(({ m, kind }) => kind === 'leaves' && m <= minute && m >= point.m)) return null;
  const place = (of: PersonPoint, when: number): LonLat | null => of.at ?? unitAt(units.get(of.with!)!, when)?.at ?? null;
  const killed = person.events.find(({ m, kind }) => m <= minute && kind === 'killed');
  if (killed && minute > killed.m + REMAINS) return null;
  const fell = killed && point.with !== undefined && point.m <= killed.m && units.get(point.with)!.looks !== 'ship';
  const here = place(point, fell ? killed.m : minute);
  const fates = person.events.filter(({ m, kind }) => m <= minute && ['wounded', 'killed', 'captured'].includes(kind));
  const fate = fates.at(-1) ?? null;
  if (!here) return null;
  const rest = { fate, note: point.note };
  if (!next || (point.with !== undefined && point.with === next.with)) return { at: here, with: fell ? null : (point.with ?? null), moving: false, indoors: point.indoors === true, ...rest };
  const there = place(next, minute) ?? place(next, next.m) ?? here;
  // From or to a unit people go late, at a walk, and stay with it until then.
  const [x, y] = away(here, there);
  const walk = point.with !== undefined || next.with !== undefined ? Math.min(next.m - point.m, Math.max(2, Math.hypot(x, y) / WALK)) : next.m - point.m;
  const part = Math.min(1, Math.max(0, (minute - (next.m - walk)) / walk));
  return { at: along(here, point.way, there, part).at, with: part === 0 ? (point.with ?? null) : null, moving: part > 0 && !same(here, there), indoors: point.indoors === true && (part === 0 || same(here, there)), ...rest };
}
/** Metres a minute. */
const WALK = 80;

/** The stretches of time in which something can be seen to happen: somebody goes from one place to another, or a fight is on. */
export function busy({ units, people }: Pick<Happening, 'units' | 'people'>): [from: number, until: number][] {
  const found = [
    ...units.flatMap(({ track }) => track.flatMap((point, i): [number, number][] => {
      const next = track[i + 1];
      return next && point.state !== 'gone' && (!same(point.at, next.at) || point.state === 'engaged' || point.state === 'routed') ? [[point.m, next.m]] : [];
    })),
    ...people.flatMap(({ track, events }) => track.flatMap((point, i): [number, number][] => {
      const next = track[i + 1];
      if (!next?.at || !point.at || same(point.at, next.at)) return [];
      return [[point.m, events.find(({ m, kind }) => kind === 'leaves' && m >= point.m && m < next.m)?.m ?? next.m]];
    })),
  ].sort(([a], [b]) => a - b);
  const joined: [number, number][] = [];
  for (const [from, until] of found) {
    const last = joined.at(-1);
    if (last && from <= last[1]) last[1] = Math.max(last[1], until);
    else if (until > from) joined.push([from, until]);
  }
  return joined;
}

/** Whether a person is on the map at some time between two minutes. */
export function around(person: Person, units: ReadonlyMap<string, Unit>, from: number, until: number): boolean {
  const turns = [...person.track, ...(person.track.flatMap((point) => (point.with === undefined ? [] : units.get(point.with)!.track)))].map(({ m }) => m);
  return [from, ...turns.filter((m) => m > from && m < until)].some((minute) => personAt(person, minute, units) !== null);
}

/** Whether something is there at any time between two minutes. */
export const during = ({ from = -Infinity, until = Infinity }: Pick<Span, 'from' | 'until'>, start: number, end: number): boolean => from < end && until > start;

/** The snow that lies at a minute, or null. */
export const snowAt = ({ snow = [] }: Pick<Happening, 'snow'>, minute: number): Snow | null => snow.find((one) => isThere(one, minute)) ?? null;

/** Whether it is a fire, a line of floats, a wave of the sea, a flood or smoke: nobody goes there, so it leaves no trail. */
export const lies = ({ looks }: Pick<Unit, 'looks'>) => looks === 'fire' || looks === 'floats' || looks === 'wave' || looks === 'flood' || looks === 'smoke';

/** The shortest way in metres that counts as a route, rather than a few steps. */
const ROUTE = 20;

/** The routes that somebody takes along the streets between two minutes, and whether a source names their streets. */
function routesOf({ track, events = [] }: Pick<Unit, 'track'> & { events?: PersonEvent[] } | Person, from: number, until: number): boolean[] {
  return track.flatMap((point, i) => {
    const next = track[i + 1];
    if (!point.at || !next?.at || next.m <= from || point.m >= until || Math.hypot(...away(point.at, next.at)) < ROUTE) return [];
    return events.some(({ m, kind }) => kind === 'leaves' && m >= point.m && m < next.m) ? [] : [point.sure === true];
  });
}

/** Whether the route that somebody is on at a minute is known. Null if they are on none. */
export const routeAt = (who: Unit | Person, minute: number): boolean | null => routesOf(who, minute, minute + 0.01)[0] ?? null;

/** Who takes a route between two minutes that is only a guess, and who one that a source names. Some do both. */
export function routes({ units, people }: Pick<Happening, 'units' | 'people'>, from: number, until: number): { guessed: string[]; told: string[] } {
  const all = [...units.filter((unit) => !lies(unit)), ...people].map((who) => ({ name: who.name, sure: routesOf(who, from, until) }));
  return { guessed: all.filter(({ sure }) => sure.includes(false)).map(({ name }) => name), told: all.filter(({ sure }) => sure.includes(true)).map(({ name }) => name) };
}

export interface Note extends Timed {
  m: number;
  who: string;
  text: string;
}

/** What the tracks say happened in the minutes up to one, in the order in which it happened. */
export function latestNotes({ units, people }: Pick<Happening, 'units' | 'people'>, minute: number, since: number): Note[] {
  const said = (who: string, { m, told, moved }: Timed & { m: number }, text: string | undefined): Note[] => (text !== undefined && m <= minute && m > since ? [{ m, who, text, told, moved }] : []);
  return [
    ...units.flatMap(({ name, track }) => track.flatMap((point) => said(name, point, point.note))),
    ...people.flatMap(({ name, track, events }) => [...track.flatMap((point) => said(name, point, point.note)), ...events.flatMap((event) => said(name, event, event.text))]),
  ].sort((a, b) => a.m - b.m);
}

/** What became of a person or a unit, once the story has told the last of them. */
export function laterOf({ track, later, ...rest }: Person | Unit, minute: number): string | null {
  const last = Math.max(track.at(-1)!.m, ...('events' in rest ? rest.events.map(({ m }) => m) : []));
  return later !== undefined && minute >= last ? later : null;
}
