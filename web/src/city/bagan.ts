// Solids for Bagan: the hollow temples (gu), which people enter, and the solid pagodas (zedi), which hold relics. landmarks.ts calls them.
// Sizes are those of the recipe in content/bagan/landmarks.yaml, and `height` is always the top above the ground.
// The lesser monuments of the plain are made of simple buildings instead (pipeline/src/atlas/derivations/bagan/monuments.py).

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const GOLD = S.gold;
const DARK = plain([58, 46, 40]);
/** The skin of a monument: brick that lost its stucco, stucco under whitewash, the yellow-grey sandstone of Tuyin hill, ochre, or gilt. */
const SKINS = {
  brick: plain([172, 106, 76]),
  white: plain([236, 231, 220]),
  worn: plain([198, 172, 148]),
  stone: plain([176, 160, 132]),
  ochre: plain([206, 178, 132]),
  gold: GOLD,
} as const satisfies Record<string, Surface>;
const BRICK = SKINS.brick;

/** The height of each terrace of a temple's roof as a share of its side, and how far each steps in. */
const STEP = 0.045;
const IN = 0.13;

/** A door in the side whose middle is x, y, with a flame-like pediment over it. `ax` is 1 for a side that faces along x. */
function door(out: Solids, x: number, y: number, ax: 0 | 1, wide: number, low: number, high: number, skin: Surface): void {
  const thick = 0.5;
  const [w, d] = ax ? [thick, wide] : [wide, thick];
  out.box(x, y, w, d, low, low + high * 0.72, DARK);
  // Three narrowing steps for the pediment's points.
  for (const [share, from, to] of [[1.5, 0.72, 0.84], [1.05, 0.84, 0.95], [0.5, 0.95, 1.12]] as const) {
    out.box(x, y, ax ? thick * 1.6 : wide * share, ax ? wide * share : thick * 1.6, low + high * from, low + high * to, skin);
  }
}

/** A small stupa for the corner of a terrace. */
function corner(out: Solids, x: number, y: number, z: number, high: number, skin: Surface): void {
  out.box(x, y, high * 0.42, high * 0.42, z - 0.1, z + high * 0.3, skin);
  out.round(x, y, z + high * 0.3, z + high * 0.6, high * 0.19, high * 0.12, skin, 6);
  out.round(x, y, z + high * 0.6, z + high, high * 0.08, 0.04, skin, 5);
}

/** A tower of Indian form: four sides that curve in, with a rib down the middle of each, and a small stupa on top. */
function sikhara(out: Solids, side: number, low: number, top: number, skin: Surface): void {
  const body = (top - low) * 0.68;
  const steps = 8;
  const wide = (t: number) => side * (1 - 0.62 * t ** 2.1);
  for (let i = 0; i < steps; i++) {
    const [a, b] = [i / steps, (i + 1) / steps];
    const w = wide(b);
    out.box(0, 0, w, w, low + body * a - 0.2, low + body * b, skin);
    out.box(0, 0, w * 1.12, w * 0.36, low + body * a - 0.2, low + body * b - body * 0.02, skin);
    out.box(0, 0, w * 0.36, w * 1.12, low + body * a - 0.2, low + body * b - body * 0.02, skin);
  }
  const crown = wide(1) / 2;
  out.round(0, 0, low + body - 0.1, low + body * 1.07, crown * 1.1, crown * 0.9, skin, 12).disc(0, 0, low + body * 1.07, crown * 0.9, skin, 12);
  out.round(0, 0, low + body * 1.07, low + body * 1.2, crown * 0.62, crown * 0.4, skin, 12);
  out.round(0, 0, low + body * 1.2, top, crown * 0.36, 0.05, skin === BRICK ? skin : GOLD, 10);
}

/** The bell, the rings and the point of a solid pagoda from `low` to `top`, `r` wide at its foot. */
function bell(out: Solids, r: number, low: number, top: number, form: 'bell' | 'bulb' | 'dome' | 'gourd', skin: Surface, broken = false): void {
  const high = top - low;
  const sides = r > 8 ? 32 : 20;
  // Radius shares by height shares.
  const lines: Record<typeof form, [number, number][]> = {
    bell: [[0, 1], [0.05, 1.02], [0.1, 0.92], [0.2, 0.82], [0.34, 0.74], [0.42, 0.62], [0.46, 0.46]],
    bulb: [[0, 0.8], [0.08, 0.95], [0.2, 1.02], [0.32, 0.98], [0.44, 0.8], [0.52, 0.56], [0.55, 0.4]],
    dome: [[0, 1], [0.18, 1], [0.32, 0.92], [0.44, 0.74], [0.52, 0.5], [0.55, 0.36]],
    gourd: [[0, 0.86], [0.14, 1], [0.34, 1.04], [0.5, 0.92], [0.6, 0.72], [0.66, 0.5]],
  };
  const line = lines[form];
  const until = broken ? Math.ceil(line.length * 0.7) : line.length;
  for (let i = 0; i + 1 < until; i++) {
    const [[a, p], [b, q]] = [line[i]!, line[i + 1]!];
    out.round(0, 0, low + high * a, low + high * b, r * p, r * q, skin, sides);
  }
  const [end, last] = line[until - 1]!;
  out.disc(0, 0, low + high * end, r * last, skin, sides);
  if (broken) {
    out.round(0, 0, low + high * end - 0.2, low + high * (end + 0.05), r * last * 0.7, r * last * 0.4, BRICK, 9);
    return;
  }
  // A box for relics over the older forms, then the rings, which narrow to the point.
  let z = low + high * end;
  if (form !== 'bell') {
    out.box(0, 0, r * last * 1.3, r * last * 1.3, z - 0.1, z + high * 0.05, skin);
    z += high * 0.05;
  }
  const rings = 7;
  const span = (top - z) * 0.62;
  for (let i = 0; i < rings; i++) {
    const [a, b] = [1 - (0.78 * i) / rings, 1 - (0.78 * (i + 0.8)) / rings];
    out.round(0, 0, z + (span * i) / rings - 0.05, z + (span * (i + 1)) / rings, r * last * 0.86 * a, r * last * 0.86 * b * 0.92, skin, 14);
  }
  // The gilt umbrella.
  const tip = skin === BRICK ? skin : GOLD;
  out.round(0, 0, z + span - 0.05, z + span * 1.12, r * last * 0.12, r * last * 0.24, tip, 10);
  out.round(0, 0, z + span * 1.12, top, r * last * 0.24, 0.04, tip, 10);
}

/** The two shrines of a gate, joined over the road while it is whole. */
function shrines(out: Solids, width: number, depth: number, height: number, passage: number, skin: Surface, look: Look): void {
  const wide = (width - passage) / 2;
  for (const s of [-1, 1]) {
    const x = (s * (passage + wide)) / 2;
    out.box(x, 0, wide + 0.6, depth + 0.6, -1.5, 0.5, skin);
    if (look === 'floor') continue;
    out.box(x, 0, wide, depth, 0, height * 0.66, skin);
    door(out, x, depth / 2 + 0.2, 0, wide * 0.45, 0, height * 0.5, skin);
    if (look === 'ruin') ragged(out, rectangle(x, 0, wide * 0.86, depth * 0.86), height * 0.66, height * 0.9, skin, 0.9, Math.round(width * 5) + s);
  }
  if (look === 'whole') {
    out.box(0, 0, width, depth, height * 0.66, height * 0.86, skin);
    out.box(0, 0, width * 0.7, depth * 0.7, height * 0.86, height, skin);
  }
}

/**
 * A hollow temple: a body of brick with porches at its front or on all four sides, terraces with small stupas at their corners, a second
 * body on top where it has two `storeys`, and a tower. As a ruin its tower is broken and its porches lie open, and one that never had a
 * tower has lost its flat roof and shows its walls and the cells inside. With a `passage` it is a gate, two shrines with a road between them.
 */
export function gu(out: Solids, shape: Of<'gu'>, look: Look): void {
  const { width, depth, height, storeys = 1, porches = 1, porch = Math.min(width, depth) * 0.3, tower = 'sikhara', surface = 'white', gilded = false, terraces = 3 } = shape;
  const side = Math.min(width, depth);
  const ruin = look === 'ruin';
  const skin = SKINS[surface];
  const body = shape.body ?? height * (storeys === 2 ? 0.27 : 0.34);
  if (shape.passage) return shrines(out, width, depth, height, shape.passage, ruin ? BRICK : skin, look);
  if (ruin && tower === 'none') {
    out.box(0, 0, width + side * 0.06 + 1, depth + side * 0.06 + 1, -1.5, 0.4, BRICK);
    const seed = Math.round(width * 11);
    ragged(out, rectangle(0, 0, width, depth), 0, body * 0.95, BRICK, Math.min(1.4, side * 0.12), seed);
    if (side > 12) ragged(out, rectangle(0, 0, width * 0.5, depth * 0.5), 0, body * 0.85, BRICK, 1.2, seed + 1);
    ragged(out, rectangle(0, (depth + porch) / 2, side * 0.46, porch), 0, body * 0.6, BRICK, Math.min(1, porch * 0.4), seed + 2);
    return;
  }
  out.box(0, 0, width + side * 0.06 + 1, depth + side * 0.06 + 1, -1.5, Math.min(1.2, body * 0.14), skin);
  if (look === 'floor') return;
  const windows = side > 12 ? patterned(skin, MATERIAL.windows, Math.max(4, width / 7), body * 0.9) : skin;
  out.box(0, 0, width, depth, 0, body, windows, skin);
  // Pilasters at the corners and a cornice.
  const post = side * 0.05;
  for (const x of [-1, 1]) for (const y of [-1, 1]) out.box((x * (width - post)) / 2, (y * (depth - post)) / 2, post + 0.6, post + 0.6, 0, body, skin);
  out.box(0, 0, width + side * 0.03, depth + side * 0.03, body * 0.93, body, skin);
  const wide = side * (porches === 4 ? 0.38 : 0.46);
  const sides = porches === 4 ? ([[0, 1], [1, 0], [0, -1], [-1, 0]] as const) : ([[0, 1]] as const);
  for (const [dx, dy] of sides) {
    const reach = porches === 4 && dy !== 1 && shape.even === false ? porch * 0.4 : porch;
    const [x, y] = [dx * (width / 2 + reach / 2), dy * (depth / 2 + reach / 2)];
    const [w, d] = dx ? [reach + 0.4, wide] : [wide, reach + 0.4];
    if (ruin) ragged(out, rectangle(x, y, w, d), 0, body * 0.7, BRICK, 1.2, Math.round(width * 7 + dx * 3 + dy));
    else {
      out.box(x, y, w, d, -1, body * 0.78, skin);
      // The porch's own low roof in two steps.
      out.box(x, y, w * (dx ? 0.98 : 0.74), d * (dx ? 0.74 : 0.98), body * 0.78, body * 0.9, skin);
    }
    door(out, dx * (width / 2 + reach + 0.2), dy * (depth / 2 + reach + 0.2), dx ? 1 : 0, wide * 0.4, 0, body * 0.72, skin);
  }
  if (tower === 'none') return;
  let z = body;
  let [w, d] = [width * 0.94, depth * 0.94];
  const rise = side * STEP;
  const terrace = (count: number, stupas: boolean) => {
    for (let i = 0; i < count; i++) {
      out.box(0, 0, w, d, z - 0.1, z + rise, skin);
      if (stupas && !ruin) for (const x of [-1, 1]) for (const y of [-1, 1]) corner(out, x * w * 0.46, y * d * 0.46, z + rise, Math.max(1.6, side * 0.11), skin);
      z += rise;
      [w, d] = [w - side * IN, d - side * IN];
    }
  };
  terrace(storeys === 2 ? Math.max(1, terraces - 1) : terraces, true);
  if (storeys === 2) {
    // The upper body, with a door on each side under a pediment, and its own terraces.
    [w, d] = [Math.min(w, width * 0.66), Math.min(d, depth * 0.66)];
    const upper = height * 0.2;
    out.box(0, 0, w, d, z, z + upper, w > 14 ? patterned(skin, MATERIAL.windows, Math.max(4, w / 5), upper * 0.9) : skin, skin);
    out.box(0, 0, w + side * 0.03, d + side * 0.03, z + upper * 0.92, z + upper, skin);
    door(out, 0, d / 2 + 0.2, 0, w * 0.2, z, upper * 0.75, skin);
    door(out, 0, -d / 2 - 0.2, 0, w * 0.2, z, upper * 0.75, skin);
    door(out, w / 2 + 0.2, 0, 1, d * 0.2, z, upper * 0.75, skin);
    door(out, -w / 2 - 0.2, 0, 1, d * 0.2, z, upper * 0.75, skin);
    z += upper;
    [w, d] = [w * 0.94, d * 0.94];
    terrace(terraces, true);
  }
  const base = Math.min(w, d);
  const top = gilded ? GOLD : skin;
  if (ruin) {
    out.box(0, 0, base * 0.9, base * 0.9, z - 0.1, z + (height - z) * 0.28, BRICK);
    ragged(out, rectangle(0, 0, base * 0.8, base * 0.8), z + (height - z) * 0.28, z + (height - z) * 0.5, BRICK, 1.2, Math.round(width * 13));
    return;
  }
  if (tower === 'stupa') bell(out, base * 0.5, z, height, 'bell', top);
  else sikhara(out, base * 0.86, z, height, top);
}

/** A ring of `n` equal sides, `r` from the middle of the figure to the middle of a side, with one side to the front. */
function regular(n: number, r: number): [number, number][] {
  const far = r / Math.cos(Math.PI / n);
  return Array.from({ length: n }, (_, k) => {
    const a = Math.PI / 2 - Math.PI / n + (2 * Math.PI * k) / n;
    return [Math.cos(a) * far, Math.sin(a) * far];
  });
}

/**
 * A solid pagoda: `terraces` of four sides, or of five, with a stair up the middle of each side and small stupas at their corners, a step of
 * eight sides, and a bell, a bulb, a dome or a gourd under a ringed point. As a ruin its point and the top of its bell are gone.
 */
export function zedi(out: Solids, shape: Of<'zedi'>, look: Look): void {
  const { base, height, terraces = 3, form = 'bell', sides = 4, surface = 'white', corners = true, foot = 0.36, foundation } = shape;
  const skin = SKINS[surface];
  const under = SKINS[foundation ?? surface];
  const ruin = look === 'ruin';
  const high = terraces ? height * foot : 0;
  const least = shape.round ?? 0.46;
  const wide = (i: number) => base * (terraces < 2 ? 1 : 1 - ((1 - least - 0.1) * i) / (terraces - 0.2));
  for (let i = 0; i < terraces; i++) {
    const [low, top] = [i ? (high * i) / terraces : -1.5, (high * (i + 1)) / terraces];
    out.prism(regular(sides, wide(i) / 2), low, top, under);
    out.prism(regular(sides, wide(i) / 2 + 0.35), top - Math.min(0.8, (high / terraces) * 0.2), top, under);
    if (corners && !ruin && (i === terraces - 1 || base > 30)) {
      for (const [x, y] of regular(sides, wide(i) / 2)) corner(out, x * 0.93, y * 0.93, top, Math.max(1.6, base * (i === terraces - 1 ? 0.13 : 0.07)), under);
    }
  }
  if (look === 'floor') return;
  if (terraces > 1 && sides === 4 && base > 14) {
    // Stairs up the middle of each side, as one steep block for each terrace.
    const step = base * 0.09;
    for (let i = 0; i < terraces; i++) {
      const away = wide(i) / 2 + step * 0.35;
      const top = (high * (i + 0.86)) / terraces;
      for (const [dx, dy] of [[0, 1], [1, 0], [0, -1], [-1, 0]] as const) out.box(dx * away, dy * away, dx ? step * 0.8 : step, dx ? step : step * 0.8, -1, top, under);
    }
  }
  const r = (base * least) / 2;
  let z = high;
  if (terraces) {
    const step = height * 0.03;
    out.prism(regular(8, r * 1.16), z - 0.1, z + step, skin);
    z += step;
  }
  bell(out, r, z, height, form, skin, ruin);
}
