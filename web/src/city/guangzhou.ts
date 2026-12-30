// Solids for two things of Guangzhou that no other city has: the Canton Tower, a twisted net of steel tubes, and the eight-sided
// memorial hall of Sun Yat-sen. landmarks.ts calls them. Sizes are those of the recipe in content/guangzhou/landmarks.yaml.

import { dian } from './beijing';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Point = readonly [number, number, number];

const STEEL: Surface = { material: MATERIAL.plain, colour: [206, 210, 214] };
const FLOORS: Surface = { ...S.glass, colour: [120, 140, 152] };
/** The tubes of the net, and how far they turn around the axis on their way up, which draws the waist in. */
const TUBES = 24;
const TWIST = (130 * Math.PI) / 180;
/** The top oval against the one at the foot. */
const NARROWER = 0.675;
/** The floors behind the net: from and to, as shares of its height. */
const PODS = [[0, 0.07], [0.185, 0.255], [0.324, 0.37], [0.736, 0.782], [0.83, 0.985]] as const;

/**
 * The Canton Tower. Straight tubes run from an oval at the foot, `width` by `depth`, to a smaller one at `height` that is turned
 * against it, so that they close to a waist about two thirds up. Rings hold them, a shaft of concrete stands inside, and the mast
 * ends at `top`.
 */
export function canton(out: Solids, { width, depth, height, top }: Of<'canton'>): void {
  const spot = (i: number, share: number, inwards = 1): Point => {
    const a = (i / TUBES) * 2 * Math.PI;
    const b = a + TWIST;
    const [x0, y0, x1, y1] = [(Math.cos(a) * width) / 2, (Math.sin(a) * depth) / 2, (Math.cos(b) * width * NARROWER) / 2, (Math.sin(b) * depth * NARROWER) / 2];
    return [(x0 + (x1 - x0) * share) * inwards, (y0 + (y1 - y0) * share) * inwards, height * share];
  };
  // Both sides of a band between two points, `high` metres high, or `wide` metres across where it stands.
  const band = (a: Point, b: Point, dx: number, dy: number, dz: number) => {
    const [p, q, r, s]: Point[] = [[a[0] - dx, a[1] - dy, a[2] - dz], [b[0] - dx, b[1] - dy, b[2] - dz], [b[0] + dx, b[1] + dy, b[2] + dz], [a[0] + dx, a[1] + dy, a[2] + dz]];
    out.quad(p!, q!, r!, s!, STEEL).quad(q!, p!, s!, r!, STEEL);
  };
  const parts = 6;
  for (let i = 0; i < TUBES; i++) {
    for (let k = 0; k < parts; k++) {
      const [a, b] = [spot(i, k / parts), spot(i, (k + 1) / parts)];
      const length = Math.hypot(a[0], a[1]);
      // Across the view from outside, and out from the axis.
      band(a, b, (-a[1] / length) * 0.9, (a[0] / length) * 0.9, 0);
      band(a, b, (a[0] / length) * 0.9, (a[1] / length) * 0.9, 0);
    }
  }
  const rings = 30;
  for (let k = 1; k <= rings; k++) {
    for (let i = 0; i < TUBES; i++) band(spot(i, k / rings), spot(i + 1, k / rings), 0, 0, k === rings ? 1.4 : 0.45);
  }
  // The shaft, and the floors in their groups.
  out.round(0, 0, -2, height * 0.99, 7.5, 7.5, S.concrete, 14);
  const glass = patterned(FLOORS, MATERIAL.windows, 3, 5);
  for (const [from, to] of PODS) {
    const slices = Math.max(1, Math.round((to - from) / 0.05));
    for (let k = 0; k < slices; k++) {
      const [low, high] = [from + ((to - from) * k) / slices, from + ((to - from) * (k + 1)) / slices];
      for (let i = 0; i < TUBES; i++) out.quad(spot(i, low, 0.86), spot(i + 1, low, 0.86), spot(i + 1, high, 0.86), spot(i, high, 0.86), glass, [[0, 0], [6, 0], [6, 20], [0, 20]]);
    }
    const lid = Array.from({ length: TUBES }, (_, i) => spot(i, to, 0.86));
    for (let i = 1; i + 1 < TUBES; i++) out.triangle(lid[0]!, lid[i]!, lid[i + 1]!, S.concrete);
  }
  // The mast.
  const mast = top - height;
  out.box(0, 0, 11, 11, height, height + mast * 0.2, patterned(STEEL, MATERIAL.lattice, 2.5, 2.5));
  out.box(0, 0, 7, 7, height + mast * 0.2, height + mast * 0.5, patterned(STEEL, MATERIAL.lattice, 2, 2));
  out.round(0, 0, height + mast * 0.5, height + mast * 0.8, 1.7, 1.3, STEEL, 8).round(0, 0, height + mast * 0.8, top, 0.9, 0.3, STEEL, 6);
}

/** The Sun Yat-sen Memorial Hall: a hall of eight sides under a steep roof of blue tiles, `width` across, with a porch on each side. */
export function zhongshan(out: Solids, { width, height }: Of<'zhongshan'>): void {
  const wall = patterned({ ...S.plaster, colour: [214, 196, 160] }, MATERIAL.windows, 5, 6);
  const blue: Surface = { material: MATERIAL.tiles, colour: [44, 84, 142] };
  const red: Surface = { material: MATERIAL.plain, colour: [150, 58, 44] };
  const turned = [22.5, 382.5] as const;
  out.box(0, 0, width * 1.12, width * 1.12, -2, 1.6, S.marble, S.paving);
  const r = width * 0.4;
  const eaves = height * 0.5;
  out.round(0, 0, 1.6, eaves, r, r, wall, 8, turned);
  out.round(0, 0, eaves - 2, eaves + 0.2, r + 0.5, r + 0.5, red, 8, turned);
  // The roof rises gently from the eaves and then steeply to its point.
  out.round(0, 0, eaves - 0.8, eaves + height * 0.14, r + 3.5, r * 0.68, blue, 8, turned).round(0, 0, eaves + height * 0.14, height * 0.95, r * 0.68, 1.2, blue, 8, turned);
  out.round(0, 0, height * 0.94, height, 1.5, 0.4, S.gold, 10);
  // The porches: the front one is the widest and has two roofs.
  for (const [x, y, w, d, high, tiers] of [[0, 1, 0.56, 0.26, 0.56, 2], [0, -1, 0.5, 0.2, 0.5, 1], [1, 0, 0.2, 0.46, 0.46, 1], [-1, 0, 0.2, 0.46, 0.46, 1]] as const) {
    const back = out.shift((x * width * (1 - w)) / 2, (y * width * (1 - d)) / 2, 1.6);
    dian(out, { kind: 'dian', width: w * width, depth: d * width, height: high * height - 1.6, roof: x ? 'hip' : 'gable', eaves: tiers, tiles: 'blue' }, 'whole');
    back();
  }
}
