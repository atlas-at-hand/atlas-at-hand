// Solids for the buildings of Chichen Itza: the pyramid of Kukulkan and others with a stair on every side and serpents' heads at
// its foot, temples behind a hall of columns, halls of columns with vaulted or thatched roofs, the Great Ball Court between
// upright walls, dance platforms and the rack of skulls, the round Caracol, and Puuc houses with masks of stone mosaic.
// landmarks.ts calls them. Sizes are those of the recipe in content/chichen_itza/landmarks.yaml. `whole` is stucco painted
// white and red, `ruin` the bare limestone, much of it put up again, and `grass` a mound under trees.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import { frustum } from './mexico';
import type { Look, Shape } from './model';
import { dice, rectangle, type Solids } from './solids';
import { CREAM, MOUND, mound, RED, SKINS, type Skin, stairs } from './tikal';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const DARK = S.dark;
const THATCH: Surface = { material: MATERIAL.thatch, colour: [156, 132, 90] };
/** The upper walls of a Puuc house: small cut stones set as lattice and frets, painted or bare. */
export const MOSAIC: Surface = { material: MATERIAL.carved, colour: [176, 92, 70], a: 1.2, b: 0 };
export const BARE_MOSAIC: Surface = { material: MATERIAL.carved, colour: [158, 151, 133], a: 1.2, b: 0 };
const BONE: Surface = { material: MATERIAL.plain, colour: [222, 214, 196] };

export const lived = (look: Look) => look === 'whole' || look === 'early';
export const skinOf = (look: Look, colour: 'red' | 'white' | 'stone' = 'white'): Skin => SKINS[lived(look) ? colour : 'stone'];
/** A stair of the northern pyramids climbs at 45 degrees. landmarks.py has the same. */
const RUN = 1;

/** The head of a serpent, looking along +y from its neck at (x, y). */
function serpent(out: Solids, x: number, y: number, low: number, size: number, surface: Surface, mouth: Surface): void {
  out.box(x, y + size * 0.5, size * 0.62, size, low, low + size * 0.62, surface);
  out.box(x, y + size * 1.05, size * 0.56, size * 0.4, low, low + size * 0.2, surface);
  out.box(x, y + size * 1.02, size * 0.5, size * 0.3, low + size * 0.2, low + size * 0.36, mouth, null);
  out.box(x, y + size * 1.08, size * 0.58, size * 0.46, low + size * 0.36, low + size * 0.66, surface);
}

/** Walls around a room with a door in the front, open above or under a flat roof with a row of battlements along its edge. */
function room(out: Solids, y: number, [w, d]: Flat, low: number, high: number, door: number, skin: Skin, roofed: boolean): void {
  const top = low + high;
  out.box(0, y, w, d, low - 0.4, roofed ? top : low + high * 0.62, skin.face, roofed ? skin.floor : S.paving);
  out.box(0, y + d / 2 + 0.06, door, 0.16, low, low + high * 0.5, DARK, null);
  // Two columns part the door into three.
  for (const s of door > 4 ? [-1, 1] : []) out.box(s * door / 6, y + d / 2 + 0.3, 0.7, 0.7, low, low + high * 0.5, skin.trim, null);
  if (!roofed) return;
  for (const [at, thick] of [[0.55, 0.3], [0.86, 0.3]] as const) out.box(0, y, w + 0.5, d + 0.5, low + high * at, low + high * at + thick, skin.trim);
  const count = Math.max(3, Math.round(w / 2.4));
  for (let i = 0; i < count; i++) {
    for (const side of [-1, 1]) out.box(((i + 0.5) / count - 0.5) * w, y + side * (d / 2 - 0.25), w / count * 0.5, 0.4, top, top + 0.9, skin.trim);
  }
}

/** A square pyramid in tiers with a stair on each side, or on its front only, serpents at the foot of the front one, and a temple on top. */
export function kukulkan(out: Solids, { width, height, tiers = 9, top = 0.36, temple = 6, stair = width * 0.17, single, serpents = true, colour = 'white' }: Of<'kukulkan'>, look: Look): void {
  const skin = skinOf(look, colour);
  const [half, reach] = [width / 2, (width / 2) * top];
  const from = Math.max(half + 1, reach + height * RUN);
  if (look === 'grass') {
    // Trees and rubble hide the tiers. What is left of the temple looks out of them, and some of the stairs.
    mound(out, 0, 0, width, width, height, top);
    stairs(out, 0, stair, from, reach, -0.5, height * 0.94, SKINS.stone);
    if (temple > 4) out.box(0, 0, width * top * 0.72, width * top * 0.64, height * 0.8, height + temple * 0.8, SKINS.stone.face, MOUND);
    return;
  }
  for (let i = 0; i < tiers; i++) {
    const [a, b] = [1 - ((1 - top) * i) / tiers, 1 - ((1 - top) * (i + 1)) / tiers];
    const [low, up] = [(height * i) / tiers, (height * (i + 1)) / tiers];
    const [foot, head] = [width * a, width * (a * 0.55 + b * 0.45)];
    frustum(out, 0, 0, [foot, foot], i ? low : -2, [head, head], up, skin.face, skin.floor);
    // A band runs along the edge of each tier, and panels hang from it.
    out.box(0, 0, head + 0.5, head + 0.5, up - (up - low) * 0.26, up - 0.05, skin.trim, skin.floor);
  }
  for (const side of single ? ([0] as const) : ([0, 1, 2, 3] as const)) {
    stairs(out, side, stair, from, reach, -0.5, height, skin);
    const at = (across: number, away: number, z: number): [number, number, number] =>
      side === 0 ? [across, away, z] : side === 1 ? [away, -across, z] : side === 2 ? [-across, -away, z] : [-away, across, z];
    // Broad balustrades, a little higher than the steps.
    for (const [l, r] of [[-stair / 2 - 0.9, -stair / 2 + 0.3], [stair / 2 - 0.3, stair / 2 + 0.9]] as const) {
      out.quad(at(r, from, 0.8), at(l, from, 0.8), at(l, reach, height + 0.8), at(r, reach, height + 0.8), skin.trim);
      out.quad(at(l, from, -0.5), at(l, from, 0.8), at(l, reach, height + 0.8), at(l, reach, height - 0.5), skin.trim).quad(at(l, from, 0.8), at(l, from, -0.5), at(l, reach, height - 0.5), at(l, reach, height + 0.8), skin.trim);
      out.quad(at(r, from, -0.5), at(r, from, 0.8), at(r, reach, height + 0.8), at(r, reach, height - 0.5), skin.trim).quad(at(r, from, 0.8), at(r, from, -0.5), at(r, reach, height - 0.5), at(r, reach, height + 0.8), skin.trim);
      out.quad(at(r, from, -0.5), at(l, from, -0.5), at(l, from, 0.8), at(r, from, 0.8), skin.trim);
    }
  }
  if (serpents) for (const s of [-1, 1]) serpent(out, s * (stair / 2 + 0.3), from, -0.1, Math.min(2.6, width * 0.06), skin.trim, lived(look) ? RED : DARK);
  if (temple > 0 && look !== 'early') room(out, 0, [width * top * 0.72, width * top * 0.66], height, temple, width * top * 0.32, skin, true);
}

/** Rows of columns standing free, `rows` deep and `count` wide, from `low` up to `high`. In a ruin some are broken. */
function columns(out: Solids, x: number, y: number, [w, d]: Flat, count: number, rows: number, low: number, high: number, surface: Surface, broken: boolean, seed: number, thick = 0.7): void {
  const random = dice(seed);
  for (let i = 0; i < count; i++) {
    for (let j = 0; j < rows; j++) {
      const share = broken ? 0.3 + random() * 0.75 : 1;
      out.box(x + ((i + 0.5) / count - 0.5) * w, y + (rows > 1 ? (j / (rows - 1) - 0.5) * (d - thick) : 0), thick, thick, low - 0.3, low + (high - low) * Math.min(1, share), surface);
    }
  }
}

/** Vaults side by side over rows of columns: a beam along the front and a low ridge over each aisle. */
function vaults(out: Solids, x: number, y: number, [w, d]: Flat, aisles: number, low: number, rise: number, skin: Skin): void {
  out.box(x, y, w, d, low, low + rise * 0.45, skin.face, skin.floor);
  out.box(x, y, w + 0.4, d + 0.4, low + rise * 0.45, low + rise * 0.6, skin.trim);
  for (let i = 0; i < aisles; i++) {
    const deep = d / aisles;
    frustum(out, x, y + ((i + 0.5) / aisles - 0.5) * d, [w * 0.99, deep * 0.94], low + rise * 0.6, [w * 0.985, deep * 0.4], low + rise, skin.floor);
  }
}

/**
 * A temple with room for many: a pyramid in few broad tiers, a stair on its front, and on its back half a wide temple whose roof rests
 * on pillars, with two serpents as columns in its door. `porch` is the hall of columns (width, depth) at its foot.
 */
export function guerreros(out: Solids, { width, depth, height, tiers = 4, temple, porch, stair = width * 0.28, colour = 'white' }: Of<'guerreros'>, look: Look, seed = 0): void {
  const skin = skinOf(look, colour);
  const [tw, td, th] = temple;
  const y = -(depth * 0.86 - td) / 2 + 0.8;
  if (look === 'grass') {
    mound(out, 0, 0, width, depth, height, 0.7);
    if (porch) frustum(out, 0, depth / 2 + porch[1] / 2, [porch[0], porch[1]], -1, [porch[0] * 0.94, porch[1] * 0.5], 1.6, MOUND);
    return;
  }
  for (let i = 0; i < tiers; i++) {
    const [a, b] = [1 - (0.14 * i) / tiers, 1 - (0.14 * (i + 1)) / tiers];
    const [low, up] = [(height * i) / tiers, (height * (i + 1)) / tiers];
    // A sloping foot under an upright band of reliefs.
    frustum(out, 0, 0, [width * a, depth * a], i ? low : -2, [width * b, depth * b], low + (up - low) * 0.55, skin.face, null);
    out.box(0, 0, width * (a + b) / 2, depth * (a + b) / 2, low + (up - low) * 0.55, up, skin.trim, skin.floor);
  }
  const reach = depth * 0.43;
  if (stair) stairs(out, 0, stair, Math.max(depth / 2 + 1, reach + height * RUN), reach, -0.5, height, skin);
  const open = !lived(look);
  if (open) {
    // The roof has fallen: walls to half their height, and the pillars inside them.
    for (const s of [-1, 1]) out.box(s * (tw / 2 - 0.5), y, 1, td, height - 0.3, height + th * 0.55, skin.face, skin.floor);
    out.box(0, y - td / 2 + 0.5, tw, 1, height - 0.3, height + th * 0.55, skin.face, skin.floor);
    for (const s of [-1, 1]) out.box(s * tw * 0.33, y + td / 2 - 0.5, tw * 0.34, 1, height - 0.3, height + th * 0.55, skin.face, skin.floor);
    columns(out, 0, y, [tw * 0.84, td * 0.7], Math.max(2, Math.round(tw / 4)), Math.max(2, Math.round(td / 4.5)), height, height + th * 0.5, skin.floor, false, seed);
  } else {
    room(out, y, [tw, td], height, th, tw * 0.3, skin, true);
    if (porch) {
      const [pw, pd] = porch;
      const rows = Math.max(2, Math.round(pd / 3.4));
      columns(out, 0, depth / 2 + pd / 2 + 1, [pw, pd], Math.round(pw / 3.6), rows, 0.4, 3.4, skin.trim, false, seed);
      vaults(out, 0, depth / 2 + pd / 2 + 1, [pw + 1, pd + 1.4], rows, 3.4, 2, skin);
    }
  }
  if (open && porch) columns(out, 0, depth / 2 + porch[1] / 2 + 1, [...porch], Math.round(porch[0] / 3.6), Math.max(2, Math.round(porch[1] / 3.4)), 0.3, 3, skin.floor, true, seed);
  // Two serpents hold up the lintel with their tails, and before them lies the figure that Le Plongeon named Chac Mool.
  for (const s of [-1, 1]) {
    const at = [s * tw * 0.09, y + td / 2 + 0.5] as const;
    out.box(at[0], at[1], 0.9, 0.9, height, height + th * 0.55, lived(look) ? RED : skin.floor);
    serpent(out, at[0], at[1] + 0.3, height, 1.5, skin.trim, RED);
  }
  const front = Math.min(depth * 0.4, y + td / 2 + 4.5);
  out.box(0, front, 1.5, 0.7, height, height + 0.55, skin.trim).box(0.6, front, 0.4, 0.5, height + 0.5, height + 1.1, skin.trim).box(-0.6, front, 0.4, 0.6, height + 0.4, height + 0.9, skin.trim);
}

/**
 * A hall of columns on a platform `base` high, `rows` deep, with a wall along its back and vaults, or thatch, over it. `patio` (width,
 * depth) is a square yard behind it with columns around its open middle, as in the building called the Market.
 */
export function hypostyle(out: Solids, { width, depth, height, rows = 3, base = 1, patio, thatch, open, colour = 'white' }: Of<'hypostyle'>, look: Look, seed = 0): void {
  const skin = skinOf(look, colour);
  const grown = look === 'grass';
  const back = patio ? patio[1] : 0;
  const mid = back / 2;
  const count = Math.max(2, Math.round(width / 3.4));
  if (grown) {
    frustum(out, 0, mid, [width + 3, depth + 3], -2, [width - 2, Math.max(2, depth - 4)], base + height * 0.35, MOUND);
    if (patio) frustum(out, 0, mid - depth / 2 - back / 2, [patio[0] + 3, back + 3], -2, [patio[0] - 3, back - 3], base + 1, MOUND);
    return;
  }
  out.box(0, mid, width + 2, depth + 2, -2, base, skin.face, skin.floor);
  if (base > 0.8) stairs(out, 0, Math.min(width * 0.3, 16), mid + depth / 2 + 1 + base, mid + depth / 2 + 1, -0.4, base, skin);
  const high = base + height * 0.62;
  columns(out, 0, mid + 0.6, [width - 0.6, depth - 1.6], count, rows, base, high, lived(look) ? skin.trim : skin.floor, look === 'ruin', seed);
  if (!open) {
    out.box(0, mid - depth / 2 + 0.4, width, 0.8, base - 0.2, look === 'ruin' ? base + height * 0.4 : high, skin.face, skin.floor);
    // A bench runs along the back wall.
    out.box(0, mid - depth / 2 + 1.5, width * 0.98, 1.5, base - 0.2, base + 0.6, skin.trim);
  }
  if (look !== 'ruin') {
    if (thatch) out.hip(0, mid, width, depth, high, height * 0.38 + depth * 0.18, THATCH, 0.9);
    else vaults(out, 0, mid, [width, depth], rows, high, height * 0.38, skin);
  }
  if (!patio) return;
  const [pw, pd] = patio;
  const y = mid - depth / 2 - pd / 2;
  const wall = look === 'ruin' ? base + 1.2 : high;
  out.box(0, y, pw + 2, pd, -2, base, skin.face, skin.floor);
  for (const s of [-1, 1]) out.box(s * (pw / 2 + 0.4), y, 0.8, pd, base - 0.2, wall, skin.face, skin.floor);
  out.box(0, y - pd / 2 + 0.4, pw + 1.6, 0.8, base - 0.2, wall, skin.face, skin.floor);
  // Slender columns around the sunken middle, which had no roof.
  const [iw, id] = [pw * 0.62, pd * 0.62];
  const each = Math.max(3, Math.round(iw / 2.6));
  const random = dice(seed + 3);
  const spots = rectangle(0, y, iw, id).flatMap((from, i, ring) => {
    const to = ring[(i + 1) % 4]!;
    return Array.from({ length: each }, (_, k) => [from[0] + ((to[0] - from[0]) * k) / each, from[1] + ((to[1] - from[1]) * k) / each] as const);
  });
  for (const [x, at] of spots) out.box(x, at, 0.6, 0.6, base - 0.3, look === 'ruin' ? base + (random() < 0.4 ? 4.2 : 0.8 + random() * 2) : high + 0.6, skin.trim);
  if (look === 'ruin') return;
  // A roof of beams and palm leaves slopes from the columns to the wall.
  const outer = rectangle(0, y, pw + 2.4, pd + 1);
  const inner = rectangle(0, y, iw - 0.6, id - 0.6);
  outer.forEach((from, i) => {
    const j = (i + 1) % 4;
    out.quad([...from, high - 0.3], [...outer[j]!, high - 0.3], [...inner[j]!, high + 1.5], [...inner[i]!, high + 1.5], THATCH);
    out.quad([...outer[j]!, high - 0.4], [...from, high - 0.4], [...inner[i]!, high + 1.4], [...inner[j]!, high + 1.4], DARK);
  });
}

/** The Great Ball Court: an alley between two upright walls with sloping benches at their feet, a stone ring high on each, and low walls around its ends. */
export function pelota(out: Solids, { length, width, height, wall, alley }: Of<'pelota'>, look: Look): void {
  const skin = skinOf(look, 'white');
  const grown = look === 'grass';
  const thick = 8;
  for (const s of [-1, 1]) {
    const x = s * (alley / 2 + thick / 2);
    out.box(x, 0, thick, wall, -2, height * (grown ? 0.86 : 1), skin.face, grown ? MOUND : skin.floor);
    if (grown) frustum(out, s * (alley / 2 + thick), 0, [thick * 1.6, wall * 1.02], -1, [2, wall * 0.9], height * 0.6, MOUND);
    else {
      // The bench along the foot of the wall leans back, with reliefs of the players on it.
      const [low, high] = [s * (alley / 2 - 3.2), s * (alley / 2)];
      const ends = [-wall / 2, wall / 2] as const;
      if (s > 0) out.quad([low, ends[0], 0], [low, ends[0], 1.2], [low, ends[1], 1.2], [low, ends[1], 0], skin.trim).quad([low, ends[1], 1.2], [low, ends[0], 1.2], [high, ends[0], 2], [high, ends[1], 2], skin.floor);
      else out.quad([low, ends[1], 0], [low, ends[1], 1.2], [low, ends[0], 1.2], [low, ends[0], 0], skin.trim).quad([low, ends[0], 1.2], [low, ends[1], 1.2], [high, ends[1], 2], [high, ends[0], 2], skin.floor);
      out.box(x, 0, thick + 0.4, wall + 0.4, height - 1.1, height - 0.5, skin.trim, null);
    }
    // The ring stands out of the middle of the wall like a millstone.
    const ring = s * (alley / 2 - 0.6);
    out.box(ring, 0, 1.3, 0.35, 5.6, 6.9, skin.trim).box(ring, 0, 0.5, 0.4, 6, 6.5, DARK);
  }
  if (grown) return;
  // The ends are wider than the alley, with a low wall around them.
  for (const end of [-1, 1]) {
    const deep = (length - wall) / 2;
    const y = end * (wall / 2 + deep / 2);
    for (const s of [-1, 1]) out.box(s * (width / 2 - 0.6), y, 1.2, deep, -1, 2.2, skin.face, skin.floor);
    out.box(0, end * (length / 2 - 0.6), width, 1.2, -1, 2.2, skin.face, skin.floor);
    out.lid(rectangle(0, y, width - 2, deep), 0.15, lived(look) ? CREAM : S.grass);
  }
  out.lid(rectangle(0, 0, alley - 6, wall), 0.15, lived(look) ? CREAM : S.grass);
}

/** A low square or `round` platform for dances and rites, with a stair on each of `flights` sides. `skulls` are carved round it, and a wooden rack stands on it. */
export function dais(out: Solids, { width, depth, height, flights = 4, round, skulls, serpents, posts }: Of<'dais'>, look: Look): void {
  const skin = skinOf(look, 'white');
  if (look === 'grass') {
    frustum(out, 0, 0, [width * 1.1, depth * 1.1], -1, [width * 0.7, depth * 0.7], height * 0.8, MOUND);
    return;
  }
  if (round) {
    out.round(0, 0, -1, height, width / 2, width / 2, skin.face, 24).disc(0, 0, height, width / 2, skin.floor, 24);
    out.round(0, 0, height * 0.7, height * 0.92, width / 2 + 0.15, width / 2 + 0.15, skin.trim, 24);
  } else {
    out.box(0, 0, width, depth, -1, height, skin.face, skin.floor);
    out.box(0, 0, width + 0.4, depth + 0.4, height * 0.78, height * 0.96, skin.trim, null);
    out.box(0, 0, width + 0.3, depth + 0.3, -1, height * 0.22, skin.trim, null);
  }
  if (skulls) {
    // Rows of skulls carved in stone, and in the years of the city real ones on poles above them.
    for (const row of [0.3, 0.48, 0.66]) out.box(0, 0, width + 0.35, depth + 0.35, height * row, height * (row + 0.1), BONE, null);
    if (lived(look)) {
      const along = depth > width;
      const long = Math.max(width, depth);
      const count = Math.round(long / 4);
      for (let i = 0; i <= count; i++) {
        const at = (i / count - 0.5) * long * 0.94;
        out.box(along ? 0 : at, along ? at : 0, 0.3, 0.3, height, height + 3.2, S.wood);
      }
      for (const z of [0.9, 1.7, 2.5]) out.box(0, 0, along ? 0.34 : long * 0.94, along ? long * 0.94 : 0.34, height + z, height + z + 0.32, BONE);
    }
  }
  for (const side of ([0, 2, 1, 3] as const).slice(0, flights)) {
    const across = side % 2 ? depth : width;
    const reach = (side % 2 ? width : depth) / 2;
    const wide = Math.max(1.8, across * 0.32);
    stairs(out, side, wide, reach + height * 0.9, reach, -0.3, height, skin);
    if (!serpents) continue;
    for (const s of [-1, 1]) {
      const [a, b] = [s * (wide / 2 + 0.35), reach + 0.35];
      const [x, y] = side === 0 ? [a, b] : side === 1 ? [b, -a] : side === 2 ? [-a, -b] : [-b, a];
      out.box(x, y, 0.8, 0.8, height - 0.3, height + 0.45, lived(look) ? RED : skin.trim);
    }
  }
  if (posts && lived(look)) {
    // Columns under a roof of palm leaves.
    columns(out, 0, 0, [width * 0.8, depth * 0.8], 3, 2, height, height + 2.4, skin.trim, false, 1, 0.5);
    out.hip(0, 0, width * 0.92, depth * 0.92, height + 2.4, 2.4, THATCH, 0.4);
  } else if (posts) columns(out, 0, 0, [width * 0.8, depth * 0.8], 3, 2, height, height + 1.4, skin.floor, true, 1, 0.5);
}

/** The Caracol: a round tower on two broad terraces, each with its stair, not quite in line. `upper` is the second terrace (width, depth, height). */
export function caracol(out: Solids, { width, depth, base, upper, diameter, height }: Of<'caracol'>, look: Look): void {
  const skin = skinOf(look, 'white');
  const [uw, ud, uh] = upper;
  const low = base + uh;
  if (look === 'grass') {
    frustum(out, 0, 0, [width * 1.04, depth * 1.04], -2, [width * 0.9, depth * 0.9], base * 0.95, MOUND);
    frustum(out, 0, 0, [uw * 1.3, ud * 1.3], base * 0.9, [uw * 0.8, ud * 0.8], low * 0.95, MOUND);
    out.round(0, 0, low * 0.9, low + (height - low) * 0.72, diameter / 2, diameter / 2, SKINS.stone.face, 20).disc(0, 0, low + (height - low) * 0.72, diameter / 2, MOUND, 20);
    return;
  }
  frustum(out, 0, 0, [width, depth], -2, [width - 1.5, depth - 1.5], base, skin.face, skin.floor);
  out.box(0, 0, width - 0.9, depth - 0.9, base - 0.9, base - 0.3, skin.trim, null);
  stairs(out, 0, 13.7, depth / 2 + base * 0.95, depth / 2 - 0.7, -0.5, base, skin);
  if (look === 'early') return;
  frustum(out, 0, 0, [uw, ud], base - 0.2, [uw - 1, ud - 1], low, skin.face, skin.floor);
  stairs(out, 0, 12.8, ud / 2 + uh * 0.95, ud / 2 - 0.5, base - 0.2, low, skin);
  const r = diameter / 2;
  const cornice = low + (height - low) * 0.42;
  const roof = low + (height - low) * 0.66;
  out.round(0, 0, low - 0.2, cornice, r, r, skin.face, 28);
  for (let i = 0; i < 4; i++) {
    const a = (i * Math.PI) / 2;
    const [x, y] = [Math.sin(a) * (r + 0.02), Math.cos(a) * (r + 0.02)];
    out.box(x, y, i % 2 ? 0.2 : 1.5, i % 2 ? 1.5 : 0.2, low, low + (cornice - low) * 0.62, DARK, null);
    // A mask of the rain god over each door.
    out.box(x * 1.02, y * 1.02, i % 2 ? 0.8 : 2.4, i % 2 ? 2.4 : 0.8, cornice + 0.7, roof - 0.5, lived(look) ? RED : skin.trim);
  }
  out.round(0, 0, cornice, cornice + 0.7, r + 0.35, r + 0.45, skin.trim, 28).disc(0, 0, cornice + 0.7, r + 0.45, skin.trim, 28);
  out.round(0, 0, cornice + 0.7, roof, r - 0.1, r - 0.5, lived(look) ? RED : skin.face, 28).disc(0, 0, roof, r - 0.5, skin.floor, 28);
  // The small room at the top, from whose windows the horizon was watched. Half of it has fallen.
  const top = r * 0.52;
  if (lived(look)) {
    out.round(0, 0, roof, height, top, top, skin.face, 20).disc(0, 0, height, top, skin.floor, 20);
    out.round(0, 0, height - 0.6, height - 0.2, top + 0.2, top + 0.2, skin.trim, 20);
    for (const a of [0, 0.7, 5.6]) out.box(Math.sin(a) * top, Math.cos(a) * top, 0.6, 0.6, roof + 0.8, roof + 1.9, DARK, null);
  } else {
    out.round(0, 0, roof, height, top, top, skin.face, 12, [90, 290]);
    out.round(0, 0, roof, height * 0.98, top - 1, top - 1, skin.face, 12, [290, 90]);
    out.disc(0, 0, roof + (height - roof) * 0.35, top - 0.1, skin.floor, 20);
  }
}

/** A face of the rain god Chaac in stone mosaic, with its long curled nose, on a wall that looks along `side` (0 is the front). */
export function mask(out: Solids, x: number, y: number, side: 0 | 1 | 2 | 3, low: number, size: number, face: Surface, eyes: Surface): void {
  const [dx, dy] = ([[0, 1], [1, 0], [0, -1], [-1, 0]] as const)[side];
  const flat = side % 2;
  const part = (across: number, away: number, wide: number, deep: number, from: number, to: number, surface: Surface) => {
    const [cx, cy] = [x + dx * away + (flat ? 0 : across), y + dy * away + (flat ? across : 0)];
    out.box(cx, cy, flat ? deep : wide, flat ? wide : deep, from, to, surface);
  };
  part(0, 0.15, size * 1.3, 0.3, low, low + size, face);
  for (const s of [-1, 1]) part(s * size * 0.36, 0.35, size * 0.28, 0.2, low + size * 0.5, low + size * 0.78, eyes);
  part(0, 0.55, size * 0.2, 0.7, low + size * 0.42, low + size * 0.6, eyes);
  part(0, 0.95, size * 0.2, 0.25, low + size * 0.42, low + size * 0.95, eyes);
}

/**
 * A house in the Puuc style: plain walls below, and above a moulding a wall of stone mosaic with masks at its corners and over its
 * doors. `base` is the height of the terrace under it and `terrace` that one's size (width, depth). `comb` is a pierced wall on the roof, and
 * `upper` a second house (width, depth, height) on top with a stair to it. A ruin keeps its walls, as most of them have.
 */
export function puuc(out: Solids, { width, depth, height, doors = 3, base = 0.6, terrace, masks, comb = 0, upper, sides, colour = 'white' }: Of<'puuc'>, look: Look, seed = 0): void {
  const skin = skinOf(look, colour);
  const grown = look === 'grass';
  const [bw, bd] = terrace ?? [width + 2, depth + 2];
  // The house stands towards the back of a deep terrace, with a yard before its doors.
  const y = terrace ? -Math.max(0, (bd - depth) / 2 - 2) * 0.4 : 0;
  const lean = Math.min(1.6, base * 0.14);
  frustum(out, 0, 0, [bw + lean * 2, bd + lean * 2], -2, [bw, bd], base, grown ? MOUND : skin.face, grown ? MOUND : skin.floor);
  if (base > 1.6) out.box(0, 0, bw + lean, bd + lean, base - 0.9, base - 0.25, grown ? MOUND : skin.trim, null);
  if (base > 1) stairs(out, 0, Math.min(bw * 0.42, 17), bd / 2 + base * 0.95, bd / 2, -0.5, base, grown ? { ...SKINS.stone, face: MOUND } : skin);
  const house = (cy: number, w: number, d: number, low: number, high: number, count: number, extra: boolean): void => {
    const belt = low + high * 0.5;
    const top = low + high * (grown ? 0.9 : 1);
    out.box(0, cy, w, d, low - 0.4, belt, skin.face, null);
    out.box(0, cy, w - 0.2, d - 0.2, belt, top, lived(look) ? MOSAIC : BARE_MOSAIC, grown ? MOUND : skin.floor);
    // Three bands along the middle and three at the edge of the roof.
    for (const at of [belt, top - 0.8]) out.box(0, cy, w + 0.5, d + 0.5, at - 0.1, at + 0.2, skin.trim).box(0, cy, w + 0.9, d + 0.9, at + 0.2, at + 0.6, skin.trim);
    for (let i = 0; i < count; i++) {
      const x = ((i + 0.5) / count - 0.5) * w * 0.94;
      out.box(x, cy + d / 2 + 0.05, Math.min(1.6, (w / count) * 0.42), 0.14, low, low + high * 0.38, DARK, null);
      if (extra) out.box(x, cy - d / 2 - 0.05, Math.min(1.6, (w / count) * 0.42), 0.14, low, low + high * 0.38, DARK, null);
    }
    if (!masks) return;
    const [from, size] = [belt + 0.65, Math.max(1, top - belt - 1.6)];
    const [face, eyes] = [skin.trim, lived(look) ? RED : skin.face];
    for (const s of [-1, 1]) {
      mask(out, (s * (w - size * 1.3)) / 2, cy + d / 2, 0, from, size, face, eyes);
      mask(out, (s * w) / 2, cy + d / 2 - size * 0.75, s > 0 ? 1 : 3, from, size, face, eyes);
      mask(out, (s * w) / 2, cy - d / 2 + size * 0.75, s > 0 ? 1 : 3, from, size, face, eyes);
    }
    for (let i = 0; i < (count > 1 ? count : 1); i++) if (w > size * 5) mask(out, ((i + 0.5) / count - 0.5) * w * 0.9, cy + d / 2, 0, from, size, face, eyes);
  };
  house(y, width, depth, base, height, doors, Boolean(sides));
  const top = base + height * (grown ? 0.9 : 1);
  if (comb) {
    // A wall with openings over the front, and masks on it.
    const count = Math.max(3, Math.round(width / 2.2));
    out.box(0, y + depth * 0.2, width * 0.94, 0.9, top - 0.1, top + comb * 0.3, skin.face, skin.floor).box(0, y + depth * 0.2, width * 0.94, 0.9, top + comb * 0.8, top + comb, skin.trim);
    for (let i = 0; i <= count; i++) out.box((i / count - 0.5) * width * 0.9, y + depth * 0.2, (width / count) * 0.4, 0.8, top + comb * 0.3, top + comb * 0.8, skin.face, null);
  }
  if (upper) {
    const [uw, ud, uh] = upper;
    const back = y - Math.max(0, (depth - ud) / 2 - 0.4);
    stairs(out, 0, Math.min(width * 0.4, 15), y + depth / 2 + height * 0.62, Math.max(back + ud / 2, y), base, top, skin);
    if (look === 'whole') house(back, uw, ud, top, uh, 1, false);
    else {
      const random = dice(seed + 9);
      for (const s of [-1, 0, 1]) out.box((s * uw) / 3, back, uw / 3.4, ud, top - 0.2, top + uh * (0.45 + random() * 0.3), skin.face, grown ? MOUND : skin.floor);
    }
  }
}
