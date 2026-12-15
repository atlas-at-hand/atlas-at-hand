// Triangles and lines for the GPU, from the topology, at two levels of detail.

import earcut from 'earcut';
import { EARTH_RADIUS_M } from '../gl/view';
import { COAST, type Marsh, type Polygons, type Shape, type Topology, unit } from './topology';

/**
 * Detail by how much ground a screen pixel covers. A level leaves out points that
 * change a line by less than about a quarter of a pixel at `from` metres per
 * pixel, and cuts every edge to at most `edge` degrees, because the GPU draws an
 * edge as a straight line through the globe.
 */
export const LEVELS = [
  { from: 0, edge: 1 },
  { from: 8_000, edge: 4 },
] as const;

export function detailFor(metresPerPixel: number): number {
  return LEVELS.filter(({ from }) => metresPerPixel >= from).length - 1;
}

/**
 * Numbers per vertex: the point on the unit sphere, then longitude and latitude in radians.
 * Both, because the globe needs the first and the flat map the second.
 */
export const VERTEX_FLOATS = 5;

/**
 * What a vertex belongs to is a number into the tables the map keeps for the date:
 * the atoms, the lakes, the rivers, the marshes, and last one entry for nothing.
 */
export interface ShapeNumbers {
  atoms: number;
  lakes: number;
  rivers: number;
  marshes: number;
  nothing: number;
}

export function shapeNumbers(topology: Pick<Topology, 'atoms' | 'lakes' | 'rivers' | 'marshes'>): ShapeNumbers {
  const lakes = topology.atoms.length;
  const rivers = lakes + topology.lakes.length;
  const marshes = rivers + topology.rivers.length;
  return { atoms: 0, lakes, rivers, marshes, nothing: marshes + topology.marshes.length };
}

/** Groups of lines in drawing order. Each is a run of the line vertices. */
export const LINE_GROUPS = ['majorRivers', 'water', 'borders', 'coasts'] as const;
export type LineGroup = (typeof LINE_GROUPS)[number];

/** A run of indices: where it starts, and how many there are. */
export type Run = [start: number, count: number];

export interface Mesh {
  fill: {
    vertices: Float32Array;
    shapes: Uint16Array;
    indices: Uint32Array;
    atoms: Run;
    /** Each marsh has its own run, since its pattern hangs on its own spot on the ground: degrees. */
    marshes: { kind: Marsh['kind']; run: Run; anchor: [lon: number, lat: number] }[];
    lakes: Run;
  };
  /**
   * Each vertex but the last of a line starts a segment to the next one. `sides`
   * holds two shape numbers per vertex: the segment shows when the date's table
   * gives them different values. At the end of a line they are equal.
   */
  lines: { vertices: Float32Array; sides: Uint16Array; groups: Record<LineGroup, Run> };
}

const RAD = Math.PI / 180;

/** Degrees between two points, along the longer of the two axes. Parallels curve, so longitude counts at the widest. */
function reach(aLon: number, aLat: number, bLon: number, bLat: number): number {
  const wide = Math.max(Math.cos(aLat * RAD), Math.cos(bLat * RAD));
  return Math.max(Math.abs(aLon - bLon) * wide, Math.abs(aLat - bLat));
}

/** The points of an arc at a level, as longitude and latitude in turn. Both directions give the same points. */
function arcPoints({ points, start, weight }: Topology, arc: number, smallest: number, edge: number): number[] {
  const kept: number[] = [];
  for (let i = start[arc]!; i < start[arc + 1]!; i++) {
    if (weight[i]! < smallest) continue;
    const [lon, lat] = [points[i * 2]!, points[i * 2 + 1]!];
    if (kept.length > 0) {
      const [a, b] = [kept.at(-2)!, kept.at(-1)!];
      const parts = Math.ceil(reach(a, b, lon, lat) / edge);
      for (let k = 1; k < parts; k++) kept.push(a + ((lon - a) * k) / parts, b + ((lat - b) * k) / parts);
    }
    kept.push(lon, lat);
  }
  return kept;
}

export function buildMesh(topology: Topology, level: number): Mesh {
  const { from, edge } = LEVELS[level]!;
  const smallest = 0.25 * (from / EARTH_RADIUS_M) ** 2;
  const arcs = new Map<number, number[]>();
  const arc = (number: number) => {
    let points = arcs.get(number);
    if (!points) arcs.set(number, (points = arcPoints(topology, number, smallest, edge)));
    return points;
  };
  const numbers = shapeNumbers(topology);
  return { fill: buildFill(topology, numbers, arc, edge), lines: buildLines(topology, numbers, arc) };
}

type ArcSource = (arc: number) => number[];

const toVertices = (degrees: number[]): Float32Array => {
  const out = new Float32Array((degrees.length / 2) * VERTEX_FLOATS);
  for (let i = 0; i * 2 < degrees.length; i++) {
    const [lon, lat] = [degrees[i * 2]!, degrees[i * 2 + 1]!];
    out.set(unit(lon, lat), i * VERTEX_FLOATS);
    out[i * VERTEX_FLOATS + 3] = lon * RAD;
    out[i * VERTEX_FLOATS + 4] = lat * RAD;
  }
  return out;
};

/** Polygons cut to triangles with short edges, all turning the same way. */
class Triangles {
  /** Longitude and latitude in turn, and the shape each point belongs to. */
  readonly degrees: number[] = [];
  readonly shapes: number[] = [];
  readonly indices: number[] = [];

  constructor(private readonly edge: number) {}

  /** A polygon's points, and where each of its holes starts in them. */
  add(flat: number[], holes: number[], number: number): void {
    const { degrees, shapes, indices, edge } = this;
    const base = degrees.length / 2;
    for (const value of flat) degrees.push(value);
    for (let i = 0; i < flat.length / 2; i++) shapes.push(number);
    const triangles = earcut(flat, holes);
    const middles = new Map<string, number>();
    const lon = (i: number) => degrees[i * 2]!;
    const lat = (i: number) => degrees[i * 2 + 1]!;
    const isLong = (a: number, b: number) => reach(lon(a), lat(a), lon(b), lat(b)) > edge * 1.001;
    const middle = (a: number, b: number) => {
      const key = a < b ? `${a},${b}` : `${b},${a}`;
      let point = middles.get(key);
      if (point === undefined) {
        point = degrees.length / 2;
        degrees.push((lon(a) + lon(b)) / 2, (lat(a) + lat(b)) / 2);
        shapes.push(number);
        middles.set(key, point);
      }
      return point;
    };
    // Halve long edges. Triangles on both sides of an edge halve it at the same point.
    const cut = (a: number, b: number, c: number): void => {
      const long = [isLong(a, b), isLong(b, c), isLong(c, a)];
      const count = long.filter(Boolean).length;
      if (count === 0) return void indices.push(a, b, c);
      if (count === 3) {
        const [ab, bc, ca] = [middle(a, b), middle(b, c), middle(c, a)];
        cut(a, ab, ca);
        cut(ab, b, bc);
        cut(ca, bc, c);
        cut(ab, bc, ca);
      } else if (long[0]) {
        const ab = middle(a, b);
        cut(a, ab, c);
        cut(ab, b, c);
      } else if (long[1]) cut(b, c, a);
      else cut(c, a, b);
    };
    for (let i = 0; i < triangles.length; i += 3) {
      const [a, b, c] = [base + triangles[i]!, base + triangles[i + 1]!, base + triangles[i + 2]!];
      // Seen from outside, every triangle turns the same way, so the GPU can drop the far side.
      const turn = (lon(b) - lon(a)) * (lat(c) - lat(a)) - (lon(c) - lon(a)) * (lat(b) - lat(a));
      if (turn > 0) cut(a, b, c);
      else if (turn < 0) cut(a, c, b);
    }
  }

  /** Run `draw`, and say which indices it added. */
  run(draw: () => void): Run {
    const start = this.indices.length;
    draw();
    return [start, this.indices.length - start];
  }

  get vertices(): Float32Array {
    return toVertices(this.degrees);
  }
}

/** Closed rings of longitude and latitude as triangles, each ring a piece of its own. */
export function ringTriangles(rings: readonly (readonly [number, number][])[]): { vertices: Float32Array; indices: number[] } {
  const triangles = new Triangles(LEVELS[0].edge);
  for (const ring of rings) triangles.add(ring.slice(1).flat(), [], 0);
  return { vertices: triangles.vertices, indices: triangles.indices };
}

function buildFill({ atoms, lakes, marshes }: Topology, numbers: ShapeNumbers, arc: ArcSource, edge: number): Mesh['fill'] {
  const triangles = new Triangles(edge);
  const add = (shape: Shape<Polygons>, number: number) => {
    for (const rings of shape.arcs) {
      const flat: number[] = [];
      const holes: number[] = [];
      rings.forEach((ring, i) => {
        const points = ringPoints(ring, arc);
        // Too small to show at this level.
        if (points.length < 6) return;
        if (i > 0) holes.push(flat.length / 2);
        for (const value of points) flat.push(value);
      });
      if (flat.length >= 6) triangles.add(flat, holes, number);
    }
  };
  const runs = {
    atoms: triangles.run(() => atoms.forEach((shape, i) => add(shape, numbers.atoms + i))),
    marshes: marshes.map(({ kind, rings }, i) => ({
      kind,
      anchor: rings[0]![0]!,
      run: triangles.run(() => {
        for (const ring of rings) triangles.add(ring.slice(1).flat(), [], numbers.marshes + i);
      }),
    })),
    lakes: triangles.run(() => lakes.forEach((shape, i) => add(shape, numbers.lakes + i))),
  };
  const { vertices, shapes, indices } = triangles;
  return { vertices, shapes: Uint16Array.from(shapes), indices: Uint32Array.from(indices), ...runs };
}

/** A ring without its closing point. */
function ringPoints(ring: number[], arc: ArcSource): number[] {
  const out: number[] = [];
  for (const number of ring) {
    const points = arc(number < 0 ? ~number : number);
    // The last point of an arc is the first of the next one.
    for (let i = 0; i + 2 < points.length; i += 2) {
      const at = number < 0 ? points.length - 2 - i : i;
      out.push(points[at]!, points[at + 1]!);
    }
  }
  return out;
}

const MAJOR_RIVER_KM = 500;

function buildLines(topology: Topology, numbers: ShapeNumbers, arc: ArcSource): Mesh['lines'] {
  const { sides, seam, lakes, rivers } = topology;
  const degrees: number[] = [];
  const pairs: number[] = [];
  const add = (number: number, a: number, b: number) => {
    const points = arc(number);
    if (points.length < 4) return;
    for (const value of points) degrees.push(value);
    for (let i = 0; i < points.length / 2 - 1; i++) pairs.push(a, b);
    pairs.push(numbers.nothing, numbers.nothing);
  };
  const arcNumber = (number: number) => (number < 0 ? ~number : number);
  const major = majorRivers(topology);
  const riverLines = (wanted: boolean) =>
    rivers.forEach((river, i) => {
      if (major[i] !== wanted) return;
      for (const number of river.arcs.flat()) add(arcNumber(number), numbers.rivers + i, numbers.nothing);
    });
  const side = (who: number) => (who >= 0 ? who : numbers.nothing);
  const draw: Record<LineGroup, () => void> = {
    majorRivers: () => riverLines(true),
    water: () => {
      riverLines(false);
      lakes.forEach((lake, i) => {
        for (const number of lake.arcs.flat(2)) add(arcNumber(number), numbers.lakes + i, numbers.nothing);
      });
    },
    borders: () => {
      for (let a = 0; a < seam.length; a++) {
        const [one, two] = [sides[a * 2]!, sides[a * 2 + 1]!];
        if (one >= 0 && two !== COAST && one !== two) add(a, one, side(two));
      }
    },
    coasts: () => {
      for (let a = 0; a < seam.length; a++) {
        if (sides[a * 2 + 1] === COAST && !seam[a]) add(a, sides[a * 2]!, numbers.nothing);
      }
    },
  };
  const groups = {} as Mesh['lines']['groups'];
  for (const name of LINE_GROUPS) {
    const start = degrees.length / 2;
    draw[name]();
    groups[name] = [start, degrees.length / 2 - start];
  }
  return { vertices: toVertices(degrees), sides: Uint16Array.from(pairs), groups };
}

/**
 * Whether each river is at least 500 km long. A river is the pieces of one name that
 * meet end to end, so the Severn of Wales is not lengthened by the Severn of Canada.
 */
export function majorRivers({ rivers, points, start }: Topology): boolean[] {
  const root = rivers.map((_, i) => i);
  const find = (i: number): number => (root[i] === i ? i : (root[i] = find(root[i]!)));
  const ends = new Map<string, number>();
  const lengths = rivers.map((river, i) => {
    let km = 0;
    for (const number of river.arcs.flat()) {
      const a = number < 0 ? ~number : number;
      const [first, last] = [start[a]!, start[a + 1]! - 1];
      for (let p = first + 1; p <= last; p++) {
        const [u, v] = [unit(points[p * 2 - 2]!, points[p * 2 - 1]!), unit(points[p * 2]!, points[p * 2 + 1]!)];
        km += (Math.hypot(u[0] - v[0], u[1] - v[1], u[2] - v[2]) * EARTH_RADIUS_M) / 1000;
      }
      for (const p of [first, last]) {
        const key = `${river.n}|${points[p * 2]},${points[p * 2 + 1]}`;
        const other = ends.get(key);
        if (other === undefined) ends.set(key, i);
        else if (river.n) root[find(i)] = find(other);
      }
    }
    return km;
  });
  const total = new Map<number, number>();
  lengths.forEach((km, i) => total.set(find(i), (total.get(find(i)) ?? 0) + km));
  return rivers.map((river, i) => Boolean(river.n) && total.get(find(i))! >= MAJOR_RIVER_KM);
}
