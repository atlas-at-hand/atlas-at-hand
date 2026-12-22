// Solids for the buildings of Monte Albán and the valley of Oaxaca: platforms with the Zapotecs' hanging panels, broad stairs
// between wide balustrades and temples with two columns, the arrow-shaped Building J, the sunken patio of the North Platform, the
// roofless basilica of Cuilapan, the open-air theatre of the Guelaguetza and the cypress of El Tule. landmarks.ts calls them.
// Sizes are those of the recipe in content/monte_alban/landmarks.yaml. `whole` is white plaster with red paint, `early` the same with a
// roof of thatch, `ruin` the bare stone, much of it put up again, `floor` the lowest courses, and `grass` a mound.

import { lived } from './chichen';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import { frustum } from './mexico';
import type { Look, Shape } from './model';
import { dice, type Point, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];
interface Skin { slope: Surface; panel: Surface; frame: Surface; floor: Surface; steps: Surface }

const plain = (r: number, g: number, b: number): Surface => ({ material: MATERIAL.plain, colour: [r, g, b] });
const LIME = plain(228, 218, 196);
const RED = plain(168, 78, 58);
/** The stone of the ridge without its plaster, and the paler dust and gravel on floors and steps. */
const STONE: Surface = { material: MATERIAL.blocks, colour: [172, 156, 128] };
const PALE: Surface = { material: MATERIAL.blocks, colour: [192, 178, 150] };
const DUST = plain(196, 182, 152);
/** Dry grass and scrub on a mound. */
const SCRUB: Surface = { material: MATERIAL.foliage, colour: [124, 122, 74] };
const THATCH: Surface = { material: MATERIAL.thatch, colour: [156, 132, 90] };
const seats = ({ colour }: Surface): Surface => ({ material: MATERIAL.seats, colour, a: 0, b: 0 });

const SKINS: Record<'white' | 'red' | 'bare', Skin> = {
  white: { slope: LIME, panel: LIME, frame: RED, floor: plain(222, 210, 184), steps: seats(LIME) },
  red: { slope: RED, panel: RED, frame: LIME, floor: plain(222, 210, 184), steps: seats(LIME) },
  bare: { slope: STONE, panel: STONE, frame: PALE, floor: DUST, steps: seats(PALE) },
};
const skinOf = (look: Look, colour: 'white' | 'red' = 'white'): Skin => SKINS[lived(look) ? colour : 'bare'];

/** The slope and the ledge of one tier, in metres inwards for a tier `high`. */
const leanOf = (high: number) => Math.min(1.6, high * 0.28);

/** A mound of rubble under grass and scrub, whose top still carries what stands on it. */
function mound(out: Solids, [width, depth]: Flat, height: number): void {
  const side = Math.min(height * 1.1, width * 0.3, depth * 0.3);
  frustum(out, 0, 0, [width * 1.04, depth * 1.04], -2, [width - side, depth - side], height * 0.55, SCRUB, null);
  frustum(out, 0, 0, [width - side, depth - side], height * 0.55, [width - side * 2, depth - side * 2], height, SCRUB);
}

/**
 * The Zapotec panel round a body: two flat bands, the lower one behind the upper, that hang down in tabs at the corners, as a
 * scapular hangs from the shoulders.
 */
function panel(out: Solids, x: number, y: number, [width, depth]: Flat, low: number, high: number, { frame, floor }: Skin): void {
  const tall = high - low;
  for (const [stand, from, to] of [[0.45, 0.62, 1], [0.25, 0.34, 0.62]] as const) {
    out.box(x, y, width + stand * 2, depth + stand * 2, low + tall * from, low + tall * to, frame, to === 1 ? floor : null);
    const tab = Math.min(3.2, width * 0.14, depth * 0.14);
    for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) {
      out.box(x + sx * (width / 2 + stand - tab / 2), y + sy * (depth / 2 + stand - tab / 2), tab, tab, low + tall * (from - 0.3), low + tall * from, frame, null);
    }
  }
}

/** Tiers of a slope under a panel each. Gives how far the top tier's edge lies inside the foot. */
function body(out: Solids, [width, depth]: Flat, height: number, tiers: number, skin: Skin): number {
  const [tall, lean] = [height / tiers, leanOf(height / tiers)];
  const step = lean + 1.3;
  for (let i = 0; i < tiers; i++) {
    const [w, d, low] = [width - step * 2 * i, depth - step * 2 * i, tall * i];
    const belt = low + tall * 0.5;
    frustum(out, 0, 0, [w, d], i ? low : -2, [w - lean * 2, d - lean * 2], belt, skin.slope, null);
    out.box(0, 0, w - lean * 2, d - lean * 2, belt, low + tall, skin.panel, skin.floor);
    if (tall > 1.4) panel(out, 0, 0, [w - lean * 2 - 0.5, d - lean * 2 - 0.5], belt, low + tall, skin);
  }
  return step * (tiers - 1);
}

/** A block whose top slopes from `from` metres out at the foot up to `reach` at `high`: a flight of steps, or a balustrade `over` it. */
function flight(out: Solids, x: number, wide: number, from: number, reach: number, high: number, top: Surface, side: Surface, over = 0): void {
  const [l, r] = [x - wide / 2, x + wide / 2];
  const long = Math.hypot(from - reach, high);
  out.quad([r, from, over], [l, from, over], [l, reach, high + over], [r, reach, high + over], top, [[0, 0], [wide, 0], [wide, long], [0, long]]);
  out.quad([l, from, -1], [l, from, over], [l, reach, high + over], [l, reach, -1], side).quad([r, from, -1], [r, reach, -1], [r, reach, high + over], [r, from, over], side);
  if (over) out.quad([l, from, -1], [r, from, -1], [r, from, over], [l, from, over], side).quad([r, reach, high], [l, reach, high], [l, reach, high + over], [r, reach, high + over], side);
}

/** How far a stair reaches out before the foot. landmarks.py has the same. */
const outOf = (height: number, tiers: number) => Math.max(leanOf(height / tiers) + 1.3, height * 0.95 - (leanOf(height / tiers) + 1.3) * (tiers - 1));

/** A broad stair up the front, between balustrades as wide as a small house. */
function stair(out: Solids, wide: number, depth: number, inset: number, height: number, tiers: number, skin: Skin): void {
  const [from, reach] = [depth / 2 + outOf(height, tiers), depth / 2 - inset];
  flight(out, 0, wide, from, reach, height, skin.steps, skin.slope);
  // A landing joins the last step to the top.
  out.box(0, reach - 1.4, wide, 3, height - 1, height + 0.02, skin.slope, skin.floor);
  const rail = Math.min(4.5, wide * 0.14);
  if (wide > 5) for (const s of [-1, 1]) flight(out, s * (wide / 2 + rail / 2), rail, from, reach, height, skin.panel, skin.slope, 0.6);
}

/** A temple open to the front between two thick columns, or what is left of one. */
function temple(out: Solids, y: number, [width, depth, height]: readonly [number, number, number], low: number, skin: Skin, look: Look): void {
  const thick = Math.min(1.6, width * 0.1);
  const up = lived(look) ? height * 0.78 : look === 'ruin' ? 1.1 : 0.5;
  out.box(0, y, width + 2, depth + 2, low - 0.4, low + 0.4, skin.slope, skin.floor);
  out.box(0, y - depth / 2 + thick / 2, width, thick, low, low + up, skin.panel, skin.floor);
  for (const s of [-1, 1]) {
    out.box(s * (width / 2 - thick / 2), y, thick, depth, low, low + up, skin.panel, skin.floor);
    out.box(s * (width / 2 - width * 0.11), y + depth / 2 - thick / 2, width * 0.22, thick, low, low + up, skin.panel, skin.floor);
    out.round(s * width * 0.12, y + depth / 2 - thick / 2, low, low + up, 0.75, 0.75, skin.panel, 10).disc(s * width * 0.12, y + depth / 2 - thick / 2, low + up, 0.75, skin.floor, 10);
  }
  // A wall parts the room of the priests from the one before it.
  for (const s of [-1, 1]) out.box(s * width * 0.32, y - depth * 0.08, width * 0.34, thick * 0.7, low, low + up, skin.panel, skin.floor);
  if (!lived(look)) return;
  if (look === 'early') return void out.hip(0, y, width, depth, low + up, Math.min(width, depth) * 0.5, THATCH, 0.9);
  out.box(0, y, width, depth, low + up, low + height, skin.panel, skin.floor);
  panel(out, 0, y, [width, depth], low + up - 0.2, low + height, skin);
}

/** Upright stones with a figure cut in each, in a row along the front of a wall from x0 to x1. */
function slabs(out: Solids, x0: number, x1: number, y: number, count: number): void {
  const throws = dice(count);
  for (let i = 0; i < count; i++) {
    const [x, high] = [x0 + ((x1 - x0) * (i + 0.5)) / count, 1.5 + throws() * 0.7];
    out.box(x, y, 1, 0.3, -0.5, high, PALE);
    // The dark lines of a body cut into the stone.
    out.box(x, y + 0.16, 0.5, 0.06, 0.3, high - 0.3, plain(126, 110, 88), null);
  }
}

export function zapotec(out: Solids, { width, depth, height, tiers = 1, stair: wide = width * 0.45, temple: house, lift = 0, slabs: stones, colour }: Of<'zapotec'>, look: Look): void {
  const back = out.shift(0, 0, lift);
  const skin = skinOf(look, colour);
  if (look === 'grass') mound(out, [width, depth], height);
  else if (look === 'floor') {
    // The feet of its walls and of its stair, in the earth.
    out.box(0, 0, width, depth, -1, Math.min(0.5, height * 0.4), skin.slope, skin.floor);
    out.box(0, depth / 2 + 1, wide, 2, -1, 0.3, skin.slope, skin.floor);
  } else {
    const inset = body(out, [width, depth], height, tiers, skin);
    if (wide) stair(out, wide, depth, inset, height, tiers, skin);
    const lean = leanOf(height / tiers);
    if (house) temple(out, depth / 2 - inset - lean - 4 - house[1] / 2 < 0 ? 0 : -Math.min(depth * 0.12, (depth / 2 - inset - lean - house[1] / 2) * 0.6), house, height, skin, look);
    if (stones) slabs(out, wide / 2 + 5, width / 2 - 0.5, depth / 2 + 0.4, stones);
  }
  back();
}

export function arrowhead(out: Solids, { width, depth, height, temple: house, slabs: stones = 0, lift = 0 }: Of<'arrowhead'>, look: Look): void {
  const back = out.shift(0, 0, lift);
  const skin = skinOf(look);
  const [w, d] = [width / 2, depth / 2];
  // Square to the stair in front, and pointed behind like the head of an arrow.
  const ring = (by: number): Flat[] => [[0, -d + by * 1.5], [w - by, -d * 0.12 + by * 0.4], [w - by, d - by], [by - w, d - by], [by - w, -d * 0.12 + by * 0.4]];
  if (look === 'grass' || look === 'floor') {
    const [side, top] = look === 'grass' ? [SCRUB, height] : [STONE, 0.5];
    const [foot, head] = [ring(0), ring(look === 'grass' ? height * 0.8 : 0.2)];
    foot.forEach((from, i) => {
      const j = (i + 1) % 5;
      out.quad([...from, -2], [...foot[j]!, -2], [...head[j]!, top], [...head[i]!, top], side);
    });
    out.lid(head, top, look === 'grass' ? SCRUB : DUST);
  } else {
    out.prism(ring(0), -2, height * 0.5, skin.slope, skin.floor).prism(ring(0.7), height * 0.5, height, skin.panel, skin.floor);
    out.prism(ring(0.35), height * 0.76, height * 0.96, skin.frame, skin.floor);
    stair(out, width * 0.52, depth, 0.7, height, 1, skin);
    if (house) temple(out, d * 0.12, house, height, skin, look);
    // The slabs with the names of places are set in the walls behind.
    const throws = dice(41);
    const corners = ring(0);
    for (const [a, b] of [[corners[4]!, corners[0]!], [corners[0]!, corners[1]!]] as const) {
      const long = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const [nx, ny] = [(b[1] - a[1]) / long, (a[0] - b[0]) / long];
      const each = Math.floor(stones / 2);
      for (let i = 0; i < each; i++) {
        const at = (t: number): Flat => [a[0] + (b[0] - a[0]) * t + nx * 0.12, a[1] + (b[1] - a[1]) * t + ny * 0.12];
        const low = throws() * 0.5;
        out.wall(at((i + 0.15) / each), at((i + 0.85) / each), low, low + 1.5, PALE);
      }
    }
  }
  back();
}

export function sunkcourt(out: Solids, { width, depth, height, patio: [pw, pd], deep, stair: wide, columns = 6 }: Of<'sunkcourt'>, look: Look): void {
  const skin = skinOf(look);
  const grown = look === 'grass';
  const lean = grown ? height * 0.9 : leanOf(height);
  const [w, d] = [width - lean * 2, depth - lean * 2];
  const [side, floor] = grown ? [SCRUB, SCRUB] : [skin.slope, skin.floor];
  // The patio lies behind the hall of columns at the head of the stair.
  const middle = depth / 2 - lean - 24 - pd / 2;
  frustum(out, 0, 0, [width, depth], -3, [w, d], grown ? height : height * 0.6, side, null);
  if (!grown) {
    rectangle(0, 0, w, d).forEach((from, i, all) => out.wall(from, all[(i + 1) % 4]!, height * 0.6, height, skin.panel));
    rectangle(0, 0, w + 0.6, d + 0.6).forEach((from, i, all) => out.wall(from, all[(i + 1) % 4]!, height * 0.78, height, skin.frame));
  }
  const [north, south] = [middle - pd / 2, middle + pd / 2];
  for (const [x, y, across, along] of [
    [0, (south + d / 2) / 2, w, d / 2 - south], [0, (north - d / 2) / 2, w, north + d / 2],
    [-(w / 2 + pw / 2) / 2, middle, (w - pw) / 2, pd], [(w / 2 + pw / 2) / 2, middle, (w - pw) / 2, pd],
  ] as const) out.lid(rectangle(x, y, across, along), height, floor);
  const low = height - (grown ? deep * 0.6 : deep);
  out.lid(rectangle(0, middle, pw, pd), low, floor);
  rectangle(0, middle, pw, pd).forEach((from, i, all) => out.wall(all[(i + 1) % 4]!, from, low, height, grown ? SCRUB : skin.panel));
  if (grown) return;
  // Steps go down into it on its four sides, and an altar stands in its middle.
  const run = deep * 1.1;
  const steps = (across: Flat, away: Flat, half: number, long: number) => {
    const at = (s: number, out_: number, z: number): Point => [across[0] * s + away[0] * out_, middle + across[1] * s + away[1] * out_, z];
    out.quad(at(-long, half - run, low), at(long, half - run, low), at(long, half, height), at(-long, half, height), skin.steps, [[0, 0], [2 * long, 0], [2 * long, run * 1.4], [0, run * 1.4]]);
    out.triangle(at(-long, half, low), at(-long, half - run, low), at(-long, half, height), skin.slope).triangle(at(long, half - run, low), at(long, half, low), at(long, half, height), skin.slope);
  };
  steps([1, 0], [0, 1], pd / 2, pw * 0.3);
  steps([-1, 0], [0, -1], pd / 2, pw * 0.3);
  steps([0, -1], [1, 0], pw / 2, pd * 0.25);
  steps([0, 1], [-1, 0], pw / 2, pd * 0.25);
  out.box(0, middle, 7, 7, low, low + 1.4, skin.panel, skin.floor);
  // The great stair, with a pier on each side of its head.
  stair(out, wide, depth, lean, height, 1, skin);
  for (const s of [-1, 1]) {
    out.box(s * (wide / 2 + 9), depth / 2 - 5, 9, 12, height - 1, height + (lived(look) ? 4.5 : 3), skin.panel, skin.floor);
    if (lived(look)) panel(out, s * (wide / 2 + 9), depth / 2 - 5, [9, 12], height + 1.6, height + 4.5, skin);
  }
  // Two rows of thick round columns, which carried a roof while people lived here.
  const [y0, tall] = [depth / 2 - lean - 13, lived(look) ? 5 : 1.6];
  for (const row of [0, 1]) {
    for (let i = 0; i < columns; i++) {
      const [x, y] = [((i + 0.5) / columns - 0.5) * wide * 0.92, y0 - row * 6];
      out.round(x, y, height, height + tall, 1, 1, skin.panel, 12).disc(x, y, height + tall, 1, skin.floor, 12);
    }
  }
  if (lived(look)) {
    out.box(0, y0 - 3, wide, 12, height + tall, height + tall + 1.6, skin.panel, skin.floor);
    panel(out, 0, y0 - 3, [wide, 12], height + tall, height + tall + 1.6, skin);
  }
}

const CANTERA: Surface = { material: MATERIAL.blocks, colour: [186, 178, 152] };

/** Three naves without a roof between rows of round arches, behind a front with two round towers. It never had its vaults. */
export function arcaded(out: Solids, { width, depth, height, arches = 13 }: Of<'arcaded'>, look: Look): void {
  const thick = 1.8;
  out.lid(rectangle(0, 0, width, depth), 0.25, look === 'grass' ? S.grass : S.paving);
  // The outer walls, with open arches between their piers.
  for (const s of [-1, 1]) {
    for (const x of [s * (width / 2 - thick / 2), s * width * 0.18]) {
      const inner = Math.abs(x) < width * 0.3;
      const top = height * (inner ? 0.86 : 0.72);
      const bay = depth / arches;
      for (let i = 0; i <= arches; i++) out.box(x, -depth / 2 + i * bay, inner ? 1.2 : thick, inner ? 1.2 : bay * 0.42, -2, top * 0.62, CANTERA);
      out.box(x, 0, inner ? 1 : thick, depth, top * 0.62, top, patterned(CANTERA, MATERIAL.openArcade, bay, top * 0.38), CANTERA);
    }
  }
  out.box(0, -depth / 2 + thick / 2, width, thick, -2, height * 0.8, CANTERA);
  // The front rises to a gable over three doors.
  const y = depth / 2 - 1;
  out.box(0, y, width, 2, -2, height * 0.8, patterned(CANTERA, MATERIAL.blocks, 0, 0), CANTERA);
  for (const side of [-1, 1]) out.triangle([side * width * 0.32, y + side * 1, height * 0.8], [-side * width * 0.32, y + side * 1, height * 0.8], [0, y + side * 1, height * 1.05], CANTERA);
  out.box(0, y + 1.05, 3.4, 0.2, 0, height * 0.42, S.dark, null);
  for (const s of [-1, 1]) {
    out.box(s * width * 0.34, y + 1.05, 2.2, 0.2, 0, height * 0.28, S.dark, null);
    const [x, r] = [s * (width / 2 + 1), Math.max(2.4, width * 0.1)];
    out.round(x, y, -2, height * 0.98, r, r, CANTERA, 16).round(x, y, height * 0.98, height * 1.25, r, 0.2, CANTERA, 16);
  }
}

/** Rows of seats that fan down a hillside to a stage, half of them under a white sail since it was given one. */
export function velaria(out: Solids, { diameter, height, angle = 150, stage, sail }: Of<'velaria'>, _look: Look): void {
  const [r, inner] = [diameter / 2, diameter * 0.16];
  const range = [270 - angle / 2, 270 + angle / 2] as const;
  const rows: Surface = { material: MATERIAL.seats, colour: [206, 196, 176], a: 0, b: 0 };
  out.disc(0, 0, 0.4, inner, S.concrete, 28);
  const walk = inner + (r - inner) * 0.5;
  out.round(0, 0, height * 0.42, 0.6, walk - 1.5, inner, rows, 32, range).round(0, 0, height * 0.42, height * 0.42, walk + 1, walk - 1.5, S.concrete, 32, range);
  out.round(0, 0, height, height * 0.46, r, walk + 1, rows, 32, range).round(0, 0, -6, height, r, r, S.concrete, 32, range);
  const spot = (at: number, reach: number, z: number): Point => [reach * Math.cos((at * Math.PI) / 180), reach * Math.sin((at * Math.PI) / 180), z];
  for (const [at, turned] of [[range[0], false], [range[1], true]] as const) {
    const face: Point[] = [spot(at, inner, -4), spot(at, r, -4), spot(at, r, height), spot(at, inner, 0.6)];
    if (turned) face.reverse();
    out.quad(face[0]!, face[1]!, face[2]!, face[3]!, S.concrete);
  }
  const [wide, deep, high] = stage;
  out.box(0, inner * 0.7 + deep / 2, wide, deep, -3, 1.6, S.concrete, S.paving);
  for (const s of [-1, 1]) out.box(s * (wide / 2 + 3), inner * 0.7 + deep / 2, 6, deep * 0.8, -3, high * 0.6, S.plaster, S.concrete);
  if (!sail) return;
  // Cloth between masts, higher over every second one, seen from both sides.
  const [cloth, parts] = [plain(238, 238, 232), 10];
  for (let i = 0; i < parts; i++) {
    const [a, b] = [range[0] + (angle * i) / parts, range[0] + (angle * (i + 1)) / parts];
    const [za, zb] = [i % 2 ? sail : sail - 5, i % 2 ? sail - 5 : sail];
    const cloths: Point[] = [spot(a, inner * 0.9, za - 6), spot(a, r * 1.02, za), spot(b, r * 1.02, zb), spot(b, inner * 0.9, zb - 6)];
    out.quad(cloths[0]!, cloths[1]!, cloths[2]!, cloths[3]!, cloth).quad(cloths[3]!, cloths[2]!, cloths[1]!, cloths[0]!, cloth);
    const [mx, my] = spot(a, r * 1.02, 0);
    out.round(mx, my, 0, za, 0.35, 0.25, S.concrete, 6);
  }
}

/** An old Montezuma cypress: a trunk like many trunks grown together, and a crown wider than it is high. */
export function ahuehuete(out: Solids, { diameter, height, trunk }: Of<'ahuehuete'>, _look: Look): void {
  const bark = plain(120, 98, 76);
  const throws = dice(Math.round(diameter * 10 + height));
  const [r, crown] = [trunk / 2, height * 0.24];
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * Math.PI * 2;
    out.round(Math.cos(a) * r * 0.62, Math.sin(a) * r * 0.62, -0.5, crown + 4, r * 0.48, r * 0.3, bark, 7);
    out.round(Math.cos(a) * r * 1.3, Math.sin(a) * r * 1.3, crown * 0.7, crown + 7, r * 0.2, r * 0.12, bark, 5);
  }
  for (let i = 0; i < 16; i++) {
    const [a, away] = [i * 2.4, Math.sqrt((i + 0.5) / 16) * diameter * 0.36];
    const [size, tall] = [diameter * (0.15 + throws() * 0.04), (height - crown) * (0.95 - (away / diameter) * 0.9)];
    const green: Surface = { material: MATERIAL.foliage, colour: [82 + Math.round(throws() * 22), 112 + Math.round(throws() * 16), 62] };
    const [x, y, low] = [Math.cos(a) * away, Math.sin(a) * away, crown + throws() * 2];
    out.dome(x, y, low + tall * 0.35, size, tall * 0.65, green, { sides: 10, rings: 4 }).round(x, y, low, low + tall * 0.35, size * 0.55, size, green, 10);
  }
}
