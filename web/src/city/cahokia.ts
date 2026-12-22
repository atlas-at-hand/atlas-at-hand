// Solids for Cahokia and St. Louis that no other city has: mounds of earth with their temples of thatch, circles of posts,
// halls of poles and thatch, the Gateway Arch, the Eads Bridge, steamboats and a water tower in the shape of a bottle.
// landmarks.ts calls them. Sizes are those of the recipe in content/cahokia/landmarks.yaml.

import { bar, loft } from './london';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { circle, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [x: number, y: number];

const plain = (colour: readonly [number, number, number]): Surface => ({ material: MATERIAL.plain, colour });
/** The dark clay that capped a mound, its trodden top, and the grass that has grown over it since. */
const CLAY = plain([112, 92, 70]);
const TOP = plain([158, 134, 100]);
const TURF: Surface = { material: MATERIAL.grass, colour: [108, 124, 70] };
/** Walls of poles daubed with clay, and steep roofs of prairie grass. */
const DAUB = plain([176, 142, 100]);
const THATCH: Surface = { material: MATERIAL.thatch, colour: [168, 142, 92] };
const POST = plain([122, 82, 58]);
const OCHRE = plain([164, 78, 56]);
const STEEL = plain([204, 209, 214]);
const IRON = plain([112, 116, 118]);
const GRANITE: Surface = { material: MATERIAL.blocks, colour: [170, 160, 146] };
const LOG_STEPS: Surface = { material: MATERIAL.seats, colour: [140, 114, 84], a: 0, b: 0 };

/** How many metres a side of a mound runs in for each metre that it rises, when new and when worn. */
const [STEEP, WORN] = [1.25, 2];
/** How far the top of a landmark's mound may narrow, as a share of its foot. */
const LEAST = 0.24;

/** A slope between two rectangles, given by their middles and sides. */
function slope(out: Solids, [x0, y0, w0, d0]: readonly number[], low: number, [x1, y1, w1, d1]: readonly number[], high: number, side: Surface, top: Surface | null): void {
  const [foot, head] = [rectangle(x0!, y0!, w0!, d0!), rectangle(x1!, y1!, w1!, d1!)];
  foot.forEach((a, i) => {
    const j = (i + 1) % 4;
    out.quad([...a, low], [...foot[j]!, low], [...head[j]!, high], [...head[i]!, high], side);
  });
  if (top) out.lid(head, high, top);
}

/** A house of poles and thatch: walls set in trenches and daubed, under a steep hipped roof that ends in a crest. */
function house(out: Solids, x: number, y: number, [w, d, h]: readonly [number, number, number], low: number): void {
  const eaves = Math.min(h * 0.38, 5);
  out.box(x, y, w, d, low - 0.5, low + eaves, DAUB, null);
  out.hip(x, y, w, d, low + eaves, h - eaves, THATCH, Math.min(1.2, h * 0.08));
  out.box(x, y + d / 2 + 0.06, Math.min(2.4, w * 0.2), 0.12, low, low + Math.min(eaves * 0.8, 2.6), S.dark, null);
}

/** A ring of posts, not one touching the next, around a rectangle. */
function fence(out: Solids, x: number, y: number, w: number, d: number, low: number, high: number): void {
  const ring = rectangle(x, y, w, d);
  ring.forEach(([ax, ay], i) => {
    const [bx, by] = ring[(i + 1) % 4]!;
    // An opening in the middle of the front.
    const parts = i === 2 ? [[0, 0.42], [0.58, 1]] : [[0, 1]];
    for (const [s, e] of parts as [number, number][]) {
      const at = (t: number): Flat => [ax + (bx - ax) * t, ay + (by - ay) * t];
      out.wall(at(s), at(e), low, high, { ...S.wood, colour: [128, 98, 70] }).wall(at(e), at(s), low, high, { ...S.wood, colour: [128, 98, 70] });
    }
  });
}

/**
 * A mound of earth: a `platform` with a flat top, a `cone`, or a `ridge` like a roof with its long side along the front.
 * `terraces` are the blocks of a mound of several levels: x, y, width and depth at the foot, and the height of its top.
 * A `ramp` that wide climbs the front. `hall` is a house of thatch on the highest top (width, depth and height), with a
 * `fence` of posts around it. Under `grass` the edges are worn and the houses gone.
 */
export function earthwork(out: Solids, shape: Of<'earthwork'>, look: Look): void {
  const { width, depth, height, form, terraces, ramp, hall, fence: fenced } = shape;
  const worn = look === 'grass' || look === 'ruin';
  const [side, top] = worn ? [TURF, TURF] : [CLAY, TOP];
  if (form === 'cone') {
    const r = Math.min(width, depth) / 2;
    const stretch = [width / 2 / r, depth / 2 / r] as const;
    const ring = (share: number): Flat[] => circle(0, 0, r * share, 28).map(([x, y]): Flat => [x * stretch[0], y * stretch[1]]);
    const levels = (worn ? [[1, -1.5], [0.8, 0.26], [0.55, 0.62], [0.3, 0.88], [0.12, 1]] : [[1, -1.5], [0.98, 0.02], [0.1, 1]]) as [number, number][];
    for (let i = 1; i < levels.length; i++) {
      const [[s0, z0], [s1, z1]] = [levels[i - 1]!, levels[i]!];
      const [a, b] = [ring(s0), ring(s1)];
      a.forEach((p, k) => {
        const j = (k + 1) % a.length;
        out.quad([...p, z0 < 0 ? z0 : z0 * height], [...a[j]!, z0 < 0 ? z0 : z0 * height], [...b[j]!, z1 * height], [...b[k]!, z1 * height], side);
      });
    }
    out.lid(ring(levels.at(-1)![0]), height, top);
    return;
  }
  if (form === 'ridge') {
    const run = Math.min(depth * 0.5, height * STEEP * 1.4);
    slope(out, [0, 0, width, depth], -1.5, [0, 0, width - 0.4, depth - 0.4], 0, side, null);
    const crest = width - 2 * run;
    slope(out, [0, 0, width - 0.4, depth - 0.4], 0, [0, 0, worn ? crest * 0.9 : crest, worn ? depth * 0.12 : 0.6], height, side, top);
    return;
  }
  const blocks = terraces ?? [[0, 0, width, depth, height] as [number, number, number, number, number]];
  // One slope for all blocks, or the steep side of a small one would cut through the gentle side of the large one below it.
  const lean = Math.min(worn ? WORN : STEEP, ...blocks.map(([, , w, d, z]) => (Math.min(w, d) * (1 - LEAST)) / 2 / z));
  let peak: readonly number[] = [0, 0, width, depth, height];
  let highest = -Infinity;
  // Each block stands on what is lower around it, so the slopes of the lower ones run into it.
  for (const [x, y, w, d, z] of blocks) {
    const inset = z * lean;
    const head = [x, y, w - 2 * inset, d - 2 * inset] as const;
    slope(out, [x, y, w + 3, d + 3], -1.5, head, z, side, top);
    if (z > highest) [peak, highest] = [[...head, z], z];
  }
  const [px, py, pw, pd, pz] = peak as [number, number, number, number, number];
  if (ramp && !worn) {
    // A ramp of logs and earth in front of the lowest block that faces front.
    const [fx, fy, , fd, fz] = blocks.reduce((a, b) => (b[1] + b[3] / 2 > a[1] + a[3] / 2 ? b : a));
    const edge = fy + fd / 2;
    const inset = fz * lean;
    const [y0, y1] = [edge + fz * 0.9, edge - inset];
    out.quad([fx + ramp / 2, y0, 0], [fx - ramp / 2, y0, 0], [fx - ramp / 2, y1, fz + 0.1], [fx + ramp / 2, y1, fz + 0.1], LOG_STEPS, [[0, 0], [ramp, 0], [ramp, y0 - y1], [0, y0 - y1]]);
    out.triangle([fx + ramp / 2, y1, 0], [fx + ramp / 2, y0, 0], [fx + ramp / 2, y1, fz], side);
    out.triangle([fx - ramp / 2, y0, 0], [fx - ramp / 2, y1, 0], [fx - ramp / 2, y1, fz], side);
  }
  if (hall && !worn) {
    const back = Math.max(0, (pd - hall[1]) / 2 - 3) * 0.6;
    house(out, px, py - back, hall, pz);
    if (fenced) fence(out, px, py, pw - 1.5, pd - 1.5, pz - 0.2, pz + 3);
  }
}

/** A circle of `posts` upright posts of red cedar, `diameter` across, with one near its middle, `off` metres to the right of it. */
export function henge(out: Solids, { diameter, posts, height, off = 0 }: Of<'henge'>): void {
  for (let i = 0; i < posts; i++) {
    const angle = (i / posts) * 2 * Math.PI;
    const [x, y] = [(Math.cos(angle) * diameter) / 2, (Math.sin(angle) * diameter) / 2];
    out.round(x, y, -1, height, 0.36, 0.3, OCHRE, 7).disc(x, y, height, 0.3, POST, 7);
  }
  out.round(off, 0, -1, height * 1.4, 0.45, 0.38, OCHRE, 7).disc(off, 0, height * 1.4, 0.38, POST, 7);
}

/** A great house of poles and thatch: long with a hipped roof, or `round` under a cone, as the council houses and sweat lodges were. `count` stand in a row along the front. */
export function thatched(out: Solids, { width, depth, height, round, count = 1 }: Of<'thatched'>): void {
  const one = width / count;
  for (let i = 0; i < count; i++) {
    const x = -width / 2 + one * (i + 0.5);
    if (!round) {
      house(out, x, 0, [one * (count > 1 ? 0.7 : 1), depth, height], 0);
      continue;
    }
    const r = Math.min(one * (count > 1 ? 0.7 : 1), depth) / 2;
    const eaves = Math.min(height * 0.32, 3.4);
    out.round(x, 0, -1, eaves, r, r, DAUB, 20);
    out.round(x, 0, eaves - 0.3, height, r + 0.9, 0.3, THATCH, 20);
    out.box(x, r, Math.min(2, r * 0.4), 0.3, 0, Math.min(eaves * 0.8, 2.2), S.dark);
  }
}

/** One big post set in the ground, as in the plazas. */
export function post(out: Solids, { diameter, height }: Of<'post'>): void {
  out.round(0, 0, -1, height, diameter / 2, diameter * 0.42, OCHRE, 9).disc(0, 0, height, diameter * 0.42, POST, 9);
}

/**
 * The Gateway Arch: a weighted catenary of stainless steel, as wide as it is high, whose section is a triangle with its
 * point inwards, `foot` wide at the ground and a third of that at the top. `built` is the share of its height that
 * stands on each side while it is built.
 */
export function catenary(out: Solids, { width, height, foot, built = 1 }: Of<'catenary'>): void {
  const tip = foot * 0.315;
  // The middle line of the arch, between the middles of its feet and of its top.
  const [half, rise] = [width / 2 - foot * 0.42, height - tip * 0.5];
  const sag = 3.0022;
  const line = (t: number): Flat => {
    // `t` runs from one foot over the top to the other.
    const x = half * Math.sin((t * Math.PI) / 2);
    return [x, rise * (1 - (Math.cosh((sag * x) / half) - 1) / (Math.cosh(sag) - 1))];
  };
  const steps = 72;
  const section = (t: number): [readonly [number, number, number], readonly [number, number, number], readonly [number, number, number]] => {
    const [x, z] = line(t);
    const [x0, z0] = line(Math.max(-1, t - 0.004));
    const [x1, z1] = line(Math.min(1, t + 0.004));
    const long = Math.hypot(x1 - x0, z1 - z0) || 1;
    // Outwards, away from the space under the arch.
    const [nx, nz] = [-(z1 - z0) / long, (x1 - x0) / long];
    const size = foot + (tip - foot) * Math.max(0, z / rise);
    const deep = size * 0.866;
    const at = (away: number, y: number) => [x + nx * away, y, Math.max(-2, z + nz * away)] as const;
    return [at(-deep * 0.6, 0), at(deep * 0.4, size / 2), at(deep * 0.4, -size / 2)];
  };
  for (let i = 0; i < steps; i++) {
    const [s, e] = [-1 + (2 * i) / steps, -1 + (2 * (i + 1)) / steps];
    if (Math.min(line(s)[1], line(e)[1]) > rise * built && built < 1) continue;
    const [a, b] = [section(s), section(e)];
    for (let k = 0; k < 3; k++) {
      const j = (k + 1) % 3;
      out.quad(a[j]!, a[k]!, b[k]!, b[j]!, STEEL);
    }
    if (built < 1 && Math.max(line(s)[1], line(e)[1]) >= rise * built * 0.97) {
      out.triangle(b[0], b[1], b[2], IRON).triangle(b[2], b[1], b[0], IRON).triangle(a[0], a[1], a[2], IRON).triangle(a[2], a[1], a[0], IRON);
    }
  }
}

/**
 * A bridge on arches of steel under its road, as Eads built it: `spans` arches between piers of stone, the road `deck`
 * above the water and the railway on a floor below it. Its front looks along it.
 */
export function deckarch(out: Solids, { length, spans, width, deck, rise, approach = 0 }: Of<'deckarch'>): void {
  const span = length / spans;
  const rail = deck - 6.5;
  const road = { ...S.paving, colour: [150, 144, 134] } as Surface;
  out.box(0, 0, width, length + approach * 2, deck - 1.2, deck, IRON, road);
  out.box(0, 0, width * 0.8, length, rail - 0.8, rail, IRON);
  for (let i = 0; i <= spans; i++) {
    const y = i * span - length / 2;
    const thick = i === 0 || i === spans ? 12 : 9;
    out.box(0, y, width + 5, thick, -10, deck - 1.2, GRANITE);
    out.box(0, y, width + 7, thick + 2, deck - 1.2, deck + 1, GRANITE);
  }
  const panels = 18;
  for (let i = 0; i < spans; i++) {
    const start = i * span - length / 2 + 5;
    const free = span - 10;
    const arc = (t: number) => rail - 1.5 - rise + rise * 4 * t * (1 - t);
    for (const x of [-width * 0.42, -width * 0.14, width * 0.14, width * 0.42]) {
      for (let k = 0; k < panels; k++) {
        const [s, e] = [k / panels, (k + 1) / panels];
        const [ys, ye] = [start + s * free, start + e * free];
        // Two tubes one over the other, with braces between them.
        for (const up of [0, 3.4]) bar(out, [x, ys, arc(s) + up - 1.7], [x, ye, arc(e) + up - 1.7], 0.6, IRON);
        bar(out, [x, ys, arc(s) - 1.7], [x, ye, arc(e) + 1.7], 0.25, IRON);
        bar(out, [x, ys, arc(s) + 1.7], [x, ys + 0.01, deck - 1.2], 0.3, IRON);
      }
    }
  }
  // The approaches run on arches of stone.
  if (approach) {
    const arches = patterned(GRANITE, MATERIAL.openArcade, 11, deck);
    for (const y of [-1, 1]) out.box(0, y * (length / 2 + approach / 2 + 6), width, approach - 12, -3, deck - 1.2, arches, null);
  }
}

/** A steamboat of the Mississippi: a flat hull, two or three decks with galleries, a pilot house, two tall chimneys, and a wheel on each side or at the `stern`. */
export function steamboat(out: Solids, { width, depth, height, stern }: Of<'steamboat'>): void {
  const white = patterned({ ...S.marble, colour: [238, 234, 224] }, MATERIAL.colonnade, 3, 3.2);
  const deck = plain([222, 214, 198]);
  const hull = (z: number, s: number): Flat[] => ([[0.1, 0.5], [-0.1, 0.5], [-0.5, 0.3], [-0.5, -0.46], [-0.4, -0.5], [0.4, -0.5], [0.5, -0.46], [0.5, 0.3]] as Flat[]).map(([x, y]) => [x * width * s, y * depth * (z < 0 ? 0.97 : 1)]);
  loft(out, [[-1.5, hull(-1, 0.86)], [1.3, hull(1, 1)]], plain([92, 58, 48]), deck);
  const step = (height * 0.42) / 2;
  out.box(0, -depth * 0.04, width * 0.92, depth * 0.76, 1.3, 1.3 + step, white, deck);
  out.box(0, -depth * 0.05, width * 0.84, depth * 0.66, 1.3 + step, 1.3 + 2 * step, white, deck);
  out.box(0, 0, width * 0.36, depth * 0.3, 1.3 + 2 * step, 1.3 + 2.6 * step, white, deck);
  out.box(0, depth * 0.08, width * 0.26, width * 0.26, 1.3 + 2.6 * step, 1.3 + 3.3 * step, white, S.dark);
  for (const x of [-0.24, 0.24]) {
    out.round(x * width, depth * 0.2, 1.3, height, width * 0.045, width * 0.045, S.dark, 9);
    out.round(x * width, depth * 0.2, height - 0.9, height, width * 0.07, width * 0.09, S.dark, 9);
  }
  const red = plain([168, 58, 46]);
  if (stern) {
    const r = height * 0.16;
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI;
      const [c, s] = [Math.cos(a) * r, Math.sin(a) * r];
      out.quad([-width * 0.36, -depth * 0.5 - r - c, r + 0.4 - s], [width * 0.36, -depth * 0.5 - r - c, r + 0.4 - s], [width * 0.36, -depth * 0.5 - r + c, r + 0.4 + s], [-width * 0.36, -depth * 0.5 - r + c, r + 0.4 + s], red);
      out.quad([width * 0.36, -depth * 0.5 - r - c, r + 0.4 - s], [-width * 0.36, -depth * 0.5 - r - c, r + 0.4 - s], [-width * 0.36, -depth * 0.5 - r + c, r + 0.4 + s], [width * 0.36, -depth * 0.5 - r + c, r + 0.4 + s], red);
    }
    return;
  }
  // The boxes over the side wheels.
  for (const side of [-1, 1]) {
    const r = height * 0.26;
    out.box(side * width * 0.58, -depth * 0.02, width * 0.18, r * 2, 0.4, r * 0.9, white, deck);
    out.box(side * width * 0.58, -depth * 0.02, width * 0.18, r * 1.3, r * 0.9, r * 1.5, white, deck);
  }
}

/** A water tank in the shape of a bottle of catsup, on a tower of steel legs. */
export function bottle(out: Solids, { diameter, height, legs }: Of<'bottle'>): void {
  const r = diameter / 2;
  for (const [x, y] of circle(0, 0, r * 0.95, 8)) bar(out, [x, y, 0], [x * 0.94, y * 0.94, legs], 0.5, S.lead);
  for (const z of [legs * 0.33, legs * 0.66]) out.round(0, 0, z, z + 0.4, r * 0.95, r * 0.95, S.lead, 8);
  out.round(0, 0, -1, legs, r * 0.14, r * 0.14, S.lead, 8);
  const long = height - legs;
  const label = plain([236, 226, 206]);
  const red = plain([170, 44, 36]);
  for (const [a, b, r0, r1, skin] of [[0, 0.06, 0.8, 1, red], [0.06, 0.14, 1, 1, red], [0.14, 0.44, 1, 1, label], [0.44, 0.52, 1, 0.94, red], [0.52, 0.78, 0.94, 0.42, red], [0.78, 0.9, 0.42, 0.36, red], [0.9, 1, 0.46, 0.46, label]] as const) {
    out.round(0, 0, legs + a * long, legs + b * long, r * r0, r * r1, skin, 20);
  }
  out.disc(0, 0, height, r * 0.46, label, 20);
}
