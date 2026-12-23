// Where peoples without a state lived, and migrations, from a release's
// peoples.json (pipeline/src/atlas/derivations/world_at_war.py).

import { inPeriod, type Period } from './timeline';
import { unit } from './topology';

type Point = [lon: number, lat: number];

export interface Range {
  period: Period;
  /** How far it reaches from its middle, in radians. */
  size: number;
  /** Even-odd: a ring inside another is a hole. */
  rings: Point[][];
}

export interface People {
  name: string;
  note: string;
  sources: string[];
  /** Of its soft mark, and of its migrations. */
  colour: string;
  ink: string;
  ranges: Range[];
  moves: { period: Period; path: Point[]; known_from?: KnownFrom[]; note?: string }[];
  /** Only for the early peoples (derivations/early_peoples.py), whom no writing of their own names. */
  known_from?: KnownFrom[];
}

/** What tells of a people or a migration. */
export type KnownFrom = 'archaeology' | 'genetics' | 'language' | 'writing';

/** A people's extent at a date. */
export interface Mark {
  people: People;
  range: Range;
}

export interface Move {
  people: People;
  path: Point[];
  /** From finds, old DNA or languages, and not from writing. */
  inferred: boolean;
}

/** The peoples of a date. */
export interface Living {
  /** The widest first, so that a small one inside a large one lies on top. */
  marks: Mark[];
  /** Migrations under way. */
  moves: Move[];
  /** The names of those under way, in alphabetical order. */
  moving: string[];
}

/** Whether a people is one of the early peoples, which have a file and a source of their own. */
export const isEarly = ({ known_from }: People): boolean => known_from !== undefined;

export class Peoples {
  /** Dates on which something changes, and what each stretch of time between them shows. */
  private readonly changes: number[];
  private readonly stretches = new Map<number, Living>();

  constructor(private readonly list: readonly People[]) {
    const dates = list.flatMap(({ ranges, moves }) => [...ranges, ...moves].flatMap(({ period }) => period));
    this.changes = [...new Set(dates.filter((date) => date !== null))].sort((a, b) => a - b);
  }

  /** The same object for every date of a stretch without changes. */
  at(date: number): Living {
    // Known by the change that ends it, or -1 for the last.
    const stretch = this.changes.findIndex((change) => change > date);
    let living = this.stretches.get(stretch);
    if (!living) this.stretches.set(stretch, (living = this.find(date)));
    return living;
  }

  private find(date: number): Living {
    const marks = this.list.flatMap((people) => {
      const range = people.ranges.find(({ period }) => inPeriod(date, period));
      return range ? [{ people, range }] : [];
    });
    const moves = this.list.flatMap((people) =>
      people.moves.filter(({ period }) => inPeriod(date, period)).map(({ path, known_from }) => ({ people, path, inferred: known_from !== undefined && !known_from.includes('writing') })),
    );
    return {
      marks: marks.sort((a, b) => b.range.size - a.range.size),
      moves,
      moving: [...new Set(moves.map(({ people }) => people.name))].sort((a, b) => a.localeCompare(b)),
    };
  }
}

/** The peoples around a place, the smallest first. */
export function peoplesAround(marks: readonly Mark[], lat: number, lon: number): People[] {
  return marks.filter(({ range }) => range.rings.reduce((inside, ring) => inside !== around(ring, lat, lon), false))
    .map(({ people }) => people).reverse();
}

function around(ring: Point[], lat: number, lon: number): boolean {
  let inside = false;
  const line = unwrap(ring);
  for (const turn of [-360, 0, 360]) {
    const x = lon + turn;
    for (let i = 0, j = line.length - 1; i < line.length; j = i++) {
      const [[x1, y1], [x2, y2]] = [line[i]!, line[j]!];
      if (y1 > lat !== y2 > lat && x < ((x2 - x1) * (lat - y1)) / (y2 - y1) + x1) inside = !inside;
    }
  }
  return inside;
}

/** The points with no jump at 180 degrees: longitudes run on past it. */
export function unwrap(points: readonly Point[]): Point[] {
  let last = points[0]?.[0] ?? 0;
  return points.map(([lon, lat]) => {
    last += ((((lon - last) % 360) + 540) % 360) - 180;
    return [last, lat];
  });
}

/** Cells across the picture of the world that the marks are drawn in, and down. */
export const MARK_WIDTH = 720;
export const MARK_HEIGHT = 360;

/** Fill the marks on a picture of the world, 180 degrees west at its left side and north at the top. */
export function paintMarks(context: OffscreenCanvasRenderingContext2D, marks: readonly Mark[]): void {
  const { width, height } = context.canvas;
  context.resetTransform();
  context.clearRect(0, 0, width, height);
  context.setTransform(width / 360, 0, 0, -height / 180, width / 2, height / 2);
  for (const { people, range } of marks) {
    context.beginPath();
    for (const ring of range.rings) {
      const line = unwrap(ring);
      const lons = line.map(([lon]) => lon);
      // A ring past 180 degrees comes in again on the other side.
      const turns = [0, ...(Math.min(...lons) < -180 ? [360] : []), ...(Math.max(...lons) > 180 ? [-360] : [])];
      for (const turn of turns) {
        line.forEach(([lon, lat], i) => (i === 0 ? context.moveTo(lon + turn, lat) : context.lineTo(lon + turn, lat)));
        context.closePath();
      }
    }
    context.fillStyle = people.colour;
    context.fill('evenodd');
  }
}

const RAD = Math.PI / 180;

/** Points along the shortest way over the globe between each two, at most a degree apart. */
export function overGlobe(path: readonly Point[]): Point[] {
  const out: Point[] = path.slice(0, 1) as Point[];
  for (let i = 1; i < path.length; i++) {
    const [a, b] = [unit(...path[i - 1]!), unit(...path[i]!)];
    const angle = 2 * Math.asin(Math.min(1, Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) / 2));
    const parts = Math.ceil(angle / RAD);
    for (let k = 1; k < parts; k++) {
      const [from, to] = [Math.sin(angle * (1 - k / parts)), Math.sin((angle * k) / parts)];
      const [x, y, z] = [0, 1, 2].map((axis) => (a[axis]! * from + b[axis]! * to) / Math.sin(angle)) as [number, number, number];
      out.push([Math.atan2(y, x) / RAD, Math.asin(Math.max(-1, Math.min(1, z))) / RAD]);
    }
    out.push(path[i]!);
  }
  return unwrap(out);
}
