// Solids for the buildings of Aleppo that no other city's cover: the entrance of the citadel, with its bridge over the moat, and the
// square minaret of the Great Mosque in its five storeys. landmarks.ts calls them. The walls of the citadel are the `arg` of herat.ts
// and the covered markets the `bazaar` of isfahan.ts, both in `stone`. Sizes are those of the recipe in content/aleppo/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { dice, rectangle, type Solids } from './solids';

type Flat = readonly [number, number];
type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The pale limestone of the city, lighter where it is cut smooth, and the dark of an open doorway. */
export const LIMESTONE: Surface = { material: MATERIAL.blocks, colour: [207, 192, 160] };
const ASHLAR: Surface = { material: MATERIAL.plain, colour: [220, 206, 176] };
const DARK_STONE: Surface = { material: MATERIAL.plain, colour: [122, 110, 94] };
export const STONE_ROOF: Surface = { material: MATERIAL.terrace, colour: [206, 194, 166] };
/** How deep the footings of the bridge and the gate reach below the street, in the moat. */
const DEEP = 16;

/** Merlons along the edge of a flat roof. */
function merlons(out: Solids, x: number, y: number, width: number, depth: number, top: number): void {
  const [across, along] = [Math.max(2, Math.round(width / 2.4)), Math.max(2, Math.round(depth / 2.4))];
  for (let i = 0; i < across; i++) for (const side of [-1, 1]) out.box(x + ((i + 0.5) / across - 0.5) * width, y + side * (depth / 2 - 0.4), 1.1, 0.8, top, top + 1.5, LIMESTONE, ASHLAR);
  for (let i = 0; i < along; i++) for (const side of [-1, 1]) out.box(x + side * (width / 2 - 0.4), y + ((i + 0.5) / along - 0.5) * depth, 0.8, 1.1, top, top + 1.5, LIMESTONE, ASHLAR);
}

/** A tall doorway under a pointed arch in a front that looks along `ahead` (1 to the front, -1 to the back), a little before it. */
function doorway(out: Solids, x: number, y: number, ahead: 1 | -1, width: number, low: number, high: number): void {
  const w = (width / 2) * ahead;
  const spring = low + (high - low) * 0.62;
  const p = (dx: number, z: number) => [x + dx, y, z] as const;
  out.quad(p(w, low), p(-w, low), p(-w, spring), p(w, spring), S.dark);
  out.quad(p(w, spring), p(-w, spring), p(-w * 0.55, (spring + high) / 2 + (high - spring) * 0.22), p(w * 0.55, (spring + high) / 2 + (high - spring) * 0.22), S.dark);
  out.triangle(p(w * 0.55, (spring + high) / 2 + (high - spring) * 0.22), p(-w * 0.55, (spring + high) / 2 + (high - spring) * 0.22), p(0, high), S.dark);
}

/**
 * The entrance of the citadel. The landmark's place is the outer tower at the street, `width` by `depth`, and its front looks away from
 * the hill. Behind it a bridge climbs `rise` metres on arches to the gate block, which ends `top` metres above the street.
 */
export function citadelgate(out: Solids, { width, depth, height, bridge: [length, wide, rise], block: [bw, bd, top], domes }: Of<'citadelgate'>, look: Look): void {
  const ruin = look === 'ruin';
  const random = dice(1213);
  const wall = patterned(LIMESTONE, MATERIAL.blocks, 0, 0);
  const foot = 3;
  // The outer tower, with the way through it.
  const tower = ruin ? height * 0.45 : height;
  out.box(0, 0, width, depth, -DEEP, tower, wall, STONE_ROOF);
  doorway(out, 0, depth / 2 + 0.06, 1, 4.4, 0, 8);
  doorway(out, 0, -depth / 2 - 0.06, -1, 4.4, foot, foot + 6);
  if (!ruin) {
    merlons(out, 0, 0, width, depth, tower);
    // A box on corbels over the door, for pouring down on attackers.
    out.box(0, depth / 2 + 0.7, 5, 1.4, tower * 0.68, tower * 0.86, wall, ASHLAR);
    for (const x of [-width * 0.32, width * 0.32]) out.box(x, depth / 2 + 0.05, 0.5, 0.2, tower * 0.4, tower * 0.55, S.dark);
  }
  // The bridge: spans with an arch in each, whose way climbs from the tower to the gate.
  const start = -depth / 2;
  const spans = Math.max(3, Math.round(length / 8));
  const step = length / spans;
  const deck = (t: number) => foot + (rise - foot) * t;
  const half = wide / 2;
  for (let i = 0; i < spans; i++) {
    const [y0, y1] = [start - step * i, start - step * (i + 1)];
    const [z0, z1] = [deck(i / spans), deck((i + 1) / spans)];
    const crown = Math.min(z0, z1) - 1.4;
    const arches = patterned(LIMESTONE, MATERIAL.openArcade, step, crown + DEEP);
    for (const x of [-half, half]) {
      const [a, b]: [Flat, Flat] = x > 0 ? [[x, y1], [x, y0]] : [[x, y0], [x, y1]];
      out.wall(a, b, -DEEP, crown, arches).wall(b, a, -DEEP, crown, arches);
      // The band of wall over the arches, up to the parapet.
      const [za, zb] = x > 0 ? [z1, z0] : [z0, z1];
      out.quad([...a, crown], [...b, crown], [...b, zb + 1.1], [...a, za + 1.1], wall);
      out.quad([...b, crown], [...a, crown], [...a, za + 1.1], [...b, zb + 1.1], wall);
    }
    out.box(0, y1 + 1.2, wide, 2.4, -DEEP, Math.min(z0, z1) - 0.4, wall, null);
    if (ruin && i === spans - 2) continue;
    out.quad([-half, y1, z1], [half, y1, z1], [half, y0, z0], [-half, y0, z0], STONE_ROOF);
    out.quad([-half, y0, crown], [half, y0, crown], [half, y1, crown], [-half, y1, crown], LIMESTONE);
  }
  // The gate block on the edge of the hill: two towers joined by a wall, with a tall recess between them.
  const middle = start - length - bd / 2;
  const front = middle + bd / 2;
  const roof = ruin ? rise + (top - rise) * 0.35 : top;
  const recess = bw * 0.24;
  out.box(0, middle - 1.6, bw, bd - 3.2, -DEEP, roof, wall, STONE_ROOF);
  for (const side of [-1, 1]) out.box((side * (bw + recess)) / 4, front - 1.6, (bw - recess) / 2, 3.2, -DEEP, ruin ? roof - 2 - random() * 4 : roof, wall, STONE_ROOF);
  doorway(out, 0, front - 3.1, 1, recess * 0.62, rise, rise + (roof - rise) * 0.5);
  if (ruin) {
    for (let i = 0; i < 9; i++) out.box((random() - 0.5) * bw, middle + (random() - 0.5) * bd * 0.8, 1.5 + random() * 3, 1.5 + random() * 2, roof - 1, roof + random() * 3, LIMESTONE);
    return;
  }
  out.box(0, front - 1.6, recess, 3.2, roof - 4, roof, wall, STONE_ROOF);
  // Bands of dark stone, the boxes on corbels, and the windows of the hall above.
  for (const z of [rise + (roof - rise) * 0.3, rise + (roof - rise) * 0.58]) for (const side of [-1, 1]) out.box((side * (bw + recess)) / 4, front + 0.05, (bw - recess) / 2, 0.3, z, z + 0.8, DARK_STONE);
  for (const x of [-0.36, -0.17, 0.17, 0.36]) out.box(x * bw, front + 0.6, 2.6, 1.2, rise + (roof - rise) * 0.44, rise + (roof - rise) * 0.55, wall, ASHLAR);
  if (roof > rise + 28) {
    out.box(0, front - 2.8, recess * 0.7, 0.5, roof - 8.5, roof - 4.5, S.dark);
    for (const x of [-0.37, -0.22, 0.22, 0.37]) out.box(x * bw, front + 0.05, 1.7, 0.3, roof - 6.5, roof - 3, S.dark);
  }
  merlons(out, 0, middle, bw, bd, roof);
  if (domes) {
    for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) {
      const r = Math.min(bw, bd) * 0.125;
      const [dx, dy] = [x * bw * 0.27, middle + y * bd * 0.27];
      out.round(dx, dy, roof, roof + 0.9, r * 1.05, r * 1.05, LIMESTONE, 8);
      out.dome(dx, dy, roof + 0.9, r, r * 0.8, STONE_ROOF, { sides: 14, rings: 4 });
    }
  }
}

/**
 * The minaret of the Great Mosque: a square shaft in five storeys, richer towards the top, a gallery under a wooden roof, and a lantern
 * with a small dome. `built` is the share of its height that stands while it goes up again. As a ruin it is a heap of its blocks.
 */
export function storeyed(out: Solids, { side, height, built = 1 }: Of<'storeyed'>, look: Look): void {
  if (look === 'ruin') {
    const random = dice(2013);
    out.box(0, 0, side * 1.1, side * 1.1, -2, 3.2, patterned(LIMESTONE, MATERIAL.blocks, 0, 0), STONE_ROOF);
    for (let i = 0; i < 46; i++) {
      const [a, r] = [random() * Math.PI * 2, side * (0.4 + random() * 1.5)];
      const size = 0.7 + random() * 1.5;
      out.box(Math.cos(a) * r, Math.sin(a) * r, size, size * (0.6 + random() * 0.6), -1, (1 - r / (side * 2.1)) * 4.5 * (0.5 + random() * 0.6), i % 3 ? LIMESTONE : ASHLAR);
    }
    return;
  }
  const gallery = height * 0.87;
  const shares = [0, 0.24, 0.42, 0.6, 0.79, 1];
  const wall = patterned(LIMESTONE, MATERIAL.blocks, 0, 0);
  const reached = height * built;
  for (let i = 0; i < 5; i++) {
    const [z0, z1] = [gallery * shares[i]!, Math.min(gallery * shares[i + 1]!, reached)];
    if (z0 >= reached) break;
    const wide = side * (1 - i * 0.012);
    out.box(0, 0, wide, wide, i ? z0 : -3, z1, wall, STONE_ROOF);
    // Blind arches on slim columns, which grow richer with each storey, and a cornice.
    if (i && z1 - z0 > 3) {
      const count = i > 2 ? 3 : 2;
      rectangle(0, 0, wide + 0.16, wide + 0.16).forEach((p, k, ring) => out.wall(p, ring[(k + 1) % 4]!, z0 + 0.9, z1 - 1.3, patterned(ASHLAR, MATERIAL.arcade, wide / count, z1 - z0 - 2.4)));
    }
    if (z1 < reached || built === 1) out.box(0, 0, wide * 1.09, wide * 1.09, z1 - 0.7, z1, ASHLAR);
  }
  if (built < 1) {
    // The scaffold around the storey that is being laid.
    const s = side * 1.5;
    rectangle(0, 0, s, s).forEach((p, k, ring) => out.wall(p, ring[(k + 1) % 4]!, Math.max(0, reached - 14), reached + 2.5, S.iron).wall(ring[(k + 1) % 4]!, p, Math.max(0, reached - 14), reached + 2.5, S.iron));
    return;
  }
  // The gallery stands out on tiers of niches, with a parapet and a roof on posts.
  out.box(0, 0, side * 1.3, side * 1.3, gallery, gallery + 0.6, ASHLAR);
  rectangle(0, 0, side * 1.28, side * 1.28).forEach((p, k, ring) => out.wall(p, ring[(k + 1) % 4]!, gallery + 0.6, gallery + 1.6, ASHLAR).wall(ring[(k + 1) % 4]!, p, gallery + 0.6, gallery + 1.6, ASHLAR));
  for (const [x, y] of rectangle(0, 0, side * 1.2, side * 1.2)) out.box(x, y, 0.25, 0.25, gallery + 0.6, gallery + 3.4, S.wood);
  out.box(0, 0, side * 1.42, side * 1.42, gallery + 3.4, gallery + 3.7, S.wood);
  const r = side * 0.32;
  out.round(0, 0, gallery + 0.6, height - r * 1.1, r, r, wall, 12);
  out.dome(0, 0, height - r * 1.1, r * 1.06, r * 1.1, ASHLAR, { sides: 14, rings: 4 });
  out.round(0, 0, height, height + 1.4, 0.1, 0.03, S.bronze, 5);
}
