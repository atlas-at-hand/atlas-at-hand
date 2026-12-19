// Solids for the temples of Angkor (khmer): terraces in steps, covered galleries around courts, gates, and towers that
// narrow into the shape of a lotus bud, of sandstone, laterite or brick. landmarks.ts calls them. Sizes are those of the
// recipe in content/angkor/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Tier = readonly [width: number, depth: number, top: number];
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number]): Surface => ({ material, colour });
/** Sandstone darkened by lichen, as most of Angkor reads from above, laterite, brick and the paler grey sandstone of the Bayon. */
const STONES: Record<string, Surface> = {
  sandstone: tone(MATERIAL.blocks, [150, 140, 120]),
  laterite: tone(MATERIAL.blocks, [120, 100, 86]),
  brick: tone(MATERIAL.blocks, [164, 102, 76]),
  grey: tone(MATERIAL.blocks, [138, 134, 124]),
};
/** The stone roofs of the galleries, in rows like tiles, and the dark of doors and stairs. */
const ROOF: Surface = tone(MATERIAL.tiles, [112, 104, 92]);
const DARK: Surface = tone(MATERIAL.plain, [62, 54, 46]);
const FLOOR: Surface = tone(MATERIAL.plain, [160, 150, 132]);

/**
 * A temple of Angkor: terraces in steps from the ground (`tiers`), covered galleries around courts with towers at their
 * corners and gates in the middle of their sides (`galleries`), towers on the highest terrace under them (`towers`), walls
 * without a roof (`walls`), long halls (`halls`), and small towers along the edges of the terraces (`small`). Towers of
 * the Bayon's time carry faces on four sides (`faces`). A ruin keeps its terraces, with broken galleries and towers; `early`
 * is a temple begun but without any towers.
 */
export function khmer(out: Solids, shape: Of<'khmer'>, look: Look, seed = 0): void {
  const { tiers = [], galleries = [], towers = [], walls = [], halls = [], small, faces = false } = shape;
  const stone = STONES[shape.stone ?? 'sandstone'] ?? STONES.sandstone!;
  const ruin = look === 'ruin';
  const random = dice(seed + 17);
  let low = -1.5;
  for (const [width, depth, top] of tiers) {
    terrace(out, width, depth, low, top, stone);
    low = top;
  }
  for (const [width, depth, high] of walls) {
    const ring = corners(width, depth);
    if (ruin) ragged(out, ring, 0, high, stone, 1.4, seed + Math.round(width));
    else out.prism(ring, -1, high, stone).prism(corners(width - 2.8, depth - 2.8).reverse(), -1, high, stone, null);
  }
  for (const [x, y, width, depth, high] of halls) {
    if (ruin) {
      ragged(out, corners(width, depth).map(([a, b]) => [x + a, y + b] as const), base(tiers, x, y), base(tiers, x, y) + high * 0.7, stone, 1.2, seed + Math.round(x * 3 + y));
      continue;
    }
    const z = base(tiers, x, y);
    out.box(x, y, width, depth, z, z + high, stone, null);
    if (width > depth) out.gableAcross(x, y, width, depth, z + high, depth * 0.45, ROOF, stone, 0.4);
    else out.gable(x, y, width, depth, z + high, width * 0.45, ROOF, stone, 0.4);
  }
  for (const [width, depth, at, high, thick] of galleries) {
    gallery(out, width, depth, at, high, thick ?? Math.max(3, Math.min(10, Math.min(width, depth) * 0.06)), stone, ruin, faces, towers, look === 'early');
  }
  if (small && !ruin && look !== 'early') {
    const [side, high, gap] = small;
    // The small towers stand along the edges of each terrace but the lowest, and on the ground around its foot.
    for (const [width, depth, top] of tiers.slice(1)) {
      for (const [x, y] of along(width, depth, side, gap)) tower(out, x, y, side, top, top + high, stone, false, 0);
    }
    for (const [x, y] of along((tiers[0]?.[0] ?? 0) + side * 4, (tiers[0]?.[1] ?? 0) + side * 4, side, gap)) tower(out, x, y, side, 0, high, stone, false, 0);
  }
  if (look === 'early') return;
  for (const [x, y, side, top] of towers) {
    const z = base(tiers, x, y);
    // A ruin's towers lost their tops, some more than others.
    const lost = ruin ? 0.35 + random() * 0.4 : 0;
    tower(out, x, y, side, z, top - (top - z) * lost, stone, faces, lost);
  }
}

/** The ring of a rectangle, anticlockwise. */
const corners = (width: number, depth: number): Flat[] => [[-width / 2, -depth / 2], [width / 2, -depth / 2], [width / 2, depth / 2], [-width / 2, depth / 2]];

/** The top of the highest terrace that holds a place, or the ground. */
function base(tiers: readonly Tier[], x: number, y: number): number {
  let z = 0;
  for (const [width, depth, top] of tiers) if (Math.abs(x) < width / 2 && Math.abs(y) < depth / 2) z = top;
  return z;
}

/** Places along the edges of a terrace, `gap` apart, kept clear of the stairs in the middle of each side. */
function along(width: number, depth: number, side: number, gap: number): Flat[] {
  const out: Flat[] = [];
  const edge = (long: number) => {
    const count = Math.max(1, Math.floor(long / gap));
    return Array.from({ length: count + 1 }, (_, i) => -long / 2 + (i * long) / count).filter((t) => Math.abs(t) > side * 1.6);
  };
  const [hw, hd] = [width / 2 - side * 0.8, depth / 2 - side * 0.8];
  for (const t of edge(width - side * 1.6)) out.push([t, hd], [t, -hd]);
  for (const t of edge(depth - side * 1.6)) if (Math.abs(t) < hd - 0.1) out.push([hw, t], [-hw, t]);
  return out;
}

/** A terrace with its walls a little battered, and a steep stair up the middle of each side. */
function terrace(out: Solids, width: number, depth: number, low: number, top: number, stone: Surface): void {
  const high = top - low;
  // The walls lean in by a tenth of their height, in three mouldings.
  for (let k = 0; k < 3; k++) {
    const inset = (high * 0.1 * k) / 3;
    out.box(0, 0, width - 2 * inset, depth - 2 * inset, low + (high * k) / 3 - (k ? 0 : 0.5), low + (high * (k + 1)) / 3, stone, k === 2 ? FLOOR : null);
  }
  const stair = Math.max(2, Math.min(width, depth) * 0.08);
  const run = Math.min(high * 1.1, 14);
  for (const [ax, ay] of [[0, 1], [1, 0], [0, -1], [-1, 0]] as const) {
    const [reach] = [ax ? width / 2 : depth / 2];
    const x = ax * (reach + run / 2 - 0.4);
    const y = ay * (reach + run / 2 - 0.4);
    // A stair of several flights read from afar as a dark ramp.
    const steps = Math.max(2, Math.round(high / 2));
    for (let i = 0; i < steps; i++) {
      const out_ = (run * (steps - i)) / steps;
      out.box(x - ax * (run - out_) / 2, y - ay * (run - out_) / 2, ax ? out_ : stair, ay ? out_ : stair, low - 0.5, low + (high * (i + 1)) / steps, i === steps - 1 ? stone : DARK, stone);
    }
  }
}

/**
 * A covered gallery around a court: a ring of walls under a vaulted roof of stone, a tower over each corner, and a gate on
 * each side, a little higher, with a cross of roofs over it. `thick` is how wide the gallery is.
 */
function gallery(out: Solids, width: number, depth: number, at: number, high: number, thick: number, stone: Surface, ruin: boolean, faces: boolean,
  towers: readonly (readonly number[])[], bare = false): void {
  const outer = corners(width, depth);
  const inner = corners(width - 2 * thick, depth - 2 * thick);
  if (ruin) {
    ragged(out, outer, at, high, stone, 1.2, Math.round(width * 7 + depth));
    ragged(out, inner, at, high * 0.8, stone, 1.2, Math.round(width * 5 + depth * 3));
    return;
  }
  out.prism(outer, at - 0.5, high, stone, null);
  out.prism([...inner].reverse(), at - 0.5, high, stone, null);
  const rise = thick * 0.42;
  // The roofs along the four sides, their ends hidden under the corner towers.
  for (const side of [-1, 1]) {
    out.gable((side * (width - thick)) / 2, 0, thick, depth - thick, high, rise, ROOF, stone, 0.3);
    out.gableAcross(0, (side * (depth - thick)) / 2, width - thick, thick, high, rise, ROOF, stone, 0.3);
  }
  // A tower over each corner, unless the recipe gives one of its own there or the temple is still being built.
  const corner = thick * 1.25;
  for (const [x, y] of corners(width - thick, depth - thick)) {
    if (bare || towers.some(([tx, ty]) => Math.hypot(tx! - x, ty! - y) < thick * 2)) continue;
    tower(out, x, y, corner, at, high + thick * 1.8, stone, faces, 0);
  }
  // The gates: wider and higher than the gallery, with a tower over the main one at the front.
  for (const [ax, ay] of [[0, 1], [1, 0], [0, -1], [-1, 0]] as const) {
    const [x, y] = [(ax * (width - thick)) / 2, (ay * (depth - thick)) / 2];
    const [w, d] = ax ? [thick * 1.6, thick * 3] : [thick * 3, thick * 1.6];
    out.box(x, y, w, d, at - 0.5, high + thick * 0.4, stone, null);
    out.gable(x, y, ax ? w : thick * 1.2, ax ? thick * 1.2 : d, high + thick * 0.4, rise * 1.2, ROOF, stone, 0.3);
    out.gableAcross(x, y, w, d * (ax ? 1 : 0.6), high + thick * 0.4, rise * 1.2, ROOF, stone, 0.3);
    if (ay === 1 && !bare && !towers.some(([tx, ty]) => Math.hypot(tx! - x, ty! - y) < thick * 2)) tower(out, x, y, thick * 1.4, high + thick * 0.4, high + thick * 3, stone, faces, 0);
  }
}

/**
 * A tower of Angkor: a plinth, a square body with a door or a false door on each side, then tiers that shrink and round
 * into the shape of a lotus bud, with a finial. With `faces` the body carries four great faces, drawn as a block that
 * stands out on each side. `lost` is the share of the tower that has fallen, for a ruin.
 */
function tower(out: Solids, x: number, y: number, side: number, low: number, top: number, stone: Surface, faces: boolean, lost: number): void {
  const high = (top - low) / (1 - lost);
  const z = (share: number) => low + high * share;
  const until = (share: number) => Math.min(z(share), top);
  out.box(x, y, side * 1.15, side * 1.15, low - 0.5, until(0.07), stone);
  if (z(0.07) >= top) return;
  // The body, redented: two boxes across each other, with a porch on each side.
  out.box(x, y, side, side * 0.78, z(0.07), until(0.4), stone);
  out.box(x, y, side * 0.78, side, z(0.07), until(0.4), stone);
  for (const [ax, ay] of [[0, 1], [1, 0], [0, -1], [-1, 0]] as const) {
    const [w, d] = ax ? [side * 0.16, side * 0.34] : [side * 0.34, side * 0.16];
    out.box(x + (ax * side) / 2, y + (ay * side) / 2, w, d, z(0.07), until(0.3), stone);
    out.box(x + ax * (side / 2 + side * 0.081), y + ay * (side / 2 + side * 0.081), ax ? 0.2 : side * 0.14, ay ? 0.2 : side * 0.14, z(0.09), until(0.25), DARK, null);
  }
  if (z(0.4) >= top) return;
  let at = 0.4;
  if (faces) {
    // The faces look out from a block wider than the body, under a band.
    out.box(x, y, side * 1.08, side * 1.08, z(0.4), until(0.58), stone);
    at = 0.58;
  }
  // Tiers that shrink, each a little lower than the last, then the bud and its finial.
  const tiers = 5;
  const end = 0.88;
  let width = side * (faces ? 0.86 : 0.82);
  for (let k = 0; k < tiers; k++) {
    const [a, b] = [at + ((end - at) * k) / tiers, at + ((end - at) * (k + 1)) / tiers];
    if (z(a) >= top) return;
    const next = width * (k < 2 ? 0.9 : 0.8);
    out.round(x, y, z(a), until(b), width * 0.62, next * 0.62, stone, 12);
    out.round(x, y, until(b) - 0.01, until(b) + 0.01, next * 0.62, next * 0.56, stone, 12);
    width = next;
  }
  if (z(end) >= top) return;
  out.dome(x, y, z(end), width * 0.56, high * (1 - end) * 0.75, stone, { sides: 12, rings: 3 });
  out.round(x, y, z(end) + high * (1 - end) * 0.7, top, Math.max(0.15, width * 0.08), 0.05, stone, 6);
}
