// Solids for things of Memphis and its cemeteries that no other city has: the step pyramids, the pyramid whose slope was
// changed half way, pyramids that fell into heaps, the sun temples, the tombs with the front of a palace, the colossus on its
// back, a palace on a platform of cells and the court of the dummy chapels of Djoser. landmarks.ts calls them. Sizes are those
// of the recipe in content/memphis/landmarks.yaml, and every height counts from the ground.

import { type Colour, MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, type Point, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const blocks = (colour: Colour): Surface => ({ material: MATERIAL.blocks, colour });
/** Polished limestone of Tura, the local stone of the cores, and the same after four thousand years. */
const TURA = plain([238, 230, 210]);
const CORE = blocks([206, 182, 138]);
const WORN = blocks([222, 206, 172]);
const FLOOR: Surface = { material: MATERIAL.terrace, colour: [210, 190, 152] };
const SAND: Surface = { material: MATERIAL.sand, colour: [204, 178, 134] };
const GRANITE = plain([166, 122, 106]);
const ALABASTER = plain([236, 226, 204]);
const PLASTER = plain([232, 222, 200]);
const BRICK = plain([158, 130, 96]);
const SHADE = plain([70, 56, 46]);
const RED = plain([164, 78, 58]);
const GREEN = plain([104, 134, 96]);
/** What a fallen pyramid is made of on its surface. */
const HEAPS = { limestone: SAND, mudbrick: { material: MATERIAL.sand, colour: [150, 120, 88] }, dark: { material: MATERIAL.sand, colour: [112, 90, 70] } } satisfies Record<string, Surface>;

/** Four sides between one rectangle and a smaller one above it, with a flat top. */
function batter(out: Solids, x: number, y: number, [w0, d0]: Flat, low: number, [w1, d1]: Flat, high: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(x, y, w0, d0), rectangle(x, y, w1, d1)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    const [to, up, beside] = [foot[j]!, head[j]!, head[i]!];
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    out.quad([...from, low], [...to, low], [...up, high], [...beside, high], side, [[0, 0], [long, 0], [long, high - low], [0, high - low]]);
  });
  if (top && w1 > 0.2) out.lid(head, high, top);
}

/**
 * A pyramid in `steps`, `width` from left to right and `depth` from front to back. `done` of the steps were finished, if not all.
 * In ruins the casing is gone, the edges have crumbled and rubble lies on the steps.
 */
export function steppyramid(out: Solids, { width, depth, height, steps, done = steps }: Of<'steppyramid'>, look: Look): void {
  const whole = look === 'whole';
  const face = whole ? TURA : CORE;
  // The top step is about a fifth of the foot across, and each side leans in by a quarter of its height.
  const least = Math.min(width, depth) * 0.2;
  const tall = height / steps;
  const lean = tall * (whole ? 0.55 : 0.95);
  const back = (Math.min(width, depth) - least) / 2 / steps;
  for (let i = 0; i < done; i++) {
    const [w, d] = [width - 2 * back * i, depth - 2 * back * i];
    batter(out, 0, 0, [w, d], tall * i - (i ? 0.2 : 3), [w - lean, d - lean], tall * (i + 1), face, whole ? TURA : SAND);
    if (!whole && i + 1 < done) {
      const [inner, outer] = [2 * back * (i + 1) - 0.4, 2 * back * (i + 1) - back * 1.1];
      batter(out, 0, 0, [width - outer, depth - outer], tall * (i + 1) - 0.1, [width - inner, depth - inner], tall * (i + 1) + tall * 0.24, SAND, null);
    }
  }
}

/** A pyramid whose sides turn less steep at `bend` of its height, where it is `neck` of its side across. In ruins its foot and edges have lost their casing. */
export function bentpyramid(out: Solids, { side, height, bend, neck }: Of<'bentpyramid'>, look: Look): void {
  const whole = look === 'whole';
  const face = whole ? TURA : WORN;
  const at = (z: number) => (z <= bend * height ? side * (1 - (1 - neck) * (z / (bend * height))) : side * neck * (1 - (z / height - bend) / (1 - bend)));
  if (whole) {
    batter(out, 0, 0, [side, side], -2, [at(bend * height), at(bend * height)], bend * height, face, null);
    batter(out, 0, 0, [at(bend * height), at(bend * height)], bend * height, [0.1, 0.1], height, face, null);
    return;
  }
  // The core shows along the foot, the edges and the top.
  const [low, high] = [height * 0.09, height * 0.965];
  const cut = 5;
  batter(out, 0, 0, [side - cut, side - cut], -2, [at(bend * height) - cut, at(bend * height) - cut], bend * height, CORE, null);
  batter(out, 0, 0, [at(bend * height) - cut, at(bend * height) - cut], bend * height, [at(high), at(high)], high, CORE, CORE);
  const plate = (from: number, to: number, share: number) => {
    const [a, b] = [at(from), at(to)];
    for (const [ux, uy] of [[0, 1], [-1, 0], [0, -1], [1, 0]] as const) {
      const point = (half: number, s: number, z: number): Point => [ux * half + -uy * s, uy * half + ux * s, z];
      const [p, q] = [(a / 2) * share, (b / 2) * share];
      out.quad(point(a / 2, -p, from), point(a / 2, p, from), point(b / 2, q, to), point(b / 2, -q, to), face, [[0, 0], [2 * p, 0], [2 * p, to - from], [0, to - from]]);
    }
  };
  plate(low, bend * height, 0.93);
  plate(bend * height, height * 0.9, 0.9);
}

/** What is left of a pyramid that lost its casing or was built of rubble and mud: a mound `side` across, with perhaps a steep `core` (side and height) left standing on it. */
export function heap(out: Solids, { side, height, stone = 'limestone', core }: Of<'heap'>, _look: Look, seed = 0): void {
  const surface = HEAPS[stone];
  const random = dice(seed + Math.round(side * 3));
  const around = 24;
  const bumps = Array.from({ length: around }, () => 0.86 + random() * 0.22);
  const low = core ? Math.min(height, core[1] * 0.45) : height;
  // How far out a mound reaches at each share of its height: steep in the middle, with a long foot of rubble.
  const levels: Flat[] = [[1.06, -2], [0.98, 0.06 * low], [0.76, 0.34 * low], [0.5, 0.64 * low], [0.26, 0.9 * low], [0.1, low]];
  const rings = levels.map(([share, z], level) =>
    Array.from({ length: around }, (_, i): Point => {
      const a = (i / around) * 2 * Math.PI;
      // Between a square and a circle, rounder towards the top.
      const square = 1 / Math.max(Math.abs(Math.cos(a)), Math.abs(Math.sin(a)));
      const r = (side / 2) * share * (1 + (square - 1) * Math.max(0, 0.8 - level * 0.16)) * (level ? bumps[(i + level) % around]! : 1);
      return [r * Math.cos(a), r * Math.sin(a), z + (level && level < 5 ? (bumps[(i * 5 + level * 3) % around]! - 0.97) * low * 0.22 : 0)];
    }));
  for (let l = 0; l + 1 < rings.length; l++) for (let i = 0; i < around; i++) {
    const j = (i + 1) % around;
    out.triangle(rings[l]![i]!, rings[l]![j]!, rings[l + 1]![j]!, surface).triangle(rings[l]![i]!, rings[l + 1]![j]!, rings[l + 1]![i]!, surface);
  }
  const crown = rings.at(-1)!;
  for (let i = 1; i + 1 < around; i++) out.triangle(crown[0]!, crown[i]!, crown[i + 1]!, surface);
  if (!core) return;
  const [wide, tall] = core;
  batter(out, 0, 0, [wide, wide], 0, [wide * 0.72, wide * 0.66], tall * 0.62, surface);
  batter(out, wide * 0.05, -wide * 0.04, [wide * 0.6, wide * 0.56], tall * 0.62, [wide * 0.36, wide * 0.3], tall * 0.86, surface);
  batter(out, wide * 0.1, -wide * 0.02, [wide * 0.28, wide * 0.24], tall * 0.86, [wide * 0.12, wide * 0.1], tall, surface);
}

/**
 * A temple of the sun: a walled court `width` by `depth`, open to the front, with an altar in its middle and, behind it, a thick obelisk up to
 * `height` on a base that is `base` across. In ruins, the mound of the base and the foot of the walls.
 */
export function suntemple(out: Solids, { width, depth, height, base }: Of<'suntemple'>, look: Look, seed = 0): void {
  const whole = look === 'whole';
  const y = -depth / 2 + base * 0.85;
  out.lid(rectangle(0, 0, width, depth), 0.16, whole ? FLOOR : SAND);
  // The altar: a disc between four signs for an offering, pointing to the four winds.
  const front = depth * 0.16;
  out.round(0, front, 0.1, whole ? 1.2 : 0.9, 1.7, 1.7, ALABASTER, 12).disc(0, front, whole ? 1.2 : 0.9, 1.7, ALABASTER, 12);
  for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) out.box(dx * 2.6, front + dy * 2.6, dx ? 2.2 : 3, dy ? 2.2 : 3, 0.1, 0.8, ALABASTER);
  // The basins in the north of the court, in a row along its side.
  const side = -width / 2 + width * 0.14;
  for (let i = 0; i < 9; i++) out.round(side, depth * 0.38 - i * depth * 0.05, 0.1, 0.8, 0.8, 0.8, ALABASTER, 8).disc(side, depth * 0.38 - i * depth * 0.05, 0.8, 0.8, ALABASTER, 8);
  if (!whole) {
    ragged(out, rectangle(0, 0, width, depth), 0, 1.6, CORE, -2, seed + 3, true, { gaps: 0.3 });
    batter(out, 0, y, [base * 1.25, base * 1.25], -1, [base * 0.72, base * 0.6], height * 0.13, SAND);
    batter(out, base * 0.06, y - base * 0.05, [base * 0.6, base * 0.5], height * 0.13, [base * 0.34, base * 0.26], height * 0.24, CORE, SAND);
    return;
  }
  const [thick, high] = [2.6, 6];
  for (const s of [-1, 1]) out.box(s * (width / 2 - thick / 2), 0, thick, depth, -2, high, TURA);
  out.box(0, -depth / 2 + thick / 2, width, thick, -2, high, TURA);
  for (const s of [-1, 1]) out.box(s * (width / 4 + 2), depth / 2 - thick / 2, width / 2 - 4, thick, -2, high, TURA);
  // The porch, and a covered passage along the left and behind the altar to the base.
  out.box(0, depth / 2 - 5, 16, 12, -2, 7.5, TURA).box(0, depth / 2 + 1.05, 3.2, 0.2, 0, 5, SHADE);
  out.box(width / 2 - thick - 3, 0, 5, depth - 4, -1, 4.6, TURA).box(-width / 2 + thick + 2, -depth * 0.12, 4, depth * 0.7, -1, 4, TURA);
  const step = height * 0.36;
  batter(out, 0, y, [base, base], -2, [base * 0.78, base * 0.78], step, TURA);
  out.box(0, y, base * 1.01, base * 1.01, -1, 2, GRANITE, null);
  batter(out, 0, y, [base * 0.42, base * 0.42], step, [base * 0.28, base * 0.28], height * 0.9, TURA, null);
  batter(out, 0, y, [base * 0.28, base * 0.28], height * 0.9, [0.1, 0.1], height, plain([218, 184, 104]), null);
}

/** A tomb of mud brick with niches all around like the front of a palace, plastered white and painted, inside a low wall. In ruins, the stumps of the niches. */
export function niched(out: Solids, { width, depth, height, niches = 9 }: Of<'niched'>, look: Look, seed = 0): void {
  const whole = look === 'whole';
  const share = depth / width;
  const count = { long: niches, short: Math.max(2, Math.round(niches * share)) };
  const deep = 1.4;
  const random = dice(seed + 17);
  const high = () => (whole ? height : height * (0.14 + random() * 0.24));
  if (whole) {
    out.box(0, 0, width - 2 * deep, depth - 2 * deep, -2, height, PLASTER, null);
    // The top, vaulted from front to back.
    const [w, d] = [width - 2 * deep, depth - 2 * deep];
    for (let i = 0; i < 6; i++) {
      const z = (t: number) => height + Math.sin(t * Math.PI) * d * 0.07;
      const [a, b] = [i / 6, (i + 1) / 6];
      out.quad([w / 2, -d / 2 + d * a, z(a)], [w / 2, -d / 2 + d * b, z(b)], [-w / 2, -d / 2 + d * b, z(b)], [-w / 2, -d / 2 + d * a, z(a)], PLASTER);
    }
    for (const s of [-1, 1]) out.box(s * (w / 2 + deep / 2), 0, deep, depth, height, height + d * 0.075, PLASTER);
  } else out.lid(rectangle(0, 0, width - 2 * deep, depth - 2 * deep), height * 0.12, SAND);
  // Between the niches stand flat buttresses with narrow recesses, painted like woven mats.
  const row = (long: number, n: number, place: (s: number, w: number, d: number, z: number, surface: Surface, off?: number) => void) => {
    const part = long / n;
    for (let i = 0; i < n; i++) {
      const s = -long / 2 + part * (i + 0.5);
      const z = high();
      place(s - part * 0.3, part * 0.4, deep, z, whole ? PLASTER : BRICK);
      if (whole) {
        place(s - part * 0.3, part * 0.12, 0.08, z * 0.86, i % 2 ? RED : GREEN, deep / 2 + 0.04);
        place(s + part * 0.2, part * 0.3, 0.3, z * 0.8, SHADE, -deep / 2 + 0.15);
      } else if (random() < 0.7) place(s + part * 0.2, part * 0.6, deep * 0.5, z * 0.7, BRICK, -deep * 0.25);
    }
  };
  for (const s of [-1, 1]) {
    row(width, count.long, (x, w, d, z, surface, off = 0) => out.box(x * s, s * (depth / 2 - deep / 2 + off), w, d, -1.5, z, surface));
    row(depth, count.short, (y, w, d, z, surface, off = 0) => out.box(s * (width / 2 - deep / 2 + off), y * s, d, w, -1.5, z, surface));
  }
  // The wall around it, and on its ledge the heads of bulls made of clay with real horns, which are too small to draw.
  if (whole) {
    const [w, d] = [width + 5, depth + 5];
    for (const s of [-1, 1]) out.box(0, s * (d / 2), w, 0.9, -1.5, 1.3, PLASTER).box(s * (w / 2), 0, 0.9, d, -1.5, 1.3, PLASTER);
  }
}

/** A giant of stone on its back, `length` long, with its head to the front, on blocks inside a railing. */
export function lying(out: Solids, { length, stone = 'limestone' }: Of<'lying'>, _look: Look): void {
  const u = length / 10;
  const face = stone === 'granite' ? GRANITE : plain([222, 208, 178]);
  const at = (from: number, to: number, x: number, wide: number, low: number, high: number) => out.box(x, ((from + to) / 2 - 5) * u, wide * u, (to - from) * u, low * u, high * u, face);
  for (const y of [1.6, 4.4, 7.2]) out.box(0, (y - 5) * u, 2.8 * u, 0.5 * u, -1, 0.35 * u, CORE);
  // Legs broken off below the knees, the kilt, the chest with the arms beside it, the neck, the face and its headcloth.
  at(0, 2.2, -0.5, 0.75, 0.35, 1.25);
  at(0.5, 2.2, 0.5, 0.75, 0.35, 1.3);
  at(2.2, 4.4, 0, 2, 0.35, 1.5);
  at(4.4, 7.3, 0, 2.1, 0.35, 1.6);
  at(3.4, 7, -1.4, 0.6, 0.35, 1.25);
  at(3.4, 7, 1.4, 0.6, 0.35, 1.25);
  at(7.3, 9, 0, 1.6, 0.35, 1.45);
  at(7.7, 8.9, 0, 0.95, 1.45, 1.85);
  at(9, 10, 0, 0.9, 0.4, 1.2);
}

/** A palace on a platform `base` high, with a ramp to its front, halls with columns and a court. In ruins, the cells of the platform, whose filling and floors are gone. */
export function qasr(out: Solids, { width, depth, base, height }: Of<'qasr'>, look: Look, seed = 0): void {
  if (look !== 'whole') {
    const [nx, ny] = [Math.max(3, Math.round(width / 15)), Math.max(3, Math.round(depth / 15))];
    batter(out, 0, 0, [width * 1.06, depth * 1.06], -2, [width * 0.98, depth * 0.98], base * 0.4, HEAPS.mudbrick);
    ragged(out, rectangle(0, 0, width * 0.96, depth * 0.96), base * 0.4, base, BRICK, -4, seed + 1, true, { gaps: 0.1, least: 0.3 });
    for (let i = 1; i < nx; i++) {
      const x = -width * 0.48 + (width * 0.96 * i) / nx;
      ragged(out, [[x, -depth * 0.46], [x, depth * 0.46]], base * 0.4, base * 0.95, BRICK, 2.6, seed + 20 + i, false, { gaps: 0.18, least: 0.2 });
    }
    for (let j = 1; j < ny; j++) {
      const y = -depth * 0.48 + (depth * 0.96 * j) / ny;
      ragged(out, [[-width * 0.46, y], [width * 0.46, y]], base * 0.4, base * 0.95, BRICK, 2.6, seed + 50 + j, false, { gaps: 0.18, least: 0.2 });
    }
    return;
  }
  batter(out, 0, 0, [width + base * 0.24, depth + base * 0.24], -2, [width, depth], base, PLASTER, FLOOR);
  // The ramp up the front.
  const [run, w] = [base * 3, 9];
  const [near, far] = [depth / 2 + 0.1, depth / 2 + run];
  out.quad([-w, far, 0], [w, far, 0], [w, near, base], [-w, near, base], FLOOR);
  for (const s of [-1, 1]) {
    const [a, b, c] = [[s * w, far, 0], [s * w, near, 0], [s * w, near, base]] as const;
    if (s > 0) out.triangle(a, b, c, PLASTER);
    else out.triangle(a, c, b, PLASTER);
  }
  const top = base + height;
  // A court of columns at the front, halls behind it and rooms along both sides.
  const court: Flat = [width * 0.5, depth * 0.36];
  const y0 = depth * 0.24;
  for (const s of [-1, 1]) out.box(s * width * 0.375, 0, width * 0.23, depth * 0.94, base - 1, base + height * 0.6, PLASTER, FLOOR);
  out.box(0, -depth * 0.22, width * 0.52, depth * 0.5, base - 1, top, PLASTER, FLOOR);
  out.box(0, -depth * 0.22, width * 0.525, depth * 0.505, top - 1.6, top - 0.7, RED, null);
  for (const s of [-1, 1]) out.box(s * (width * 0.14 + 1.5), depth * 0.46, width * 0.24, 2.4, base - 1, base + height * 0.7, PLASTER);
  for (let i = 0; i < 6; i++) for (const y of [-0.38, 0.38]) out.round(-court[0] / 2 + (court[0] * (i + 0.5)) / 6, y0 + y * court[1], base, base + height * 0.62, 1.1, 0.95, TURA, 8);
  for (const y of [-0.38, 0.38]) out.box(0, y0 + y * court[1], court[0], 3, base + height * 0.62, base + height * 0.7, TURA);
}

/** Two rows of `count` dummy chapels that face each other over a court, solid behind their fronts, with vaulted roofs. In ruins, their foundations with a few that were put up again. */
export function sedcourt(out: Solids, { width, depth, height, count }: Of<'sedcourt'>, look: Look, seed = 0): void {
  const whole = look === 'whole';
  const random = dice(seed + 7);
  out.lid(rectangle(0, 0, width, depth), 0.14, whole ? FLOOR : SAND);
  const wing = width * 0.3;
  const part = depth / count;
  for (const s of [-1, 1]) for (let i = 0; i < count; i++) {
    const [x, y] = [s * (width / 2 - wing / 2), -depth / 2 + part * (i + 0.5)];
    const again = !whole && random() < 0.28;
    const z = whole || again ? height * (0.85 + (i % 3) * 0.075) : 0.5 + random() * 1.4;
    const face = whole ? TURA : WORN;
    out.box(x, y, wing, part - 0.9, -1, z, face, whole || again ? null : SAND);
    if (!whole && !again) continue;
    const rise = part * 0.16;
    for (let k = 0; k < 4; k++) {
      const at = (t: number): Flat => [y - (part - 0.9) / 2 + (part - 0.9) * t, z + Math.sin(t * Math.PI) * rise];
      const [[a, za], [b, zb]] = [at(k / 4), at((k + 1) / 4)];
      out.quad([x + wing / 2, a, za], [x + wing / 2, b, zb], [x - wing / 2, b, zb], [x - wing / 2, a, za], face);
      for (const e of [-1, 1]) {
        const c = x + (e * wing) / 2;
        if (e > 0) out.quad([c, a, z - 0.01], [c, b, z - 0.01], [c, b, zb], [c, a, za], face);
        else out.quad([c, b, z - 0.01], [c, a, z - 0.01], [c, a, za], [c, b, zb], face);
      }
    }
    // Three thin half columns and the niche for a statue.
    const front = x - s * (wing / 2 + 0.1);
    for (const o of [-0.3, 0, 0.3]) out.box(front, y + o * part, 0.3, 0.35, 0, z, face);
    out.box(front, y + part * 0.15, 0.1, 0.9, 1, 3, SHADE);
  }
}
