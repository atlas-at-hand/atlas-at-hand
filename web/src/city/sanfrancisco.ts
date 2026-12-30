// San Francisco's own landmarks: the ships left in Yerba Buena Cove, the row of painted houses on Alamo Square, the
// Transamerica Pyramid and the Sutro Tower. landmarks.ts calls them. Sizes are those of the recipes in
// content/san_francisco/landmarks.yaml.

import { bar, loft, ship } from './london';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Point, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Ring = readonly (readonly [number, number])[];

const square = (side: number): Ring => [[-side / 2, -side / 2], [side / 2, -side / 2], [side / 2, side / 2], [-side / 2, side / 2]];

/** Sailing ships at anchor or laid up, one at each point of the path. They lie as the wind and the crowd left them, so each has its own size and turn. */
export function fleet(out: Solids, { path, depth, heading = 60, spread = 40, bare, single, yachts }: Of<'fleet'>): void {
  path.forEach(([x, y], i) => {
    // Numbers between 0 and 1 that look like chance but are the same in every drawing.
    const chance = (k: number): number => {
      const n = Math.sin((i + 1) * 12.9898 + k * 78.233) * 43758.5453;
      return n - Math.floor(n);
    };
    const long = depth * (0.75 + chance(1) * 0.45);
    const back = out.shift(x, y, 0, heading + (chance(2) - 0.5) * 2 * spread);
    if (yachts) yacht(out, long, chance(3) < 0.7);
    else if (single) trader(out, long);
    else ship(out, { kind: 'ship', width: long * 0.24, depth: long, height: long * (bare ? 0.75 : 0.95), masts: chance(3) < 0.35 ? 2 : 3 });
    back();
  });
}

/** A merchant ship of before the 15th century, `long` metres: a broad hull and one mast with one long yard, its sail furled. */
function trader(out: Solids, long: number): void {
  const [width, height] = [long * 0.29, long * 0.62];
  const sail: Surface = { material: MATERIAL.plain, colour: [214, 204, 180] };
  ship(out, { kind: 'ship', width, depth: long, height, masts: 0 });
  out.round(0, long * 0.04, 0, height, 0.32, 0.18, S.wood, 6).box(0, long * 0.04, width * 2.3, 0.7, height * 0.86, height * 0.92, sail);
  for (const x of [-1, 1]) bar(out, [(x * width) / 2, -long * 0.06, height * 0.16], [0, long * 0.04, height * 0.84], 0.14, S.dark);
}

/** A white boat of today, `long` metres, under one bare mast or with only a cabin. */
function yacht(out: Solids, long: number, mast: boolean): void {
  const hull: Surface = { material: MATERIAL.plain, colour: [236, 237, 234] };
  const glass: Surface = { material: MATERIAL.plain, colour: [70, 86, 98] };
  const [half, high] = [long * 0.15, long * 0.1];
  out.prism([[-half * 0.8, -long / 2], [half * 0.8, -long / 2], [half, long * 0.05], [half * 0.55, long * 0.32], [0, long / 2], [-half * 0.55, long * 0.32], [-half, long * 0.05]], -0.5, high, hull);
  out.box(0, -long * 0.08, half * 1.1, long * 0.36, high, high * 1.9, glass, hull);
  if (mast) out.box(0, long * 0.08, 0.22, 0.22, high, long * 1.15, hull).box(0, -long * 0.12, 0.3, long * 0.4, high * 2.4, high * 2.7, { material: MATERIAL.plain, colour: [62, 84, 118] });
}

/** The colours of the seven houses, from the corner down the hill. */
const PAINTS = [[214, 196, 150], [150, 176, 168], [222, 210, 184], [168, 186, 206], [226, 200, 188], [196, 204, 170], [232, 222, 206]] as const;

/** A row of `count` houses of wood on a slope, each a step lower than the last, with a bay window, a porch and a steep gable to the front. */
export function ladies(out: Solids, { count, width, depth, height, step = 0 }: Of<'ladies'>): void {
  const wide = width / count;
  const eaves = height * 0.66;
  for (let i = 0; i < count; i++) {
    const [x, z] = [-width / 2 + (i + 0.5) * wide, (i - (count - 1) / 2) * step];
    const wood: Surface = { material: MATERIAL.windows, colour: [...PAINTS[i % PAINTS.length]!], a: 2.4, b: eaves / 3 };
    const plain: Surface = { material: MATERIAL.plain, colour: [...PAINTS[i % PAINTS.length]!] };
    const trim: Surface = { ...S.marble, colour: [244, 240, 230] };
    const back = out.shift(x, 0, z);
    out.box(0, -1, wide - 0.9, depth - 2, -5, eaves, wood).gable(0, -1, wide - 0.9, depth - 2, eaves, height - eaves, S.slate, wood, 0.35);
    // The bay with its own small gable, and the porch over the stairs.
    const bay = -wide * 0.16;
    out.box(bay, depth / 2 - 0.4, wide * 0.44, 2.2, 0, eaves * 0.98, wood, trim);
    out.gable(bay, depth / 2 - 0.4, wide * 0.48, 2.4, eaves * 0.98, (height - eaves) * 0.62, S.slate, plain, 0.2);
    out.box(wide * 0.26, depth / 2 - 0.2, wide * 0.34, 1.8, 1.6, 4.4, trim, S.slate).box(wide * 0.26, depth / 2 + 1.6, wide * 0.3, 2.4, -2, 1.4, S.concrete);
    for (const at of [0.34, 0.67]) out.box(bay, depth / 2 - 0.3, wide * 0.47, 2.4, eaves * at - 0.15, eaves * at + 0.15, trim);
    back();
  }
}

/** The Transamerica Pyramid: four sides of white quartz from `side` metres to a point, two wings beside its upper floors, and a tip of metal. */
export function transamerica(out: Solids, { side, height }: Of<'transamerica'>): void {
  const quartz: Surface = { material: MATERIAL.windows, colour: [226, 224, 216], a: 2.6, b: 3.9 };
  const plain: Surface = { ...S.marble, colour: [230, 228, 220] };
  const at = (z: number): number => side * (1 - z / height);
  // The struts at the foot, and above them the floors.
  const foot = 14;
  out.box(0, 0, at(foot) * 0.72, at(foot) * 0.72, -4, foot, S.glass);
  const base = square(at(0));
  const above = square(at(foot));
  base.forEach(([x, y], i) => {
    const [ax, ay] = above[i]!;
    const [[nx, ny], [mx, my]] = [base[(i + 1) % 4]!, above[(i + 1) % 4]!];
    for (let k = 0; k < 5; k++) {
      const [s, t] = [k / 5, (k + 1) / 5];
      const middle: Point = [ax + (mx - ax) * ((s + t) / 2), ay + (my - ay) * ((s + t) / 2), foot];
      for (const u of [s, t]) bar(out, [x + (nx - x) * u, y + (ny - y) * u, -2], middle, 1.3, plain);
    }
  });
  const tip = height * 0.75;
  loft(out, [[foot, above], [tip, square(at(tip))]], quartz, plain);
  loft(out, [[tip, square(at(tip))], [height, square(0.4)]], { ...S.lead, colour: [206, 210, 212] });
  // The wings hold a lift on one side and a stair and a smoke shaft on the other. They rise straight where the sides lean in.
  const [low, high] = [height * 0.44, height * 0.76];
  for (const s of [-1, 1]) {
    const [inner, outer] = [(at(high) / 2) * s, (at(low) / 2) * s];
    const wide = side * 0.11;
    const ring: Ring = s > 0 ? [[inner, -wide / 2], [outer, -wide / 2], [outer, wide / 2], [inner, wide / 2]] : [[outer, -wide / 2], [inner, -wide / 2], [inner, wide / 2], [outer, wide / 2]];
    out.prism(ring, low, high, plain);
  }
}

/** The Sutro Tower: three legs of steel that lean in to a waist and stand up from there as masts, painted orange and white. */
export function sutro(out: Solids, { side, height }: Of<'sutro'>): void {
  const paints: Surface[] = [{ ...S.lead, colour: [196, 78, 48] }, { ...S.lead, colour: [236, 234, 228] }];
  const waist = 0.62;
  // The distance of a leg from the middle, by the share of the height.
  const reach = (t: number): number => (side / Math.sqrt(3)) * (t < waist ? 1 - (t / waist) * 0.62 : 0.38 + (t - waist) * 0.35);
  const leg = (i: number, t: number): Point => {
    const a = ((90 + i * 120) * Math.PI) / 180;
    return [reach(t) * Math.cos(a), reach(t) * Math.sin(a), t * height];
  };
  const bands = 9;
  for (let i = 0; i < 3; i++) {
    out.box(leg(i, 0)[0], leg(i, 0)[1], 9, 9, -4, 3, S.concrete);
    for (let k = 0; k < bands; k++) {
      const [a, b] = [k / bands, (k + 1) / bands];
      // The masts above the platforms are thinner.
      bar(out, leg(i, a), leg(i, b), a < 0.77 ? 5.2 - a * 2.6 : 1.7, paints[k % 2]!);
    }
  }
  // Trusses join the legs at six heights, and crossed cables run between them.
  const levels = [0.19, 0.34, 0.5, 0.62, 0.7, 0.77];
  levels.forEach((t, k) => {
    for (let i = 0; i < 3; i++) {
      const [p, q] = [leg(i, t), leg((i + 1) % 3, t)];
      const steel = patterned({ ...S.iron, colour: k % 2 ? [196, 78, 48] : [226, 224, 218] }, MATERIAL.lattice, 3, 3);
      const deep = height * 0.024;
      out.quad([p[0], p[1], p[2] - deep], [q[0], q[1], q[2] - deep], q, p, steel).quad([q[0], q[1], q[2] - deep], [p[0], p[1], p[2] - deep], p, q, steel);
      if (k) {
        const from = leg(i, levels[k - 1]!);
        const other = leg((i + 1) % 3, levels[k - 1]!);
        bar(out, from, q, 0.5, S.dark);
        bar(out, other, p, 0.5, S.dark);
      }
    }
  });
}

/**
 * The Cathedral of Saint Mary: four walls that curve from a square `side` metres wide, on a low hall `base` metres high, up to a cross. Each
 * is part of two saddles. Slits of coloured glass run up between them and meet on top.
 */
export function saddles(out: Solids, { side, base, height }: Of<'saddles'>): void {
  const travertine: Surface = { ...S.marble, colour: [232, 228, 218] };
  out.box(0, 0, side * 1.25, side * 1.25, -4, base, { ...S.glass, colour: [96, 104, 108] }, S.paving);
  const [half, slit] = [side / 2, side * 0.022];
  // Around one wall: the middle of a side, the corner, the middle of the next side. The corner runs in to the middle of the cross.
  const steps = 10;
  for (const [sx, sy] of [[1, 1], [-1, 1], [-1, -1], [1, -1]] as const) {
    const ring = (t: number): readonly Point[] => {
      const z = base + (height - base) * t;
      const corner = half * (1 - t) + slit * t;
      return [[sx * half, sy * slit, z], [sx * corner, sy * corner, z], [sx * slit, sy * half, z]];
    };
    for (let k = 0; k < steps; k++) {
      const [low, high] = [ring(k / steps), ring((k + 1) / steps)];
      for (let i = 0; i < 2; i++) {
        const [a, b, c, d] = [low[i]!, low[i + 1]!, high[i + 1]!, high[i]!];
        if (sx * sy > 0) out.quad(a, b, c, d, travertine);
        else out.quad(b, a, d, c, travertine);
      }
    }
  }
  const glass: Surface = { ...S.glass, colour: [70, 92, 120] };
  out.box(0, 0, side - 0.6, slit * 2, base, height - 0.4, glass).box(0, 0, slit * 2, side - 0.6, base, height - 0.4, glass);
}
