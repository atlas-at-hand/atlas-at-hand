// Solids for Moscow: churches under onion domes and tents, the towers of the Kremlin, bell towers, the tall towers of the
// 1950s, Shukhov's tower of steel, the mausoleum and the television tower. landmarks.ts calls them. Sizes are those of the
// recipe in content/moscow/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Gilt = NonNullable<Of<'onion'>['gilt']>;
type Face = NonNullable<Of<'onion'>['wall']>;

/** The white-washed walls of the churches, the red brick of the Kremlin, and plaster in the colours of the 18th century. */
const WALLS: Record<Face, Surface> = {
  white: { ...S.marble, colour: [238, 234, 224] },
  red: { ...S.brick, colour: [164, 70, 52] },
  plaster: { ...S.plaster, colour: [226, 196, 128] },
  green: { ...S.plaster, colour: [150, 178, 150] },
  blue: { ...S.plaster, colour: [150, 180, 210] },
};
/** Domes of gold leaf, of iron painted green or blue (blue ones often with golden stars), of tin, and of dark shingles. */
const GILT: Record<Gilt, Surface> = {
  gold: { ...S.gold, colour: [214, 172, 72] },
  green: { ...S.lead, colour: [70, 118, 88] },
  blue: { ...S.lead, colour: [52, 88, 152] },
  silver: { ...S.lead, colour: [196, 200, 204] },
  black: { ...S.lead, colour: [70, 64, 60] },
};
const GREEN_ROOF: Surface = { ...S.lead, colour: [74, 112, 86] };
const RED_STAR: Surface = { ...S.lead, colour: [176, 32, 40] };
const CREAM: Surface = { ...S.travertine, colour: [224, 210, 180] };

/** The outline of a dome like a helmet: how high, and how wide against its drum. */
const HELMET: [number, number][] = [[0, 1.04], [0.16, 1.12], [0.34, 1.08], [0.52, 0.9], [0.7, 0.6], [0.86, 0.26], [1, 0.04]];

/** An onion dome on a drum with windows, and its cross: from `low` up, `r` the drum's radius. Returns the top. */
function onion(out: Solids, x: number, y: number, low: number, r: number, surface: Surface, drum = r * 2.2, wall: Surface = WALLS.white, helm = false): number {
  out.round(x, y, low - 1, low + drum, r, r, patterned(wall, MATERIAL.windows, Math.max(1.2, r * 0.7), drum * 0.9), 12);
  out.round(x, y, low + drum, low + drum + r * 0.25, r * 1.08, r * 1.08, wall, 12);
  // The bulb is wider than its drum and ends in a point. The older dome is a helmet, hardly wider than its drum.
  const profile: [number, number][] = helm ? HELMET : [[0, 0.95], [0.12, 1.18], [0.3, 1.3], [0.48, 1.2], [0.64, 0.9], [0.78, 0.52], [0.9, 0.22], [1, 0.05]];
  const base = low + drum + r * 0.25;
  const high = r * (helm ? 1.9 : 2.5);
  for (let i = 0; i + 1 < profile.length; i++) {
    const [[a, ra], [b, rb]] = [profile[i]!, profile[i + 1]!];
    out.round(x, y, base + a * high, base + b * high, r * ra, r * rb, surface, 16);
  }
  const top = base + high;
  const arm = Math.max(0.5, r * 0.45);
  out.box(x, y, 0.22 + r * 0.06, 0.22 + r * 0.06, top - 0.2, top + arm * 2.2, GILT.gold, GILT.gold);
  out.box(x, y, arm * 1.6, 0.2 + r * 0.05, top + arm * 1.3, top + arm * 1.55, GILT.gold, GILT.gold);
  return top + arm * 2.2;
}

/** A tent of eight sides from a ring of radius `r` at `low` up to `high`. */
function tent(out: Solids, x: number, y: number, low: number, high: number, r: number, surface: Surface): void {
  out.round(x, y, low, high, r, r * 0.05, surface, 8);
}

/** Half round gables along the top of each side, as the vaults inside end there. */
function gables(out: Solids, width: number, depth: number, z: number, count: number, surface: Surface): void {
  const sides: [readonly [number, number], readonly [number, number]][] = [[[-width / 2, -depth / 2], [width / 2, -depth / 2]], [[width / 2, -depth / 2], [width / 2, depth / 2]], [[width / 2, depth / 2], [-width / 2, depth / 2]], [[-width / 2, depth / 2], [-width / 2, -depth / 2]]];
  for (const [a, b] of sides) {
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const across = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    const outward = [across[1]!, -across[0]!];
    const n = Math.max(1, Math.round((count * length) / Math.max(width, depth)));
    const r = length / n / 2;
    for (let k = 0; k < n; k++) {
      const middle = [a[0] + across[0]! * r * (2 * k + 1) + outward[0]! * 0.05, a[1] + across[1]! * r * (2 * k + 1) + outward[1]! * 0.05];
      const steps = 8;
      for (let i = 0; i < steps; i++) {
        const [t0, t1] = [Math.PI * (i / steps), Math.PI * ((i + 1) / steps)];
        const p = (t: number) => [middle[0]! - across[0]! * r * Math.cos(t), middle[1]! - across[1]! * r * Math.cos(t), z + r * 0.8 * Math.sin(t)] as const;
        out.triangle([middle[0]!, middle[1]!, z], p(t0), p(t1), surface);
        out.triangle([middle[0]!, middle[1]!, z], p(t1), p(t0), surface);
      }
    }
  }
}

/** A Russian church: a block with apses at the back, gables on its sides, and onions on drums. */
export function onionChurch(out: Solids, { width, depth, height, top, domes = 1, dome, gilt = 'gold', crown = gilt, wall = 'white', apses = 3, belfry, refectory, stair, helm }: Of<'onion'>): void {
  const face = WALLS[wall];
  const skin = GILT[gilt];
  const roof = wall === 'red' || gilt === 'green' ? GREEN_ROOF : { ...S.lead, colour: [150, 156, 160] as const };
  const walls = patterned(face, MATERIAL.windows, Math.max(3, width / 5), height * 0.42);
  out.box(0, 0, width, depth, -3, height, walls, null);
  gables(out, width, depth, height, 3, face);
  out.hip(0, 0, width, depth, height, Math.min(width, depth) * 0.12, roof, 0.3);
  // The apses at the back, half rounds as high as the walls' lower part.
  const apse = Math.min(width / (apses * 2 + 0.4), depth * 0.3);
  for (let i = 0; i < apses; i++) {
    const x = (i - (apses - 1) / 2) * apse * 2;
    out.round(x, -depth / 2, -3, height * 0.78, apse, apse, walls, 12, [180, 360]);
    out.round(x, -depth / 2, height * 0.78, height * 0.86, apse * 1.04, apse * 0.3, roof, 12, [180, 360]);
  }
  if (refectory) {
    const [w, d, h] = refectory;
    out.box(0, depth / 2 + d / 2, w, d, -3, h, patterned(face, MATERIAL.windows, 3.4, h * 0.45), null).gable(0, depth / 2 + d / 2, w, d, h, w * 0.18, roof, face);
  }
  // The middle drum stands a little east of the middle, as over the crossing.
  const r = (dome ?? Math.min(width, depth) * 0.28) / 2;
  const middle: [number, number] = [0, -depth * 0.06];
  const lift = height + Math.min(width, depth) * 0.12;
  const drum = Math.max(r * 1.6, (top - lift - r * 3.6) * 0.75);
  onion(out, ...middle, lift, r, GILT[crown], drum, face, helm);
  // Three domes: the middle one and two over the corners by the front, as the oldest churches of Novgorod have them.
  if (domes === 3) for (const side of [-1, 1]) onion(out, side * width * 0.32, depth * 0.34, lift, r * 0.7, skin, drum * 0.7, face, helm);
  if (stair) {
    const [x, y] = stair.at;
    out.box(x, y, stair.side, stair.side, -3, height, walls, null).hip(x, y, stair.side, stair.side, height, stair.side * 0.12, roof, 0.3);
    onion(out, x, y, height, stair.dome / 2, skin, Math.max(stair.dome * 0.6, stair.top - height - stair.dome * 1.8), face, helm);
  }
  if (domes >= 5) {
    for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) onion(out, sx * width * 0.29, middle[1] + sy * depth * 0.27, lift, r * 0.66, skin, drum * 0.75, face, helm);
  }
  if (domes > 5) {
    // Small onions over the chapels at the corners, lower down.
    for (const [sx, sy] of [[-1, 0], [1, 0], [0, -1], [0, 1]] as const) onion(out, sx * width * 0.47, sy * depth * 0.47, height * 0.82, r * 0.4, skin, r * 0.6, face, helm);
  }
  if (belfry) bell(out, belfry.at[0], belfry.at[1], belfry.side, belfry.height, face, skin, belfry.tent ?? false);
}

/** A bell tower: a square foot, storeys of eight sides with openings for the bells, and a tent or an onion on top. */
function bell(out: Solids, x: number, y: number, side: number, height: number, face: Surface, skin: Surface, tented: boolean): void {
  const foot = height * (tented ? 0.32 : 0.42);
  out.box(x, y, side, side, -3, foot, patterned(face, MATERIAL.windows, side / 2.2, 5), face);
  const r = side * 0.48;
  const ring = height * (tented ? 0.2 : 0.26);
  out.round(x, y, foot, foot + ring, r, r, patterned(face, MATERIAL.arcade, r * 0.75, ring), 8);
  if (tented) {
    tent(out, x, y, foot + ring, height * 0.9, r * 1.04, GREEN_ROOF);
    onion(out, x, y, height * 0.88, r * 0.16, skin, r * 0.25, face);
    return;
  }
  out.round(x, y, foot + ring, foot + ring * 1.7, r * 0.75, r * 0.75, patterned(face, MATERIAL.arcade, r * 0.6, ring * 0.7), 8);
  onion(out, x, y, foot + ring * 1.7, r * 0.45, skin, Math.max(1, height - foot - ring * 1.7 - r * 0.45 * 4.4), face);
}

/** A church under a tall tent of eight sides, and chapels around it each under an onion. */
export function tented(out: Solids, { width, height, top, chapels = [], wall = 'white', gilt = 'gold', belfry }: Of<'tented'>): void {
  const face = WALLS[wall];
  const skin = GILT[gilt];
  const walls = patterned(face, MATERIAL.windows, Math.max(3, width / 5), height * 0.4);
  // A high cellar with galleries around it, and the square of the church on it.
  out.box(0, 0, width * 1.3, width * 1.3, -3, height * 0.25, patterned(face, MATERIAL.arcade, 3.6, height * 0.25), S.paving);
  out.box(0, 0, width, width, height * 0.25, height, walls, null);
  // Rows of small gables lead from the square to the eight sides.
  for (let i = 0; i < 3; i++) {
    const r = width * (0.62 - i * 0.07);
    out.round(0, 0, height + i * width * 0.06, height + (i + 1) * width * 0.06, r, r * 0.97, face, 8).disc(0, 0, height + (i + 1) * width * 0.06, r, GREEN_ROOF, 8);
  }
  const base = height + width * 0.18;
  const r = width * 0.42;
  const ring = Math.max(4, (top - base) * 0.16);
  out.round(0, 0, base, base + ring, r, r, patterned(face, MATERIAL.windows, r * 0.6, ring * 0.8), 8);
  tent(out, 0, 0, base + ring, top - width * 0.18, r * 1.02, wall === 'red' ? { ...S.brick, colour: [176, 92, 70] } : patterned(face, MATERIAL.blocks, 0, 0));
  onion(out, 0, 0, top - width * 0.22, Math.max(0.6, width * 0.05), skin, width * 0.04, face);
  for (const { at: [x, y], diameter, top: high, gilt: own } of chapels) {
    const d = diameter / 2;
    const low = height * 0.25;
    const wallTop = Math.max(low + 4, high - d * 3.6);
    out.round(x, y, low - 0.5, wallTop, d, d, patterned(face, MATERIAL.windows, Math.max(1.5, d * 0.6), (wallTop - low) * 0.5), 8);
    out.disc(x, y, wallTop, d * 1.02, GREEN_ROOF, 8);
    onion(out, x, y, wallTop, d * 0.55, own ? GILT[own] : skin, d * 0.6, face);
  }
  if (belfry) bell(out, belfry.at[0], belfry.at[1], belfry.side, belfry.height, face, skin, belfry.tent ?? true);
}

/** A tower of a wall: a foot with forked battlements, and over it storeys that narrow up to a tent with a star, an eagle or a vane. A gate of two towers has them `pair` metres apart, with an arch between. */
export function kremlinTower(out: Solids, shape: Of<'kremlin'>): void {
  if (!shape.pair) {
    oneTower(out, 0, shape);
    return;
  }
  const face = shape.wall === 'white' ? WALLS.white : WALLS.red;
  for (const side of [-1, 1]) oneTower(out, (side * shape.pair) / 2, shape);
  const gap = shape.pair - shape.side;
  out.box(0, 0, gap, shape.side * 0.8, shape.height * 0.45, shape.height * 0.8, patterned(face, MATERIAL.blocks, 0, 0), face);
  out.gable(0, 0, gap, shape.side * 0.8, shape.height * 0.8, shape.side * 0.25, GREEN_ROOF, face);
}

function oneTower(out: Solids, cx: number, { side, height, top, round, tiers = 0, star, wall = 'red' }: Of<'kremlin'>): void {
  const face = wall === 'white' ? WALLS.white : WALLS.red;
  const walls = patterned(face, MATERIAL.blocks, 0, 0);
  const sides = round ? 16 : 4;
  const r = round ? side / 2 : side / Math.SQRT2;
  const prism = (low: number, high: number, radius: number, surface: Surface) =>
    round ? out.round(cx, 0, low, high, radius, radius, surface, sides) : out.box(cx, 0, radius * Math.SQRT2, radius * Math.SQRT2, low, high, surface, null);
  prism(-3, height, r, walls);
  // The parapet on brackets, a little wider than the tower, with its forked merlons.
  prism(height, height + 1.6, r * 1.08, face);
  const ring = round ? circle(cx, 0, r * 1.02, 16) : rectangle(cx, 0, side * 1.06, side * 1.06);
  const edge = ring.flatMap((p, i) => {
    const q = ring[(i + 1) % ring.length]!;
    const n = Math.max(1, Math.round(Math.hypot(q[0] - p[0], q[1] - p[1]) / 2.4));
    return Array.from({ length: n }, (_, k) => [p[0] + ((q[0] - p[0]) * (k + 0.5)) / n, p[1] + ((q[1] - p[1]) * (k + 0.5)) / n] as const);
  });
  for (const [x, y] of edge) out.box(x, y, 0.9, 0.9, height + 1.6, height + 3.2, face);
  if (!top) {
    out.disc(cx, 0, height + 1.5, r, S.paving, sides === 4 ? 4 : 16);
    return;
  }
  let low = height + 1.6;
  let radius = r * 0.82;
  const rest = top - low;
  for (let i = 0; i < tiers; i++) {
    const high = low + rest * (0.18 - i * 0.03);
    out.round(cx, 0, low, high, radius, radius, patterned(face, MATERIAL.arcade, Math.max(1.5, radius * 0.7), high - low), i === 0 && !round ? 4 : 8, i === 0 && !round ? [45, 405] : [0, 360]);
    out.disc(cx, 0, high, radius * 1.05, GREEN_ROOF, 8);
    low = high;
    radius *= 0.72;
  }
  const point = top - (star ? Math.max(3, side * 0.3) : 1.5);
  tent(out, cx, 0, low, point, radius * 1.05, GREEN_ROOF);
  out.round(cx, 0, point - 0.5, top - (star ? side * 0.3 : 0), 0.25, 0.15, GILT.gold, 5);
  if (star) {
    const s = Math.max(1.6, side * 0.15);
    out.round(cx, 0, top - s * 2, top - s, 0.1, s, RED_STAR, 5).round(cx, 0, top - s, top, s, 0.1, RED_STAR, 5);
  }
}

/** A bell tower of storeys of eight sides, each narrower than the one below it, under a gilded helmet. */
export function belfry(out: Solids, { side, height, tiers, gilt = 'gold' }: Of<'belfry'>): void {
  const face = WALLS.white;
  const helmet = height * 0.16;
  const body = height - helmet;
  let low = -3;
  let r = side / 2;
  for (let i = 0; i < tiers; i++) {
    const high = (body * (i + 1)) / (tiers + 0.6);
    out.round(0, 0, low, high - 2.5, r, r, patterned(face, MATERIAL.windows, r * 0.7, (high - low) * 0.4), 8);
    out.round(0, 0, high - 2.5, high, r, r, patterned(face, MATERIAL.arcade, r * 0.6, 2.5), 8).disc(0, 0, high, r * 1.04, face, 8);
    low = high;
    r *= 0.84;
  }
  out.round(0, 0, low, body, r * 0.8, r * 0.8, patterned(face, MATERIAL.windows, r * 0.6, (body - low) * 0.5), 16);
  // A helmet, rounder than an onion and as wide as its drum.
  const skin = GILT[gilt];
  const profile: [number, number][] = [[0, 1.0], [0.2, 1.08], [0.45, 0.95], [0.7, 0.6], [0.88, 0.25], [1, 0.05]];
  for (let i = 0; i + 1 < profile.length; i++) {
    const [[a, ra], [b, rb]] = [profile[i]!, profile[i + 1]!];
    out.round(0, 0, body + a * helmet * 0.82, body + b * helmet * 0.82, r * 0.8 * ra, r * 0.8 * rb, skin, 16);
  }
  out.box(0, 0, 0.4, 0.4, body + helmet * 0.8, height, skin).box(0, 0, helmet * 0.12, 0.3, height - helmet * 0.12, height - helmet * 0.09, skin);
}

/** A tall tower of the 1950s: a foot with wings, setbacks with small towers on their corners, and a spire with a star. */
export function vysotka(out: Solids, { width, depth, height, top, wings, colour = 'cream' }: Of<'vysotka'>): void {
  const stone = colour === 'brick' ? { ...S.brick, colour: [176, 120, 92] as const } : CREAM;
  const wall = patterned(stone, MATERIAL.windows, 3.2, 3.4);
  const roof = { ...S.lead, colour: [120, 124, 124] as const };
  if (wings) {
    const [w, d, h] = wings;
    for (const side of [-1, 1]) {
      out.box(side * (width / 2 + w / 2), -depth * 0.1, w, d, -3, h, wall, roof);
      out.box(side * (width / 2 + w - 4), -depth * 0.1, 8, 8, h, h + 6, wall, roof);
    }
  }
  // The setbacks go up to the foot of the spire, which takes a third of the rest.
  const spire = (top - height) * 0.34;
  const steps: [number, number][] = [[1, height * 0.5], [0.76, height * 0.78], [0.56, height], [0.38, height + (top - height - spire) * 0.5], [0.26, top - spire]];
  let low = -3;
  for (const [share, high] of steps) {
    out.box(0, 0, width * share, depth * share, low, high, wall, roof);
    if (share < 1 && share > 0.3) for (const [x, y] of rectangle(0, 0, width * share * 0.92, depth * share * 0.92)) out.box(x, y, 2.4, 2.4, high, high + 4, stone).round(x, y, high + 4, high + 8, 1.2, 0.1, GILT.gold, 6);
    low = high;
  }
  const r = width * 0.13;
  out.round(0, 0, low, low + spire * 0.12, r, r * 0.9, stone, 8);
  out.round(0, 0, low + spire * 0.12, top - spire * 0.08, r * 0.9, 0.3, GILT.gold, 8);
  const s = Math.max(2, spire * 0.04);
  out.round(0, 0, top - s * 2, top - s, 0.1, s, RED_STAR, 5).round(0, 0, top - s, top, s, 0.1, RED_STAR, 5);
}

/** Vladimir Shukhov's tower of steel: rings of straight bars, one above the other, each narrower. */
export function hyperboloid(out: Solids, { diameter, height, sections }: Of<'hyperboloid'>): void {
  const steel = patterned({ ...S.iron, colour: [96, 102, 104] }, MATERIAL.lattice, 1.2, 1.2);
  for (let i = 0; i < sections; i++) {
    const [low, high] = [(height * i) / sections, (height * (i + 1)) / sections];
    const [r0, r1] = [(diameter / 2) * (1 - i * 0.14), (diameter / 2) * (1 - (i + 1) * 0.14 + 0.02)];
    const waist = Math.min(r0, r1) * 0.78;
    out.round(0, 0, low, (low + high) / 2, r0, waist, steel, 24).round(0, 0, (low + high) / 2, high, waist, r1, steel, 24);
    out.round(0, 0, high - 0.4, high, r1 + 0.3, r1 + 0.3, steel, 24);
  }
}

/** A tomb of steps of stone, or of wood before it. */
export function stepped(out: Solids, { width, depth, height, steps, stone = 'granite' }: Of<'stepped'>): void {
  // Red granite as Lenin's, grey as Hồ Chí Minh's in Hanoi.
  const granite = stone === 'grey' ? ([128, 126, 122] as const) : ([118, 62, 56] as const);
  const surface = stone === 'wood' ? { ...S.wood, colour: [122, 82, 60] as const } : patterned({ ...S.granite, colour: granite }, MATERIAL.blocks, 0, 0);
  const dark = { ...S.dark, colour: [52, 40, 40] as const };
  // A low wide foot, the hall, and a temple of columns on top.
  out.box(0, 0, width, depth, -2, height * 0.45, surface, surface);
  for (let i = 1; i < steps; i++) {
    const share = 1 - (i * 0.55) / steps;
    out.box(0, 0, width * share, depth * share * 0.8, height * (0.45 + (0.4 * (i - 1)) / (steps - 1)), height * (0.45 + (0.4 * i) / (steps - 1)), surface, surface);
  }
  out.box(0, 0, width * 0.36, depth * 0.3, height * 0.85, height * 0.92, patterned(surface, MATERIAL.colonnade, 1.4, height * 0.07), dark);
  out.box(0, 0, width * 0.4, depth * 0.34, height * 0.92, height, surface);
  out.box(0, depth / 2, width * 0.14, 0.6, height * 0.12, height * 0.4, dark);
}

/** A tower of concrete for television: a cone on legs, a long shaft with a ring of rooms, and a mast of steel. */
export function telecom(out: Solids, { diameter, height, pod }: Of<'telecom'>): void {
  const r = diameter / 2;
  const concrete = patterned({ ...S.concrete, colour: [214, 212, 206] }, MATERIAL.blocks, 0, 0);
  const mast = height * 0.3;
  const shaft = height - mast;
  out.round(0, 0, -3, shaft * 0.12, r, r * 0.32, concrete, 20);
  // The ten legs that the cone stands on.
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * 2 * Math.PI;
    out.box(Math.cos(a) * r * 0.95, Math.sin(a) * r * 0.95, 3, 3, -3, 6, concrete);
  }
  out.round(0, 0, shaft * 0.12, shaft, r * 0.32, r * 0.12, concrete, 16);
  const glass = patterned({ ...S.glass, colour: [92, 110, 120] }, MATERIAL.glass, 2.5, 3.6);
  for (let i = 0; i < 3; i++) {
    const z = pod + i * 6;
    out.round(0, 0, z, z + 4.5, r * 0.28, r * 0.28, glass, 20).disc(0, 0, z + 4.5, r * 0.28, S.concrete, 20).disc(0, 0, z, r * 0.28, S.concrete, 20);
  }
  const steel = { ...S.lead, colour: [196, 92, 76] as const };
  out.round(0, 0, shaft, height, r * 0.08, 0.3, steel, 8);
  for (let i = 1; i <= 3; i++) out.round(0, 0, shaft + (mast * i) / 4, shaft + (mast * i) / 4 + 1.5, r * 0.08 * (1 - i / 4) + 0.3, r * 0.08 * (1 - i / 4) + 0.3, { ...S.marble, colour: [236, 236, 232] }, 8);
}
