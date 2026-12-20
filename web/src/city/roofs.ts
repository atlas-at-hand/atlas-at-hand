// Pitched roofs over a landmark's outline, for the `roof` of a facade or an outline when it is a Pitched (model.ts). The outline
// is cut into rectangles on the axes its walls follow, as castle wings are, and each rectangle is a wing with its ridge along its
// length. A wing that runs into another reaches on into that one's roof, so the two meet in a valley. Parts that are not made
// of rectangles, such as round towers and slanting walls, keep the flat top under the roof.

import { colour, MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Pitched, RoofColour } from './model';
import type { Point, Solids } from './solids';

type Flat = readonly [x: number, y: number];

/** Roofs of clay tiles, slate, lead, copper gone green, and iron painted grey, green or red, as the facades of St Petersburg have. */
export const ROOF_COLOURS = {
  tiles: S.tiles,
  slate: S.slate,
  lead: S.lead,
  copper: { ...S.slate, colour: [108, 150, 128] },
  iron: { ...S.lead, colour: [122, 124, 122] },
  green: { ...S.lead, colour: [88, 124, 102] },
  red: { ...S.lead, colour: [146, 82, 66] },
} satisfies Record<RoofColour, Surface>;

/** The roof's surface: a named one, or plain sheets in a colour "#rrggbb", with dormers where it has them. */
export function roofSurface(roof: Pitched, fallback: Surface): Surface {
  const base = roof.colour === undefined ? fallback : roof.colour.startsWith('#') ? { material: MATERIAL.plain, colour: colour(roof.colour) } : ROOF_COLOURS[roof.colour as RoofColour];
  return roof.dormers ? { ...base, material: MATERIAL.zinc } : base;
}

/** A rectangle on the outline's own axes: from `u0` to `u1` along u and from `v0` to `v1` along v. */
interface Box {
  u0: number;
  u1: number;
  v0: number;
  v1: number;
}

/**
 * A wing: its rectangle, whether its ridge runs along u, and for each end how far its roof reaches on past it into the wing it
 * runs into, and whether it ends there inside that wing's roof or with an end of its own.
 */
export interface Wing extends Box {
  alongU: boolean;
  reach: [number, number];
  inside: [boolean, boolean];
}

/** Walls within this many degrees of the axes count as square to them. */
const SQUARE = 15;
/** Walls closer than this many metres are one line, so that small steps and buttresses do not cut the wings. */
const SNAP = 1;
/** How many metres of wall make a line. */
const LINE = 3;
/** How much of a cell the outline must cover for the cell to be roofed. */
const FULL = 0.85;
/** Wings narrower or smaller than this keep the flat top. */
const NARROW = 4;
const SMALL = 30;
/** How far a wing that ends inside another is lowered, so that where their roofs lie in one plane the other's is drawn. */
const LOWER = 0.15;
/** How far the eaves hang out. */
const OVER = 0.4;

/** The angle of the axes that most of the walls follow, in radians from x, as the mean of four times each wall's angle. */
function axesOf(parts: readonly (readonly Flat[])[]): number {
  let [c, s] = [0, 0];
  for (const ring of parts) {
    ring.forEach((a, i) => {
      const b = ring[(i + 1) % ring.length]!;
      const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
      const angle = Math.atan2(dy, dx);
      const length = Math.hypot(dx, dy);
      c += length * Math.cos(4 * angle);
      s += length * Math.sin(4 * angle);
    });
  }
  return Math.atan2(s, c) / 4;
}

/** The lines of u (`across` 0) or of v (1) along which walls square to the axes run, each the mean of walls within SNAP of it. */
function linesOf(rings: readonly (readonly Flat[])[], across: 0 | 1): number[] {
  const walls: [at: number, length: number][] = [];
  const slant = Math.sin((SQUARE * Math.PI) / 180);
  for (const ring of rings) {
    ring.forEach((a, i) => {
      const b = ring[(i + 1) % ring.length]!;
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (length > 0.3 && Math.abs(b[across] - a[across]) / length < slant) walls.push([(a[across] + b[across]) / 2, length]);
    });
  }
  walls.sort((a, b) => a[0] - b[0]);
  const lines: number[] = [];
  let group: [number, number][] = [];
  const close = () => {
    const length = group.reduce((sum, [, l]) => sum + l, 0);
    if (length >= LINE) lines.push(group.reduce((sum, [at, l]) => sum + at * l, 0) / length);
    group = [];
  };
  for (const wall of walls) {
    if (group.length && (wall[0] - group[group.length - 1]![0] > SNAP || wall[0] - group[0]![0] > 2 * SNAP)) close();
    group.push(wall);
  }
  if (group.length) close();
  return lines;
}

/** The area of a ring inside a box, by cutting the ring at each of the box's sides in turn. */
function areaIn(ring: readonly Flat[], { u0, u1, v0, v1 }: Box): number {
  let points: Flat[] = [...ring];
  const sides: [0 | 1, number, number][] = [[0, 1, u0], [0, -1, u1], [1, 1, v0], [1, -1, v1]];
  for (const [axis, sign, at] of sides) {
    const kept: Flat[] = [];
    points.forEach((a, i) => {
      const b = points[(i + 1) % points.length]!;
      const [da, db] = [(a[axis] - at) * sign, (b[axis] - at) * sign];
      if (da >= 0) kept.push(a);
      if (da >= 0 !== db >= 0) {
        const f = da / (da - db);
        kept.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]);
      }
    });
    points = kept;
    if (!points.length) return 0;
  }
  let twice = 0;
  points.forEach((a, i) => {
    const b = points[(i + 1) % points.length]!;
    twice += a[0] * b[1] - b[0] * a[1];
  });
  return Math.abs(twice) / 2;
}

/**
 * The wings of an outline, given as its outer ring and its courts, and the angle of the axes they lie on. The outline is cut
 * into cells along the lines its walls follow; the largest rectangle of cells it covers is the first wing, and so on while one
 * is left that is wide and large enough.
 */
export function wings(parts: readonly (readonly Flat[])[]): { angle: number; wings: Wing[] } {
  const angle = axesOf(parts);
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  const rings = parts.map((ring) => ring.map(([x, y]): Flat => [x * cos + y * sin, -x * sin + y * cos]));
  const [us, vs] = [linesOf(rings, 0), linesOf(rings, 1)];
  const free = us.slice(1).map((u1, i) => vs.slice(1).map((v1, j) => {
    const box = { u0: us[i]!, u1, v0: vs[j]!, v1 };
    const covered = areaIn(rings[0]!, box) - rings.slice(1).reduce((sum, ring) => sum + areaIn(ring, box), 0);
    return covered >= FULL * (u1 - us[i]!) * (v1 - vs[j]!);
  }));
  const boxes: Box[] = [];
  for (let n = 0; n < 24; n++) {
    // The largest rectangle of free cells: for each run of rows, the longest run of columns free in all of them.
    let best: { i: [number, number]; j: [number, number]; area: number } | null = null;
    for (let i0 = 0; i0 < free.length; i0++) {
      const open = free[i0]!.map(() => true);
      for (let i1 = i0; i1 < free.length; i1++) {
        const wide = us[i1 + 1]! - us[i0]!;
        let start = -1;
        for (let j = 0; j < open.length; j++) {
          open[j] = open[j]! && free[i1]![j]!;
          if (!open[j]) {
            start = -1;
            continue;
          }
          if (start < 0) start = j;
          const long = vs[j + 1]! - vs[start]!;
          if (wide >= NARROW && long >= NARROW && wide * long > (best?.area ?? SMALL)) best = { i: [i0, i1], j: [start, j], area: wide * long };
        }
      }
    }
    if (!best) break;
    const { i, j } = best;
    for (let a = i[0]; a <= i[1]; a++) for (let b = j[0]; b <= j[1]; b++) free[a]![b] = false;
    boxes.push({ u0: us[i[0]]!, u1: us[i[1] + 1]!, v0: vs[j[0]]!, v1: vs[j[1] + 1]! });
  }
  return { angle, wings: joined(boxes) };
}

type Side = 'u0' | 'u1' | 'v0' | 'v1';
const OPPOSITE: Record<Side, Side> = { u0: 'u1', u1: 'u0', v0: 'v1', v1: 'v0' };

/** How many metres of the side `side` of `a` the box `b` shares, standing beyond it. */
function shared(a: Box, b: Box, side: Side): number {
  if (a[side] !== b[OPPOSITE[side]]) return 0;
  const [lo, hi] = side[0] === 'u' ? ['v0', 'v1'] as const : ['u0', 'u1'] as const;
  return Math.max(0, Math.min(a[hi], b[hi]) - Math.max(a[lo], b[lo]));
}

/**
 * The ridges and the ends of the wings. A ridge runs along the longer side, unless the wing stands against a larger one with
 * most of a long side and with neither end, as a short wing out of the middle of a front does; then it runs into that one.
 */
function joined(boxes: readonly Box[]): Wing[] {
  const sizes = boxes.map((b) => [b.u1 - b.u0, b.v1 - b.v0] as const);
  const alongs = boxes.map((box, k) => {
    const [lu, lv] = sizes[k]!;
    const alongU = lu >= lv;
    const [ends, sides] = alongU ? [['u0', 'u1'], ['v0', 'v1']] as const : [['v0', 'v1'], ['u0', 'u1']] as const;
    const [long, across] = alongU ? [lu, lv] : [lv, lu];
    const held = ends.some((side) => boxes.some((other) => other !== box && shared(box, other, side) >= across / 2));
    const leans = sides.some((side) => boxes.slice(0, k).reduce((sum, other) => sum + shared(box, other, side), 0) >= 0.6 * long);
    return !held && leans ? !alongU : alongU;
  });
  return boxes.map((box, k) => {
    const alongU = alongs[k]!;
    const [lo, hi] = alongU ? ['v0', 'v1'] as const : ['u0', 'u1'] as const;
    const across = box[hi] - box[lo];
    const ends = ([alongU ? 'u0' : 'v0', alongU ? 'u1' : 'v1'] as const).map((side): [number, boolean] => {
      // The wing beyond this end that shares most of it.
      let [best, most] = [-1, 1];
      boxes.forEach((other, n) => {
        const length = n === k ? 0 : shared(box, other, side);
        if (length > most) [best, most] = [n, length];
      });
      // It reaches on only where the other wing is as long as this one is wide, so that its roof stays over walls.
      const other = boxes[best];
      if (!other || box[lo] < other[lo] - 0.5 || box[hi] > other[hi] + 0.5) return [0, false];
      const deep = alongU ? other.u1 - other.u0 : other.v1 - other.v0;
      // Into a wing in line with it, a little; into one across it, to that one's ridge, or across it where this one is wider.
      if (alongs[best] === alongU) return [Math.min(across / 2, deep), true];
      return across <= deep + 0.5 ? [deep / 2, true] : [deep, false];
    });
    return { ...box, alongU, reach: [ends[0]![0], ends[1]![0]], inside: [ends[0]![1], ends[1]![1]] };
  });
}

/**
 * A pitched roof over an outline, as its outer ring and its courts, from walls whose top is at `base`. `wall` is the face of
 * a gable and `trim` the stone of its steps.
 */
export function pitchedRoof(out: Solids, parts: readonly (readonly Flat[])[], base: number, roof: Pitched, surface: Surface, wall: Surface, trim: Surface): void {
  const { angle, wings: all } = wings(parts);
  const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
  const slope = Math.tan(((roof.pitch ?? 45) * Math.PI) / 180);
  for (const wing of all) {
    // Along the wing s, across it t, from its middle line.
    const [s0, s1] = wing.alongU ? [wing.u0, wing.u1] : [wing.v0, wing.v1];
    const [t0, t1] = wing.alongU ? [wing.v0, wing.v1] : [wing.u0, wing.u1];
    const middle = (t0 + t1) / 2;
    const w = (t1 - t0) / 2;
    const at = (s: number, t: number, z: number): Point => {
      const [u, v] = wing.alongU ? [s, middle + t] : [middle + t, s];
      return [u * cos - v * sin, u * sin + v * cos, z];
    };
    const low = base - (wing.inside.some(Boolean) ? LOWER : 0);
    const rise = Math.min(roof.rise ?? Infinity, w * slope);
    const [top, inset] = [low + rise, rise / slope];
    const [eaves, wide] = [low - OVER * slope, w + OVER];
    // Each end: where the roof ends, how it ends, and where its eaves and its top end.
    const ends = ([0, 1] as const).map((e) => {
      const out_ = e ? 1 : -1;
      const end = (e ? s1 : s0) + out_ * wing.reach[e];
      const hip = !wing.inside[e] && roof.kind === 'hipped';
      return { out: out_, end, inside: wing.inside[e], hip, eave: end + (hip ? out_ * OVER : 0), ridge: end - (hip ? out_ * inset : 0) };
    });
    // A wing too short for both its hips: the free end becomes a gable.
    if (ends[1]!.ridge - ends[0]!.ridge < -0.01) for (const end of ends) if (end.hip) Object.assign(end, { hip: false, eave: end.end, ridge: end.end });
    const [a, b] = ends as [(typeof ends)[number], (typeof ends)[number]];
    const middleS = (a.end + b.end) / 2;
    const within = at(middleS, 0, eaves + (top - eaves) * 0.25);
    const face = (points: Point[], skin: Surface, uv: Flat[], inside: Point = within) => {
      const [p, q, r] = [points[0]!, points[1]!, points[points.length - 1]!];
      const normal = [(q[1] - p[1]) * (r[2] - p[2]) - (q[2] - p[2]) * (r[1] - p[1]), (q[2] - p[2]) * (r[0] - p[0]) - (q[0] - p[0]) * (r[2] - p[2]), (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])];
      const centre = [0, 1, 2].map((i) => points.reduce((sum, point) => sum + point[i]!, 0) / points.length);
      const outward = normal[0]! * (centre[0]! - inside[0]) + normal[1]! * (centre[1]! - inside[1]) + normal[2]! * (centre[2]! - inside[2]);
      const [order, spots] = outward < 0 ? [[...points].reverse(), [...uv].reverse()] : [points, uv];
      for (let i = 1; i + 1 < order.length; i++) out.triangle(order[0]!, order[i]!, order[i + 1]!, skin, [spots[0]!, spots[i]!, spots[i + 1]!]);
    };
    const climb = Math.hypot(wide - (w - inset), top - eaves);
    for (const side of [-1, 1]) {
      face([at(a.eave, side * wide, eaves), at(b.eave, side * wide, eaves), at(b.ridge, side * (w - inset), top), at(a.ridge, side * (w - inset), top)], surface,
        [[0, 0], [b.eave - a.eave, 0], [b.ridge - a.eave, climb], [a.ridge - a.eave, climb]]);
    }
    if (w - inset > 0.05) {
      face([at(a.ridge, -(w - inset), top), at(b.ridge, -(w - inset), top), at(b.ridge, w - inset, top), at(a.ridge, w - inset, top)], surface,
        [[0, 0], [b.ridge - a.ridge, 0], [b.ridge - a.ridge, 2 * (w - inset)], [0, 2 * (w - inset)]]);
    }
    /** A gable that rises in steps above the roof, a little thicker than a wall, with a pinnacle on its top. */
    const stepped = (end: number, outward: number): void => {
      const count = Math.max(3, Math.min(9, Math.round(rise / 1.5)));
      const block = (from: number, to: number, half: number, z0: number, z1: number) => {
        const corners = [at(from, -half, z0), at(to, -half, z0), at(to, half, z0), at(from, half, z0), at(from, -half, z1), at(to, -half, z1), at(to, half, z1), at(from, half, z1)];
        const centre = at((from + to) / 2, 0, (z0 + z1) / 2);
        const [deep, high] = [Math.abs(to - from), z1 - z0];
        for (const [i, j, k, l, along] of [[0, 1, 5, 4, deep], [1, 2, 6, 5, 2 * half], [2, 3, 7, 6, deep], [3, 0, 4, 7, 2 * half]] as const) {
          face([corners[i]!, corners[j]!, corners[k]!, corners[l]!], trim, [[0, 0], [along, 0], [along, high], [0, high]], centre);
        }
        face([corners[4]!, corners[5]!, corners[6]!, corners[7]!], trim, [[0, 0], [deep, 0], [deep, 2 * half], [0, 2 * half]], centre);
      };
      const [from, to] = [end - outward * 0.6, end + outward * 0.15];
      for (let k = 0; k < count; k++) {
        block(from, to, w - (rise * k) / count / slope, k ? low + (rise * k) / count : low - 0.5, low + (rise * (k + 1)) / count);
      }
      block(from, to, 0.35, top, top + 1.2);
    };
    for (const end of ends) {
      if (end.hip) {
        const up = Math.hypot(end.ridge - end.eave, top - eaves);
        face([at(end.eave, -wide, eaves), at(end.eave, wide, eaves), at(end.ridge, w - inset, top), at(end.ridge, -(w - inset), top)], surface,
          [[0, 0], [2 * wide, 0], [wide + w - inset, up], [wide - w + inset, up]]);
      } else if (roof.gables === 'stepped' && !end.inside) {
        stepped(end.end, end.out);
      } else {
        face([at(end.end, -w, low), at(end.end, w, low), at(end.end, w - inset, top), at(end.end, -(w - inset), top)], wall,
          [[0, 0], [2 * w, 0], [2 * w - inset, rise], [inset, rise]]);
      }
    }

  }
}
