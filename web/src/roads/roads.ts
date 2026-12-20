// The roads of a release, from the files that pipeline/src/atlas/derivations/roman_roads.py describes.

export interface RoadIndex {
  first_year: number;
  last_year: number;
  /** The roads of every box for the map from afar. */
  far: string;
  /** The parts of a degree that lines are written in. */
  parts: { far: number; near: number };
  /** West, south, east and north of the roads in it, and the file with them close up. */
  boxes: { box: Box; path: string }[];
}
export type Box = [west: number, south: number, east: number, north: number];

/** Its look, the first and the last year it shows, and its packed line. */
export type FarRoad = readonly [look: number, first: number, last: number, line: readonly number[]];
export type NearRoad = readonly [
  ...FarRoad, name: string, road: string | null, start: number | null, end: number | null, works: string | null,
  replaced: 0 | 1,
];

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

/** The pieces of some roads for the GPU, with angles in radians. */
export function pieces(roads: readonly FarRoad[], parts: number): Float32Array {
  const count = roads.reduce((sum, [, , , line]) => sum + line.length / 2 - 1, 0);
  const out = new Float32Array(count * PIECE);
  let at = 0;
  for (const [look, first, last, line] of roads) {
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
  /** Whether a modern road took its place then, as far as the atlas can tell. */
  replaced: boolean;
  km: number;
}

/** The roads that show in a year within some kilometres of a place, the nearest first. */
export function roadsAround(roads: readonly NearRoad[], parts: number, { lat, lon }: { lat: number; lon: number }, year: number, km: number): Road[] {
  const across = Math.cos(lat * RAD);
  const found: Road[] = [];
  for (const [look, first, last, line, name, road, start, end, works, replaced] of roads) {
    if (year < first || year > last) continue;
    const points = unpack(line, parts).map(([x, y]): Point => [(x - lon) * across * KM, (y - lat) * KM]);
    let nearest = Infinity;
    for (let i = 1; i < points.length; i++) {
      const [[a, b], [c, d]] = [points[i - 1]!, points[i]!];
      const [dx, dy] = [c - a, d - b];
      const part = Math.min(1, Math.max(0, -(a * dx + b * dy) / (dx * dx + dy * dy || 1)));
      nearest = Math.min(nearest, Math.hypot(a + part * dx, b + part * dy));
    }
    if (nearest <= km) found.push({ name, main: isMain(look), certainty: certaintyOf(look), road, start, end, works, first, last, replaced: replaced === 1, km: nearest });
  }
  return found.sort((a, b) => a.km - b.km);
}
