// Solids for Hong Kong: two of its towers, the junks of its harbour, and the hills that were cut away for it. landmarks.ts calls
// them. Sizes are those of the recipes in content/hong_kong/landmarks.yaml, and the shares of each tower were read from photographs.

import { bar, loft } from './london';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import type { Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [x: number, y: number];

const MIRROR: Surface = patterned({ ...S.glass, colour: [112, 142, 166] }, MATERIAL.glass, 2.6, 4);
const BRACE: Surface = { ...S.lead, colour: [214, 220, 224] };
const STEEL: Surface = { ...S.lead, colour: [150, 156, 160] };
const PANES: Surface = patterned({ ...S.glass, colour: [116, 128, 134] }, MATERIAL.windows, 2.4, 3.9);
const TEAK: Surface = { ...S.wood, colour: [104, 74, 50] };
const SAIL: Surface = { material: MATERIAL.bands, colour: [150, 98, 62], a: 1, b: 2 };
const CLAY: Surface = { ...S.sand, colour: [158, 138, 108] };
const SALT: Surface = { ...S.sand, colour: [214, 208, 194] };
const BRINE: Surface = { ...S.sand, colour: [150, 152, 142] };
const HILL: Surface = { ...S.grass, colour: [104, 116, 70] };

/** The Bank of China Tower: a square cut by its diagonals into four prisms. Each ends at its own height under a slope of glass, and the last, at the front, bears two masts up to `height`. */
export function prisms(out: Solids, { width, height, roof }: Of<'prisms'>): void {
  const h = width / 2;
  // Counted against the clock from the front: how high each prism's outer edge ends, as a share of the roof.
  const ends = [0.92, 0.33, 0.51, 0.69];
  const corners: Flat[] = [[h, h], [-h, h], [-h, -h], [h, -h]];
  const step = width;
  ends.forEach((share, i) => {
    const [a, b] = [corners[i]!, corners[(i + 1) % 4]!];
    const [low, high] = [share * roof, (share + 0.08) * roof];
    out.quad([...a, -3], [...b, -3], [...b, low], [...a, low], MIRROR, [[0, -3], [width, -3], [width, low], [0, low]]);
    // The sides towards the middle, seen above the lower prisms beside it.
    const inner = Math.hypot(h, h);
    out.quad([...b, -3], [0, 0, -3], [0, 0, high], [...b, low], MIRROR, [[0, -3], [inner, -3], [inner, high], [0, low]]);
    out.quad([0, 0, -3], [...a, -3], [...a, low], [0, 0, high], MIRROR, [[0, -3], [inner, -3], [inner, low], [0, high]]);
    out.quad([...a, low], [...b, low], [0, 0, high], [0, 0, high], MIRROR);
    // Crosses of pale steel, one to each square of the face.
    const push = 1.012;
    const [p, q] = [[a[0] * push, a[1] * push], [b[0] * push, b[1] * push]] as const;
    const count = Math.max(1, Math.round((low - 16) / step));
    for (let k = 0; k < count; k++) {
      const [z0, z1] = [16 + ((low - 16) * k) / count, 16 + ((low - 16) * (k + 1)) / count];
      bar(out, [p[0], p[1], z0], [q[0], q[1], z1], 1.6, BRACE);
      bar(out, [q[0], q[1], z0], [p[0], p[1], z1], 1.6, BRACE);
    }
    bar(out, [p[0], p[1], low], [q[0], q[1], low], 1.4, BRACE);
    for (const [x, y] of [p, q]) {
      bar(out, [x, y, 0], [x, y, low], 1.6, BRACE);
      bar(out, [x, y, low], [0, 0, high], 1.3, BRACE);
    }
  });
  out.box(0, 0, width + 6, width + 6, -3, 14, { ...S.travertine, material: MATERIAL.blocks, colour: [150, 146, 140] }, S.concrete);
  for (const x of [-0.14, 0.14]) out.round(x * width, h * 0.4, roof * 0.9, height, 0.9, 0.4, BRACE, 8);
}

/** The Hongkong Bank of 1985: three slabs of glass, one behind the other and of unequal height, that hang from trusses between masts of steel, over an open ground floor. */
export function hangers(out: Solids, { width, depth, height }: Of<'hangers'>): void {
  const slabs = [[0.34, 0.66], [0, 1], [-0.34, 0.83]] as const;
  const [foot, deep] = [12, depth / 3];
  // The floors hang in five groups, each shorter than the one below.
  const levels = [0.24, 0.42, 0.58, 0.72, 0.84, 0.95];
  for (const [y, share] of slabs) {
    const top = height * share * 0.93;
    out.box(0, y * depth, width * 0.86, deep, foot, top, PANES, STEEL);
    // Stairs, lifts and machines in shafts at both ends.
    for (const x of [-1, 1]) out.box(x * width * 0.46, y * depth, width * 0.08, deep * 0.6, -3, top + 4, patterned(STEEL, MATERIAL.windows, 3, 3.9), STEEL);
  }
  for (const [side, share] of [[1, 0.66], [-1, 0.83]] as const) {
    const y = side * (depth / 2 + 0.9);
    const top = height * share * 0.93;
    for (const x of [-0.27, 0.27]) for (const beside of [-0.03, 0.03]) out.box((x + beside) * width, y, 1.6, 1.8, -3, top + 5, STEEL);
    for (const level of levels) {
      const z = level * height;
      if (z > top) continue;
      bar(out, [-width * 0.43, y, z - 7], [width * 0.43, y, z - 7], 1, STEEL);
      for (const x of [-0.27, 0.27]) for (const [to, down] of [[0, 7], [Math.sign(x) * 0.43, 7]] as const) bar(out, [x * width, y, z], [to * width, y, z - down], 1.3, STEEL);
    }
  }
  // The masts of the highest slab, and the cranes that clean the glass.
  for (const x of [-0.27, 0.27]) for (const y of [-0.12, 0.12]) out.box(x * width, y * depth, 2.4, 2.4, height * 0.9, height * 0.97, STEEL);
  for (const x of [-0.2, 0.2]) {
    out.box(x * width, 0, 3, 3, height * 0.93, height * 0.97, STEEL);
    bar(out, [x * width, 0, height * 0.965], [x * width * 2.1, depth * 0.1, height - 0.4], 0.9, STEEL);
  }
}

/** The Convention Centre on its island: halls of glass under three roofs that lie over each other like the wings of a bird, which flies towards its front. */
export function gull(out: Solids, { width, depth, height }: Of<'gull'>): void {
  const sides = 24;
  const hall = (share: number): Flat[] => Array.from({ length: sides }, (_, i) => {
    const angle = (2 * Math.PI * i) / sides;
    // Wide and flat towards the land, round towards the harbour.
    return [Math.cos(angle) * width * 0.44 * share, (Math.sin(angle) * depth * (Math.sin(angle) > 0 ? 0.44 : 0.4)) * share];
  });
  loft(out, [[-3, hall(1)], [height * 0.42, hall(1)]], PANES, S.concrete);
  loft(out, [[height * 0.42, hall(0.72)], [height * 0.66, hall(0.62)]], PANES, S.concrete);
  const steps = 12;
  // Each roof: how wide, how far to the front and the back, how high its middle, and how far its tips hang down.
  for (const [span, ahead, behind, top, drop] of [[1, 0.5, 0.42, 0.62, 0.2], [0.74, 0.36, 0.42, 0.82, 0.24], [0.46, 0.2, 0.42, 1, 0.26]] as const) {
    const point = (i: number, j: number, under: number) => {
      const [u, v] = [(2 * i) / steps - 1, j / 4];
      const front = ahead * depth * Math.sqrt(Math.max(0, 1 - u * u * 0.92));
      const y = -behind * depth * (1 - 0.35 * u * u) + v * (front + behind * depth * (1 - 0.35 * u * u));
      // The middle is a round back, and the tips turn up a little again.
      const z = height * (top - drop * Math.sin(Math.min(1, Math.abs(u) * 1.25) * (Math.PI / 2)) ** 2 + 0.05 * Math.max(0, Math.abs(u) - 0.8) * 5 - 0.1 * v * v);
      return [(u * width * span) / 2, y, z - under] as const;
    };
    for (let i = 0; i < steps; i++) for (let j = 0; j < 4; j++) {
      out.quad(point(i, j, 0), point(i + 1, j, 0), point(i + 1, j + 1, 0), point(i, j + 1, 0), BRACE);
      out.quad(point(i, j + 1, 1.2), point(i + 1, j + 1, 1.2), point(i + 1, j, 1.2), point(i, j, 1.2), STEEL);
    }
    for (let i = 0; i < steps; i++) {
      out.quad(point(i + 1, 4, 1.2), point(i, 4, 1.2), point(i, 4, 0), point(i + 1, 4, 0), BRACE);
      out.quad(point(i, 0, 1.2), point(i + 1, 0, 1.2), point(i + 1, 0, 0), point(i, 0, 0), BRACE);
    }
  }
}

/** A low hill, grown over with grass, that was dug away later. With `stone` a boulder lies on its top. */
export function knoll(out: Solids, { width, depth, height, stone }: Of<'knoll'>, seed: number): void {
  const sides = 28;
  const ring = (share: number): Flat[] => Array.from({ length: sides }, (_, i) => {
    const angle = (2 * Math.PI * i) / sides;
    const wave = 1 + 0.07 * Math.sin(3 * angle + seed) + 0.05 * Math.sin(5 * angle + seed * 2);
    return [(Math.cos(angle) * width * share * wave) / 2, (Math.sin(angle) * depth * share * wave) / 2];
  });
  const steps = 8;
  loft(out, Array.from({ length: steps }, (_, i) => {
    const t = i / (steps - 1);
    return [i === 0 ? -8 : (height * (1 - Math.cos(Math.PI * t))) / 2, ring(1 - 0.93 * t)] as const;
  }), HILL);
  if (stone) loft(out, [[height - 2, ring(0.05 + stone / width)], [height + stone * 0.45, ring(0.04 + (stone * 0.95) / width)], [height + stone * 0.7, ring((stone * 0.5) / width)]], { ...S.granite, colour: [148, 136, 122] });
}

/** Shallow pans for salt behind low banks of clay, `across` by `along` of them, where the sun dries sea water: some hold water still, some a crust of salt. */
export function pans(out: Solids, { width, depth, across, along }: Of<'pans'>, seed: number): void {
  const [w, d] = [width / across, depth / along];
  out.box(0, 0, width + 2, depth + 2, -1, 0.35, CLAY);
  for (let i = 0; i < across; i++) for (let j = 0; j < along; j++) {
    const [x, y] = [(i + 0.5) * w - width / 2, (j + 0.5) * d - depth / 2];
    const dry = Math.abs(Math.sin(i * 12.9 + j * 78.2 + seed)) * 3;
    out.box(x, y, w - 2, d - 2, 0.3, 0.42, dry > 2 ? SALT : dry > 1 ? BRINE : { ...S.water, material: MATERIAL.plain });
  }
}

/** A junk `length` metres long that looks along its front, or `count` of them over a circle of the harbour `spread` metres wide. */
export function junk(out: Solids, shape: Of<'junk'>, seed: number): void {
  const { count = 1, spread = 0 } = shape;
  for (let i = 0; i < count; i++) {
    // Turns by the golden angle spread them evenly. At anchor they all lie with the wind.
    const [angle, away] = [i * 2.4 + seed, (spread / 2) * Math.sqrt(i / count)];
    const size = i === 0 ? 1 : 1 - 0.3 * Math.abs(Math.sin(i * 7.3 + seed));
    const back = out.shift(away * Math.cos(angle), away * Math.sin(angle), 0);
    hull(out, { ...shape, length: shape.length * size, height: shape.height * size });
    back();
  }
}

/** One junk, with a high stern and battened sails like fans, or with bare masts at anchor. */
function hull(out: Solids, { length, height, masts = 2, furled }: Of<'junk'>): void {
  const wide = length * 0.24;
  const deck = length * 0.08;
  const ring = (share: number, stem: number): Flat[] => {
    const half: Flat[] = [[0.32, -0.5], [0.46, -0.3], [0.5, 0], [0.42, 0.28], [0.2, stem]];
    const side = half.map(([x, y]): Flat => [x * wide * share, y * length]);
    return [...side, ...side.map(([x, y]): Flat => [-x, y]).reverse()];
  };
  loft(out, [[-1.5, ring(0.72, 0.42)], [deck, ring(1, 0.5)]], TEAK);
  // The stern stands high, with a cabin on it.
  out.box(0, -length * 0.4, wide * 0.72, length * 0.2, deck, deck * 1.9, TEAK).box(0, -length * 0.22, wide * 0.55, length * 0.14, deck, deck * 1.5, TEAK);
  for (let i = 0; i < masts; i++) {
    const y = length * [0.05, 0.36, -0.38][i]!;
    const high = height * [1, 0.72, 0.58][i]!;
    out.round(0, y, deck, high, length * 0.009, length * 0.005, TEAK, 6);
    if (furled) {
      out.box(0, y - high * 0.16, 0.5, high * 0.36, deck + 2, deck + 3.2, SAIL);
      continue;
    }
    // The luff is upright and the leech bows out, on both sides of the sail.
    const shape: [ahead: number, up: number][] = [[0.07, 0.16], [0.09, 0.8], [-0.05, 0.98], [-0.28, 0.72], [-0.34, 0.44], [-0.3, 0.16]];
    const point = ([ahead, up]: [number, number], x: number) => [x + ahead * high * 0.12, y + ahead * high, up * high] as const;
    for (const x of [-0.12, 0.12]) {
      const at = shape.map((s) => point(s, x));
      out.quad(at[0]!, at[1]!, at[4]!, at[5]!, SAIL).quad(at[1]!, at[2]!, at[3]!, at[4]!, SAIL);
      out.quad(at[5]!, at[4]!, at[1]!, at[0]!, SAIL).quad(at[4]!, at[3]!, at[2]!, at[1]!, SAIL);
    }
  }
}
