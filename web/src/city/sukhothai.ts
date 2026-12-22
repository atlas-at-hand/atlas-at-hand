// Solids for Sukhothai: the towers under a closed lotus bud (phum), the bell-shaped stupas on square bases, some carried by elephants (lankan),
// the halls of columns with a Buddha at the back (wihan), the square shrines of brick around one (mondop), rows of Khmer towers (prangs), the
// kilns of the potters (kilns) and the gates through the three ramparts (pratu). landmarks.ts calls them. Sizes are those of the recipe in
// content/sukhothai/landmarks.yaml, and `height` is always the top above the ground, or of a hall its ridge.

import { type Colour, MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Skin = 'white' | 'worn' | 'brick' | 'laterite' | 'gold';

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
/** Stucco under whitewash, stucco that weather has greyed, bare brick, laterite, and gilt. */
const SKINS = {
  white: plain([238, 233, 221]),
  worn: plain([190, 176, 156]),
  brick: plain([164, 110, 84]),
  laterite: { material: MATERIAL.blocks, colour: [126, 96, 80] },
  gold: S.gold,
} as const satisfies Record<Skin, Surface>;
const DARK = plain([64, 52, 44]);
const FLOOR = plain([172, 156, 132]);
/** Roofs of glazed tiles, brown-green as the potters of Sukhothai made them, or of wooden shingles. */
const ROOF: Surface = { material: MATERIAL.tiles, colour: [150, 100, 66] };
const EDGE: Surface = { material: MATERIAL.tiles, colour: [98, 116, 84] };
const GABLE = plain([172, 126, 70]);
const TEAK = plain([124, 82, 56]);

const SIDES = [[0, 1], [1, 0], [0, -1], [-1, 0]] as const;

/** A Buddha who sits, `wide` from knee to knee, with his seat at z and his face to the front. */
function seated(out: Solids, x: number, y: number, z: number, wide: number, skin: Surface): void {
  out.box(x, y, wide, wide * 0.58, z, z + wide * 0.2, skin);
  out.box(x, y - wide * 0.05, wide * 0.62, wide * 0.4, z + wide * 0.2, z + wide * 0.32, skin);
  out.round(x, y - wide * 0.08, z + wide * 0.3, z + wide * 0.82, wide * 0.2, wide * 0.27, skin, 12);
  out.dome(x, y - wide * 0.08, z + wide * 0.82, wide * 0.27, wide * 0.12, skin, { sides: 12, rings: 2 });
  // The arms: one hand lies on the knee and touches the earth.
  for (const side of [-1, 1]) out.box(x + side * wide * 0.3, y + wide * 0.02, wide * 0.12, wide * 0.18, z + wide * 0.2, z + wide * 0.8, skin);
  head(out, x, y - wide * 0.06, z + wide * 0.9, wide * 0.3, skin);
}

/** A head `high` from the chin to the crown, with the flame over it. */
function head(out: Solids, x: number, y: number, z: number, high: number, skin: Surface): void {
  out.round(x, y, z, z + high * 0.55, high * 0.26, high * 0.36, skin, 10);
  out.dome(x, y, z + high * 0.55, high * 0.36, high * 0.42, skin, { sides: 10, rings: 3 });
  out.round(x, y, z + high * 0.95, z + high * 1.4, high * 0.12, 0.03, skin, 8);
}

/** A Buddha who stands, or walks with one foot ahead, `high` from the sole to the flame. */
function standing(out: Solids, x: number, y: number, z: number, high: number, skin: Surface, walking = false, across = false): void {
  const box = (dx: number, dy: number, w: number, d: number, low: number, top: number) =>
    across ? out.box(x + dy, y + dx, d, w, z + low, z + top, skin) : out.box(x + dx, y + dy, w, d, z + low, z + top, skin);
  const step = walking ? high * 0.05 : 0;
  box(-high * 0.055, step, high * 0.08, high * 0.11, 0, high * 0.46);
  box(high * 0.055, -step, high * 0.08, high * 0.11, 0, high * 0.46);
  // The robe hangs down behind both legs.
  box(0, -high * 0.03, high * 0.26, high * 0.05, high * 0.06, high * 0.78);
  box(0, 0, high * 0.22, high * 0.13, high * 0.44, high * 0.62);
  box(0, 0, high * 0.29, high * 0.14, high * 0.62, high * 0.79);
  for (const side of [-1, 1]) box(side * high * 0.17, side > 0 && walking ? high * 0.05 : 0, high * 0.055, high * 0.09, side > 0 && walking ? high * 0.52 : high * 0.36, high * 0.77);
  head(out, x, y, z + high * 0.8, high * 0.143, skin);
}

/** The front half of an elephant that stands out of a wall whose middle is x, y and which faces ax, ay. */
function elephant(out: Solids, x: number, y: number, ax: number, ay: number, z: number, high: number, skin: Surface): void {
  const at = (ahead: number, beside: number, long: number, wide: number, low: number, top: number) =>
    out.box(x + ax * ahead - ay * beside, y + ay * ahead + ax * beside, ax ? long : wide, ax ? wide : long, z + high * low, z + high * top, skin);
  at(high * 0.2, 0, high * 0.45, high * 0.5, 0.42, 0.9);
  for (const side of [-1, 1]) {
    at(high * 0.32, side * high * 0.16, high * 0.18, high * 0.16, 0, 0.45);
    at(high * 0.42, side * high * 0.28, high * 0.06, high * 0.18, 0.55, 0.92);
  }
  at(high * 0.52, 0, high * 0.26, high * 0.32, 0.55, 1);
  at(high * 0.68, 0, high * 0.1, high * 0.1, 0.08, 0.7);
}

/** Terraces in steps on a square, each `into` narrower than the last. Gives back the top. */
function steps(out: Solids, x: number, y: number, side: number, low: number, high: number, count: number, into: number, skin: Surface): number {
  for (let i = 0; i < count; i++) out.box(x, y, side - 2 * into * i, side - 2 * into * i, i ? low + (high * i) / count - 0.1 : low - 1.5, low + (high * (i + 1)) / count, skin);
  return low + high;
}

/** The bud, which swells and closes to a point, `r` wide at its widest. */
function bud(out: Solids, x: number, y: number, low: number, top: number, r: number, skin: Surface, broken: boolean): void {
  const high = top - low;
  // Radius shares by height shares: a neck, petals that open a little, the closed bud, and the rings of the point.
  const line: readonly (readonly [number, number])[] = [[0, 0.72], [0.05, 0.95], [0.12, 0.8], [0.18, 0.78], [0.34, 1], [0.48, 0.92], [0.62, 0.6], [0.72, 0.32], [0.86, 0.16], [1, 0.03]];
  const until = broken ? 6 : line.length;
  for (let i = 0; i + 1 < until; i++) {
    const [[a, p], [b, q]] = [line[i]!, line[i + 1]!];
    out.round(x, y, low + high * a, low + high * b, r * p, r * q, i >= 7 && skin === SKINS.white ? S.gold : skin, 14);
  }
  if (broken) out.disc(x, y, low + high * line[until - 1]![0], r * line[until - 1]![1], SKINS.brick, 14);
}

/** One tower: terraces, a tall square shaft with a niche on each side, and the bud. */
function tower(out: Solids, x: number, y: number, side: number, low: number, top: number, skin: Surface, broken = false): void {
  const high = top - low;
  const foot = steps(out, x, y, side, low, high * 0.3, 4, side * 0.075, skin);
  const shaft = side * 0.4;
  const head_ = low + high * 0.56;
  // Redented corners: two boxes across each other.
  out.box(x, y, shaft, shaft * 0.76, foot - 0.1, head_, skin).box(x, y, shaft * 0.76, shaft, foot - 0.1, head_, skin);
  out.box(x, y, shaft * 1.1, shaft * 1.1, head_ - high * 0.03, head_, skin);
  for (const [ax, ay] of SIDES) {
    const [w, d] = ax ? [0.25, shaft * 0.36] : [shaft * 0.36, 0.25];
    out.box(x + ax * shaft * 0.505, y + ay * shaft * 0.505, w, d, foot + high * 0.03, foot + high * 0.17, DARK);
  }
  bud(out, x, y, head_, top, shaft * 0.52, skin, broken);
}

/**
 * A tower under a lotus bud, the form that Sukhothai made its own. With `ring` it stands on a high platform with eight smaller towers around it,
 * those at the corners under bells and those between them of Khmer form, as at Wat Mahathat. As a ruin its point is gone.
 */
export function phum(out: Solids, { side, height, surface = 'white', ring = false }: Of<'phum'>, look: Look): void {
  const ruin = look === 'ruin';
  const skin = ruin ? SKINS.brick : SKINS[surface];
  if (look === 'floor') {
    steps(out, 0, 0, side, 0, Math.min(2.4, height * 0.15), 3, side * 0.06, SKINS.brick);
    return;
  }
  if (!ring) return tower(out, 0, 0, side, 0, height, skin, ruin);
  const base = steps(out, 0, 0, side, 0, height * 0.13, 2, 0.8, skin);
  // Monks who walk around the foot, as a band.
  out.box(0, 0, side + 0.5, side + 0.5, 0.4, 1.3, SKINS.worn, null);
  for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) {
    if (!x && !y) continue;
    const [px, py, wide] = [x * side * 0.365, y * side * 0.365, side * 0.2];
    const corner = x !== 0 && y !== 0;
    const top = height * (corner ? 0.56 : 0.5);
    if (corner) {
      const body = steps(out, px, py, wide, base, height * 0.2, 3, wide * 0.08, skin);
      if (ruin) out.round(px, py, body, body + height * 0.06, wide * 0.3, wide * 0.2, SKINS.brick, 10).disc(px, py, body + height * 0.06, wide * 0.2, SKINS.brick, 10);
      else bell(out, px, py, body, top, wide * 0.36, skin, 12);
    } else khmer(out, px, py, wide * 0.95, base, ruin ? base + (top - base) * 0.6 : top, skin, ruin);
  }
  tower(out, 0, 0, side * 0.56, base, height, skin, ruin);
}

/** A bell, the box over it and the ringed point. */
function bell(out: Solids, x: number, y: number, low: number, top: number, r: number, skin: Surface, sides = 24, broken = false): void {
  const high = top - low;
  for (let i = 0; i < 3; i++) out.round(x, y, low + high * 0.05 * i, low + high * 0.05 * (i + 1), r * (1.14 - i * 0.05), r * (1.12 - i * 0.05), skin, sides).disc(x, y, low + high * 0.05 * (i + 1), r * (1.12 - i * 0.05), skin, sides);
  const line: readonly (readonly [number, number])[] = [[0.15, 0.98], [0.2, 0.9], [0.32, 0.84], [0.42, 0.72], [0.48, 0.5], [0.5, 0.3]];
  for (let i = 0; i + 1 < line.length - (broken ? 1 : 0); i++) {
    const [[a, p], [b, q]] = [line[i]!, line[i + 1]!];
    out.round(x, y, low + high * a, low + high * b, r * p, r * q, skin, sides);
  }
  if (broken) {
    out.disc(x, y, low + high * 0.48, r * 0.5, SKINS.brick, sides).box(x, y, r * 0.55, r * 0.55, low + high * 0.47, low + high * 0.54, SKINS.brick);
    return;
  }
  out.box(x, y, r * 0.52, r * 0.52, low + high * 0.49, low + high * 0.56, skin);
  out.round(x, y, low + high * 0.56, low + high * 0.84, r * 0.22, r * 0.1, skin, 10);
  out.round(x, y, low + high * 0.84, top, r * 0.1, 0.03, skin === SKINS.white ? S.gold : skin, 8);
}

/**
 * A bell-shaped stupa of Lankan form on square terraces that take up `base` of its height. `elephants` stand out of each side of the lowest one,
 * `niches` hold a Buddha on each side, and `gallery` is a square of columns around it, so many metres wide. As a ruin it has lost its point.
 */
export function lankan(out: Solids, { side, height, base = 0.34, tiers = 3, elephants = 0, niches = false, gallery, surface = 'white' }: Of<'lankan'>, look: Look): void {
  const ruin = look === 'ruin';
  const skin = ruin ? SKINS.brick : SKINS[surface];
  if (look === 'floor') {
    steps(out, 0, 0, side, 0, Math.min(1.8, height * 0.12), 2, side * 0.08, SKINS.brick);
    return;
  }
  const foot = height * base;
  const first = elephants ? Math.max(foot * 0.55, 1.6) : foot / tiers;
  out.box(0, 0, side, side, -1.5, first, skin);
  if (elephants) {
    const high = first * 0.92;
    for (const [ax, ay] of SIDES) for (let i = 0; i < elephants; i++) {
      const t = ((i + 0.5) / elephants - 0.5) * side;
      elephant(out, ax * (side / 2) + ay * t, ay * (side / 2) + ax * t, ax, ay, 0, high, ruin ? SKINS.worn : skin);
    }
  }
  const into = Math.min(side * 0.09, 1.8);
  const rest = Math.max(1, tiers - 1);
  for (let i = 0; i < rest; i++) {
    const wide = side - 2 * into * (i + 1);
    out.box(0, 0, wide, wide, first - 0.1 + ((foot - first) * i) / rest, first + ((foot - first) * (i + 1)) / rest, skin);
  }
  const top = side - 2 * into * rest;
  if (niches) for (const [ax, ay] of SIDES) {
    const [w, d] = ax ? [side * 0.1, side * 0.24] : [side * 0.24, side * 0.1];
    out.box(ax * top * 0.5, ay * top * 0.5, w, d, first, foot + height * 0.09, skin);
    out.box(ax * (top * 0.5 + side * 0.052), ay * (top * 0.5 + side * 0.052), ax ? 0.2 : side * 0.14, ay ? 0.2 : side * 0.14, first + 0.2, foot + height * 0.05, DARK);
  }
  bell(out, 0, 0, foot, height, top * 0.44, skin, 24, ruin);
  if (gallery) for (const [ax, ay] of SIDES) for (let t = -gallery / 2; t < gallery / 2 - 0.1; t += gallery / 8) {
    out.box(ax * (gallery / 2) + ay * t, ay * (gallery / 2) + ax * t, 0.6, 0.6, -0.5, ruin || surface !== 'white' ? 0.8 + ((Math.abs(t) * 7) % 1.6) : 3, SKINS.laterite);
  }
}

/** Roofs in tiers that sweep low, over a hall: the highest in the middle, and lower ones towards both ends and along the sides. */
function roofs(out: Solids, width: number, depth: number, eaves: number, top: number): void {
  const rise = top - eaves;
  const inner = width * 0.62;
  out.gable(0, 0, inner, depth * 0.62, eaves + rise * 0.32, rise * 0.68, ROOF, GABLE, 0.5);
  for (const side of [-1, 1]) {
    out.gable(0, side * depth * 0.4, inner * 0.96, depth * 0.2, eaves + rise * 0.22, rise * 0.64, ROOF, GABLE, 0.5);
    // The skirts over the side aisles.
    const [near, far] = [side * inner * 0.5, side * (width / 2 + 0.9)];
    const [a, b] = side === 1 ? [-depth / 2 - 0.5, depth / 2 + 0.5] : [depth / 2 + 0.5, -depth / 2 - 0.5];
    out.quad([far, a, eaves - 0.4], [far, b, eaves - 0.4], [near, b, eaves + rise * 0.36], [near, a, eaves + rise * 0.36], EDGE);
    // A horn on each gable.
    out.box(0, side * (depth * 0.31 + 0.5), 0.3, 0.3, top - 0.2, top + Math.min(1.4, rise * 0.14), S.gold);
  }
}

/**
 * A hall of `rows` rows of columns on a platform, under roofs in tiers, with a Buddha at the back who is seated or stands (`buddha`, so many
 * metres wide or high). Its sides are open over a low wall, or `closed`. As a ruin the platform, the columns, each broken at its own height, and
 * the Buddha are left, and as a floor the platform with stumps.
 */
export function wihan(out: Solids, { width, depth, height, base = 1, rows = 4, buddha, posture = 'seated', closed = false, columns = 'laterite', statue = 'worn' }: Of<'wihan'>, look: Look, seed = 0): void {
  const ruin = look === 'ruin';
  const low = look === 'floor' ? Math.min(base, 0.8) : base;
  const ground = ruin || look === 'floor' ? SKINS.brick : SKINS.white;
  out.box(0, 0, width + 1.6, depth + 1.6, -1.5, low * 0.6, ground, FLOOR);
  out.box(0, 0, width, depth, low * 0.6 - 0.1, low, ground, FLOOR);
  out.box(0, depth / 2 + 1.6, Math.min(4, width * 0.3), 2.2, -1, low * 0.6, ground);
  const random = dice(seed + Math.round(width * 7 + depth));
  const eaves = low + Math.max(3, (height - low) * 0.36);
  const count = Math.max(3, Math.round(depth / 4));
  const thick = Math.min(1, width * 0.05);
  const post = SKINS[columns];
  for (let r = 0; r < rows; r++) {
    const x = (((r + 0.5) / rows) * 2 - 1) * width * 0.48;
    // The two middle rows carry the high roof.
    const tall = low + (rows > 2 && r > 0 && r < rows - 1 ? (eaves - low) * 1.35 : eaves - low);
    for (let k = 0; k < count; k++) {
      const y = -depth * 0.46 + (depth * 0.92 * (k + 0.5)) / count;
      if (buddha && Math.abs(x) < buddha * 0.55 && y < -depth * 0.5 + buddha * 0.9 + 1) continue;
      const share = random();
      if (look === 'whole') out.round(x, y, low, tall, thick / 2, thick / 2, SKINS.white, 8);
      else if (share > 0.13) {
        const top = low + (look === 'floor' ? 0.3 + share * 0.5 : (tall - low) * (0.3 + share * 0.7));
        out.round(x, y, low - 0.1, top, thick / 2, thick / 2, post, 8).disc(x, y, top, thick / 2, post, 8);
      }
    }
  }
  if (buddha && look !== 'floor') {
    const skin = SKINS[look === 'whole' ? 'gold' : statue];
    const y = -depth / 2 + (posture === 'seated' ? buddha * 0.42 : buddha * 0.12) + 0.9;
    const seat = posture === 'seated' ? buddha * 0.2 : 0.8;
    out.box(0, y, posture === 'seated' ? buddha * 1.2 : buddha * 0.42, posture === 'seated' ? buddha * 0.8 : buddha * 0.26, low - 0.1, low + seat, SKINS[look === 'whole' ? 'white' : 'brick']);
    if (posture === 'seated') seated(out, 0, y, low + seat, buddha, skin);
    else standing(out, 0, y, low + seat, buddha, skin);
    // The wall behind the image.
    if (ruin) out.box(0, -depth / 2 + 0.35, Math.min(width * 0.8, buddha * 1.1), 0.7, low - 0.1, low + buddha * (posture === 'seated' ? 0.5 : 0.62), SKINS.brick);
  }
  if (look !== 'whole') {
    if (closed && ruin) ragged(out, rectangle(0, 0, width, depth), low, low + (eaves - low) * 0.6, SKINS.brick, 0.7, seed + 5);
    return;
  }
  const wall = closed ? eaves : low + 1.1;
  for (const side of [-1, 1]) out.box((side * width) / 2 - side * 0.3, 0, 0.6, depth, low - 0.1, wall, SKINS.white);
  out.box(0, -depth / 2 + 0.3, width, 0.6, low - 0.1, eaves + (height - eaves) * 0.3, SKINS.white);
  if (closed) {
    for (const side of [-1, 1]) out.box(side * width * 0.32, depth / 2 - 0.3, width * 0.36, 0.6, low - 0.1, eaves, SKINS.white);
  }
  roofs(out, width, depth, eaves, height);
}

/**
 * A square shrine of brick around a Buddha, with thick walls and one tall slit of a door, under a roof in steps that ends in a point. `buddha` is
 * the width of the seated image inside, or its height where it stands. With `four` images stand or walk on the outer sides of a block instead.
 * As a ruin the walls stand without the roof, and as a floor their feet.
 */
export function mondop(out: Solids, { width, depth, height, wall, buddha, posture = 'seated', four = false, porch = 0, statue = 'white', roof = 'steps' }: Of<'mondop'>, look: Look, seed = 0): void {
  const skin = look === 'whole' ? SKINS.white : SKINS.worn;
  const side = Math.min(width, depth);
  out.box(0, 0, width + 2, depth + 2, -1.5, 0.8, look === 'whole' ? SKINS.white : SKINS.brick, FLOOR);
  const image = SKINS[look === 'whole' && !four ? 'gold' : statue];
  if (look === 'floor') {
    ragged(out, rectangle(0, 0, width, depth), 0.8, 0.8 + wall * 0.35, SKINS.brick, side * 0.12, seed + 3);
    return;
  }
  if (four) {
    // A solid block, with a tall image in a frame of brick on each side.
    // Its plaster has fallen off a ruin, so that the images stand out from the brick.
    out.box(0, 0, width * 0.62, depth * 0.62, 0.7, 0.7 + wall, look === 'whole' ? skin : SKINS.brick);
    SIDES.forEach(([ax, ay], i) => {
      const [x, y] = [ax * width * 0.34, ay * depth * 0.34];
      if (i === 2) {
        // The image that lies down.
        out.box(x, y, width * 0.44, depth * 0.08, 0.8, 0.8 + wall * 0.24, image).dome(x + width * 0.24, y, 0.8 + wall * 0.1, wall * 0.13, wall * 0.13, image, { sides: 8, rings: 2 });
      } else if (i === 0) seated(out, x, y + side * 0.03, 0.8, wall * 0.62, image);
      else standing(out, x, y, 0.8, wall * 0.94, image, i === 1, ax !== 0);
      for (const s of [-1, 1]) out.box(ax * width * 0.36 + (ax ? 0 : s * width * 0.27), ay * depth * 0.36 + (ay ? 0 : s * depth * 0.27), ax ? width * 0.16 : side * 0.06, ay ? depth * 0.16 : side * 0.06, 0.7, 0.7 + wall * 0.98, skin);
    });
  } else {
    const thick = side * (side > 16 ? 0.11 : 0.09);
    const gap = Math.max(1.6, width * 0.16);
    const front = (width - gap) / 2;
    const top = 0.8 + wall;
    for (const s of [-1, 1]) {
      out.box(s * (width / 2 - thick / 2), 0, thick, depth, 0.7, top, skin);
      out.box(s * (gap / 2 + front / 2), depth / 2 - thick / 2, front, thick, 0.7, top, skin);
      // The sides of the door lean together towards a point.
      out.box(s * gap * 0.38, depth / 2 - thick / 2, gap * 0.26, thick, 0.7 + wall * 0.62, top, skin);
    }
    out.box(0, -depth / 2 + thick / 2, width, thick, 0.7, top, skin);
    out.box(0, 0, width * 0.98, depth * 0.98, 0.7, 0.9, FLOOR);
    if (buddha) {
      if (posture === 'seated') seated(out, 0, -depth * 0.06, 0.9 + buddha * 0.1, buddha, image);
      else standing(out, 0, -depth * 0.12, 0.9, buddha, image);
    }
  }
  if (porch) {
    for (const s of [-1, 1]) out.box(s * width * 0.24, depth / 2 + porch / 2, side * 0.07, porch, 0.2, 0.8 + wall * 0.5, skin);
    if (look === 'whole') out.gable(0, depth / 2 + porch / 2, width * 0.55, porch, 0.8 + wall * 0.5, width * 0.22, ROOF, GABLE, 0.4);
  }
  if (look !== 'whole') return;
  // The roof: hips that shrink one over the other, and a gilt point.
  const eaves = 0.8 + wall;
  const rise = height - eaves;
  if (roof === 'gable') {
    out.gable(0, 0, width, depth, eaves, rise, ROOF, GABLE, 0.8);
    return;
  }
  const count = 4;
  for (let i = 0; i < count; i++) {
    const wide = 1 - i * 0.22;
    out.hip(0, 0, width * wide, depth * wide, eaves + rise * 0.19 * i, rise * 0.27, i % 2 ? EDGE : ROOF, 0.6);
  }
  out.round(0, 0, eaves + rise * 0.74, height, side * 0.05, 0.04, S.gold, 8);
}

/** A tower of Khmer form: a body with a door or a false door on each side, and tiers that shrink like an ear of maize. */
function khmer(out: Solids, x: number, y: number, side: number, low: number, top: number, skin: Surface, broken: boolean): void {
  const full = broken ? low + (top - low) / 0.6 : top;
  const high = full - low;
  const z = (share: number) => Math.min(top, low + high * share);
  out.box(x, y, side, side, low - 0.8, z(0.08), skin);
  out.box(x, y, side * 0.86, side * 0.66, z(0.08) - 0.1, z(0.4), skin).box(x, y, side * 0.66, side * 0.86, z(0.08) - 0.1, z(0.4), skin);
  for (const [ax, ay] of SIDES) {
    const [w, d] = ax ? [side * 0.1, side * 0.34] : [side * 0.34, side * 0.1];
    out.box(x + ax * side * 0.46, y + ay * side * 0.46, w, d, z(0.08) - 0.1, z(0.33), skin);
    out.box(x + ax * side * 0.515, y + ay * side * 0.515, ax ? 0.2 : side * 0.17, ay ? 0.2 : side * 0.17, z(0.09), z(0.25), DARK);
  }
  let wide = side * 0.86;
  const tiers = 6;
  for (let i = 0; i < tiers; i++) {
    const [a, b] = [0.4 + (0.48 * i) / tiers, 0.4 + (0.48 * (i + 1)) / tiers];
    if (low + high * a >= top - 0.05) {
      out.disc(x, y, top, wide * 0.55, skin, 12);
      return;
    }
    const next = wide * (i < 3 ? 0.94 : 0.84);
    out.round(x, y, z(a) - 0.05, z(b), wide * 0.55, next * 0.52, skin, 12).disc(x, y, z(b), next * 0.55, skin, 12);
    wide = next;
  }
  out.dome(x, y, low + high * 0.88, wide * 0.52, high * 0.08, skin, { sides: 12, rings: 3 });
  out.round(x, y, low + high * 0.95, full, side * 0.03, 0.03, skin === SKINS.white ? S.gold : skin, 6);
}

/**
 * `count` Khmer towers side by side on one platform, `gap` metres from middle to middle, each `side` wide. The middle one is the highest. With
 * `hall` a hall of columns stands before the middle one. `left` are the numbers of those that still stand as a ruin; the others are stumps.
 */
export function prangs(out: Solids, { side, height, count = 3, gap, surface = 'laterite', hall, left = [], stump = 2.8 }: Of<'prangs'>, look: Look, seed = 0): void {
  const ruin = look === 'ruin' || look === 'floor';
  const span = (count - 1) * gap;
  out.box(0, 0, span + side * 1.5, side * 1.5, -1.5, 0.9, SKINS.laterite, FLOOR);
  for (let i = 0; i < count; i++) {
    const x = i * gap - span / 2;
    const top = height * (count > 1 && i !== (count - 1) / 2 ? 0.84 : 1);
    const stands = !ruin || (look === 'ruin' && left.includes(i));
    if (stands) khmer(out, x, 0, side, 0.9, top, SKINS[surface], false);
    else out.box(x, 0, side * 0.86, side * 0.86, 0.8, 2, SKINS.laterite).box(x, 0, side * 0.55, side * 0.55, 1.9, look === 'floor' ? 2.1 : stump, SKINS.laterite);
  }
  if (!hall) return;
  const [wide, deep] = hall;
  const undo = out.shift(0, side * 0.6 + deep / 2, 0);
  wihan(out, { kind: 'wihan', width: wide, depth: deep, height: Math.min(height * 0.6, wide * 1.1), base: 0.9, rows: 4, closed: true, columns: 'laterite' }, look, seed);
  undo();
}

/** `count` kilns side by side in a bank of earth, each a long vault of brick with a fire hole in front and a chimney at the back. Not whole, their vaults fell in. */
export function kilns(out: Solids, { count, spacing, length = 6 }: Of<'kilns'>, look: Look, seed = 0): void {
  const random = dice(seed + count);
  const earth: Surface = { material: MATERIAL.grass, colour: [128, 112, 78] };
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * spacing;
    const [wide, long] = [length * 0.42, length * (0.85 + random() * 0.3)];
    out.box(x, 0, wide + 1.4, long + 1, -1, 0.5, earth);
    if (look === 'whole') {
      for (const [share, low, high] of [[1, 0.4, 1.1], [0.8, 1, 1.5], [0.45, 1.4, 1.75]] as const) out.box(x, 0, wide * share, long * (0.7 + share * 0.3), low, high, SKINS.brick);
      out.round(x, -long / 2 + 0.5, 0.4, 3.1, 0.75, 0.5, SKINS.brick, 10).disc(x, -long / 2 + 0.5, 3.05, 0.42, DARK, 10);
      out.box(x, long / 2 + 0.04, wide * 0.42, 0.12, 0.35, 1, DARK);
    } else {
      ragged(out, rectangle(x, 0, wide, long), 0.4, 0.4 + 0.5 + random() * 0.6, SKINS.brick, 0.35, seed + i * 7, true, { part: 1.4, gaps: 0.12 });
      out.box(x, 0, wide - 0.5, long - 0.5, 0.4, 0.55, DARK);
    }
  }
}

/** A gate through the ramparts: two shoulders of brick and earth with a road between them, and over it a watch house of teak. Not whole, the shoulders are left. */
export function pratu(out: Solids, { width, depth, height, passage = 6 }: Of<'pratu'>, look: Look): void {
  const wide = (width - passage) / 2;
  const bank: Surface = look === 'whole' ? SKINS.laterite : { material: MATERIAL.grass, colour: [122, 116, 78] };
  const high = look === 'whole' ? height * 0.55 : height * 0.34;
  for (const s of [-1, 1]) {
    const x = s * (passage / 2 + wide / 2);
    out.box(x, 0, wide, depth, -1.5, high * 0.7, bank);
    out.box(x, 0, wide * 0.84, depth * 0.78, high * 0.65, high, bank);
    if (look !== 'whole') out.box(x - s * wide * 0.42, 0, wide * 0.16, depth * 0.8, -0.5, high * 0.85, SKINS.laterite);
  }
  if (look !== 'whole') return;
  for (const s of [-1, 1]) for (const y of [-1, 1]) out.box(s * (passage / 2 - 0.3), y * depth * 0.22, 0.5, 0.5, -0.5, high + 2.6, TEAK);
  out.box(0, 0, passage + 3, depth * 0.55, high, high + 0.4, TEAK);
  out.box(0, 0, passage + 2, depth * 0.48, high + 0.4, high + 1.4, TEAK, null);
  out.hip(0, 0, passage + 3, depth * 0.55, high + 2.4, height - high - 2.4, ROOF, 0.7);
}

/** A Buddha of stucco in the open, seated or on foot, `height` metres high on a plinth. Not whole, the plinth is left with the lower half of the image. */
export function phra(out: Solids, { height, posture = 'seated', surface = 'white', plinth = 1.5 }: Of<'phra'>, look: Look): void {
  const skin = SKINS[surface];
  const wide = posture === 'seated' ? (height - plinth) / 1.32 : (height - plinth) * 0.4;
  out.box(0, 0, wide * 1.3, posture === 'seated' ? wide * 0.9 : wide * 0.8, -1.5, plinth * 0.6, SKINS.brick);
  out.box(0, 0, wide * 1.15, posture === 'seated' ? wide * 0.75 : wide * 0.66, plinth * 0.5, plinth, look === 'whole' ? skin : SKINS.brick);
  if (look !== 'whole') {
    out.box(0, 0, wide * (posture === 'seated' ? 0.95 : 0.6), wide * 0.5, plinth - 0.1, plinth + (height - plinth) * 0.24, SKINS.brick);
    return;
  }
  if (posture === 'seated') seated(out, 0, 0, plinth, wide, skin);
  else standing(out, 0, 0, plinth, height - plinth, skin, posture === 'walking');
}
