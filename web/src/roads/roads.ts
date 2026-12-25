// The roads of a release, from the files that pipeline/src/atlas/derivations/roman_roads.py describes,
// and the trade routes of trade_routes.py beside it, whose files are alike.

export interface RoadIndex {
  first_year: number;
  last_year: number;
  /** The roads of every box for the map from afar. */
  far: string;
  /** The parts of a degree that lines are written in. */
  parts: { far: number; near: number };
  /** West, south, east and north of the roads in it, and the file with them close up. */
  boxes: { box: Box; path: string }[];
  /** So many roads that only the largest show from afar. */
  dense?: true;
  /** The file that tells of the trade routes, where these are any. */
  routes?: string;
}
export type Box = readonly [west: number, south: number, east: number, north: number];

/** The last year of a road that is still there. */
export const STILL = 9999;

/** In releases up to 2026-12-25.5, a road that was replaced ended then, and has this in place of the year. Links can still open them. */
const ENDED = 1;

/** Its look, the first and the last year it shows, and its packed line. */
type Drawn = readonly [look: number, first: number, last: number, line: readonly number[]];
/** With the number of its trade route, if it belongs to one. */
export type FarRoad = readonly [...Drawn, route?: unknown, ...unknown[]];
export type NearRoad = readonly [
  ...Drawn, name: string, road: string | null, start: number | null, end: number | null, works: string | null,
  replaced: number,
];

/** A road of today: how its year is known stands where older ones have their name, and then what kind of road it is. */
export type ModernRoad = readonly [...Drawn, dated: 0 | 1 | 2 | 3, kind: 1 | 2 | 3];
/** A way that no source has, where the atlas thinks that people went before the road of today (old_ways.py). */
export type OldWay = readonly [...Drawn, 'way'];
/** In the order of the pipeline's ESTIMATED, REPLACED, KNOWN and LINK: a guess, the time when it took the line of an old road, a source, or a line over a gap. */
const DATED = ['guessed', 'replaced', 'known', 'link'] as const;
/** In the order of HIGHWAY, PRIMARY and SECONDARY in pipeline/src/atlas/derivations/modern_roads.py, which begin at 1. */
const MODERN = ['highway', 'primary', 'secondary'] as const;

/** An arm of a river, with its name (atlas.derivations.shores). */
export type WaterLine = readonly [...Drawn, name: string];
/** A stretch of a trade route, by the route's number in the file of routes. */
export type NearLeg = readonly [...Drawn, route: number, name: string | null, way: LegWay];
export type LegWay = 'road' | 'track' | 'railway' | 'river' | 'canal' | 'sea';

/** A trade route as routes.json tells of it. */
export interface Route {
  id: string;
  name: string;
  goods: string[];
  note: string;
  sources: string[];
  /** The first and the last year of any part of it. */
  years: [first: number, last: number];
  /** When some part of it was in use, in order. */
  periods: [first: number, last: number][];
  /** East may run past 180 degrees. */
  box: Box;
}

export const inUse = ({ periods }: Pick<Route, 'periods'>, year: number): boolean => periods.some(([first, last]) => first <= year && year <= last);

/** A year that shows a route: the middle of its longest time in use, up to the map's last year. */
export function yearOfUse({ periods }: Pick<Route, 'periods'>, lastYear: number): number {
  const spans = periods.map(([first, last]) => [first, Math.min(last, lastYear)] as const);
  const [first, last] = spans.reduce((longest, span) => (span[1] - span[0] > longest[1] - longest[0] ? span : longest));
  return Math.round((first + last) / 2);
}

/** In the order of the pipeline's CERTAINTIES. */
export const CERTAINTIES = ['certain', 'conjectured', 'hypothetical'] as const;
export type Certainty = (typeof CERTAINTIES)[number];

export const certaintyOf = (look: number): Certainty => CERTAINTIES[look >> 1]!;
export const isMain = (look: number): boolean => (look & 1) === 0;

type Point = [lon: number, lat: number];

export function unpack(line: readonly number[], parts: number): Point[] {
  const out: Point[] = [];
  let [x, y] = [0, 0];
  for (let i = 0; i < line.length; i += 2) {
    x += line[i]!;
    y += line[i + 1]!;
    out.push([x / parts, y / parts]);
  }
  return out;
}

/** Numbers per piece of a road on the GPU: both ends, how far along the road they lie, its look and its years. */
export const PIECE = 9;
const RAD = Math.PI / 180;
/** The look of a stretch on the GPU holds the number of its trade route too, counted from 1, in steps of this many. */
export const LOOKS = 8;

/** The pieces of some roads for the GPU, with angles in radians. */
export function pieces(roads: readonly FarRoad[], parts: number): Float32Array {
  const count = roads.reduce((sum, [, , , line]) => sum + line.length / 2 - 1, 0);
  const out = new Float32Array(count * PIECE);
  let at = 0;
  for (const [bare, first, last, line, route] of roads) {
    const look = bare + (typeof route === 'number' ? LOOKS * (route + 1) : 0);
    const points = unpack(line, parts);
    let distance = 0;
    for (let i = 1; i < points.length; i++) {
      const [[a, b], [c, d]] = [points[i - 1]!, points[i]!];
      const next = distance + Math.hypot((c - a) * Math.cos(((b + d) / 2) * RAD), d - b) * RAD;
      out.set([a * RAD, b * RAD, c * RAD, d * RAD, distance, next, look, first, last], at);
      at += PIECE;
      distance = next;
    }
  }
  return out;
}

const KM = 111.19;

/** Whether a place lies in a box, or within some kilometres of it. */
export function touches([west, south, east, north]: Box, { lat, lon }: { lat: number; lon: number }, km: number): boolean {
  const up = km / KM;
  const side = up / Math.max(0.05, Math.cos(lat * RAD));
  return lon >= west - side && lon <= east + side && lat >= south - up && lat <= north + up;
}

/** A road as the inspector tells of it. */
export interface Road {
  /** The two places it runs between. */
  name: string;
  main: boolean;
  certainty: Certainty;
  /** The road's own name, or the ancient list of stops that gives it. */
  road: string | null;
  /** The source's own dates. */
  start: number | null;
  end: number | null;
  works: string | null;
  /** The first and the last year it shows. */
  first: number;
  last: number;
  /** The year in which a modern road took its line, as far as the atlas can tell. Null where none did. */
  replaced: number | null;
  /** Whether no source has it, and the atlas only thinks that people went this way. */
  guessed: boolean;
  /** What kind of road of today it is, and how the year is known in which it was built. Null for older roads. */
  modern: { kind: (typeof MODERN)[number]; dated: (typeof DATED)[number] } | null;
  km: number;
}

/** How many kilometres a line passes from a place. */
export function away(line: readonly number[], parts: number, { lat, lon }: { lat: number; lon: number }): number {
  const across = Math.cos(lat * RAD);
  let nearest = Infinity;
  // A line over the Pacific runs on past 180 degrees.
  for (const turn of [-360, 0, 360]) {
    const points = unpack(line, parts).map(([x, y]): Point => [(x + turn - lon) * across * KM, (y - lat) * KM]);
    for (let i = 1; i < points.length; i++) {
      const [[a, b], [c, d]] = [points[i - 1]!, points[i]!];
      const [dx, dy] = [c - a, d - b];
      const part = Math.min(1, Math.max(0, -(a * dx + b * dy) / (dx * dx + dy * dy || 1)));
      nearest = Math.min(nearest, Math.hypot(a + part * dx, b + part * dy));
    }
  }
  return nearest;
}

/** The roads that show in a year within some kilometres of a place, the nearest first. */
export function roadsAround(roads: readonly (NearRoad | ModernRoad | OldWay)[], parts: number, place: { lat: number; lon: number }, year: number, km: number): Road[] {
  const found: Road[] = [];
  for (const row of roads) {
    const [look, first, last, line] = row;
    if (year < first || year > last) continue;
    const nearest = away(line, parts, place);
    if (nearest > km) continue;
    const shared = { main: isMain(look), certainty: certaintyOf(look), first, last, km: nearest };
    const unnamed = { name: '', road: null, start: null, end: null, works: null, replaced: null };
    if (row.length === 5) {
      found.push({ ...shared, ...unnamed, guessed: true, modern: null });
      continue;
    }
    if (row.length === 6) {
      found.push({ ...shared, ...unnamed, guessed: false, modern: { kind: MODERN[row[5] - 1]!, dated: DATED[row[4]] } });
      continue;
    }
    const [, , , , name, road, start, end, works, replaced] = row;
    found.push({ ...shared, name, road, start, end, works, replaced: (replaced === ENDED ? last : replaced) || null, guessed: false, modern: null });
  }
  return found.sort((a, b) => a.km - b.km);
}

/** A stretch of a trade route as the inspector tells of it. */
export interface Leg {
  /** The number of its route in the file of routes. */
  route: number;
  name: string | null;
  way: LegWay;
  certainty: Certainty;
  first: number;
  last: number;
  km: number;
}

/** The stretches of trade routes that show in a year within some kilometres of a place. */
export function legsAround(legs: readonly NearLeg[], parts: number, place: { lat: number; lon: number }, year: number, km: number): Leg[] {
  return legs.flatMap(([look, first, last, line, route, name, way]) => {
    if (year < first || year > last) return [];
    const nearest = away(line, parts, place);
    return nearest <= km ? [{ route, name, way, certainty: certaintyOf(look), first, last, km: nearest }] : [];
  });
}
