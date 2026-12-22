// Solids for Bruges: the belfry over its halls, the gates, the town halls, the churches of brick and the crane.
// landmarks.ts calls them. Sizes are those of the recipes in content/bruges/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The yellow-brown brick of Bruges, the pale sandstone of its fronts, and the blue-grey stone of Tournai. */
const BRICK: Surface = { ...S.brick, colour: [176, 138, 98] };
const SAND: Surface = { ...S.travertine, colour: [206, 194, 166] };
const TOURNAI: Surface = { ...S.travertine, colour: [150, 152, 150] };
const TILES: Surface = { ...S.tiles, colour: [170, 92, 66] };
const OAK: Surface = { ...S.wood, colour: [122, 94, 68] };
const SLATE = S.slate;

type Flat = readonly [number, number];
/** The corners of an octagon with flat sides, `across` from side to side. */
const eight = (x: number, y: number, across: number): Flat[] =>
  Array.from({ length: 8 }, (_, i) => [x + (across / 2 / Math.cos(Math.PI / 8)) * Math.cos(((i + 0.5) * Math.PI) / 4), y + (across / 2 / Math.cos(Math.PI / 8)) * Math.sin(((i + 0.5) * Math.PI) / 4)]);

/** Slopes from a ring up to a point. */
function point(out: Solids, ring: readonly Flat[], low: number, x: number, y: number, top: number, skin: Surface): void {
  ring.forEach((from, i) => out.triangle([...from, low], [...ring[(i + 1) % ring.length]!, low], [x, y, top], skin));
}

/** A gable that rises in steps, across x where it is not `along`, `thick` through. */
export function steps(out: Solids, x: number, y: number, width: number, low: number, rise: number, skin: Surface, along = false, thick = 0.9): void {
  const count = Math.max(4, Math.min(9, Math.round(rise / 1.5)));
  for (let i = 0; i < count; i++) {
    const wide = width * (1 - i / count);
    const z = low + (rise * 1.08 * i) / count;
    out.box(x, y, along ? thick : wide, along ? wide : thick, z, z + (rise * 1.08) / count, skin);
  }
}

/** Small round turrets on corbels at the corners of a tower, with a point each. */
function turrets(out: Solids, x: number, y: number, side: number, low: number, high: number, r: number, skin: Surface, cap: Surface): void {
  for (const [px, py] of rectangle(x, y, side, side)) out.round(px, py, low, low + r, r * 0.4, r, skin, 8).round(px, py, low + r, high, r, r, skin, 8).round(px, py, high, high + r * 3.2, r * 1.1, 0.05, cap, 8);
}

/** Teeth along the four sides of a tower's top. */
function teeth(out: Solids, x: number, y: number, side: number, z: number, skin: Surface): void {
  const count = Math.max(3, Math.round(side / 2.6));
  const gap = side / count;
  for (let i = 0; i < count; i++) {
    const at = -side / 2 + gap * (i + 0.5);
    for (const s of [-1, 1]) {
      out.box(x + at, y + (s * (side - 0.6)) / 2, gap * 0.55, 0.6, z, z + 1.5, skin);
      out.box(x + (s * (side - 0.6)) / 2, y + at, 0.6, gap * 0.55, z, z + 1.5, skin);
    }
  }
}

/**
 * The halls around their court, `width` by `depth` under steep roofs from `height`, and the belfry in the middle of their
 * front, `side` wide up to `top`. `built` says how far the tower had come: of `wood` over a stone foot, two square storeys
 * under a `spire`, the octagon of 1487 with its own spire (`steeple`), bare (`octagon`), or with its stone `crown` of 1822.
 */
export function halletoren(out: Solids, { width, depth, height, side, top, built = 'crown' }: Of<'halletoren'>): void {
  const wing = Math.min(width, depth) * 0.26;
  const eaves = height * 0.58;
  const wall = patterned(BRICK, MATERIAL.windows, 5, eaves * 0.5);
  for (const y of [-1, 1]) {
    const at = (y * (depth - wing)) / 2;
    out.box(0, at, width, wing, -3, eaves, wall, null).gableAcross(0, at, width, wing, eaves, height - eaves, SLATE, BRICK, 0.2);
    for (const x of [-1, 1]) steps(out, (x * (width - 0.9)) / 2, at, wing, eaves, height - eaves, BRICK, true);
  }
  for (const x of [-1, 1]) out.box((x * (width - wing)) / 2, 0, wing, depth - wing, -3, eaves, wall, null).gable((x * (width - wing)) / 2, 0, wing, depth - wing, eaves, height - eaves, SLATE, BRICK, 0.2);
  const y = depth / 2 - side / 2 + 0.6;
  if (built === 'wood') {
    out.box(0, y, side, side, -3, top * 0.5, patterned(BRICK, MATERIAL.windows, side / 2, 8), null);
    out.box(0, y, side * 0.92, side * 0.92, top * 0.5, top * 0.72, patterned(OAK, MATERIAL.windows, 3, 5), null);
    point(out, rectangle(0, y, side, side), top * 0.72, 0, y, top, SLATE);
    return;
  }
  // The first storey with its tall niche, the second with a pair of windows on each side.
  const [first, second] = [34, 53];
  out.box(0, y, side, side, -3, first, patterned(BRICK, MATERIAL.recessed, side / 2, first * 0.5), SAND);
  turrets(out, 0, y, side * 0.98, first - 5, first + 2.5, 1.3, SAND, SAND);
  teeth(out, 0, y, side * 1.04, first, SAND);
  const upper = side * 0.84;
  out.box(0, y, upper, upper, first, second, patterned(BRICK, MATERIAL.recessed, upper / 2, second - first), SAND);
  turrets(out, 0, y, upper * 0.98, second - 5, second + 3, 1.2, SAND, SAND);
  teeth(out, 0, y, upper * 1.04, second, SAND);
  if (built === 'spire') return point(out, rectangle(0, y, upper * 0.86, upper * 0.86), second, 0, y, top, SLATE);
  const body = built === 'steeple' ? 79 : built === 'crown' ? top - 3.2 : top;
  const across = side * 0.66;
  out.prism(eight(0, y, across), second, body, patterned(SAND, MATERIAL.recessed, across * 0.41, body - second), SAND);
  // Buttresses fly to the corners of the octagon.
  for (const [px, py] of rectangle(0, y, across * 1.12, across * 1.12)) out.box(px, py, 1.1, 1.1, second, second + (body - second) * 0.6, SAND).round(px, py, second + (body - second) * 0.6, second + (body - second) * 0.82, 0.8, 0.05, SAND, 4);
  if (built === 'steeple') return point(out, eight(0, y, across), body, 0, y, top, SLATE);
  if (built === 'crown') {
    out.prism(eight(0, y, across * 1.06), body, body + 1, SAND);
    for (const [px, py] of eight(0, y, across)) out.box(px, py, 0.9, 0.9, body + 1, top, SAND);
  }
}

/**
 * A gate of the town: a passage between two towers, `width` over both and `tower` across each, with their eaves at `height` and
 * pointed roofs over them. `square` towers stand on the Smedenpoort of today. A `fore` gate stood on the bridge so many
 * metres ahead, `wide` and `high`.
 */
export function stadspoort(out: Solids, { width, depth, height, tower, square, white, fore, flat }: Of<'stadspoort'>): void {
  const skin = white ? SAND : BRICK;
  const wall = patterned(skin, MATERIAL.windows, 4, height * 0.33);
  const between = width - tower;
  out.box(0, 0, between, depth, -3, height * 0.8, wall, null).gableAcross(0, 0, between, depth, height * 0.8, depth * 0.5, TILES, skin, 0.2);
  for (const s of [-1, 1]) {
    out.box(0, (s * depth) / 2 + s * 0.1, Math.min(4.4, between * 0.4), 0.3, -0.5, height * 0.32, S.dark);
    const x = (s * between) / 2;
    const y = depth / 2 - tower * 0.35;
    if (square) {
      out.box(x, y, tower, tower, -3, height, wall, null).hip(x, y, tower, tower, height, tower * 0.75, SLATE, 0.3);
      continue;
    }
    out.round(x, y, -3, height, tower / 2, tower / 2, wall, 14).round(x, y, height - 1, height, tower / 2 + 0.35, tower / 2 + 0.35, SAND, 14);
    if (flat) {
      out.disc(x, y, height, tower / 2 + 0.35, S.paving, 14);
      continue;
    }
    out.round(x, y, height, height + tower * 1.05, tower / 2 + 0.35, 0.1, SLATE, 14);
  }
  if (!fore) return;
  const [ahead, wide, high] = fore;
  const y = depth / 2 + ahead;
  for (const s of [-1, 1]) {
    out.box((s * (wide - 1.4)) / 2, depth / 2 + ahead / 2, 1.4, ahead, -4, high * 0.45, skin);
    out.round((s * wide) / 2, y, -4, high, 2.4, 2.4, skin, 10).round((s * wide) / 2, y, high, high + 4, 2.7, 0.1, SLATE, 10);
  }
  out.box(0, y, wide, 3.4, -4, high * 0.8, skin).box(0, y + 1.8, 3.4, 0.3, 0, high * 0.42, S.dark);
}

/**
 * A town hall in the Gothic of Brabant: tall windows between niches, `turrets` on the corners and in the middle of its front, a
 * steep roof with dormers from `eaves` to `height`, and a bell turret up to `bell` where it has one.
 */
export function raadhuis(out: Solids, { width, depth, height, eaves, turrets: count = 3, bell }: Of<'raadhuis'>): void {
  out.box(0, 0, width, depth, -3, eaves, patterned(SAND, MATERIAL.recessed, width / 6, eaves), null);
  out.box(0, 0, width + 0.6, depth + 0.6, eaves - 0.6, eaves, SAND);
  out.gableAcross(0, 0, width, depth, eaves, height - eaves, SLATE, SAND, 0.1);
  // The parapet, the dormers behind it, and the turrets that stand out of the front.
  for (const s of [-1, 1]) out.box(0, (s * depth) / 2, width, 0.4, eaves, eaves + 1.3, patterned(SAND, MATERIAL.arcade, 0.9, 1.3), SAND);
  const slope = depth / 2 / (height - eaves);
  for (let row = 0; row < 2; row++) {
    const z = eaves + (height - eaves) * (0.2 + row * 0.32);
    for (let i = 0; i < 6 - row; i++) {
      const x = (width / (6 - row)) * (i + 0.5) - width / 2;
      const y = depth / 2 - (z - eaves) * slope - 0.5;
      out.box(x, y, 1.5, 1.4, z, z + 1.8, SAND, null).gable(x, y, 1.5, 1.4, z + 1.8, 1.4, SLATE, SAND, 0.1);
    }
  }
  for (let i = 0; i < count; i++) {
    const x = count === 1 ? 0 : (i / (count - 1) - 0.5) * width;
    const y = depth / 2 + 0.3;
    const r = Math.min(1.5, width * 0.06);
    out.round(x, y, eaves * 0.42, eaves * 0.5, 0.2, r, SAND, 8).round(x, y, eaves * 0.5, height * 0.82, r, r, patterned(SAND, MATERIAL.windows, r * 1.6, 5), 8).round(x, y, height * 0.82, height * 1.16, r * 1.15, 0.05, SLATE, 8);
  }
  if (count > 1) for (const s of [-1, 1]) out.round((s * width) / 2, -depth / 2, eaves * 0.5, height * 0.82, 1.2, 1.2, SAND, 8).round((s * width) / 2, -depth / 2, height * 0.82, height * 1.1, 1.4, 0.05, SLATE, 8);
  if (!bell) return;
  out.prism(eight(0, 0, 2.8), height - 1.5, height + (bell - height) * 0.45, patterned(OAK, MATERIAL.arcade, 1.2, 3), null);
  point(out, eight(0, 0, 3.4), height + (bell - height) * 0.45, 0, 0, bell, SLATE);
}

/**
 * A church of the coast of Flanders, its front to the west: `naves` side by side under a gable each, as in a hall church,
 * or a high nave between low aisles where it is `high`. `transept` is how wide its arms reach, `choir` the share of its depth
 * behind them, which ends in an apse of five sides, with a ring of chapels where it has an `ambulatory`. The tower stands at metres
 * right and ahead of its middle, `side` wide, up to its eaves at `height` and to `top`, under a spire of slate or brick, a pyramid, a
 * saddle roof between stepped gables, an octagon with corner turrets (the `crown` of Saint Salvator's), or flat.
 */
export function kerk(out: Solids, { width, depth, height, naves = 3, high, transept, choir = 0.32, ambulatory, tower, stone = 'brick', roof = 'slate' }: Of<'kerk'>): void {
  const skin = { brick: BRICK, sand: SAND, tournai: TOURNAI }[stone];
  const cover = roof === 'tiles' ? TILES : SLATE;
  const body = high ? width * 0.42 : width / naves;
  const eaves = height * (high ? 0.68 : 0.56);
  const back = -depth / 2 + depth * choir;
  const long = depth / 2 - back;
  const y = back + long / 2;
  const wall = patterned(skin, MATERIAL.recessed, 6, eaves);
  const nave = (x: number, wide: number, from: number, to: number, low: number, top: number) => {
    out.box(x, (from + to) / 2, wide, to - from, -3, low, wall, null).gable(x, (from + to) / 2, wide, to - from, low, top - low, cover, skin, 0.15);
  };
  if (high) {
    out.box(0, y, width, long, -3, height * 0.32, patterned(skin, MATERIAL.windows, 6, height * 0.3), null);
    for (const s of [-1, 1]) {
      const [near, far] = [(s * body) / 2, (s * width) / 2];
      const [a, b] = s === 1 ? [back, depth / 2] : [depth / 2, back];
      out.quad([far, a, height * 0.32], [far, b, height * 0.32], [near, b, height * 0.45], [near, a, height * 0.45], cover);
      for (const end of [back, depth / 2]) {
        const [p, q] = (end > back) === (s > 0) ? [far, near] : [near, far];
        out.triangle([p, end, height * 0.32], [q, end, height * 0.32], [near, end, height * 0.45], skin);
      }
      for (let i = 1; i * 6.5 < long; i++) out.box((s * width) / 2 + s * 0.6, back + i * 6.5, 1.3, 0.9, -3, height * 0.3, skin);
    }
    nave(0, body, back, depth / 2, eaves, height);
  } else for (let i = 0; i < naves; i++) nave((i - (naves - 1) / 2) * body, body, back, depth / 2, eaves, height * (naves === 3 && i !== 1 ? 0.92 : 1));
  if (transept) {
    const wide = body * (high ? 1 : 0.95);
    out.box(0, back + wide / 2, transept, wide, -3, eaves, wall, null).gableAcross(0, back + wide / 2, transept, wide, eaves, height - eaves, cover, skin, 0.15);
    for (const s of [-1, 1]) for (const k of [-1, 1]) out.round((s * transept) / 2, back + wide / 2 + (k * wide) / 2, -3, eaves * 1.12, 1.2, 1.2, skin, 8).round((s * transept) / 2, back + wide / 2 + (k * wide) / 2, eaves * 1.12, eaves * 1.35, 1.3, 0.05, SLATE, 8);
  }
  // The choir, with half an octagon at its end.
  if (choir > 0.04) {
    const r = body / 2;
    const end = -depth / 2 + r + (ambulatory ? r * 0.9 : 0);
    nave(0, body, end, back, eaves, height);
    const ring: Flat[] = [[r, end], [-r, end], ...[202.5, 247.5, 292.5, 337.5].map((t) => [(r / Math.cos(Math.PI / 8)) * Math.cos((t * Math.PI) / 180), end + (r / Math.cos(Math.PI / 8)) * Math.sin((t * Math.PI) / 180)] as const)];
    out.prism(ring, -3, eaves, wall, null);
    point(out, ring, eaves, 0, end, height, cover);
    if (ambulatory) {
      const wide = r * 1.95;
      out.round(0, end, -3, height * 0.32, wide, wide, patterned(skin, MATERIAL.windows, 6, height * 0.3), 12, [180, 360]).round(0, end, height * 0.32, height * 0.45, wide, r, cover, 12, [180, 360]);
      out.box(0, (end + back) / 2, wide * 2, back - end, -3, height * 0.32, patterned(skin, MATERIAL.windows, 6, height * 0.3), cover);
      for (const t of [200, 235, 270, 305, 340]) {
        const [px, py] = [wide * 1.05 * Math.cos((t * Math.PI) / 180), end + wide * 1.05 * Math.sin((t * Math.PI) / 180)];
        out.round(px, py, -3, height * 0.24, r * 0.6, r * 0.6, skin, 8).round(px, py, height * 0.24, height * 0.38, r * 0.66, 0.1, cover, 8);
      }
    } else if (!high && naves > 1) {
      // The side naves end in an apse of their own, shorter than the choir.
      for (let i = 0; i < naves; i++) {
        const x = (i - (naves - 1) / 2) * body;
        if (Math.abs(x) < 0.1) continue;
        const from = back - (back - end) * 0.55;
        nave(x, body, from, back, eaves, height * 0.92);
        const half: Flat[] = [[x + r, from], [x - r, from], [x - r * 0.45, from - r * 0.8], [x + r * 0.45, from - r * 0.8]];
        out.prism(half, -3, eaves, wall, null);
        point(out, half, eaves, x, from, height * 0.92, cover);
      }
    }
  }
  if (tower) toren(out, tower, skin);
}

function toren(out: Solids, { at: [x, y], side, height, top, tip = 'spire' }: NonNullable<Of<'kerk'>['tower']>, skin: Surface): void {
  const storeys = Math.max(2, Math.round(height / 14));
  for (let i = 0; i < storeys; i++) {
    const [low, high] = [(height * i) / storeys, (height * (i + 1)) / storeys];
    out.box(x, y, side, side, i ? low : -3, high, i ? patterned(skin, MATERIAL.recessed, side / 2, height / storeys) : skin, skin);
    // The buttresses step back as the tower rises.
    const out1 = side * (0.13 - (0.1 * i) / storeys);
    if (out1 > 0.4 && i < storeys - 1) for (const [px, py] of rectangle(x, y, side + out1, side + out1)) out.box(px, py, out1 * 1.6, out1 * 1.6, i ? low : -3, high, skin);
  }
  if (tip === 'flat') return teeth(out, x, y, side, height, skin);
  if (tip === 'pyramid') return point(out, rectangle(x, y, side * 1.04, side * 1.04), height, x, y, top, SLATE);
  if (tip === 'saddle') {
    out.gable(x, y, side, side, height, top - height, SLATE, skin, 0);
    for (const s of [-1, 1]) steps(out, x, y + (s * (side - 0.9)) / 2, side, height, top - height, skin);
    return;
  }
  if (tip === 'crown') {
    // Saint Salvator's since 1871: a storey with corner turrets under an open crown and a small spire.
    const mid = height + (top - height) * 0.42;
    out.box(x, y, side * 0.82, side * 0.82, height, mid, patterned(skin, MATERIAL.arcade, side * 0.27, mid - height), null);
    for (const [px, py] of rectangle(x, y, side * 0.94, side * 0.94)) out.round(px, py, height, mid, side * 0.09, side * 0.09, skin, 8).round(px, py, mid, mid + side * 0.42, side * 0.1, 0.05, SAND, 8);
    return point(out, rectangle(x, y, side * 0.86, side * 0.86), mid, x, y, top, SLATE);
  }
  // A spire of eight sides between four small ones.
  const spire = tip === 'brick' ? skin : SLATE;
  for (const [px, py] of rectangle(x, y, side * 0.86, side * 0.86)) out.round(px, py, height, height + side * 0.32, side * 0.075, side * 0.075, skin, 8).round(px, py, height + side * 0.32, height + side * 0.8, side * 0.085, 0.05, spire, 8);
  teeth(out, x, y, side, height, skin);
  point(out, eight(x, y, side * 0.86), height, x, y, top, spire);
}

/** The town's crane: a house of oak on a post that turns, with a tread wheel on each side and a long beak over the water. */
export function kraan(out: Solids, { height }: Of<'kraan'>): void {
  const [side, foot] = [height * 0.42, height * 0.24];
  out.box(0, 0, side * 0.5, side * 0.5, -2, foot, OAK);
  out.box(0, 0, side, side * 1.25, foot, foot + height * 0.36, OAK, null).gable(0, 0, side, side * 1.25, foot + height * 0.36, height * 0.2, SLATE, OAK, 0.3);
  for (const s of [-1, 1]) {
    // The wheel stands upright beside the house, as a flat box of eight sides.
    const [r, z, x] = [height * 0.2, foot + height * 0.18, s * (side / 2 + 0.7)];
    const rim = Array.from({ length: 10 }, (_, i) => [r * Math.cos((i * Math.PI) / 5), z + r * Math.sin((i * Math.PI) / 5)] as const);
    rim.forEach(([a, b], i) => {
      const [c, d] = rim[(i + 1) % 10]!;
      for (const k of [-0.5, 0.5]) {
        const [p, q] = k > 0 ? [[a, b], [c, d]] as const : [[c, d], [a, b]] as const;
        out.triangle([x + k, p[0], p[1]], [x + k, q[0], q[1]], [x + k, 0, z], OAK);
      }
      out.quad([x - 0.5, a, b], [x + 0.5, a, b], [x + 0.5, c, d], [x - 0.5, c, d], S.dark);
    });
  }
  // The beak, and the rope with its hook.
  const [from, to] = [[side * 0.3, foot + height * 0.36], [side * 0.62 + height * 0.5, height]] as const;
  for (const s of [-1, 1]) {
    const x = s * 0.5;
    const [a, b] = s > 0 ? [from, to] : [to, from];
    out.quad([x, a[0], a[1] - 0.7], [x, b[0], b[1] - 0.7], [x, b[0], b[1]], [x, a[0], a[1]], OAK);
  }
  out.quad([-0.5, from[0], from[1]], [0.5, from[0], from[1]], [0.5, to[0], to[1]], [-0.5, to[0], to[1]], SLATE);
  out.box(0, to[0] - 0.2, 0.12, 0.12, height * 0.3, to[1] - 0.6, S.dark);
}

/** A post mill: a house of boards that turns on a post over a foot of brick piers, with four sails and a tail beam. */
export function staakmolen(out: Solids, { width, depth, height, sails = height * 1.35 }: Of<'staakmolen'>): void {
  const foot = height * 0.34;
  const boards: Surface = { ...S.wood, colour: [150, 128, 102] };
  for (const [x, y] of rectangle(0, 0, width * 1.1, width * 1.1)) {
    out.box(x, y, 0.9, 0.9, -1, foot * 0.35, BRICK);
    // The four beams that hold the post.
    const [dx, dy] = [Math.sign(x) * 0.3, Math.sign(y) * -0.3];
    out.quad([x - dy, y + dx, foot * 0.35], [x + dy, y - dx, foot * 0.35], [dy, -dx, foot], [-dy, dx, foot], OAK).quad([x + dy, y - dx, foot * 0.35], [x - dy, y + dx, foot * 0.35], [-dy, dx, foot], [dy, -dx, foot], OAK);
  }
  out.box(0, 0, 0.9, 0.9, -1, foot, OAK);
  const eaves = height * 0.82;
  out.box(0, 0, width, depth, foot, eaves, boards, null).gable(0, 0, width, depth, eaves, height - eaves, SLATE, boards, 0.25);
  // The tail beam, by which the miller turns the house into the wind.
  out.quad([-0.2, -depth / 2, foot + 0.6], [0.2, -depth / 2, foot + 0.6], [0.2, -depth / 2 - height * 0.5, 0.8], [-0.2, -depth / 2 - height * 0.5, 0.8], OAK);
  const hub = [depth / 2 + 0.7, eaves - 0.6] as const;
  const arm = Math.min(sails / 2, hub[1] - 0.6);
  for (let i = 0; i < 4; i++) {
    const a = (Math.PI / 2) * i + 0.5;
    const [c, n] = [Math.cos(a), Math.sin(a)];
    const at = (along: number, aside: number): [number, number, number] => [c * along - n * aside, hub[0], hub[1] + n * along + c * aside];
    out.quad(at(0, -0.15), at(arm, -0.15), at(arm, 0.15), at(0, 0.15), S.dark);
    out.quad(at(arm * 0.2, 0.15), at(arm, 0.15), at(arm, arm * 0.2), at(arm * 0.2, arm * 0.2), S.plaster).quad(at(arm * 0.2, arm * 0.2), at(arm, arm * 0.2), at(arm, 0.15), at(arm * 0.2, 0.15), S.plaster);
  }
}
