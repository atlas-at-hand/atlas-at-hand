// Solid shapes in metres, as triangles with flat faces. landmarks.ts puts buildings together from them.

import { PATTERN_STEPS, type Surface } from './materials';

export type Point = readonly [x: number, y: number, z: number];
type Flat = readonly [x: number, y: number];

/** Bytes of one corner: place (3 floats), pattern coordinates (2 floats), normal, colour, pattern, years. */
export const SOLID_STRIDE = 36;

/** A building's own axes on the ground: its middle, and the compass direction its front faces. */
export interface Frame {
  x: number;
  y: number;
  z: number;
  /** Degrees from north. */
  turn: number;
}

/** Gathers triangles. `shown` sets the years of what follows, and `at` the axes it is drawn along. */
export class Solids {
  private buffer = new ArrayBuffer(1 << 16);
  private floats = new Float32Array(this.buffer);
  private bytes = new Uint8Array(this.buffer);
  private shorts = new Int16Array(this.buffer);
  private used = 0;
  private years: readonly [number, number] = [-32768, 32767];
  private origin: readonly [number, number, number] = [0, 0, 0];
  private right: Flat = [1, 0];
  private front: Flat = [0, 1];

  get count(): number {
    return this.used / SOLID_STRIDE;
  }

  /** West, south, east and north of everything from a corner on. */
  bounds(first: number): [number, number, number, number] {
    const box: [number, number, number, number] = [Infinity, Infinity, -Infinity, -Infinity];
    for (let at = (first * SOLID_STRIDE) / 4; at < this.used / 4; at += SOLID_STRIDE / 4) {
      const [x, y] = [this.floats[at]!, this.floats[at + 1]!];
      box[0] = Math.min(box[0], x);
      box[1] = Math.min(box[1], y);
      box[2] = Math.max(box[2], x);
      box[3] = Math.max(box[3], y);
    }
    return box;
  }

  /** The lowest and highest point of everything from a corner on. */
  heights(first: number): [number, number] {
    let [low, high] = [Infinity, -Infinity];
    for (let at = (first * SOLID_STRIDE) / 4 + 2; at < this.used / 4; at += SOLID_STRIDE / 4) [low, high] = [Math.min(low, this.floats[at]!), Math.max(high, this.floats[at]!)];
    return [low, high];
  }

  done(): ArrayBuffer {
    return this.buffer.slice(0, this.used);
  }

  /** The bytes gathered so far, without copying them. */
  get gathered(): Uint8Array {
    return this.bytes.subarray(0, this.used);
  }

  /** Start again, keeping the room already taken. */
  clear(): this {
    this.used = 0;
    return this;
  }

  shown(from: number, to: number): this {
    this.years = [from, to];
    return this;
  }

  /** Draw along these axes: x to the building's right as one leaves it by the front, y out of the front, z up. */
  at({ x, y, z, turn }: Frame): this {
    const [sin, cos] = [Math.sin((turn * Math.PI) / 180), Math.cos((turn * Math.PI) / 180)];
    this.origin = [x, y, z];
    this.front = [sin, cos];
    this.right = [cos, -sin];
    return this;
  }

  /** Moves the axes by so many metres along themselves, and turns them clockwise by `turn` degrees, until the function it gives back is called. */
  shift(x: number, y: number, z: number, turn = 0): () => void {
    const [origin, front, right] = [this.origin, this.front, this.right];
    this.origin = [origin[0] + x * right[0] + y * front[0], origin[1] + x * right[1] + y * front[1], origin[2] + z];
    if (turn) {
      const [sin, cos] = [Math.sin((turn * Math.PI) / 180), Math.cos((turn * Math.PI) / 180)];
      this.front = [front[0] * cos + right[0] * sin, front[1] * cos + right[1] * sin];
      this.right = [right[0] * cos - front[0] * sin, right[1] * cos - front[1] * sin];
    }
    return () => {
      [this.origin, this.front, this.right] = [origin, front, right];
    };
  }

  private world([x, y, z]: Point): Point {
    return [
      this.origin[0] + x * this.right[0] + y * this.front[0],
      this.origin[1] + x * this.right[1] + y * this.front[1],
      this.origin[2] + z,
    ];
  }

  private corner([x, y, z]: Point, [u, v]: Flat, normal: Point, { material, colour, a = 0, b = 0 }: Surface): void {
    if (this.used + SOLID_STRIDE > this.buffer.byteLength) {
      const larger = new ArrayBuffer(this.buffer.byteLength * 2);
      new Uint8Array(larger).set(this.bytes);
      this.buffer = larger;
      [this.floats, this.bytes, this.shorts] = [new Float32Array(larger), new Uint8Array(larger), new Int16Array(larger)];
    }
    const at = this.used;
    this.floats.set([x, y, z, u, v], at / 4);
    for (let i = 0; i < 3; i++) this.bytes[at + 20 + i] = Math.round(normal[i]! * 127) & 255;
    this.bytes.set([colour[0], colour[1], colour[2], 255], at + 24);
    this.bytes.set([material, Math.min(255, Math.round(a * PATTERN_STEPS)), Math.min(255, Math.round(b * PATTERN_STEPS)), 0], at + 28);
    this.shorts.set(this.years, (at + 32) / 2);
    this.used += SOLID_STRIDE;
  }

  /** A triangle, anticlockwise from outside. Without pattern coordinates it takes its place on the ground. */
  triangle(a: Point, b: Point, c: Point, surface: Surface, uv?: readonly [Flat, Flat, Flat]): this {
    const [p, q, r] = [this.world(a), this.world(b), this.world(c)];
    const [ux, uy, uz] = [q[0] - p[0], q[1] - p[1], q[2] - p[2]];
    const [vx, vy, vz] = [r[0] - p[0], r[1] - p[1], r[2] - p[2]];
    const normal = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx] as const;
    const length = Math.hypot(...normal);
    if (length < 1e-9) return this;
    const unit: Point = [normal[0] / length, normal[1] / length, normal[2] / length];
    const spots = uv ?? ([[a[0], a[1]], [b[0], b[1]], [c[0], c[1]]] as const);
    [p, q, r].forEach((corner, i) => this.corner(corner, spots[i]!, unit, surface));
    return this;
  }

  quad(a: Point, b: Point, c: Point, d: Point, surface: Surface, uv?: readonly [Flat, Flat, Flat, Flat]): this {
    this.triangle(a, b, c, surface, uv && [uv[0], uv[1], uv[2]]);
    return this.triangle(a, c, d, surface, uv && [uv[0], uv[2], uv[3]]);
  }

  /** An upright wall from one point of the ground to another, seen from its right side. The pattern starts `along` metres in. */
  wall([ax, ay]: Flat, [bx, by]: Flat, low: number, high: number, surface: Surface, along = 0): this {
    const length = Math.hypot(bx - ax, by - ay);
    return this.quad([ax, ay, low], [bx, by, low], [bx, by, high], [ax, ay, high], surface,
      [[along, 0], [along + length, 0], [along + length, high - low], [along, high - low]]);
  }

  /** Walls around a ring that runs anticlockwise, with a flat top that is convex enough to fan out from its first corner. */
  prism(ring: readonly Flat[], low: number, high: number, sides: Surface, top: Surface | null = sides): this {
    let along = 0;
    ring.forEach((from, i) => {
      const to = ring[(i + 1) % ring.length]!;
      this.wall(from, to, low, high, sides, along);
      along += Math.hypot(to[0] - from[0], to[1] - from[1]);
    });
    if (top) this.lid(ring, high, top);
    return this;
  }

  lid(ring: readonly Flat[], z: number, surface: Surface): this {
    for (let i = 1; i + 1 < ring.length; i++) {
      const [a, b, c] = [ring[0]!, ring[i]!, ring[i + 1]!];
      this.triangle([a[0], a[1], z], [b[0], b[1], z], [c[0], c[1], z], surface);
    }
    return this;
  }

  /** A box around a middle, `width` along x and `depth` along y. */
  box(x: number, y: number, width: number, depth: number, low: number, high: number, sides: Surface, top: Surface | null = sides): this {
    return this.prism(rectangle(x, y, width, depth), low, high, sides, top);
  }

  /** A roof with its ridge along y, over a box. `over` is how far it hangs out. */
  gable(x: number, y: number, width: number, depth: number, low: number, rise: number, roof: Surface, ends: Surface, over = 0.6): this {
    const [w, d] = [width / 2 + over, depth / 2 + over];
    const slope = Math.hypot(w, rise);
    const drop = (rise * over) / w;
    for (const side of [1, -1]) {
      const [near, far] = side === 1 ? [-d, d] : [d, -d];
      this.quad([x + side * w, y + near, low - drop], [x + side * w, y + far, low - drop], [x, y + far, low + rise], [x, y + near, low + rise], roof,
        [[0, 0], [2 * d, 0], [2 * d, slope], [0, slope]]);
      this.triangle([x + side * w, y + side * d, low - drop], [x - side * w, y + side * d, low - drop], [x, y + side * d, low + rise], ends);
    }
    return this;
  }

  /** The same with its ridge along x. */
  gableAcross(x: number, y: number, width: number, depth: number, low: number, rise: number, roof: Surface, ends: Surface, over = 0.6): this {
    const [w, d] = [width / 2 + over, depth / 2 + over];
    const slope = Math.hypot(d, rise);
    const drop = (rise * over) / d;
    for (const side of [1, -1]) {
      this.quad([x + side * w, y + side * d, low - drop], [x - side * w, y + side * d, low - drop], [x - side * w, y, low + rise], [x + side * w, y, low + rise], roof,
        [[0, 0], [2 * w, 0], [2 * w, slope], [0, slope]]);
      this.triangle([x + side * w, y - side * d, low - drop], [x + side * w, y + side * d, low - drop], [x + side * w, y, low + rise], ends);
    }
    return this;
  }

  /** A roof that slopes up from all four sides. */
  hip(x: number, y: number, width: number, depth: number, low: number, rise: number, roof: Surface, over = 0.6): this {
    const [w, d] = [width / 2 + over, depth / 2 + over];
    const [rx, ry] = w > d ? [w - d, 0] : [0, d - w];
    const slope = Math.hypot(Math.min(w, d), rise);
    const ring = rectangle(x, y, 2 * w, 2 * d);
    const ridge = ring.map(([px, py]): Flat => [x + Math.sign(px - x) * rx, y + Math.sign(py - y) * ry]);
    ring.forEach((from, i) => {
      const j = (i + 1) % 4;
      const [to, up, beside] = [ring[j]!, ridge[j]!, ridge[i]!];
      const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
      this.quad([...from, low], [...to, low], [...up, low + rise], [...beside, low + rise], roof, [[0, 0], [length, 0], [length, slope], [0, slope]]);
    });
    return this;
  }

  /** A round wall that can narrow towards the top, or a part of one between two angles in degrees, anticlockwise from x. */
  round(x: number, y: number, low: number, high: number, r0: number, r1: number, surface: Surface, sides = 24, [from, to] = [0, 360] as readonly [number, number]): this {
    const spot = (i: number, r: number, z: number): Point => {
      const angle = ((from + ((to - from) * i) / sides) * Math.PI) / 180;
      return [x + r * Math.cos(angle), y + r * Math.sin(angle), z];
    };
    const step = (((to - from) / sides) * Math.PI * Math.max(r0, r1)) / 180;
    const slope = Math.hypot(high - low, r1 - r0);
    for (let i = 0; i < sides; i++) {
      this.quad(spot(i, r0, low), spot(i + 1, r0, low), spot(i + 1, r1, high), spot(i, r1, high), surface,
        [[i * step, 0], [(i + 1) * step, 0], [(i + 1) * step, slope], [i * step, slope]]);
    }
    return this;
  }

  disc(x: number, y: number, z: number, r: number, surface: Surface, sides = 24): this {
    return this.lid(circle(x, y, r, sides), z, surface);
  }

  /** A dome on a circle, `rise` high. `open` leaves a hole of that radius at the top. */
  dome(x: number, y: number, low: number, r: number, rise: number, surface: Surface, { sides = 24, rings = 6, open = 0, range = [0, 360] as readonly [number, number] } = {}): this {
    const end = Math.acos(Math.min(1, open / r));
    for (let i = 0; i < rings; i++) {
      const [a, b] = [(end * i) / rings, (end * (i + 1)) / rings];
      this.round(x, y, low + rise * Math.sin(a), low + rise * Math.sin(b), r * Math.cos(a), r * Math.cos(b), surface, sides, range);
    }
    return this;
  }

  column(x: number, y: number, low: number, height: number, surface: Surface, radius = height / 19): this {
    return this.round(x, y, low, low + height, radius, radius * 0.87, surface, 7);
  }
}

/** Anticlockwise from the back left. */
export function rectangle(x: number, y: number, width: number, depth: number): Flat[] {
  const [w, d] = [width / 2, depth / 2];
  return [[x - w, y - d], [x + w, y - d], [x + w, y + d], [x - w, y + d]];
}

export function circle(x: number, y: number, r: number, sides: number): Flat[] {
  return Array.from({ length: sides }, (_, i): Flat => {
    const angle = (i / sides) * 2 * Math.PI;
    return [x + r * Math.cos(angle), y + r * Math.sin(angle)];
  });
}

/** Points on an oval with its long side along y. */
export function oval(length: number, width: number, sides: number): Flat[] {
  return Array.from({ length: sides }, (_, i): Flat => {
    const angle = (i / sides) * 2 * Math.PI;
    return [(width / 2) * Math.cos(angle), (length / 2) * Math.sin(angle)];
  });
}

/** The same numbers between 0 and 1 for the same seed. */
export function dice(seed: number): () => number {
  let state = (Math.imul(seed, 2654435761) ^ 0x9e3779b9) >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), state | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
