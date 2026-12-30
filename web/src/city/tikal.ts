// Solids for the buildings of Tikal: steep temples on stepped pyramids with one stair, a small shrine and a tall roof comb,
// pyramids with a stair on every side, long houses with vaulted rooms, the twin-pyramid groups, and rows of stelae with their
// round altars. landmarks.ts calls them. Sizes are those of the recipe in content/tikal/landmarks.yaml. `whole` is painted red
// over stucco, `ruin` is the bare limestone that shows once the stucco has gone, and `grass` is a mound under the forest.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import { frustum } from './mexico';
import type { Look, Shape } from './model';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const plain = (r: number, g: number, b: number): Surface => ({ material: MATERIAL.plain, colour: [r, g, b] });
/** Red paint over stucco, the cream stucco of floors and stairs, and blue for the masks on the oldest temples. */
export const RED = plain(166, 68, 50);
export const CREAM = plain(226, 212, 184);
const BLUE = plain(84, 118, 128);
/** Limestone without its stucco, grey with lichen, and the paler stone of floors and steps. */
const LIMESTONE: Surface = { material: MATERIAL.blocks, colour: [150, 144, 128] };
const WORN = plain(172, 165, 146);
/** A mound of rubble under trees and moss. */
export const MOUND: Surface = { material: MATERIAL.foliage, colour: [74, 88, 50] };
const DARK = S.dark;
const THATCH: Surface = { material: MATERIAL.thatch, colour: [150, 126, 84] };
const seats = (surface: Surface): Surface => ({ material: MATERIAL.seats, colour: surface.colour, a: 0, b: 0 });

export interface Skin { face: Surface; floor: Surface; steps: Surface; trim: Surface }
export const SKINS: Record<'red' | 'white' | 'stone', Skin> = {
  red: { face: RED, floor: CREAM, steps: seats(CREAM), trim: CREAM },
  white: { face: CREAM, floor: CREAM, steps: seats(CREAM), trim: RED },
  stone: { face: LIMESTONE, floor: WORN, steps: seats(WORN), trim: LIMESTONE },
};

/** How far a stair runs for each metre it rises: the stairs of Tikal climb at about 50 degrees. landmarks.py has the same. */
const RUN = 0.8;

/** A stair to each given side, 0 the front, from `from` metres out at the foot up to `reach` at `high`, with walls at its sides. */
export function stairs(out: Solids, side: 0 | 1 | 2 | 3, wide: number, from: number, reach: number, low: number, high: number, skin: Skin): void {
  // From a place across and out to the plan, turned to its side.
  const at = (across: number, away: number, z: number): [number, number, number] =>
    side === 0 ? [across, away, z] : side === 1 ? [away, -across, z] : side === 2 ? [-across, -away, z] : [-away, across, z];
  const [l, r] = [-wide / 2, wide / 2];
  const long = Math.hypot(from - reach, high - low);
  out.quad(at(r, from, low), at(l, from, low), at(l, reach, high), at(r, reach, high), skin.steps, [[0, 0], [wide, 0], [wide, long], [0, long]]);
  out.triangle(at(l, from, low), at(l, reach, low), at(l, reach, high), skin.face);
  out.triangle(at(r, from, low), at(r, reach, high), at(r, reach, low), skin.face);
}

/** A pyramid in tiers, each a little inside the one below. Its top is `top` of its foot, at `high`. */
export function tiersOf(out: Solids, x: number, y: number, [width, depth]: readonly [number, number], top: number, high: number, tiers: number, skin: Skin, tablero = false): void {
  for (let i = 0; i < tiers; i++) {
    const [a, b] = [1 - ((1 - top) * i) / tiers, 1 - ((1 - top) * (i + 1)) / tiers];
    const [low, up] = [i === 0 ? -2 : (high * i) / tiers, (high * (i + 1)) / tiers];
    if (tablero) {
      // A short slope under an upright panel that stands out over it, as at Teotihuacan.
      const slope = (high * i) / tiers + (high / tiers) * 0.45;
      const inset = Math.min(1.4, (width * (a - b)) / 3);
      frustum(out, x, y, [width * a, depth * a], low, [width * a - inset * 2, depth * a - inset * 2], slope, skin.face, null);
      out.box(x, y, width * a - inset * 0.8, depth * a - inset * 0.8, slope, up, skin.face, skin.floor);
      out.box(x, y, width * a - inset * 0.6, depth * a - inset * 0.6, up - 0.5, up - 0.1, skin.trim, null);
      continue;
    }
    // The next tier starts inside this one's edge, so a ledge runs round between them.
    const [w, d] = [width * (a + b * 2) / 3, depth * (a + b * 2) / 3];
    frustum(out, x, y, [width * a, depth * a], low, [w, d], up, skin.face, skin.floor);
  }
}

/** What the forest makes of a pyramid: a steep mound, lower than it was, with rubble round its foot. */
export function mound(out: Solids, x: number, y: number, width: number, depth: number, high: number, top: number): void {
  frustum(out, x, y, [width * 1.06, depth * 1.06], -2, [width * 0.8, depth * 0.8], high * 0.4, MOUND, null);
  frustum(out, x, y, [width * 0.8, depth * 0.8], high * 0.4, [width * top * 0.8, depth * top * 0.8], high * 0.92, MOUND);
}

/**
 * A temple of Tikal: a steep pyramid `height` high in `tiers`, a stair up its front, a shrine `shrine` high with one door, and
 * a roof comb `comb` high over its back. A `radial` one has a stair on every side and a flat top. `tablero` gives its tiers the
 * upright panels of Teotihuacan. `masks` are the great faces of gods beside the stairs of the older temples.
 */
export function peten(out: Solids, { width, depth, height, tiers = 4, top = 0.46, shrine = 0, comb = 0, stair = width * 0.3, radial, tablero, masks, colour = 'red' }: Of<'peten'>, look: Look): void {
  const grown = look === 'grass';
  const skin = SKINS[look === 'whole' || look === 'early' ? colour : 'stone'];
  if (grown) mound(out, 0, 0, width, depth, height, top);
  else {
    tiersOf(out, 0, 0, [width, depth], top, height, tiers, skin, tablero);
    for (const side of radial ? ([0, 1, 2, 3] as const) : ([0] as const)) {
      const half = side % 2 ? width / 2 : depth / 2;
      const reach = half * top;
      const from = Math.max(half + 1.5, reach + height * RUN);
      stairs(out, side, stair, from, reach, -0.5, height, skin);
      if (masks && look !== 'ruin') {
        for (const at of [-1, 1]) {
          const across = at * (stair / 2 + width * 0.09);
          const [x, y] = side === 0 ? [across, half * 0.92] : side === 1 ? [half * 0.92, across] : side === 2 ? [across, -half * 0.92] : [-half * 0.92, across];
          out.box(x, y, width * 0.1, width * 0.1, 0, Math.min(5, height * 0.3), BLUE, RED);
        }
      }
    }
  }
  if (shrine <= 0 || look === 'early') return;
  const [w, d] = [width * top * 0.86, depth * top * 0.66];
  const back = -depth * top * 0.12;
  const broken = look !== 'whole';
  const low = grown ? height * 0.88 : height;
  // The walls stand upright, and the upper part of the shrine leans in around the vaults.
  const body = low + shrine * 0.58;
  const roof = low + shrine * (broken && !comb ? 0.6 : 1);
  out.box(0, back, w, d, low - 0.5, body, skin.face, null);
  out.box(0, back + d / 2 + 0.06, Math.min(3.2, w * 0.22), 0.14, low, low + shrine * 0.42, DARK, null);
  if (!(broken && !comb)) {
    out.box(0, back, w + 0.7, d + 0.7, body - 0.35, body + 0.15, skin.trim);
    frustum(out, 0, back, [w, d], body, [w * 0.92, d * 0.86], roof, skin.face, grown ? MOUND : skin.floor);
  }
  if (!comb) return;
  // The comb stands over the back wall, hollow inside, with a ruler on his throne in the middle of its front.
  const [cw, cd, cy] = [w * 0.78, d * 0.42, back - d * 0.2];
  const crown = roof + comb * (broken ? 0.86 : 1);
  frustum(out, 0, cy, [cw, cd], roof - 0.2, [cw * 0.86, cd * 0.7], roof + comb * 0.5, broken ? skin.face : skin.trim, skin.floor);
  frustum(out, 0, cy, [cw * 0.8, cd * 0.64], roof + comb * 0.5, [cw * 0.6, cd * 0.45], crown, broken ? skin.face : skin.trim, grown ? MOUND : skin.floor);
  if (broken) return;
  out.box(0, cy + cd * 0.42, cw * 0.36, cd * 0.24, roof + comb * 0.08, roof + comb * 0.62, RED);
  out.box(0, cy + cd * 0.5, cw * 0.18, cd * 0.24, roof + comb * 0.12, roof + comb * 0.5, BLUE);
}

/** One long house on its plinth: walls with dark doors, a moulding, and an upper part that leans in around the vaults. */
function house(out: Solids, x: number, y: number, width: number, depth: number, low: number, high: number, doors: number, skin: Skin, look: Look, thatch: boolean, seed: number): void {
  const along = width >= depth;
  const long = along ? width : depth;
  if (look === 'grass') {
    frustum(out, x, y, [width * 1.1, depth * 1.1], low - 1, [width * 0.86, depth * 0.6], low + high * 0.55, MOUND);
    return;
  }
  if (look === 'ruin') {
    // Vaults have fallen: the walls stand to different heights between their doors.
    const random = dice(seed);
    const parts = Math.max(2, Math.min(9, doors));
    for (let i = 0; i < parts; i++) {
      const at = ((i + 0.5) / parts - 0.5) * long;
      const top = low + high * (0.42 + random() * 0.4);
      const each = long / parts;
      out.box(x + (along ? at : 0), y + (along ? 0 : at), along ? each * 0.72 : width, along ? depth : each * 0.72, low - 0.5, top, skin.face, skin.floor);
      out.box(x + (along ? at : 0), y + (along ? 0 : at), along ? each : width * 0.7, along ? depth * 0.7 : each, low - 0.5, low + high * 0.34, skin.face, skin.floor);
    }
    return;
  }
  const body = low + high * (thatch ? 0.6 : 0.55);
  out.box(x, y, width, depth, low - 0.5, body, skin === SKINS.stone ? skin.face : CREAM, null);
  for (let i = 0; i < doors; i++) {
    const at = ((i + 0.5) / doors - 0.5) * long * 0.94;
    const wide = Math.min(1.8, (long / doors) * 0.4);
    for (const side of [-1, 1]) {
      if (along) out.box(x + at, y + side * (depth / 2 + 0.05), wide, 0.12, low, low + high * 0.4, DARK, null);
      else out.box(x + side * (width / 2 + 0.05), y + at, 0.12, wide, low, low + high * 0.4, DARK, null);
    }
  }
  if (thatch) {
    out.hip(x, y, width, depth, body, high * 0.7, THATCH, 0.8);
    return;
  }
  out.box(x, y, width + 0.6, depth + 0.6, body - 0.25, body + 0.15, CREAM);
  frustum(out, x, y, [width, depth], body, [width - 0.8, depth - 0.8], low + high, skin.face, CREAM);
}

/**
 * A palace of Tikal: a long house of vaulted rooms in `storeys`, each standing back from the one below, on a platform `base`
 * high. With a `court` four houses stand around a yard. `comb` is a low roof comb, and `thatch` a roof of palm leaves. A `terrace`,
 * given by its width and depth, makes the platform wider than the house and gives it tiers.
 */
export function vaulted(out: Solids, { width, depth, height, doors, storeys = 1, base = 1, terrace, court, comb = 0, thatch = false, colour = 'red' }: Of<'vaulted'>, look: Look, seed = 0): void {
  const skin = SKINS[look === 'whole' || look === 'early' ? colour : 'stone'];
  const grown = look === 'grass';
  if (terrace && !grown) {
    tiersOf(out, 0, 0, terrace, 0.88, base, Math.max(1, Math.round(base / 2.4)), skin);
    stairs(out, 0, Math.min(terrace[0] * 0.4, 14), terrace[1] / 2 + base * 0.8, terrace[1] * 0.44, -0.5, base, skin);
  } else {
    const [wide, deep] = terrace ?? [width + 4, depth + 4];
    frustum(out, 0, 0, [wide, deep], -2, [wide - 1.6, deep - 1.6], base, grown ? MOUND : skin.face, grown ? MOUND : skin.floor);
    if (!grown && base > 1.2) stairs(out, 0, Math.min(width * 0.4, 14), depth / 2 + 1.5 + base * 1.4, depth / 2 + 1, -0.5, base, skin);
  }
  if (court) {
    const deep = Math.max(3.5, Math.min(7, Math.min(width, depth) * 0.2));
    const count = (long: number) => Math.max(1, Math.round(long / 6));
    house(out, 0, (depth - deep) / 2, width, deep, base, height, count(width), skin, look, thatch, seed + 1);
    house(out, 0, -(depth - deep) / 2, width, deep, base, height * 1.15, count(width), skin, look, thatch, seed + 2);
    for (const side of [-1, 1]) house(out, (side * (width - deep)) / 2, 0, deep, depth - deep * 2 - 2, base, height, count(depth - deep * 2), skin, look, thatch, seed + 3 + side);
    return;
  }
  const each = height / storeys;
  for (let i = 0; i < storeys; i++) {
    const back = depth * 0.22 * i;
    // The rooms of an upper floor stand over the back rooms of the one below, so fallen walls stay on the ground floor.
    if (look !== 'whole' && look !== 'early' && i > 0 && storeys > 2) break;
    house(out, 0, -back / 2, width * (1 - 0.06 * i), depth - back, base + each * i, each, doors ?? Math.max(1, Math.round(width / 7)), skin, look, thatch, seed + i);
  }
  if (comb && look === 'whole') out.box(0, -depth * 0.2, width * 0.5, 1.4, base + height, base + height + comb, CREAM, RED);
}

/** An upright slab with a rounded head, and the round altar before it, looking towards +y or, with `east`, towards +x. */
function estela(out: Solids, x: number, y: number, high: number, surface: Surface, east: boolean, altar: boolean, fallen = false): void {
  const [w, d] = [high * 0.42, high * 0.14];
  if (fallen) out.box(x, y, east ? high : w, east ? w : high, -0.3, d, surface);
  else {
    out.box(x, y, east ? d : w, east ? w : d, -0.5, high * 0.88, surface);
    out.box(x, y, east ? d : w * 0.66, east ? w * 0.66 : d, high * 0.88, high, surface);
  }
  if (altar) out.round(x + (east ? 1.9 : 0), y + (east ? 0 : 1.9), -0.3, 0.45, 0.75, 0.75, surface, 12).disc(x + (east ? 1.9 : 0), y + (east ? 0 : 1.9), 0.45, 0.75, surface, 12);
}

/** Stelae in `rows`, `count` in each, `spacing` metres apart, with an altar before each. In a ruin some have fallen. */
export function estelas(out: Solids, { count, spacing, height, rows = 1, gap = 4, altars = true }: Of<'estelas'>, look: Look, seed = 0): void {
  const random = dice(seed + 5);
  const surface = look === 'whole' ? RED : look === 'ruin' ? WORN : LIMESTONE;
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < count; i++) {
      const high = height * (0.8 + random() * 0.4);
      estela(out, (i - (count - 1) / 2) * spacing, (j - (rows - 1) / 2) * gap, high, surface, false, altars, look === 'grass' && random() < 0.6);
    }
  }
}

/**
 * A twin-pyramid group, built for the end of a k'atun, 20 years of 360 days: on one platform `width` from west to east and
 * `depth` from south to north, two pyramids with a stair on every side, a row of plain stelae before the eastern one, a walled yard
 * in the north with a carved stela and its altar, and a long house with nine doors in the south. North is +y.
 */
export function twins(out: Solids, { width, depth, side, height, stelae = 9 }: Of<'twins'>, look: Look, seed = 0): void {
  const skin = SKINS[look === 'whole' || look === 'early' ? 'red' : 'stone'];
  const grown = look === 'grass';
  const edge = grown ? MOUND : skin.floor;
  frustum(out, 0, 0, [width + 3, depth + 3], -3, [width, depth], 0.6, grown ? MOUND : skin.face, edge);
  for (const at of [-1, 1]) {
    const back = out.shift(at * (width / 2 - side / 2 - height * 0.25 - 2), 0, 0.6);
    peten(out, { kind: 'peten', width: side, depth: side, height, tiers: 5, top: 0.56, stair: side * 0.34, radial: true }, look);
    back();
  }
  const row = width / 2 - side - height * 0.6 - 7;
  for (let i = 0; i < stelae; i++) estela(out, row, (i - (stelae - 1) / 2) * (depth * 0.5 / stelae), 2.6, look === 'whole' ? CREAM : WORN, true, true, grown && i % 3 !== 0);
  // The yard in the north has no roof. One goes in under a vaulted arch from the south.
  const [yard, y] = [Math.min(18, depth * 0.22), depth / 2 - Math.min(18, depth * 0.22) / 2 - 1];
  if (grown) {
    frustum(out, 0, y, [yard * 1.1, yard * 1.1], -1, [yard * 0.8, yard * 0.8], 1.8, MOUND);
    estela(out, 0, y + 1, 3.2, LIMESTONE, false, false);
  } else {
    const high = look === 'ruin' ? 2.6 : 4;
    out.box(0, y + yard / 2, yard, 1.4, 0, high, skin.face, skin.floor);
    for (const at of [-1, 1]) {
      out.box((at * yard) / 2, y, 1.4, yard, 0, high, skin.face, skin.floor);
      out.box(at * yard * 0.31, y - yard / 2, yard * 0.38, 1.6, 0, high, skin.face, skin.floor);
    }
    out.box(0, y - yard / 2, yard * 0.26, 1.6, high * 0.72, high * 1.1, skin.face, skin.floor);
    const back = out.shift(0, y + yard * 0.18, 0.5);
    out.box(0, 0, 1.5, 0.5, 0, 3.4, look === 'whole' ? RED : WORN).round(0, -2.4, 0, 0.6, 0.9, 0.9, look === 'whole' ? RED : WORN, 12).disc(0, -2.4, 0.6, 0.9, WORN, 12);
    back();
  }
  house(out, 0, -depth / 2 + 4.5, Math.min(34, width * 0.32), 5.5, 0.9, 5, 9, skin, look, false, seed);
}

/** A low platform with a stair on its front and nothing on it. */
export function platform(out: Solids, { width, depth, height, colour = 'white' }: Of<'platform'>, look: Look): void {
  const skin = SKINS[look === 'whole' || look === 'early' ? colour : 'stone'];
  const grown = look === 'grass';
  frustum(out, 0, 0, [width, depth], -3, [width - Math.min(4, height), depth - Math.min(4, height)], height, grown ? MOUND : skin.face, null);
  out.lid(rectangle(0, 0, width - Math.min(4, height), depth - Math.min(4, height)), height, grown ? MOUND : skin.floor);
  if (!grown && height > 0.8) stairs(out, 0, Math.min(width * 0.5, 30), depth / 2 + height * 0.8, depth / 2 - Math.min(4, height) / 2, -0.5, height, skin);
}
