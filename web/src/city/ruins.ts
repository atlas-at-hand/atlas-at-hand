// Walls that time broke, for ruins of every kind, and what is left of a building whose shape knows no ruin of its own.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Look, Phase, Shape } from './model';
import { dice, type Frame, type Point, Solids } from './solids';

type Flat = readonly [number, number];

/** How far walls came down: the least that is left, as a share of their height, how often a stretch is gone, and how long a stretch is. */
interface Wear {
  least?: number;
  gaps?: number;
  part?: number;
  /** Where the walls start below the ground. */
  foot?: number;
  top?: Surface;
}

/** Walls that fell, higher in some places than in others, along a line. Both sides show. */
export function ragged(out: Solids, points: readonly Flat[], low: number, high: number, surface: Surface, thick: number, seed: number, closed = true, { least = 0.12, gaps = 0.16, part = 7, foot = low - 2, top = surface }: Wear = {}): void {
  const random = dice(seed);
  const last = closed ? points.length : points.length - 1;
  let rest = 0.4 + random() * 0.6;
  for (let i = 0; i < last; i++) {
    const [a, b] = [points[i]!, points[(i + 1) % points.length]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const parts = Math.max(1, Math.round(length / part));
    const [nx, ny] = [((b[1] - a[1]) / length) * thick, (-(b[0] - a[0]) / length) * thick];
    for (let j = 0; j < parts; j++) {
      rest = Math.min(1, Math.max(least, rest + (random() - 0.5) * 0.7));
      // Gaps where a door or a whole stretch is gone.
      if (random() < gaps) continue;
      const at = (k: number): [number, number] => [a[0] + ((b[0] - a[0]) * k) / parts, a[1] + ((b[1] - a[1]) * k) / parts];
      const [p, q] = [at(j), at(j + 1)];
      out.prism([p, [p[0] + nx, p[1] + ny], [q[0] + nx, q[1] + ny], q], foot, low + (high - low) * rest, surface, top);
    }
  }
}

/**
 * Kinds whose shape draws the whole building for these looks, so that `Remains` draws what is left. A new kind needs a look of
 * its own or a place here; ruins.test.ts names those that rightly stay whole.
 */
const BREAKS: Partial<Record<Look, ReadonlySet<Shape['kind']>>> = {
  ruin: new Set([
    'arch', 'bab', 'baroque', 'basilica', 'block', 'cathedral', 'church', 'column', 'comune', 'conecourt', 'crystal', 'fort', 'gate', 'hindu', 'karaindash', 'keep',
    'kremlin', 'lombarda', 'monument', 'octagon', 'onion', 'ottagono', 'roundhall', 'shed', 'spire', 'stadspoort', 'steeple', 'stele', 'tower', 'tripartite',
    'emarat', 'gonbad', 'khoda', 'saadieh', 'taq',
    'romanik', 'torburg', 'ratsturm', 'forum', 'kerk',
    'ravennate', 'sacello', 'cilindro',
    'riga',
    'quad',
  ]),
  floor: new Set(['amphitheatre', 'baths', 'block', 'church', 'conecourt', 'karaindash', 'monument', 'stoa', 'temple', 'tripartite', 'ravennate', 'sacello', 'ottagono', 'lombarda', 'quad']),
};

/** Whether a phase is drawn as what is left of its shape. */
export function breaks({ shape: usual }: { shape: Shape }, { look, shape: own }: Pick<Phase, 'look' | 'shape'>): boolean {
  // Given for the ruin alone, an arch, a column or a low block is itself what was left.
  if (own && (own.kind === 'arch' || own.kind === 'column' || (own.kind === 'block' && own.height <= 8))) return false;
  return BREAKS[look]?.has((own ?? usual).kind) ?? false;
}

/** What lies this low, in metres, is still there: floors, steps and the feet of walls. */
const LOW = 1.5;
/** How high foundations stand, in metres. */
const FOUNDATIONS = 1;

/**
 * Draws what is left of a building while its shape draws it whole: walls from the ground up broken at different heights,
 * stumps of columns, towers without their tops, and no roofs. With `floor` only the foundations. Walls that stood on other
 * walls or on columns, as those of a nave, come down to the ground, and all else above it is gone.
 */
export class Remains extends Solids {
  private readonly out: Solids;
  private readonly floor: boolean;
  private made = 0;
  /** Whether glass is gone, so that what is left of thin walls are the frames that held it. */
  private glazed = false;

  constructor(out: Solids, floor: boolean) {
    super();
    this.out = out;
    this.floor = floor;
  }

  override shown(from: number, to: number): this {
    this.out.shown(from, to);
    return this;
  }

  override at(frame: Frame): this {
    this.out.at(frame);
    return this;
  }

  override shift(x: number, y: number, z: number): () => void {
    return this.out.shift(x, y, z);
  }

  override triangle(a: Point, b: Point, c: Point, surface: Surface, uv?: readonly [Flat, Flat, Flat]): this {
    if (Math.max(a[2], b[2], c[2]) <= LOW) this.out.triangle(a, b, c, surface.material === MATERIAL.water ? S.grass : surface, uv);
    return this;
  }

  override wall(from: Flat, to: Flat, low: number, high: number, surface: Surface, along = 0): this {
    if (high <= LOW) this.out.wall(from, to, low, high, surface, along);
    else if (this.left(low, high, surface)) this.broken([to, from], low, high, surface, 0.8, Math.hypot(to[0] - from[0], to[1] - from[1]), false);
    return this;
  }

  override prism(ring: readonly Flat[], low: number, high: number, sides: Surface, top: Surface | null = sides): this {
    if (high <= LOW) {
      this.out.prism(ring, low, high, sides, top);
      return this;
    }
    if (!this.left(low, high, sides)) return this;
    const lengths = ring.map(([x, y], i) => Math.hypot(ring[(i + 1) % ring.length]![0] - x, ring[(i + 1) % ring.length]![1] - y));
    const across = ring.length === 4 ? [(lengths[0]! + lengths[2]!) / 2, (lengths[1]! + lengths[3]!) / 2] as const : [lengths.reduce((sum, length) => sum + length, 0) / Math.PI, Infinity] as const;
    const [short, long] = [Math.min(...across), Math.max(...across)];
    if (short < 3 && (long < 7 || ring.length !== 4)) {
      // A pier, a buttress or a merlon that stood on the wall.
      if (low <= LOW) this.out.prism(ring, Math.min(low, -2), this.stump(high), sides, plain(sides));
    } else if (short < 4.5 && ring.length === 4) {
      const [from, to] = across[0] > across[1] ? [ring[1]!, ring[0]!] : [ring[2]!, ring[1]!];
      this.broken([from, to], low, high, this.glazed && short < 1 ? { ...sides, material: MATERIAL.lattice, a: 3, b: 3 } : sides, short, long, false);
    } else {
      this.broken([...ring].reverse(), low, high, sides, Math.min(1.4, short / 5), short);
      if (this.floor) this.out.lid(ring, 0.3, S.paving);
    }
    return this;
  }

  override round(x: number, y: number, low: number, high: number, r0: number, r1: number, surface: Surface, sides = 24, range: readonly [number, number] = [0, 360]): this {
    if (high <= LOW) {
      this.out.round(x, y, low, high, r0, r1, surface, sides, range);
      return this;
    }
    if (r0 < 1.5) {
      // Columns, also those on a platform.
      const top = this.stump(high * 0.7);
      if (low <= 3 && top > low) this.out.round(x, y, low, top, r0, r0 + ((r1 - r0) * (top - low)) / (high - low), surface, sides, range).disc(x, y, top, r0, plain(surface), sides);
      return this;
    }
    const arc = range[1] - range[0];
    // Roofs and domes close in, and an inner face runs the other way round.
    if (r1 < r0 * 0.6 || arc <= 0 || low > high / 2 || !this.left(low, high, surface)) return this;
    const full = arc >= 360;
    const count = Math.min(sides, Math.max(8, Math.ceil((arc * Math.PI * r0) / 180 / 5)));
    const points = Array.from({ length: full ? count : count + 1 }, (_, i): Flat => {
      const angle = ((range[0] + (arc * i) / count) * Math.PI) / 180;
      return [x + r0 * Math.cos(angle), y + r0 * Math.sin(angle)];
    });
    this.broken(points.reverse(), low, high, surface, Math.min(1.4, r0 / 3), r0 * 2, full);
    if (this.floor && full) this.out.disc(x, y, 0.3, r0, S.paving, sides);
    return this;
  }

  /** Whether anything is left of a wall: not of glass, nor of a statue of bronze, nor of what stood high up on another wall. */
  private left(low: number, high: number, { material, colour }: Surface): boolean {
    this.glazed ||= material === MATERIAL.glass;
    return high > low && material !== MATERIAL.glass && colour !== S.bronze.colour && (low <= LOW || (!this.floor && low < high * 0.7 && high - low >= 3));
  }

  private random(): number {
    this.made += 1;
    return dice(this.made)();
  }

  private stump(high: number): number {
    return this.floor ? Math.min(high, FOUNDATIONS * (0.5 + this.random() * 0.5)) : high * (0.25 + this.random() * 0.65);
  }

  private broken(points: readonly Flat[], low: number, high: number, surface: Surface, thick: number, across: number, closed = true): void {
    this.made += 1;
    // A tower loses its top and no whole side. Long walls have gaps.
    const tower = high > across * 1.2;
    const wear = this.floor ? { least: 0.5, gaps: 0.05 } : tower ? { least: 0.55, gaps: 0, part: Math.max(2, across / 3) } : { least: 0.3, gaps: 0.1, part: 5 };
    ragged(this.out, points, 0, this.floor ? FOUNDATIONS : high * (tower ? 0.85 : 1), surface, thick, this.made * 31 + Math.round(across * 10 + high), closed, { ...wear, foot: Math.min(low, -2), top: plain(surface) });
  }
}

const plain = (surface: Surface): Surface => ({ ...surface, material: MATERIAL.plain });
