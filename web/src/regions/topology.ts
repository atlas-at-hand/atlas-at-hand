// The areas, lakes and rivers of regions.json (pipeline/src/atlas/derivations/
// world_at_war.py). Neighbours share their common border as one arc, so leaving
// out the same points on both sides never opens a gap. The method is the one
// World at War's site/globe.js uses.

/** Arc numbers: `~i` is arc i backwards. Polygons of rings for areas and lakes, lines for rivers. */
export interface Shape<Arcs> {
  arcs: Arcs;
  /** Name, rank (0 the largest) and entry in the index's dated water. */
  n?: string;
  r?: number;
  w?: number;
}
export type Polygons = number[][][];

/** A marsh or delta, in longitude and latitude. Each ring is a piece of its own, closed. */
export interface Marsh {
  kind: 'marsh' | 'delta';
  rings: [number, number][][];
  /** Its entry in the index's dated water. */
  w: number;
}

export interface RegionFile {
  scale: [number, number];
  translate: [number, number];
  /** Whole steps from point to point. */
  arcs: [number, number][][];
  atoms: Shape<Polygons>[];
  world: Shape<Polygons>[];
  lakes: Shape<Polygons>[];
  rivers: Shape<number[][]>[];
  marshes: Marsh[];
}

export interface Topology {
  /** Degrees, two numbers per point. */
  points: Float64Array;
  /** Where each arc starts, in points, with the end of the last one. */
  start: Int32Array;
  /** How much each point matters: the area it adds to the line, in square radians. Arc ends are infinite. */
  weight: Float32Array;
  /** True for arcs along cuts in the data (180 degrees, the pole, 30-degree tiles), which are no coast. */
  seam: Uint8Array;
  atoms: Shape<Polygons>[];
  lakes: Shape<Polygons>[];
  rivers: Shape<number[][]>[];
  marshes: Marsh[];
  /** The atoms on both sides of each arc: -1 for none, and for land that is no atom. */
  sides: Int32Array;
}

const RAD = Math.PI / 180;

export function unit(lon: number, lat: number): [number, number, number] {
  const [l, p] = [lon * RAD, lat * RAD];
  return [Math.cos(p) * Math.cos(l), Math.cos(p) * Math.sin(l), Math.sin(p)];
}

export function decode(file: RegionFile): Topology {
  const count = file.arcs.length;
  const start = new Int32Array(count + 1);
  file.arcs.forEach((arc, i) => (start[i + 1] = start[i]! + arc.length));
  const points = new Float64Array(start[count]! * 2);
  const seam = new Uint8Array(count);
  file.arcs.forEach((arc, i) => {
    let [x, y] = [0, 0];
    const lons: number[] = [];
    const lats: number[] = [];
    arc.forEach(([dx, dy], j) => {
      [x, y] = [x + dx, y + dy];
      const [lon, lat] = [x * file.scale[0] + file.translate[0], y * file.scale[1] + file.translate[1]];
      points.set([lon, lat], (start[i]! + j) * 2);
      lons.push(lon);
      lats.push(lat);
    });
    const along = (values: number[]) =>
      values.every((v) => Math.abs(v - values[0]!) < 1e-4) && Math.abs(values[0]! / 30 - Math.round(values[0]! / 30)) < 1e-4;
    seam[i] = Number(along(lons) || along(lats) || lats.every((lat) => lat < -89.99));
  });

  const sides = new Int32Array(count * 2).fill(-1);
  const uses = new Uint8Array(count);
  const note = (shapes: Shape<Polygons>[], who: (i: number) => number) =>
    shapes.forEach((shape, i) => {
      for (const arc of shape.arcs.flat(2)) {
        const a = arc < 0 ? ~arc : arc;
        if (uses[a]! < 2) sides[a * 2 + uses[a]!] = who(i);
        uses[a]!++;
      }
    });
  note(file.atoms, (i) => i);
  note(file.world, () => -1);
  // An arc only one shape uses is a coast. Mark the rest with the far side known.
  for (let a = 0; a < count; a++) if (uses[a] === 1 && sides[a * 2]! >= 0) sides[a * 2 + 1] = COAST;

  const { atoms, lakes, rivers, marshes } = file;
  return { points, start, weight: weights(points, start), seam, atoms, lakes, rivers, marshes, sides };
}

/** Stands for the sea as the far side of an arc. */
export const COAST = -2;

/**
 * Visvalingam's effective area of every point: how large a triangle leaving it
 * out would cut off. A point never weighs less than one that goes before it, so
 * any threshold keeps a consistent line.
 */
export function weights(points: Float64Array, start: Int32Array): Float32Array {
  const out = new Float32Array(points.length / 2).fill(Infinity);
  for (let arc = 0; arc + 1 < start.length; arc++) {
    const first = start[arc]!;
    const n = start[arc + 1]! - first;
    if (n < 3) continue;
    const at = Array.from({ length: n }, (_, i) => unit(points[(first + i) * 2]!, points[(first + i) * 2 + 1]!));
    const [before, after] = [new Int32Array(n), new Int32Array(n)];
    for (let i = 0; i < n; i++) [before[i], after[i]] = [i - 1, i + 1];
    const size = new Float64Array(n);
    const measure = (i: number) => {
      const [p, q, r] = [at[before[i]!]!, at[i]!, at[after[i]!]!];
      const [ux, uy, uz] = [p[0] - q[0], p[1] - q[1], p[2] - q[2]];
      const [vx, vy, vz] = [r[0] - q[0], r[1] - q[1], r[2] - q[2]];
      return Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx) / 2;
    };
    // A binary heap of points, smallest area first.
    const heap: number[] = [];
    const place = new Int32Array(n);
    const put = (i: number, point: number) => {
      heap[i] = point;
      place[point] = i;
    };
    const up = (i: number) => {
      const point = heap[i]!;
      while (i > 0) {
        const parent = (i - 1) >> 1;
        if (size[heap[parent]!]! <= size[point]!) break;
        put(i, heap[parent]!);
        i = parent;
      }
      put(i, point);
    };
    const down = (i: number) => {
      const point = heap[i]!;
      for (;;) {
        let child = 2 * i + 1;
        if (child >= heap.length) break;
        if (child + 1 < heap.length && size[heap[child + 1]!]! < size[heap[child]!]!) child++;
        if (size[heap[child]!]! >= size[point]!) break;
        put(i, heap[child]!);
        i = child;
      }
      put(i, point);
    };
    for (let i = 1; i < n - 1; i++) {
      size[i] = measure(i);
      heap.push(i);
      up(heap.length - 1);
    }
    let last = 0;
    while (heap.length > 0) {
      const i = heap[0]!;
      const end = heap.pop()!;
      if (heap.length > 0) {
        put(0, end);
        down(0);
      }
      last = Math.max(last, size[i]!);
      out[first + i] = last;
      const [p, q] = [before[i]!, after[i]!];
      after[p] = q;
      before[q] = p;
      for (const next of [p, q]) {
        if (next === 0 || next === n - 1) continue;
        size[next] = measure(next);
        up(place[next]!);
        down(place[next]!);
      }
    }
  }
  return out;
}

/** The atom that holds a place, or -1 in the sea and on land that is no atom. */
export function atomAt({ atoms, points, start }: Topology, lat: number, lon: number): number {
  return atoms.findIndex((atom) =>
    atom.arcs.some((rings) => {
      let inside = false;
      for (const ring of rings) {
        for (const arc of ring) {
          const a = arc < 0 ? ~arc : arc;
          for (let i = start[a]! + 1; i < start[a + 1]!; i++) {
            const [x1, y1, x2, y2] = [points[i * 2 - 2]!, points[i * 2 - 1]!, points[i * 2]!, points[i * 2 + 1]!];
            if (y1 > lat !== y2 > lat && lon < ((x2 - x1) * (lat - y1)) / (y2 - y1) + x1) inside = !inside;
          }
        }
      }
      return inside;
    }),
  );
}
