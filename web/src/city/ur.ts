// Solids for the buildings of Ur: a temple tower on a rectangle with three stairs, whole, as a mound, as the excavators cleared
// it and as it was rebuilt (ziggurat); a grave cut into the ground with its ramp (shaftgrave); halls of reeds (reedhall); a boat
// of reeds or planks (reedboat); and shelters for war planes (shelter). landmarks.ts calls them. Sizes are those of the recipe in
// content/ur/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number]): Surface => ({ material, colour });
/** Baked brick set in bitumen, the new bricks of our time, mud brick, the tiles of terraces, dust, plaster, blue glaze, and shade. */
const BAKED = tone(MATERIAL.plain, [190, 156, 112]);
const NEW = tone(MATERIAL.plain, [204, 172, 126]);
const MUD = tone(MATERIAL.plain, [182, 156, 118]);
const FLOOR = tone(MATERIAL.terrace, [188, 166, 130]);
const DUST = tone(MATERIAL.sand, [186, 162, 124]);
const LIME = tone(MATERIAL.plain, [226, 218, 200]);
const BLUE = tone(MATERIAL.plain, [44, 88, 140]);
const SHADE = tone(MATERIAL.plain, [66, 52, 40]);
const STONE = tone(MATERIAL.blocks, [188, 178, 156]);
const REEDS = tone(MATERIAL.thatch, [196, 172, 116]);
const BUNDLE = tone(MATERIAL.plain, [172, 144, 88]);
const PLANK = tone(MATERIAL.blocks, [112, 84, 58]);
const PITCH = tone(MATERIAL.plain, [52, 44, 38]);
const SAIL = tone(MATERIAL.plain, [214, 200, 168]);
const CONCRETE = tone(MATERIAL.terrace, [178, 168, 148]);

/** Walls that lean, from one ring up to another with as many corners, and a flat top. */
function leaning(out: Solids, foot: readonly Flat[], head: readonly Flat[], low: number, high: number, sides: Surface, top: Surface | null = sides): void {
  foot.forEach((a, i) => {
    const j = (i + 1) % foot.length;
    const [b, c, d] = [foot[j]!, head[j]!, head[i]!];
    out.quad([a[0], a[1], low], [b[0], b[1], low], [c[0], c[1], high], [d[0], d[1], high], sides);
  });
  if (top) out.lid(head, high, top);
}

/** One stage of the tower: walls that lean in as they rise, with flat buttresses all around. */
function stage(out: Solids, width: number, depth: number, low: number, high: number, lean: number, brick: Surface): void {
  leaning(out, rectangle(0, 0, width, depth), rectangle(0, 0, width - 2 * lean, depth - 2 * lean), low, high, brick, FLOOR);
  const [bottom, top] = [low, high - 0.5];
  const side = (length: number, away: number, spot: (along: number, out: number) => Flat) => {
    const count = Math.max(2, Math.round(length / 5));
    for (let i = 0; i < count; i++) {
      const at = ((i + 0.5) / count - 0.5) * (length - 1.6);
      const ring = (off: number): Flat[] => [spot(at + 1.25, off - 0.6), spot(at + 1.25, off + 0.55), spot(at - 1.25, off + 0.55), spot(at - 1.25, off - 0.6)];
      leaning(out, ring(away), ring(away - lean * ((top - bottom) / (high - low))), bottom, top, brick);
    }
  };
  // The ring of each runs anticlockwise from above.
  side(width, depth / 2, (along, off) => [along, off]);
  side(width, depth / 2, (along, off) => [-along, -off]);
  side(depth, width / 2, (along, off) => [off, -along]);
  side(depth, width / 2, (along, off) => [-off, along]);
}

/** Three stairs that meet at a gate over the front: one straight out, and one along the wall from each corner. */
function stairs(out: Solids, { width, depth }: Of<'ziggurat'>, [wide, away, reach]: readonly [number, number, number], brick: Surface, worn = 0, seed = 0): void {
  const random = dice(seed + 41);
  const front = depth / 2;
  const count = 24;
  for (let i = 0; i < count; i++) {
    const top = (reach * (i + 1)) / count - random() * worn;
    const step = away / count;
    out.box(0, front + away - step * (i + 0.5), wide, step, -1.5, top, brick, FLOOR);
    const run = (width / 2 - wide / 2) / count;
    for (const hand of [-1, 1]) out.box(hand * (width / 2 - run * (i + 0.5)), front + wide * 0.42, run, wide * 0.84, -1.5, top, brick, FLOOR);
  }
  // Low walls along the middle stair, and the two square towers in the corners between the stairs.
  for (const hand of [-1, 1]) {
    for (let i = 0; i < 6; i++) out.box(hand * (wide / 2 + 0.4), front + away * (1 - (i + 0.5) / 6), 0.8, away / 6, -1.5, (reach * (i + 1)) / 6 + 0.3, brick);
    out.box(hand * (wide / 2 + 4), front + wide * 0.84 + 3.4, 8, 6.8, -1.5, reach * 0.72, brick, FLOOR);
  }
}

/** A worn heap over a rectangle: rings that shrink as they rise, each corner a little out of line. */
function heap(out: Solids, levels: readonly (readonly [width: number, depth: number, z: number])[], surface: Surface, seed: number): void {
  const random = dice(seed);
  const shape = Array.from({ length: 16 }, () => 0.93 + random() * 0.14);
  const rings = levels.map(([w, d]) => shape.map((rough, i): Flat => {
    const angle = (i / 16) * 2 * Math.PI;
    const [x, y] = [Math.cos(angle), Math.sin(angle)];
    // Between an oval and a rectangle.
    const square = Math.min(1.24, 1 / Math.max(Math.abs(x), Math.abs(y)));
    return [(x * square * w * rough) / 2, (y * square * d * rough) / 2];
  }));
  for (let i = 1; i < rings.length; i++) leaning(out, rings[i - 1]!, rings[i]!, levels[i - 1]![2], levels[i]![2], surface, i === rings.length - 1 ? surface : null);
}

/**
 * A temple tower `width` along its front and `depth` deep, with `tiers` from below up and a `temple` on the last. `ruin` is the
 * mound of rubble, `floor` what the excavators cleared, both up to `stump`. `rebuilt` is that core with its lowest stage and its
 * stairs in new brick around it.
 */
export function ziggurat(out: Solids, shape: Of<'ziggurat'>, look: Look, seed = 0): void {
  const { width, depth, height, tiers, stair, temple, rebuilt } = shape;
  const [, , first] = tiers[0]!;
  const stump = shape.stump ?? first * 1.4;
  if (look === 'grass') return heap(out, [[width * 1.1, depth * 1.1, -1.5], [width * 0.9, depth * 0.9, 0.8], [width * 0.6, depth * 0.6, 1.2]], DUST, seed + 3);
  if (look === 'ruin') {
    heap(out, [[width * 1.35, depth * 1.5, -1.5], [width * 1.12, depth * 1.14, first * 0.4], [width * 0.86, depth * 0.84, first * 0.85], [width * 0.66, depth * 0.66, first * 1.02]], DUST, seed + 5);
    heap(out, [[width * 0.5, depth * 0.5, first * 0.9], [width * 0.4, depth * 0.42, stump * 0.93], [width * 0.24, depth * 0.24, stump]], MUD, seed + 6);
    return;
  }
  const worn = rebuilt || look === 'floor';
  if (worn) {
    const brick = rebuilt ? NEW : BAKED;
    if (rebuilt) stage(out, width, depth, -1.5, first, 1.4, brick);
    else {
      // The faces of baked brick, higher in some places than in others, around the core.
      out.box(0, 0, width - 4, depth - 4, -1.5, first * 0.72, MUD, DUST);
      ragged(out, rectangle(0, 0, width, depth), 0, first * 0.95, BAKED, 2.4, seed + 7, true);
      for (const x of [-1, 1]) out.box(x * (width / 2 - 1.4), 0, 2.4, depth - 1, -1.5, first * 0.6, BAKED, DUST);
      for (const y of [-1, 1]) out.box(0, y * (depth / 2 - 1.4), width - 1, 2.4, -1.5, first * 0.66, BAKED, DUST);
    }
    if (stair) stairs(out, shape, stair, brick, rebuilt ? 0 : 0.5, seed);
    const [w, d] = [tiers[1]?.[0] ?? width * 0.6, tiers[1]?.[1] ?? depth * 0.6];
    heap(out, [[w * 1.12, d * 1.12, first * (rebuilt ? 0.98 : 0.7)], [w * 0.98, d * 0.96, first + (stump - first) * 0.55], [w * 0.7, d * 0.66, stump]], MUD, seed + 9);
    return;
  }
  let low = -1.5;
  tiers.forEach(([w, d, top], i) => {
    const last = i === tiers.length - 1 && temple;
    const brick = last ? (temple === 'blue' ? BLUE : LIME) : i % 2 ? MUD : BAKED;
    if (last) {
      out.box(0, 0, w, d, low, top, brick, FLOOR);
      out.box(0, 0, w + 0.8, d + 0.8, top - 0.5, top, brick, FLOOR);
      out.wall([w * 0.12, d / 2 + 0.08], [-w * 0.12, d / 2 + 0.08], low, low + (top - low) * 0.62, SHADE);
    } else stage(out, w, d, low, top, Math.min(1.4, (top - Math.max(0, low)) * 0.13), brick);
    low = top;
  });
  if (!stair) return;
  stairs(out, shape, stair, BAKED);
  // The gate where the stairs meet, under a low vault, and one more flight to the next stage.
  const [wide, , reach] = stair;
  const y = depth / 2 + wide * 0.42;
  for (const hand of [-1, 1]) out.box(hand * wide * 0.36, y, wide * 0.28, wide * 0.84, reach, Math.min(height, reach + 5), BAKED, FLOOR);
  out.box(0, y, wide * 0.5, wide * 0.84, reach + 3.2, Math.min(height, reach + 5.6), BAKED, FLOOR);
  const next = tiers[1];
  if (!next || tiers.length < 3) return;
  const from = depth / 2 - 1.5;
  const to = next[1] / 2 - 1;
  for (let i = 0; i < 8; i++) {
    const deep = (from - to) / 8;
    out.box(0, from - deep * (i + 0.5), wide * 0.7, Math.abs(deep), first - 0.5, first + ((next[2] - first) * (i + 1)) / 8, BAKED, FLOOR);
  }
}

/**
 * A grave cut into the ground, `width` by `depth`, with a `ramp` down to it from its front and a stone `chamber` at its back. The
 * map's ground has no holes, so the earth around it stands `height` high instead. `floor` is the grave as the excavators left it.
 */
export function shaftgrave(out: Solids, { width, depth, height, ramp, chamber }: Of<'shaftgrave'>, look: Look, seed = 0): void {
  if (look === 'grass') return heap(out, [[width * 1.05, depth * 1.05, -1], [width * 0.8, depth * 0.8, 0.35], [width * 0.4, depth * 0.4, 0.5]], DUST, seed + 3);
  const [w, d] = [width / 2, depth / 2];
  const bank = Math.max(1.6, height * 1.1);
  const way = ramp ? ramp[0] / 2 : 0;
  const floor = look === 'floor' ? DUST : tone(MATERIAL.thatch, [176, 154, 110]);
  out.lid(rectangle(0, 0, width, depth), 0.12, floor);
  // The earth on each side: steep to the grave, gentle outwards.
  const bankOf = (a: Flat, b: Flat, nx: number, ny: number) => {
    const off = ([x, y]: Flat, by: number, z: number) => [x + nx * by, y + ny * by, z] as const;
    out.quad(off(b, 0, 0), off(a, 0, 0), off(a, bank * 0.25, height), off(b, bank * 0.25, height), MUD);
    out.quad(off(b, bank * 0.25, height), off(a, bank * 0.25, height), off(a, bank, height * 0.9), off(b, bank, height * 0.9), DUST);
    out.quad(off(b, bank, height * 0.9), off(a, bank, height * 0.9), off(a, bank * 3, -0.6), off(b, bank * 3, -0.6), DUST);
  };
  bankOf([w, -d], [w, d], 1, 0);
  bankOf([-w, d], [-w, -d], -1, 0);
  bankOf([-w, -d], [w, -d], 0, -1);
  if (ramp) {
    if (w > way + 0.5) {
      bankOf([w, d], [way, d], 0, 1);
      bankOf([-way, d], [-w, d], 0, 1);
    }
    out.quad([-way, d, 0.14], [way, d, 0.14], [way, d + ramp[1], height * 0.5], [-way, d + ramp[1], height * 0.5], floor);
  } else bankOf([w, d], [-w, d], 0, 1);
  if (!chamber) return;
  const [cw, cd] = chamber;
  const y = -d + cd / 2 + 0.4;
  if (look === 'floor') return ragged(out, rectangle(0, y, cw, cd), 0, height * 0.6, STONE, 0.6, seed + 5);
  out.box(0, y, cw, cd, -0.5, height * 0.55, STONE);
  // A vault of stones along its length.
  out.gableAcross(0, y, cw, cd, height * 0.55, height * 0.3, STONE, STONE, 0);
  out.wall([0.6, y + cd / 2 + 0.05], [-0.6, y + cd / 2 + 0.05], 0.12, height * 0.45, SHADE);
}

/** A hall of reeds: arches of tied bundles under mats, open at its front, as the people of the marshes still build them. `ruin` is a low heap. */
export function reedhall(out: Solids, { width, depth, height }: Of<'reedhall'>, look: Look, seed = 0): void {
  if (look === 'ruin' || look === 'grass' || look === 'floor') return heap(out, [[width, depth, -0.5], [width * 0.7, depth * 0.8, 0.5]], BUNDLE, seed + 3);
  const sides = 8;
  // A section between a half circle and an arch that stands steeper at its foot.
  const arch = (grow: number): Flat[] => Array.from({ length: sides + 1 }, (_, i) => {
    const angle = (i / sides) * Math.PI;
    return [Math.cos(angle) * (width / 2 + grow), Math.sin(angle) ** 0.8 * (height - 0.3 + grow)];
  });
  const skin = (points: readonly Flat[], y0: number, y1: number, surface: Surface) => {
    for (let i = 0; i < sides; i++) {
      const [[x0, z0], [x1, z1]] = [points[i]!, points[i + 1]!];
      out.quad([x0, y0, z0], [x0, y1, z0], [x1, y1, z1], [x1, y0, z1], surface);
    }
  };
  const inner = arch(0);
  skin(inner, -depth / 2, depth / 2, REEDS);
  const ribs = Math.max(3, Math.round(depth / 2.6));
  for (let i = 0; i <= ribs; i++) {
    const y = -depth / 2 + (depth * i) / ribs;
    skin(arch(0.3), y - 0.35, y + 0.35, BUNDLE);
  }
  for (const end of [1, -1]) {
    const y = (end * depth) / 2;
    for (let i = 1; i < sides; i++) {
      const [a, b] = [inner[i]!, inner[i + 1]!];
      if (end < 0) out.triangle([inner[0]![0], y, 0], [a[0], y, a[1]], [b[0], y, b[1]], REEDS);
      else out.triangle([inner[0]![0], y, 0], [b[0], y, b[1]], [a[0], y, a[1]], REEDS);
    }
  }
  const front = depth / 2 + 0.4;
  out.wall([width * 0.16, front], [-width * 0.16, front], 0, height * 0.6, SHADE);
  // The four tall bundles beside the door.
  for (const x of [-0.42, -0.2, 0.2, 0.42]) out.round(x * width, front, -0.5, height * (Math.abs(x) < 0.3 ? 1.12 : 0.86), 0.34, 0.2, BUNDLE, 6);
}

/** A boat with high ends, of reeds or of planks under pitch, `depth` long, with a mast up to `height`. */
export function reedboat(out: Solids, { width, depth, height, planks }: Of<'reedboat'>): void {
  const hull = planks ? PITCH : BUNDLE;
  const parts = 8;
  const rim = (t: number) => ({ y: (t - 0.5) * depth, half: (width / 2) * Math.max(0.08, Math.sin(Math.PI * t) ** 0.6), z: 0.9 + 1.7 * Math.abs(2 * t - 1) ** 3 });
  for (let i = 0; i < parts; i++) {
    const [a, b] = [rim(i / parts), rim((i + 1) / parts)];
    out.quad([a.half, a.y, a.z], [a.half * 0.6, a.y, -0.4], [b.half * 0.6, b.y, -0.4], [b.half, b.y, b.z], hull);
    out.quad([a.half * -0.6, a.y, -0.4], [-a.half, a.y, a.z], [-b.half, b.y, b.z], [b.half * -0.6, b.y, -0.4], hull);
    out.quad([-a.half, a.y, a.z - 0.35], [a.half, a.y, a.z - 0.35], [b.half, b.y, b.z - 0.35], [-b.half, b.y, b.z - 0.35], planks ? PLANK : REEDS);
  }
  out.box(0, -depth * 0.14, width * 0.55, depth * 0.2, 0.5, 2.1, REEDS);
  out.round(0, depth * 0.08, 0.4, height, 0.16, 0.1, PLANK, 5);
  // Its sail is furled on the yard.
  out.box(0, depth * 0.08, width * 1.5, 0.35, height * 0.82, height * 0.82 + 0.4, SAIL);
}

/** A shelter of thick concrete for a war plane, with sides that lean and a door in its front. `ruin` is one that a bomb broke open. */
export function shelter(out: Solids, { width, depth, height }: Of<'shelter'>, look: Look, seed = 0): void {
  const lean = Math.min(width * 0.28, height * 0.9);
  const [foot, head] = [rectangle(0, 0, width, depth), rectangle(0, 0, width - 2 * lean, depth - height * 0.35)];
  const broken = look === 'ruin';
  leaning(out, foot, head, -1, broken ? height * 0.8 : height, CONCRETE, broken ? null : CONCRETE);
  const front = depth / 2;
  const door = [[width * 0.24, front + 0.15], [-width * 0.24, front + 0.15]] as const;
  out.wall(door[0], door[1], 0, height * 0.62, broken ? SHADE : tone(MATERIAL.plain, [120, 116, 104]));
  if (!broken) return;
  out.lid(head, height * 0.45, SHADE);
  ragged(out, head, height * 0.6, height, CONCRETE, 1.2, seed + 3);
  out.lid(rectangle(0, front + 3, width * 0.7, 5), 0.3, DUST);
}
