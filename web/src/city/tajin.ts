// Solids for El Tajín: pyramids and platforms whose tiers carry a row of deep niches under a cornice that flares out, with
// temples, pillared rooms under slabs of concrete or a porch of carved columns on top, ball courts between upright walls, the wall that
// draws a stepped fret on the ground, the stalls of a market, and the pole of the voladores. landmarks.ts calls them. Sizes are those of the
// recipe in content/el_tajin/landmarks.yaml. `whole` is painted stucco, `early` earth and thatch, `ruin` the bare sandstone, much of it put
// up again, `floor` the feet of walls, and `grass` a mound under the forest.

import { lived } from './chichen';
import { MATERIAL, type Colour, type Surface } from './materials';
import { frustum } from './mexico';
import type { Look, Shape } from './model';
import { dice, type Point, rectangle, type Solids } from './solids';
import { mound } from './tikal';

type Tajin = Extract<Shape, { kind: 'tajin' }>;
type Flat = readonly [number, number];
interface Skin { wall: Surface; pier: Surface; niche: Surface; trim: Surface; rail: Surface; floor: Surface; steps: Surface; slab: Surface }

const plain = (...colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const seats = (...colour: Colour): Surface => ({ material: MATERIAL.seats, colour, a: 0, b: 0 });
const LIME = plain(226, 216, 194);
/** The dark red of the city, the black of its niches, and the light blue of its stairs. Spots of all three are left. */
const RED = plain(138, 52, 42);
const BLACK = plain(38, 32, 30);
const BLUE = plain(96, 152, 162);
/** Stepped frets along a stair, cut in stone and painted. */
const FRETS: Surface = { material: MATERIAL.carved, colour: [104, 156, 164], a: 1.4, b: 0 };
const SANDSTONE: Surface = { material: MATERIAL.blocks, colour: [152, 142, 118] };
const PALE: Surface = { material: MATERIAL.blocks, colour: [170, 160, 134] };
const SHADE = plain(78, 70, 58);
const WORN = plain(164, 156, 132);
/** Stone under moss and roots. */
const MOSSY: Surface = { material: MATERIAL.blocks, colour: [112, 114, 84] };
const GREEN: Surface = { material: MATERIAL.foliage, colour: [74, 90, 50] };
const THATCH: Surface = { material: MATERIAL.thatch, colour: [156, 132, 90] };
const EARTH = plain(158, 128, 96);
const CANE = plain(150, 118, 84);

const SKINS: Record<'red' | 'blue' | 'white' | 'fret' | 'stone' | 'mossy' | 'earth', Skin> = {
  red: { wall: RED, pier: RED, niche: BLACK, trim: plain(154, 62, 50), rail: FRETS, floor: LIME, steps: seats(214, 200, 176), slab: LIME },
  blue: { wall: BLUE, pier: BLUE, niche: plain(58, 98, 108), trim: plain(118, 170, 176), rail: FRETS, floor: LIME, steps: seats(206, 206, 190), slab: LIME },
  white: { wall: LIME, pier: LIME, niche: RED, trim: RED, rail: FRETS, floor: LIME, steps: seats(214, 200, 176), slab: LIME },
  // Blue stone around frets with a red ground, as on the palaces of Tajín Chico.
  fret: { wall: LIME, pier: BLUE, niche: RED, trim: BLUE, rail: FRETS, floor: LIME, steps: seats(214, 200, 176), slab: LIME },
  stone: { wall: SANDSTONE, pier: PALE, niche: SHADE, trim: PALE, rail: PALE, floor: WORN, steps: seats(158, 148, 124), slab: WORN },
  mossy: { wall: MOSSY, pier: MOSSY, niche: plain(48, 50, 36), trim: MOSSY, rail: MOSSY, floor: GREEN, steps: seats(110, 112, 82), slab: GREEN },
  earth: { wall: EARTH, pier: EARTH, niche: EARTH, trim: EARTH, rail: EARTH, floor: plain(178, 152, 118), steps: seats(170, 144, 110), slab: EARTH },
};

/** The stairs climb at 45 degrees. landmarks.py has the same. */
const RUN = 1;
/** How far each tier stands inside the one below it, if the recipe gives no size for the top. landmarks.py has the same. */
const LEDGE = 2.4;

/** A row of niches around a block: a dark wall set back, and the piers that stand before it. */
function niches(out: Solids, x: number, y: number, [w, d]: Flat, low: number, high: number, spacing: number, skin: Skin, deep = 0.7): void {
  out.box(x, y, w - deep * 2, d - deep * 2, low, high, skin.niche, null);
  for (const [long, across, along] of [[w, [1, 0], [0, 1]], [w, [-1, 0], [0, -1]], [d, [0, -1], [1, 0]], [d, [0, 1], [-1, 0]]] as const) {
    const half = (long === w && across[1] === 0 ? d : w) / 2;
    const count = Math.max(1, Math.floor(long / spacing));
    const pitch = long / count;
    const wide = pitch * 0.38;
    for (let k = 0; k <= count; k++) {
      // The last pier of a side is the first of the next one.
      if (k === count) continue;
      const at = Math.min(long / 2 - wide / 2, Math.max(-long / 2 + wide / 2, -long / 2 + k * pitch));
      const [px, py] = [x + across[0] * at + along[0] * (half - deep / 2), y + across[1] * at + along[1] * (half - deep / 2)];
      out.box(px, py, across[0] ? wide : deep, across[0] ? deep : wide, low, high, skin.pier, null);
    }
  }
}

/** One tier with niches: a slope, the row of niches, and the cornice that flares out over them. */
function nicheTier(out: Solids, x: number, y: number, [w, d]: Flat, low: number, high: number, spacing: number, skin: Skin): void {
  const rise = high - low;
  const lean = Math.min(0.5, rise * 0.2);
  const [a, b] = [w - lean * 2, d - lean * 2];
  const [sill, lintel] = [low + rise * 0.38, low + rise * 0.8];
  frustum(out, x, y, [w, d], low - (low === 0 ? 2 : 0), [a, b], sill, skin.wall, skin.wall);
  niches(out, x, y, [a, b], sill, lintel, spacing, skin);
  frustum(out, x, y, [a, b], lintel, [a + rise * 0.24, b + rise * 0.24], high, skin.trim, skin.floor);
  // The underside of the cornice over the niches is a flat stone.
  out.box(x, y, a + 0.06, b + 0.06, lintel - 0.12, lintel + 0.02, skin.trim, null);
}

/** One tier with a plain slope and a band along its edge. */
function slopeTier(out: Solids, x: number, y: number, [w, d]: Flat, low: number, high: number, lean: number, skin: Skin): void {
  const rise = high - low;
  frustum(out, x, y, [w, d], low - (low === 0 ? 2 : 0), [w - lean * 2, d - lean * 2], high - rise * 0.2, skin.wall, null);
  out.box(x, y, w - lean * 2 + 0.3, d - lean * 2 + 0.3, high - rise * 0.2, high, skin.trim, skin.floor);
}

/** A flight of steps from the ground at `from` up to `reach` at `high`, between balustrades with frets, and with a divider in its middle. */
function flight(out: Solids, x: number, wide: number, from: number, reach: number, high: number, skin: Skin, divided: boolean, blocks = 0, spacing = 1.6): void {
  const long = Math.hypot(from - reach, high);
  const run = (px: number, w: number, over: number, top: Surface) => {
    const [l, r] = [px - w / 2, px + w / 2];
    out.quad([r, from, over], [l, from, over], [l, reach, high + over], [r, reach, high + over], top, [[0, 0], [w, 0], [w, long], [0, long]]);
    out.quad([l, from, -1], [l, from, over], [l, reach, high + over], [l, reach, -1], skin.wall).quad([r, from, -1], [r, reach, -1], [r, reach, high + over], [r, from, over], skin.wall);
    if (over) out.quad([r, from, -1], [l, from, -1], [l, from, over], [r, from, over], skin.wall).quad([l, reach, high], [r, reach, high], [r, reach, high + over], [l, reach, high + over], skin.wall);
  };
  run(x, wide, 0, skin.steps);
  const rail = Math.min(1.5, wide * 0.16);
  for (const s of [-1, 1]) run(x + s * (wide / 2 + rail / 2), rail, 0.7, skin.rail);
  if (divided && !blocks) run(x, rail, 0.7, skin.rail);
  // Low blocks with three niches each stand one over the other in the middle of the stair.
  for (let i = 0; i < blocks; i++) {
    const t = (i + 0.7) / (blocks + 0.4);
    const [py, z] = [from + (reach - from) * t, high * t];
    const w = spacing * 3;
    out.box(x, py, w - 1, 1, z - 1.6, z + 1.7, skin.niche, skin.floor);
    for (let k = 0; k < 4; k++) out.box(x + (k / 3 - 0.5) * (w - 0.5), py + 0.35, 0.5, 1.5, z - 1.6, z + 1.7, skin.pier, null);
    out.box(x, py + 0.35, w + 0.2, 1.9, z + 1.7, z + 2.1, skin.trim, skin.floor);
    out.box(x, py + 0.35, w, 1.5, z - 1.6, z + 0.3, skin.pier, skin.floor);
  }
}

/** A fallen building under earth and grass: lower than it was, and wider, since its walls slid down on all sides. */
function tell(out: Solids, [w, d]: Flat, [tw, td]: Flat, height: number): void {
  mound(out, 0, 0, w + height * 1.7, d + height * 1.7, height * 0.74, Math.min(0.5, Math.max(0.12, Math.min(tw / w, td / d) * 0.7)));
}

/** Battlements in steps along the edge of a roof or a top. */
function merlons(out: Solids, y: number, [w, d]: Flat, low: number, high: number, surface: Surface): void {
  for (const [long, across] of [[w, true], [d, false]] as const) {
    const count = Math.max(2, Math.round(long / 3));
    for (let i = 0; i < count; i++) {
      const at = ((i + 0.5) / count - 0.5) * long;
      for (const s of [-1, 1]) {
        const [px, py] = across ? [at, y + s * (d / 2 - 0.3)] : [s * (w / 2 - 0.3), y + at];
        for (const [share, up] of [[0.62, 0.5], [0.3, 1]] as const) out.box(px, py, across ? (long / count) * share : 0.6, across ? 0.6 : (long / count) * share, low, low + high * up, surface);
      }
    }
  }
}

/** A temple of stone with a door and a band of niches, or a house of cane and palm leaves. */
function temple(out: Solids, x: number, y: number, [w, d, h]: readonly [number, number, number], low: number, skin: Skin, look: Look, spacing: number): void {
  if (look === 'early') {
    out.box(x, y, w, d, low, low + h * 0.5, CANE, null);
    out.box(x, y + d / 2 + 0.05, w * 0.2, 0.12, low, low + h * 0.42, BLACK, null);
    return void out.hip(x, y, w, d, low + h * 0.5, h * 0.5, THATCH, 0.8);
  }
  if (!lived(look)) {
    // The feet of its walls, broken at different heights.
    const throws = dice(Math.round(w * 13 + d * 7));
    for (const [px, py, a, b] of [[x, y - d / 2 + 0.4, w, 0.8], [x - w / 2 + 0.4, y, 0.8, d], [x + w / 2 - 0.4, y, 0.8, d]] as const) out.box(px, py, a, b, low, low + 0.4 + throws() * 0.9, skin.wall, skin.floor);
    return;
  }
  out.box(x, y, w, d, low, low + h * 0.45, skin.wall, null);
  niches(out, x, y, [w, d], low + h * 0.45, low + h * 0.8, spacing, skin, 0.5);
  out.box(x, y, w + 0.7, d + 0.7, low + h * 0.8, low + h, skin.trim, skin.floor);
  out.box(x, y + d / 2 + 0.06, w * 0.24, 0.14, low, low + h * 0.42, BLACK, null);
}

/** Rooms under a slab of concrete a metre thick, open to the front between piers or carved columns, in one storey or two. */
function rooms(out: Solids, y: number, [w, d, h]: readonly [number, number, number], low: number, skin: Skin, look: Look, piers: number, storeys: number, columns: number): void {
  const tall = h / storeys;
  const throws = dice(Math.round(w * 11 + d * 5));
  const live = lived(look);
  const post = (px: number, py: number, wide: number, from: number, to: number) =>
    columns ? out.round(px, py, from, to, wide / 2, wide / 2, live ? skin.wall : PALE, 12).disc(px, py, to, wide / 2, skin.floor, 12) : out.box(px, py, wide, wide, from, to, live ? skin.wall : PALE, skin.floor);
  for (let s = 0; s < storeys; s++) {
    const floor = low + tall * s;
    if (!live && s) break;
    const slab = Math.min(1, tall * 0.24);
    const up = live ? tall - slab : 0.8;
    const wall = (px: number, py: number, a: number, b: number) => out.box(px, py, a, b, floor, floor + (live ? up : 0.5 + throws() * 1.4), skin.wall, skin.floor);
    wall(0, y - d / 2 + 0.45, w, 0.9);
    for (const side of [-1, 1]) wall(side * (w / 2 - 0.45), y, 0.9, d);
    wall(0, y - d * 0.06, w * 0.9, 0.7);
    if (live) out.box(0, y - d * 0.06 + 0.4, w * 0.16, 0.14, floor, floor + up * 0.8, BLACK, null);
    for (let i = 0; i < piers; i++) post(((i + 0.5) / piers - 0.5) * w * 0.98, y + d / 2 - 0.8, columns ? 1.2 : 1.3, floor, floor + (live ? up : 0.6 + throws() * 1.6));
    if (!live) continue;
    out.box(0, y, w + 0.9, d + 0.9, floor + up, floor + tall, skin.trim, skin.slab);
    out.box(0, y, w + 1.1, d + 1.1, floor + tall - 0.25, floor + tall, skin.slab, null);
  }
}

function pyramid(out: Solids, shape: Tajin, look: Look): void {
  const { width, depth, height, tiers = 1, niches: spacing = 0, rows = tiers, stair = 0, flights = 1, divided = false, blocks = 0, colour = 'red', temple: house, temples = 1, hall, piers = 5, storeys = 1, columns = 0, battlements = 0, back = 0, kept, stones } = shape;
  const top: Flat = shape.summit ?? [width - tiers * LEDGE * 2, depth - tiers * LEDGE * 2];
  const grown = look === 'grass';
  if (grown && !kept) return void tell(out, [width, depth], top, height);
  const skin = SKINS[grown ? 'mossy' : look === 'early' ? 'earth' : lived(look) ? colour : 'stone'];
  if (look === 'floor') return void out.box(0, 0, width, depth, -1, 0.5, skin.wall, skin.floor);
  // Each tier's foot, from the ground up. The last one, which nothing stands on, is the edge of the top.
  const step = (i: number): Flat => [width + ((top[0] - width) * i) / tiers, depth + ((top[1] - depth) * i) / tiers];
  for (let i = 0; i < tiers; i++) {
    const [low, high] = [(height * i) / tiers, (height * (i + 1)) / tiers];
    const [foot, next] = [step(i), step(i + 1)];
    if (spacing && i < rows && look !== 'early') nicheTier(out, 0, 0, foot, low, high, spacing, skin);
    else slopeTier(out, 0, 0, foot, low, high, Math.max(0.2, Math.min((foot[0] - next[0]) / 2, (foot[1] - next[1]) / 2) * (tiers > 1 ? 0.55 : 0.9)), skin);
  }
  const edge = step(tiers - 1);
  const reach = (tiers > 1 ? (edge[1] + top[1]) / 2 : top[1]) / 2;
  const from = Math.max(depth / 2 + 1, reach + height * RUN);
  if (stair) {
    flight(out, 0, stair, from, reach, height, skin, divided, blocks, spacing || 1.6);
    if (flights === 2) {
      const undo = out.shift(0, 0, 0, 180);
      flight(out, 0, stair, from, reach, height, skin, divided);
      undo();
    }
  }
  // Upright stones with a hole, in which the poles of banners stood, in a row before the stair.
  for (let i = 0; stones && i < stones; i++) {
    const px = ((i + 0.5) / stones - 0.5) * width * 0.9;
    if (stair && Math.abs(px) < stair / 2 + 1) continue;
    out.round(px, from + 3, -0.5, 0.9, 0.7, 0.6, skin.trim, 10).disc(px, from + 3, 0.9, 0.6, skin.floor, 10);
    if (look !== 'whole') continue;
    out.round(px, from + 3, 0.9, 6.5, 0.08, 0.06, CANE, 5);
    out.quad([px, from + 3, 4], [px + 1.3, from + 3, 4.2], [px + 1.3, from + 3, 6.2], [px, from + 3, 6.4], i % 2 ? BLUE : LIME).quad([px + 1.3, from + 3, 4.2], [px, from + 3, 4], [px, from + 3, 6.4], [px + 1.3, from + 3, 6.2], i % 2 ? BLUE : LIME);
  }
  if (grown) {
    // Trees root on its ledges, and rubble hides the stair.
    const throws = dice(Math.round(width * 3 + height));
    for (let i = 0; i < 26; i++) {
      const tier = Math.floor(throws() * tiers);
      const [w, d] = step(tier + 0.5);
      const a = throws() * 4;
      const t = (a % 1) * 2 - 1;
      const [px, py] = a < 1 ? [t * w / 2, d / 2] : a < 2 ? [w / 2, t * d / 2] : a < 3 ? [t * w / 2, -d / 2] : [-w / 2, t * d / 2];
      const size = 1.4 + throws() * 2.2;
      out.dome(px, py, (height * (tier + 0.6)) / tiers, size, size * 0.9, GREEN, { sides: 8, rings: 3 });
    }
    return void out.dome(0, 0, height - 0.5, top[0] * 0.55, 3.2, GREEN, { sides: 9, rings: 3 });
  }
  if (battlements) merlons(out, 0, [edge[0] - 1.5, edge[1] - 1.5], height, lived(look) ? battlements : battlements * 0.7, skin.trim);
  if (house) for (let i = 0; i < temples; i++) temple(out, temples > 1 ? ((i + 0.5) / temples - 0.5) * top[0] : 0, -back, house, height, skin, look, spacing || 1.6);
  if (hall) rooms(out, -back, hall, height, skin, look, piers, storeys, columns);
}

/** A court for the ball game: an alley that runs along the building's depth, between two long walls upright on the inside, with carved slabs. */
function court(out: Solids, { width, depth, height, alley = 8, panels = 0, sloped, colour = 'red' }: Tajin, look: Look): void {
  const bank = (width - alley) / 2;
  const grown = look === 'grass';
  if (grown) {
    for (const s of [-1, 1]) frustum(out, s * (alley / 2 + bank / 2), 0, [bank + height, depth + height], -1, [bank * 0.3, depth * 0.85], height * 0.75, GREEN);
    return;
  }
  const skin = SKINS[look === 'early' ? 'earth' : lived(look) ? colour : 'stone'];
  out.lid(rectangle(0, 0, alley, depth), 0.12, skin.floor);
  const high = look === 'floor' ? 0.6 : height;
  for (const s of [-1, 1]) {
    const back = out.shift(0, 0, 0, s > 0 ? 0 : 180);
    // From here on the alley lies to the left, and the wall runs along the front.
    const [inner, outer] = [alley / 2, width / 2];
    const lip = sloped ? inner + bank * 0.45 : inner + 0.05;
    const far = outer - Math.min(high * 0.5, bank * 0.3);
    const [a, b] = [-depth / 2, depth / 2];
    out.quad([inner, b, -1], [inner, a, -1], [lip, a, high], [lip, b, high], sloped ? skin.wall : lived(look) ? skin.wall : PALE);
    out.quad([outer, a, -1], [outer, b, -1], [far, b, high], [far, a, high], skin.wall);
    out.quad([lip, a, high], [far, a, high], [far, b, high], [lip, b, high], skin.floor);
    out.quad([inner, a, -1], [outer, a, -1], [far, a, high], [lip, a, high], skin.wall).quad([outer, b, -1], [inner, b, -1], [lip, b, high], [far, b, high], skin.wall);
    if (!sloped && high > 1) {
      // The frieze over the wall, and the carved slabs at both ends and in the middle.
      out.box(inner - 0.02, 0, 0.3, depth, high * 0.8, high + 0.05, skin.trim, skin.floor);
      for (let k = 0; k < panels / 2; k++) {
        const y = panels > 2 ? (k / (panels / 2 - 1) - 0.5) * (depth - 3) : 0;
        out.box(inner - 0.02, y, 0.14, Math.min(3, depth / 6), 0.25, high * 0.78, lived(look) ? { ...FRETS, colour: [222, 206, 178], a: 0.5 } : { ...FRETS, colour: [188, 178, 150], a: 0.5 }, null);
      }
    }
    back();
  }
}

/** The way of the Great Xicalcoliuhqui: three sides of a yard, and then in steps to its middle, as shares of its width and depth. */
const FRET: readonly Flat[] = [[-0.5, 0.06], [-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.1, 0.5], [-0.1, 0.3], [0.05, 0.3], [0.05, 0.1], [0.2, 0.1], [0.2, -0.1]];

/** A wall that draws a stepped fret, on a slender base with sloping sides, of niches that stand free and open to both sides. */
function fret(out: Solids, { width, depth, height, niches: spacing = 2.4, colour = 'red' }: Tajin, look: Look): void {
  const at = FRET.map(([x, y]): Flat => [x * width, y * depth]);
  const skin = SKINS[lived(look) ? colour : 'stone'];
  const base = height * 0.4;
  at.slice(1).forEach((to, i) => {
    const from = at[i]!;
    const long = Math.abs(to[0] - from[0]) + Math.abs(to[1] - from[1]);
    const across = Math.abs(to[0] - from[0]) > 0.1;
    const [x, y] = [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2];
    const size = (wide: number, more: number): Flat => (across ? [long + more, wide] : [wide, long + more]);
    const block = (wide: number, more: number, low: number, high: number, side: Surface, top: Surface | null) => {
      const [w, d] = size(wide, more);
      out.box(x, y, w, d, low, high, side, top);
    };
    if (look === 'grass') return void frustum(out, x, y, size(6, 5), -1, size(2, 1), height * 0.5, GREEN);
    frustum(out, x, y, size(3.4, 3.4), -1, size(2, 2), base, skin.wall, skin.floor);
    if (look === 'floor') return;
    const count = Math.max(1, Math.round(long / spacing));
    block(0.4, 0, base, height * 0.86, skin.niche, null);
    for (let k = 0; k <= count; k++) {
      // An entrance lies in the middle of each long side.
      const t = (k / count - 0.5) * long;
      if (long > 60 && Math.abs(t) < spacing) continue;
      const [px, py, a, b] = across ? [x + t, y, spacing * 0.36, 1.5] : [x, y + t, 1.5, spacing * 0.36];
      out.box(px, py, a, b, base, height * 0.86, skin.pier, null);
    }
    // In the ruin the cornice is gone in most places.
    if (lived(look)) block(2, 2, height * 0.86, height, skin.trim, skin.floor);
    else if (i < 3) block(1.7, -long * 0.55, height * 0.86, height * 0.97, skin.trim, skin.floor);
  });
}

const GOODS: readonly Colour[] = [[196, 122, 48], [92, 110, 58], [150, 60, 48], [222, 204, 150]];
const CLOTHS: readonly Colour[] = [[226, 216, 194], [214, 196, 160], [204, 178, 140], [176, 92, 70], [120, 150, 150], [222, 204, 150]];

/** The stalls of a market in rows: a cloth on four sticks, with a mat and heaps of goods under it. */
function stalls(out: Solids, { width, depth, height, count = 40 }: Tajin, look: Look, seed: number): void {
  if (!lived(look)) return;
  const throws = dice(seed + count);
  const across = Math.max(1, Math.round(Math.sqrt((count * width) / depth)));
  const along = Math.ceil(count / across);
  for (let i = 0; i < count; i++) {
    const [column, row] = [i % across, Math.floor(i / across)];
    if (throws() < 0.12) continue;
    const [x, y] = [((column + 0.5) / across - 0.5) * width + (throws() - 0.5), ((row + 0.5) / along - 0.5) * depth + (throws() - 0.5)];
    const [w, d, h] = [2.2 + throws() * 1.1, 1.9 + throws() * 0.7, height * (0.88 + throws() * 0.12)];
    const cloth = plain(...CLOTHS[Math.floor(throws() * CLOTHS.length)]!);
    const ring = rectangle(x, y, w, d);
    ring.forEach(([px, py], k) => {
      out.box(px, py, 0.09, 0.09, 0, h - (k < 2 ? 0.35 : 0), CANE, null);
    });
    const top = ring.map(([px, py], k): Point => [px, py, h - (k < 2 ? 0.35 : 0)]);
    out.quad(top[0]!, top[1]!, top[2]!, top[3]!, cloth).quad(top[3]!, top[2]!, top[1]!, top[0]!, cloth);
    out.box(x, y, w * 0.9, d * 0.8, 0, 0.12, plain(196, 172, 120));
    for (let k = 0; k < 3; k++) out.dome(x + (k - 1) * w * 0.27, y + (throws() - 0.5) * 0.7, 0.1, 0.32, 0.4, plain(...GOODS[Math.floor(throws() * GOODS.length)]!), { sides: 6, rings: 2 });
  }
}

/** The pole of the voladores with its turning frame: four men in the air on their ropes, and the fifth on top with his flute and drum. */
function volador(out: Solids, { width, height }: Tajin): void {
  const [pole, rope, shirt, trousers] = [plain(122, 102, 82), plain(214, 200, 170), plain(238, 234, 224), plain(190, 44, 44)];
  out.disc(0, 0, 0.1, width / 2, plain(196, 184, 160), 28);
  out.round(0, 0, -1, height, 0.26, 0.17, pole, 8);
  const frame = 1.3;
  for (const s of [-1, 1]) out.box(0, s * frame, frame * 2 + 0.1, 0.1, height - 1.3, height - 1.2, pole).box(s * frame, 0, 0.1, frame * 2 + 0.1, height - 1.3, height - 1.2, pole);
  out.round(0, 0, height, height + 0.25, 0.4, 0.4, pole, 8).disc(0, 0, height + 0.25, 0.4, pole, 8);
  const man = (x: number, y: number, z: number) => out.box(x, y, 0.34, 0.24, z, z + 0.8, trousers).box(x, y, 0.42, 0.26, z + 0.8, z + 1.4, shirt).box(x, y, 0.26, 0.26, z + 1.4, z + 1.7, plain(150, 104, 78));
  man(0, 0, height + 0.25);
  for (let i = 0; i < 4; i++) {
    const a = (i * Math.PI) / 2 + 0.5;
    const [cx, cy] = [Math.cos(a), Math.sin(a)];
    const [r, z] = [width * 0.34, height * 0.42];
    const [x, y] = [cx * r, cy * r];
    // The rope from the frame down to his feet, flat but seen from both sides.
    const [near, far]: [Point, Point] = [[cx * frame, cy * frame, height - 1.2], [x, y, z]];
    for (const [px, py, pz] of [[-cy * 0.05, cx * 0.05, 0], [0, 0, 0.07]] as const) {
      const wide = (p: Point): Point => [p[0] + px, p[1] + py, p[2] + pz];
      out.quad(near, far, wide(far), wide(near), rope).quad(wide(near), wide(far), far, near, rope);
    }
    // He hangs head down with his arms spread.
    out.box(x, y, 0.32, 0.32, z - 0.8, z, trousers).box(x, y, 0.4, 0.4, z - 1.4, z - 0.8, shirt).box(x, y, 0.24, 0.24, z - 1.7, z - 1.4, plain(150, 104, 78));
    out.box(x, y, 1.5, 0.14, z - 1.3, z - 1.15, shirt).box(x, y, 0.14, 1.5, z - 1.3, z - 1.15, shirt);
  }
}

export function tajin(out: Solids, shape: Tajin, look: Look, seed = 0): void {
  if (shape.form === 'court') return court(out, shape, look);
  if (shape.form === 'fret') return fret(out, shape, look);
  if (shape.form === 'stalls') return stalls(out, shape, look, seed);
  if (shape.form === 'volador') return volador(out, shape);
  const undo = out.shift(0, 0, shape.lift ?? 0);
  pyramid(out, shape, look);
  undo();
}
