// Everything of a city but its houses, as triangles: landmarks, walls, bridges, aqueducts and streets.

import { addLandmark, addLine } from './landmarks';
import type { CityIndex, Way } from './model';
import { SOLID_STRIDE, Solids } from './solids';
import { MOST_CORNERS } from './tiles';

/** One landmark, or one wall, bridge or aqueduct: where it stands and when, for leaving it out, lighting it and finding it. */
export interface Run {
  from: number;
  to: number;
  /** Its middle and how far it reaches from there, in metres. */
  x: number;
  y: number;
  z: number;
  reach: number;
  landmark: string | null;
  /** A wall, a bank, a bridge or an aqueduct along a line, which `linesBelow` can hide from high up. */
  along?: boolean;
}

/**
 * The corners whose years begin in one age and end in another, kept together so that the page holds on the GPU only
 * the groups of the year it shows. Some of a group's corners stand in each of its years `from` until before `to`.
 */
export interface SolidGroup {
  key: number;
  from: number;
  to: number;
  bytes: number;
}

/** A run's corners in a group, and the years in which some of them stand. */
export interface Piece {
  run: number;
  first: number;
  count: number;
  from: number;
  to: number;
}

export interface MadeGroup extends SolidGroup {
  solids: ArrayBuffer;
  pieces: Piece[];
}

export interface CityShapes {
  index: CityIndex;
  runs: Run[];
  groups: SolidGroup[];
  /** The groups of the year asked for with the index. */
  made: MadeGroup[];
  ways: { corners: ArrayBuffer; triangles: Uint16Array<ArrayBuffer>; parts: WayPart[] };
}

/** Streets whose corners 16-bit indices reach: their first corner, and their first triangle corner and how many. */
export interface WayPart {
  first: number;
  start: number;
  count: number;
}

export const standsIn = (year: number, { from, to }: { from: number; to: number }): boolean => year >= from && year < to;

export const WAY_STRIDE = 24;

/** Streets as strips with a left and a right edge, cut so that they can follow the ground. A part ends before it has more than `most` corners. */
export function strips(ways: readonly Way[], step = 30, most = MOST_CORNERS): CityShapes['ways'] {
  const SURFACES = ['stone', 'earth', 'asphalt', 'rail'];
  const rows: number[][] = [];
  const triangles: number[] = [];
  const parts: WayPart[] = [];
  const close = () => {
    const last = parts.at(-1);
    if (last) last.count = triangles.length - last.start;
  };
  for (const { from, to, width, surface, points } of ways) {
    const fine: [number, number][] = [];
    points.forEach((p, i) => {
      const next = points[i + 1];
      const pieces = next ? Math.max(1, Math.ceil(Math.hypot(next[0] - p[0], next[1] - p[1]) / step)) : 1;
      for (let j = 0; j < pieces; j++) fine.push(next ? [p[0] + ((next[0] - p[0]) * j) / pieces, p[1] + ((next[1] - p[1]) * j) / pieces] : p);
    });
    if (fine.length * 2 > most) throw new Error('a street has too many corners');
    if (!parts.length || rows.length - parts.at(-1)!.first + fine.length * 2 > most) {
      close();
      parts.push({ first: rows.length, start: triangles.length, count: 0 });
    }
    const first = parts.at(-1)!.first;
    let along = 0;
    fine.forEach((p, i) => {
      const [a, b] = [fine[i - 1] ?? p, fine[i + 1] ?? p];
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const [nx, ny] = [((b[1] - a[1]) / length) * (width / 2), (-(b[0] - a[0]) / length) * (width / 2)];
      if (i > 0) {
        along += Math.hypot(p[0] - a[0], p[1] - a[1]);
        const n = rows.length - first;
        triangles.push(n - 2, n - 1, n + 1, n - 2, n + 1, n);
      }
      for (const side of [1, -1]) rows.push([p[0] + nx * side, p[1] + ny * side, side, along, from, to, SURFACES.indexOf(surface), width]);
    });
  }
  const view = new DataView(new ArrayBuffer(rows.length * WAY_STRIDE));
  rows.forEach((row, i) => row.forEach((n, j) => (j < 4 ? view.setFloat32(i * WAY_STRIDE + j * 4, n, true) : view.setInt16(i * WAY_STRIDE + 16 + (j - 4) * 2, n, true))));
  close();
  return { corners: view.buffer as ArrayBuffer, triangles: new Uint16Array(triangles), parts };
}

/** A year where at least this share of the corners begins or ends starts a new age. */
const AGE_SHARE = 0.01;
const TRIANGLE = SOLID_STRIDE * 3;

/**
 * The landmarks, lesser buildings and lines of a city as triangles in groups by age. It makes them all once, and again
 * those parts that a group asks for, so that nothing holds all of them for long. Each part, a phase of a landmark or a
 * line, sets its own years and axes, so it comes out the same alone as among the others.
 */
export class CitySolids {
  readonly runs: Run[] = [];
  readonly groups: SolidGroup[];
  private readonly parts: { run: number; add: (out: Solids) => void; keys: Set<number> }[] = [];
  private readonly keys = new Map<number, number>();
  private readonly ages: number[];
  /** All the corners as made at first, until the first groups are taken from them. */
  private first: { out: Solids; spans: [first: number, count: number][] } | null;

  constructor(index: CityIndex) {
    const out = new Solids();
    const spans: [number, number][] = [];
    const run = (landmark: string | null, years: { from: number; to: number }[], adds: ((out: Solids) => void)[], along = false) => {
      const start = out.count;
      for (const add of adds) {
        const first = out.count;
        add(out);
        if (out.count === first) continue;
        this.parts.push({ run: this.runs.length, add, keys: new Set() });
        spans.push([first, out.count - first]);
      }
      if (out.count === start) return;
      const [x0, y0, x1, y1] = out.bounds(start);
      this.runs.push({
        landmark, x: (x0 + x1) / 2, y: (y0 + y1) / 2, z: out.middle(start), reach: Math.hypot(x1 - x0, y1 - y0) / 2,
        from: Math.min(...years.map((s) => s.from)), to: Math.max(...years.map((s) => s.to)), ...(along ? { along } : {}),
      });
    };
    const phases = (landmark: Parameters<typeof addLandmark>[1]) => landmark.phases.map((phase) => (o: Solids) => addLandmark(o, { ...landmark, phases: [phase] }));
    for (const landmark of index.landmarks) run(landmark.id, landmark.phases, phases(landmark));
    for (const small of index.minor ?? []) run(null, small.phases, phases(small));
    for (const line of index.lines) run(null, [line], [(o) => addLine(o, line)], true);
    if (out.count * SOLID_STRIDE > 2 ** 30) throw new Error('the landmarks are too large');

    const years = new Int16Array(out.gathered.buffer, 0, (out.count * SOLID_STRIDE) / 2);
    const events = new Map<number, number>();
    for (let corner = 0; corner < out.count; corner += 3) {
      for (const year of [years[(corner * SOLID_STRIDE + 32) / 2]!, years[(corner * SOLID_STRIDE + 34) / 2]!]) events.set(year, (events.get(year) ?? 0) + 3);
    }
    this.ages = [...events].filter(([, corners]) => corners >= out.count * AGE_SHARE).map(([year]) => year).sort((a, b) => a - b);
    const groups = new Map<number, SolidGroup>();
    this.parts.forEach((part, i) => {
      const [first, count] = spans[i]!;
      for (let corner = first; corner < first + count; corner += 3) {
        const [from, to] = [years[(corner * SOLID_STRIDE + 32) / 2]!, years[(corner * SOLID_STRIDE + 34) / 2]!];
        const key = this.key(from, to);
        part.keys.add(key);
        const group = groups.get(key) ?? { key, from, to, bytes: 0 };
        group.from = Math.min(group.from, from);
        group.to = Math.max(group.to, to);
        group.bytes += TRIANGLE;
        groups.set(key, group);
      }
    });
    this.groups = [...groups.values()].sort((a, b) => a.key - b.key);
    this.first = { out, spans };
  }

  /** The groups of these keys, with their corners, in the order of `groups`. */
  make(keys: readonly number[]): MadeGroup[] {
    const asked = new Set(keys);
    const wanted = new Map(this.groups.filter(({ key }) => asked.has(key))
      .map((group): [number, MadeGroup & { used: number }] => [group.key, { ...group, solids: new ArrayBuffer(group.bytes), pieces: [], used: 0 }]));
    const first = this.first;
    this.first = null;
    const scratch = new Solids();
    this.parts.forEach((part, i) => {
      if (![...part.keys].some((key) => wanted.has(key))) return;
      if (!first) part.add(scratch.clear());
      const [start, count] = first ? first.spans[i]! : [0, scratch.count];
      const bytes = (first?.out ?? scratch).gathered;
      const years = new Int16Array(bytes.buffer, 0, bytes.byteLength / 2);
      for (let corner = start; corner < start + count; corner += 3) {
        const [from, to] = [years[(corner * SOLID_STRIDE + 32) / 2]!, years[(corner * SOLID_STRIDE + 34) / 2]!];
        const group = wanted.get(this.key(from, to));
        if (!group) continue;
        new Uint8Array(group.solids, group.used, TRIANGLE).set(bytes.subarray(corner * SOLID_STRIDE, corner * SOLID_STRIDE + TRIANGLE));
        const at = group.used / SOLID_STRIDE;
        group.used += TRIANGLE;
        const last = group.pieces.at(-1);
        if (last?.run === part.run && last.first + last.count === at) {
          last.count += 3;
          last.from = Math.min(last.from, from);
          last.to = Math.max(last.to, to);
        } else {
          group.pieces.push({ run: part.run, first: at, count: 3, from, to });
        }
      }
    });
    return [...wanted.values()].map(({ used: _, ...group }) => group);
  }

  /** The group of corners that stand from one year until before another. */
  private key(from: number, to: number): number {
    const pair = (from + 32768) * 65536 + (to + 32768);
    let key = this.keys.get(pair);
    if (key === undefined) {
      const age = (year: number) => this.ages.filter((boundary) => boundary <= year).length;
      key = age(from) * (this.ages.length + 1) + age(to - 1);
      this.keys.set(pair, key);
    }
    return key;
  }
}
