// Solids for the buildings of Palenque: broad temples on stepped pyramids, with thin walls, several doors, a roof that slopes
// in over the vaults like a mansard and a light, pierced roof comb; the galleries of the Palace and of the houses of nobles; the
// Palace's platform and its tower; and the vaulted channels and bridges over the streams. landmarks.ts calls them. Sizes are
// those of the recipe in content/palenque/landmarks.yaml. `whole` is painted stucco, `ruin` is bare limestone, and `grass` is what
// stood under the forest. A `kept` building never lost its roof, so it stands in the forest and as a ruin with walls and vaults.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import { frustum } from './mexico';
import type { Look, Shape } from './model';
import type { Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const plain = (r: number, g: number, b: number): Surface => ({ material: MATERIAL.plain, colour: [r, g, b] });
/** Red paint over stucco, the cream stucco of floors, the white of the Palace's House E, and the blue and yellow of the reliefs. */
const RED = plain(172, 70, 52);
const CREAM = plain(228, 215, 188);
const WHITE = plain(238, 232, 216);
const BLUE = plain(72, 122, 140);
const YELLOW = plain(212, 166, 78);
/** Limestone without its stucco, and the paler stone of floors and steps. */
const LIMESTONE: Surface = { material: MATERIAL.blocks, colour: [166, 160, 142] };
const WORN = plain(180, 174, 154);
/** Rubble under trees and moss. */
const MOUND: Surface = { material: MATERIAL.foliage, colour: [70, 88, 48] };
const DARK = S.dark;
const WATER = plain(84, 112, 104);
const seats = (surface: Surface): Surface => ({ material: MATERIAL.seats, colour: surface.colour, a: 0, b: 0 });

interface Skin { wall: Surface; roof: Surface; floor: Surface; steps: Surface; trim: Surface; reliefs: readonly Surface[] }
const SKINS: Record<'red' | 'white' | 'stone', Skin> = {
  red: { wall: RED, roof: RED, floor: CREAM, steps: seats(CREAM), trim: CREAM, reliefs: [BLUE, YELLOW] },
  white: { wall: WHITE, roof: WHITE, floor: CREAM, steps: seats(CREAM), trim: CREAM, reliefs: [RED] },
  stone: { wall: LIMESTONE, roof: LIMESTONE, floor: WORN, steps: seats(WORN), trim: WORN, reliefs: [] },
};
const skinOf = (look: Look, colour: 'red' | 'white' | 'stone' = 'red'): Skin => SKINS[look === 'whole' || look === 'early' ? colour : 'stone'];

/** How far a stair runs for each metre it rises. landmarks.py has the same. */
const RUN = 0.75;

type Side = 0 | 1 | 2 | 3;

/** A stair to a side, 0 the front and then clockwise, from `from` metres out at `low` up to `reach` at `high`, between two ramps. */
function stairs(out: Solids, side: Side, across: number, wide: number, from: number, reach: number, low: number, high: number, skin: Skin): void {
  const at = (u: number, away: number, z: number): [number, number, number] =>
    side === 0 ? [u, away, z] : side === 1 ? [away, -u, z] : side === 2 ? [-u, -away, z] : [-away, u, z];
  const [l, r] = [across - wide / 2, across + wide / 2];
  const long = Math.hypot(from - reach, high - low);
  out.quad(at(r, from, low), at(l, from, low), at(l, reach, high), at(r, reach, high), skin.steps, [[0, 0], [wide, 0], [wide, long], [0, long]]);
  out.triangle(at(l, from, low), at(l, reach, low), at(l, reach, high), skin.wall);
  out.triangle(at(r, from, low), at(r, reach, high), at(r, reach, low), skin.wall);
}

/** Boxes along a building: `u` runs along its front, `v` away from its middle towards the front, which looks to `side`. */
function along(out: Solids, x: number, y: number, side: Side) {
  const spot = (u: number, v: number): [number, number] => (side === 0 ? [x + u, y + v] : side === 1 ? [x + v, y - u] : side === 2 ? [x - u, y - v] : [x - v, y + u]);
  const turned = side % 2 === 1;
  return {
    box(u: number, v: number, long: number, deep: number, low: number, high: number, sides: Surface, top: Surface | null = sides): void {
      const [a, b] = spot(u, v);
      out.box(a, b, turned ? deep : long, turned ? long : deep, low, high, sides, top);
    },
    slope(u: number, v: number, [long, deep]: readonly [number, number], low: number, [l1, d1]: readonly [number, number], high: number, sides: Surface, top: Surface | null = sides): void {
      const [a, b] = spot(u, v);
      frustum(out, a, b, turned ? [deep, long] : [long, deep], low, turned ? [d1, l1] : [l1, d1], high, sides, top);
    },
  };
}

interface Hall { long: number; deep: number; high: number; doors: number; comb?: number; both?: boolean }

/**
 * A vaulted building of Palenque: two parallel vaults behind a row of thin piers with doors between them, a cornice, the
 * sloping upper part, and on it a comb of two thin walls pierced by windows. `both` opens its back with doors too.
 */
function hall(out: Solids, x: number, y: number, side: Side, low: number, { long, deep, high, doors, comb = 0, both }: Hall, skin: Skin, state: 'whole' | 'kept' | 'walls' | 'mound'): void {
  const at = along(out, x, y, side);
  if (state === 'mound') {
    at.slope(0, 0, [long * 1.08, deep * 1.2], low - 1, [long * 0.86, deep * 0.5], low + high * 0.45, MOUND);
    return;
  }
  const each = long / doors;
  const pier = Math.min(each * 0.42, 2.4);
  const fronts = both ? [1, -1] : [1];
  if (state === 'walls') {
    // The vaults have fallen, and the walls stand between waist and shoulder height.
    const wall = Math.min(0.9, deep * 0.14);
    at.box(0, 0, long, wall, low - 0.5, low + high * 0.36, skin.wall, skin.floor);
    if (!both) at.box(0, -deep / 2 + wall / 2, long, wall, low - 0.5, low + high * 0.42, skin.wall, skin.floor);
    for (const end of [-1, 1]) at.box((end * (long - wall)) / 2, 0, wall, deep, low - 0.5, low + high * 0.3, skin.wall, skin.floor);
    for (const front of fronts) {
      for (let i = 0; i <= doors; i++) {
        const u = Math.max(-long / 2 + pier / 2, Math.min(long / 2 - pier / 2, i * each - long / 2));
        at.box(u, front * (deep / 2 - wall / 2), pier, wall, low - 0.5, low + high * (0.2 + 0.06 * ((i * 7) % 4)), skin.wall, skin.floor);
      }
    }
    return;
  }
  const eaves = low + high * 0.55;
  const lintel = low + high * 0.42;
  const thin = Math.min(0.9, deep * 0.12);
  // The rooms behind the open gallery, dark from outside.
  const room = deep - (both ? 2 : 1) * Math.min(2, deep * 0.24);
  at.box(0, both ? 0 : -(deep - room) / 2, long - 0.2, room, low - 0.5, eaves, DARK, null);
  for (const end of [-1, 1]) at.box((end * (long - thin)) / 2, 0, thin, deep, low - 0.5, eaves, skin.wall, null);
  if (!both) at.box(0, -(deep - thin) / 2, long, thin, low - 0.5, eaves, skin.wall, null);
  for (const front of fronts) {
    const v = front * (deep / 2 - thin / 2);
    for (let i = 0; i <= doors; i++) {
      const u = Math.max(-long / 2 + pier / 2, Math.min(long / 2 - pier / 2, i * each - long / 2));
      at.box(u, v, pier, thin, low - 0.5, lintel, skin.wall, null);
      // A figure in painted stucco on each pier.
      const paint = skin.reliefs[i % Math.max(1, skin.reliefs.length)];
      if (paint) at.box(u, front * (deep / 2 + 0.05), pier * 0.6, 0.12, low + high * 0.08, lintel - high * 0.05, paint);
    }
    at.box(0, v, long, thin, lintel, eaves, skin.wall, null);
  }
  const roof = low + high;
  const lean = Math.min(deep * 0.3, high * 0.27);
  at.box(0, 0, long + 0.9, deep + 0.9, eaves - 0.3, eaves + 0.12, skin.trim);
  const cover = state === 'kept' && skin === GROWN ? MOUND : skin.floor;
  at.slope(0, 0, [long + 0.2, deep + 0.2], eaves + 0.12, [long - lean * 1.3, deep - lean * 1.7], roof, skin.roof, cover);
  if (state === 'whole' && skin.reliefs.length) {
    // Masks and scrolls in stucco along the sloping frieze.
    const count = Math.max(1, doors - 1);
    for (const front of [1, -1]) for (let i = 0; i < count; i++) {
      at.box(((i + 0.5) / count - 0.5) * long * 0.86, front * (deep / 2 - lean * 0.42), Math.min(1.6, each * 0.4), lean * 0.7, eaves + high * 0.1, roof - high * 0.1, skin.reliefs[i % skin.reliefs.length]!);
    }
  }
  if (!comb) return;
  // The comb stands on the wall between the two vaults: posts and beams with holes between them, so that wind goes through.
  const [cl, cd] = [long * 0.74, Math.min(1.9, deep * 0.24)];
  const rows = comb > 3 ? 3 : 2;
  const step = comb / rows;
  const posts = Math.max(4, Math.min(9, Math.round(cl / 2)));
  const shades = [skin.trim, skin.reliefs[0] ?? skin.wall];
  for (let j = 0; j < rows; j++) {
    const [z, inset] = [roof - 0.15 + j * step, 1 - j * 0.05];
    at.box(0, 0, cl * inset, cd * inset, z, z + step * 0.26, skin.wall, skin.floor);
    for (let i = 0; i < posts; i++) at.box(((i + 0.5) / posts - 0.5) * cl * inset, 0, (cl * inset * 0.42) / posts, cd * inset * 0.8, z + step * 0.26, z + step, shades[(i + j) % 2]!, null);
  }
  at.box(0, 0, cl * 0.88, cd * 0.9, roof - 0.15 + comb - step * 0.14, roof + comb, skin.wall, skin.floor);
}

/** A building that kept its vaults under the forest: grey stone with plants on its roof. */
const GROWN: Skin = { wall: { material: MATERIAL.blocks, colour: [120, 122, 98] }, roof: { material: MATERIAL.blocks, colour: [104, 112, 78] }, floor: MOUND, steps: MOUND, trim: { material: MATERIAL.blocks, colour: [112, 118, 86] }, reliefs: [] };

const stateOf = (look: Look, kept: boolean | undefined): 'whole' | 'kept' | 'walls' | 'mound' => (look === 'whole' || look === 'early' ? 'whole' : kept ? 'kept' : look === 'grass' ? 'mound' : 'walls');

/** A stepped pyramid whose flat top `top` lies `back` metres behind the middle of its foot. */
function pyramid(out: Solids, width: number, depth: number, height: number, tiers: number, [w, d]: readonly [number, number], back: number, look: Look, skin: Skin): void {
  if (look === 'grass') {
    frustum(out, 0, 0, [width * 1.04, depth * 1.04], -2, [(width + w) / 2, (depth + d) / 2], height * 0.5, MOUND, null);
    frustum(out, 0, -back / 2, [(width + w) / 2, (depth + d) / 2 + back * 0.4], height * 0.5, [w * 0.98, d * 0.98], height, MOUND);
    return;
  }
  for (let i = 0; i < tiers; i++) {
    const [a, b] = [i / tiers, (i + 1) / tiers];
    const size = (t: number): [number, number] => [width + (w - width) * t, depth + (d - depth) * t];
    const [foot, next] = [size(a), size(b)];
    // Each body leans in for a third of the way to the next, and leaves a ledge.
    const head: [number, number] = [foot[0] + (next[0] - foot[0]) * 0.4, foot[1] + (next[1] - foot[1]) * 0.4];
    frustum(out, 0, -back * a, foot, i === 0 ? -3 : height * a, head, height * b, skin.wall, skin.floor);
  }
}

/** Where the stair of a temple starts, in metres before its middle. */
const foot = (height: number, depth: number, top: number, back: number) => Math.max(depth / 2 + 1, top / 2 - back + height * RUN);

/**
 * A temple: a pyramid `height` high in `tiers` with a flat `top` (width and depth) `back` metres behind its middle, a stair
 * `stair` wide, and on it a `temple` (width, depth and height without its comb) with `doors` and a roof `comb`.
 */
export function mansard(out: Solids, shape: Of<'mansard'>, look: Look): void {
  const { width, depth, height, tiers = 4, temple: [w, d, h], doors = 3, comb = 0, back = 0, kept, colour } = shape;
  const top = shape.top ?? [w + 2.4, d + 2.4];
  const skin = skinOf(look, colour);
  pyramid(out, width, depth, height, tiers, top, back, look, skin);
  const wide = shape.stair ?? Math.min(w * 0.5, 10);
  if (look !== 'grass') stairs(out, 0, 0, wide, foot(height, depth, top[1], back), top[1] / 2 - back, -0.5, height, skin);
  hall(out, 0, -back, 0, height, { long: w, deep: d, high: h, doors, comb }, look === 'grass' && kept ? GROWN : skin, stateOf(look, kept));
}

/**
 * A long house with vaults: a gallery `width` along its front on a plinth `base` high, that stands `lift` metres over the ground, on the
 * Palace's platform. `both` opens it to front and back. With a `court` four of them stand around a yard.
 */
export function casa(out: Solids, { width, depth, height, doors, lift = 0, base = 1, both, comb = 0, court, kept, colour }: Of<'casa'>, look: Look): void {
  const grown = look === 'grass';
  const skin = grown && kept ? GROWN : skinOf(look, colour);
  const state = stateOf(look, kept);
  const under = lift + base;
  if (base > 0) frustum(out, 0, 0, [width + 2.6, depth + 2.6], lift - (lift ? 0.3 : 3), [width + 1.4, depth + 1.4], under, grown ? MOUND : skin.wall, grown ? MOUND : skin.floor);
  if (!grown && base > 0.6) {
    const wide = Math.min(width * 0.4, 12);
    for (const side of both ? ([0, 2] as const) : ([0] as const)) stairs(out, side, 0, wide, depth / 2 + 0.8 + base * 1.2, depth / 2 + 0.7, lift - 0.3, under, skin);
  }
  if (!court) {
    hall(out, 0, 0, 0, under, { long: width, deep: depth, high: height, doors: doors ?? Math.max(1, Math.round(width / 4.5)), comb, both }, skin, state);
    return;
  }
  const deep = Math.max(3.6, Math.min(7, Math.min(width, depth) * 0.22));
  const count = (long: number) => Math.max(1, Math.round(long / 4.5));
  // All four look into the yard.
  hall(out, 0, -(depth - deep) / 2, 0, under, { long: width, deep, high: height, doors: count(width), comb }, skin, state);
  hall(out, 0, (depth - deep) / 2, 2, under, { long: width, deep, high: height * 0.92, doors: count(width) }, skin, state);
  const side = depth - deep * 2 - 2;
  if (side < 4) return;
  hall(out, -(width - deep) / 2, 0, 1, under, { long: side, deep, high: height * 0.9, doors: count(side) }, skin, state);
  hall(out, (width - deep) / 2, 0, 3, under, { long: side, deep, high: height * 0.9, doors: count(side) }, skin, state);
}

/** A great platform in `tiers`, with a stair `stair` wide to its front and others to its `right`, `rear` and `left`. */
export function basamento(out: Solids, { width, depth, height, tiers = 3, stair = 0, right = 0, rear = 0, left = 0, colour }: Of<'basamento'>, look: Look): void {
  const skin = skinOf(look, colour);
  const inset = Math.min(height * 0.7, Math.min(width, depth) * 0.12);
  const top: [number, number] = [width - inset * 2, depth - inset * 2];
  pyramid(out, width, depth, height, tiers, top, 0, look, skin);
  if (look === 'grass') return;
  ([stair, right, rear, left] as const).forEach((wide, side) => {
    if (!wide) return;
    const half = (side % 2 ? width : depth) / 2;
    stairs(out, side as Side, 0, wide, Math.max(half + 1, half - inset + height), half - inset, -0.5, height, skin);
  });
}

/**
 * The tower of the Palace, `side` wide, `lift` metres over the ground: a solid foot, then `storeys` with a great window to
 * each side around a stair, up to `height`. `open` leaves the top storey without its roof, as it was before 1952.
 */
export function torre(out: Solids, { side, height, storeys, lift, open }: Of<'torre'>, look: Look): void {
  const skin = look === 'grass' ? GROWN : skinOf(look);
  const under = height * 0.2;
  const rise = open ? 0 : height * 0.14;
  const each = (height - under - rise) / storeys;
  out.box(0, 0, side, side, lift - 1, lift + under, skin.wall, skin.floor);
  for (let i = 0; i < storeys; i++) {
    const [low, wide] = [lift + under + each * i, side * (1 - 0.045 * i)];
    const last = open && i === storeys - 1;
    const high = low + each * (last ? 0.5 : 1);
    const pier = wide * 0.27;
    out.box(0, 0, wide * 0.52, wide * 0.52, low, high, last ? skin.wall : DARK, skin.floor);
    for (const x of [-1, 1]) for (const y of [-1, 1]) out.box((x * (wide - pier)) / 2, (y * (wide - pier)) / 2, pier, pier, low, high, skin.wall, skin.floor);
    if (last) break;
    // The lintels over the windows, and a cornice.
    out.box(0, 0, wide, wide, high - each * 0.2, high, skin.wall, null);
    out.box(0, 0, wide + 0.7, wide + 0.7, high - 0.28, high, skin.trim, look === 'grass' ? MOUND : skin.floor);
  }
  if (open) return;
  const wide = side * (1 - 0.045 * (storeys - 1));
  frustum(out, 0, 0, [wide, wide], lift + height - rise, [wide * 0.45, wide * 0.45], lift + height, skin.roof, look === 'grass' ? MOUND : skin.floor);
}

/**
 * A stream led under the ground between walls, `length` along its front and `width` over its vault, whose slabs lie `height` metres
 * over the ground. As a ruin the first part of its roof has fallen in where `fallen` says how large a share.
 */
export function conduit(out: Solids, { length, width, height, fallen = 0 }: Of<'conduit'>, look: Look): void {
  const stone = look === 'whole' ? CREAM : look === 'grass' ? GROWN.wall : LIMESTONE;
  const wall = Math.min(0.8, width * 0.26);
  const gone = look === 'whole' ? 0 : length * fallen;
  for (const x of [-1, 1]) out.box((x * (width - wall)) / 2, 0, wall, length, -2, height * 0.7, stone, stone);
  out.box(0, 0, width - wall * 2, length, -2, 0.12, WATER);
  const roof = length - gone;
  if (roof <= 0) return;
  const y = -length / 2 + roof / 2;
  out.box(0, y, width, roof, height * 0.7, height, stone, look === 'grass' ? MOUND : look === 'whole' ? CREAM : WORN);
  // The dark mouths at both ends, narrower towards the top as the vault closes.
  for (const [end, out_] of [[y + roof / 2, 1], [y - roof / 2, -1]] as const) out.box(0, end + out_ * 0.03, (width - wall * 2) * 0.96, 0.08, 0.12, height * 0.7, DARK, null);
}

/** A bridge of stone `width` along the stream and `length` across it, over a vault `span` wide. A ruin of one keeps its piers. */
export function corbel(out: Solids, { width, length, height, span, kept }: Of<'corbel'>, look: Look): void {
  const whole = look === 'whole' || kept;
  const stone = look === 'whole' ? CREAM : look === 'grass' ? GROWN.wall : LIMESTONE;
  const pier = (length - span) / 2;
  for (const x of [-1, 1]) out.box((x * (length - pier)) / 2, 0, pier, width, -3, whole ? height : height * 0.7, stone, look === 'grass' ? MOUND : WORN);
  if (!whole) return;
  out.box(0, 0, span, width, height * 0.72, height, stone, look === 'grass' ? MOUND : WORN);
  // The vault narrows in two steps.
  for (const x of [-1, 1]) out.box((x * span * 0.84) / 2, 0, span * 0.16, width, height * 0.4, height * 0.72, stone, null);
  out.box(0, 0, span, width - 0.6, -2.4, -0.4, WATER);
}
