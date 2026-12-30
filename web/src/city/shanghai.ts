// Solids for Shanghai: the television tower and the three tall towers of Lujiazui, and the red crown of Expo 2010. landmarks.ts calls
// them. Sizes are those of the recipes in content/shanghai/landmarks.yaml, and the shares of each tower were read from drawings.

import { bar, loft } from './london';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [x: number, y: number];

const PEARL: Surface = { material: MATERIAL.glass, colour: [168, 92, 104], a: 3, b: 3 };
const CONCRETE: Surface = { ...S.concrete, material: MATERIAL.plain, colour: [196, 194, 192] };
const STEEL: Surface = { ...S.lead, colour: [186, 194, 200] };
const BLUE: Surface = { ...S.glass, colour: [118, 148, 170] };
const SILVER: Surface = { ...S.glass, colour: [158, 166, 168] };
const RED: Surface = { material: MATERIAL.plain, colour: [176, 38, 32] };
const DARK_RED: Surface = { material: MATERIAL.plain, colour: [138, 28, 26] };

/** A ball with its middle at `z`. */
function ball(out: Solids, x: number, y: number, z: number, r: number, skin: Surface, sides = 24): void {
  const rings = 10;
  for (let i = 0; i < rings; i++) {
    const [a, b] = [(Math.PI * i) / rings - Math.PI / 2, (Math.PI * (i + 1)) / rings - Math.PI / 2];
    out.round(x, y, z + r * Math.sin(a), z + r * Math.sin(b), r * Math.cos(a), r * Math.cos(b), skin, sides);
  }
}

/**
 * The Oriental Pearl Tower: three round shafts on three slanting legs, a ball `diameter` wide low on them, a smaller one high up, the
 * smallest on the single shaft above, small balls between the two large ones, and the antenna up to `height`.
 */
export function pearl(out: Solids, { diameter, height }: Of<'pearl'>): void {
  const at = (share: number) => share * height;
  const r = diameter / 2;
  const [low, high, module] = [at(0.2), at(0.582), at(0.731)];
  out.round(0, 0, -3, 7, r * 1.35, r * 1.35, patterned(CONCRETE, MATERIAL.windows, 4, 4), 36).disc(0, 0, 7, r * 1.35, S.concrete, 36);
  for (let i = 0; i < 3; i++) {
    const angle = Math.PI / 2 + (i * 2 * Math.PI) / 3;
    const [x, y] = [Math.cos(angle), Math.sin(angle)];
    out.round(x * r * 0.3, y * r * 0.3, 0, high, diameter * 0.09, diameter * 0.09, CONCRETE, 12);
    bar(out, [x * diameter * 1.05, y * diameter * 1.05, -1], [x * r * 0.35, y * r * 0.35, low], diameter * 0.13, CONCRETE);
  }
  for (let i = 1; i <= 5; i++) ball(out, 0, 0, low + r + ((high - low - r * 1.9) * (i - 0.4)) / 5, diameter * 0.12, PEARL, 14);
  ball(out, 0, 0, low, r, PEARL);
  ball(out, 0, 0, high, r * 0.9, PEARL);
  out.round(0, 0, high, module, diameter * 0.09, diameter * 0.08, CONCRETE, 14);
  ball(out, 0, 0, module, diameter * 0.16, PEARL, 16);
  out.round(0, 0, module, at(0.86), diameter * 0.05, diameter * 0.035, STEEL, 10).round(0, 0, at(0.86), height, diameter * 0.03, diameter * 0.008, STEEL, 8);
}

/** The Jin Mao Tower: a square tower with cut corners that steps in like a pagoda, each tier shorter than the one below, under a pointed crown. */
export function jinmao(out: Solids, { width, height }: Of<'jinmao'>): void {
  const skin = patterned(SILVER, MATERIAL.windows, 2.5, 4);
  const roof = height * 0.885;
  const ring = (share: number): Flat[] => {
    const [h, c] = [(width / 2) * share, (width / 2) * share * 0.62];
    return [[-c, -h], [c, -h], [h, -c], [h, c], [c, h], [-c, h], [-h, c], [-h, -c]];
  };
  // Heights of the setbacks as shares of the roof's, closer together towards the top.
  const steps = [0, 0.3, 0.47, 0.6, 0.7, 0.78, 0.845, 0.9, 0.945, 0.98, 1];
  steps.slice(1).forEach((to, i) => {
    const share = 1 - 0.045 * i;
    const [low, high] = [i === 0 ? -3 : steps[i]! * roof, to * roof];
    // Each tier leans out a little under its eave.
    loft(out, [[low, ring(share)], [high - 2, ring(share + 0.02)], [high, ring(share + 0.05)]], skin, STEEL);
  });
  loft(out, [[roof, ring(0.5)], [height * 0.93, ring(0.34)], [height * 0.96, ring(0.12)], [height, ring(0.015)]], STEEL);
}

/** The World Financial Center: a square prism that two curves cut down to a blade along its other diagonal, with an opening of four slanting sides near its top. */
export function aperture(out: Solids, { width, height }: Of<'aperture'>): void {
  const h = width / 2;
  const half = h * Math.SQRT2;
  // Seen along its axes the square stands on its corner. The corners before and behind it are cut off more and more towards the top.
  const deep = (t: number) => half * (1 - 0.88 * t ** 1.6);
  const ring = (t: number): Flat[] => {
    const d = deep(t);
    const w = half - d;
    return [[-w, -d], [w, -d], [half, 0], [w, d], [-w, d], [-half, 0]];
  };
  const skin = patterned(BLUE, MATERIAL.glass, 3, 4.2);
  const hole = 0.905;
  loft(out, Array.from({ length: 13 }, (_, i) => [i === 0 ? -3 : (height * hole * i) / 12, ring((hole * i) / 12)] as const), skin, STEEL);
  // The opening is wider at its top than at its foot, with the deck of the 100th floor over it.
  const d = deep(0.95);
  const [foot, top] = [height * hole, height * 0.975];
  for (const side of [-1, 1]) {
    const post = (inner: number, z: number): readonly [number, Flat[]] => {
      const [a, b] = side < 0 ? [-half, -inner] : [inner, half];
      return [z, rectangle((a + b) / 2, 0, b - a, d * 1.6)];
    };
    loft(out, [post(half * 0.56, foot), post(half * 0.72, top)], skin, STEEL);
  }
  out.box(0, 0, half * 2, d * 1.6, top, height, skin, STEEL);
}

/** The Shanghai Tower: a rounded triangle of glass that narrows and turns by 120 degrees up to `height`, with a notch that winds up it and a slanting open top. */
export function helix(out: Solids, { diameter, height }: Of<'helix'>): void {
  const count = 30;
  const steps = 24;
  const ring = (t: number): Flat[] => {
    const scale = (diameter / 2) * (1 - 0.45 * t);
    const turned = (t * 2 * Math.PI) / 3;
    return circle(0, 0, 1, count).map(([x, y], i) => {
      const angle = Math.atan2(y, x);
      // One of the corners is folded in.
      const notch = i === 0 ? 0.86 : i === 1 || i === count - 1 ? 0.97 : 1;
      const r = scale * (0.88 + 0.12 * Math.cos(3 * angle)) * notch;
      return [r * Math.cos(angle + turned), r * Math.sin(angle + turned)];
    });
  };
  const skin = patterned({ ...S.glass, colour: [150, 170, 180] }, MATERIAL.glass, 3, 4.5);
  const roof = height * 0.94;
  loft(out, Array.from({ length: steps + 1 }, (_, i) => [i === 0 ? -3 : (roof * i) / steps, ring(i / steps)] as const), skin, STEEL);
  // The outer skin goes on over the last floor, higher on one side.
  const [crown, inner] = [ring(1), ring(1).map(([x, y]): Flat => [x * 0.94, y * 0.94])];
  crown.forEach((from, i) => {
    const j = (i + 1) % count;
    const high = (k: number) => roof + (height - roof) * (0.62 + 0.38 * Math.cos((k / count) * 2 * Math.PI));
    out.quad([...from, roof], [...crown[j]!, roof], [...crown[j]!, high(j)], [...from, high(i)], skin, [[i, 0], [i + 1, 0], [i + 1, 30], [i, 30]]);
    out.quad([...inner[j]!, roof], [...inner[i]!, roof], [...inner[i]!, high(i)], [...inner[j]!, high(j)], STEEL);
  });
}

/** The China Pavilion of Expo 2010: rows of red beams that reach out farther with each layer, like the brackets under a temple's roof, on four square cores. */
export function dougong(out: Solids, { width, height }: Of<'dougong'>): void {
  const foot = width * 0.5;
  const lift = height * 0.48;
  const core = width * 0.135;
  for (const x of [-1, 1]) for (const y of [-1, 1]) out.box((x * (foot - core)) / 2, (y * (foot - core)) / 2, core, core, -3, height - 4, DARK_RED);
  const layers = 6;
  const step = (height - lift) / layers;
  for (let i = 0; i < layers; i++) {
    const wide = foot + ((width - foot) * (i + 0.6)) / (layers - 0.4);
    const low = lift + i * step;
    out.box(0, 0, wide * 0.94, wide * 0.94, low, low + step, DARK_RED, DARK_RED);
    out.lid(rectangle(0, 0, wide * 0.94, wide * 0.94).reverse(), low, DARK_RED);
    // Two beams each way stand out over the layer below, with their ends in the air.
    const thick = step * 0.62;
    for (const share of [-0.47, -0.16, 0.16, 0.47]) {
      out.box(share * wide, 0, thick, wide, low + (i % 2 ? 0 : step * 0.38), low + (i % 2 ? step * 0.62 : step), RED);
      out.box(0, share * wide, wide, thick, low + (i % 2 ? step * 0.38 : 0), low + (i % 2 ? step : step * 0.62), RED);
    }
  }
}
