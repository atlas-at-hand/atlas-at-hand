// Solids for the buildings of Babylon (babylonian): walls of mud brick or baked brick with shallow buttresses and stepped
// battlements under flat roofs, around one court or many; a temple tower of steps with its stairs; double gates and walls of
// blue glazed brick with rows of animals; and terraces with trees. landmarks.ts calls them. Sizes are those of the recipe
// in content/babylon/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'babylonian' }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** Yellow baked brick, mud brick under plaster of clay, the earth of the roofs, and the tiles and stone of courts. */
const BAKED = tone(MATERIAL.plain, [201, 172, 124]);
const MUD = tone(MATERIAL.plain, [205, 184, 148]);
const ROOF = tone(MATERIAL.plain, [178, 155, 120]);
const PAVING = tone(MATERIAL.terrace, [200, 182, 146]);
const DUST = tone(MATERIAL.sand, [184, 163, 126]);
const FALLEN = tone(MATERIAL.plain, [170, 140, 104]);
/** Glazed brick: the blue ground, the yellow and the white of the animals, and the pale band above them. */
const BLUE = tone(MATERIAL.plain, [38, 82, 142]);
const YELLOW = tone(MATERIAL.plain, [208, 158, 70]);
const WHITE = tone(MATERIAL.plain, [226, 218, 196]);
const LEAVES = tone(MATERIAL.foliage, [76, 98, 56]);
const LAWN = tone(MATERIAL.grass, [108, 122, 70]);
const SHADE = tone(MATERIAL.plain, [70, 54, 40]);
const WATER = tone(MATERIAL.water, [84, 104, 92]);

/**
 * A building of Babylon `width` across its front and `depth` deep, with walls up to `height`, around its `courts`. A hall
 * stands higher behind each court. `tiers` make it a temple tower instead, `gate` a double gate, `terraces` a garden on
 * steps, and `glazed` gives it blue brick with rows of animals. `roofless` are walls rebuilt without their roofs. `ruin` is
 * what stood after its end, `grass` a low mound of dust, and `floor` the walls the excavators cleared.
 */
export function babylonian(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  if (look === 'grass') return heap(out, shape, seed);
  if (shape.tiers) return ziggurat(out, shape, shape.tiers, look, seed);
  if (shape.gate) return gateway(out, shape, look, seed);
  if (look === 'ruin') return fallen(out, shape, seed);
  if (look === 'floor') return rooms(out, shape, Math.min(3, shape.height), 1.6, seed, 0.6);
  if (shape.roofless) return rooms(out, shape, shape.height, 2, seed, 0);
  if (shape.terraces) return gardens(out, shape, shape.terraces, seed);
  massing(out, shape);
}

/** A low mound of dust with a worn edge. The ground of today has the great mounds already. */
function heap(out: Solids, { width, depth }: Recipe, seed: number): void {
  const random = dice(seed + 3);
  const ring = (scale: number): Flat[] => circle(0, 0, 0.5, 14).map(([x, y]): Flat => {
    const [ax, ay] = [Math.abs(x) * 2, Math.abs(y) * 2];
    // Between a circle and a square.
    const square = 0.92 / Math.max(ax, ay, 0.72);
    return [x * width * scale * square * (0.94 + random() * 0.12), y * depth * scale * square * (0.94 + random() * 0.12)];
  });
  out.prism(ring(1.02), -1.5, 0.35, DUST);
  out.prism(ring(0.72), 0.35, 0.9, DUST);
}

/** The whole building: its rooms as one mass with the courts open in it. */
function massing(out: Solids, shape: Recipe): void {
  const { width, depth, height, courts = [], glazed } = shape;
  const brick = shape.baked ? BAKED : MUD;
  const holes = courts.map(([x, y, w, d]) => [x - w / 2, y - d / 2, x + w / 2, y + d / 2] as const);
  const edges = (low: number, high: number, at: 0 | 1) => [...new Set([low, high, ...holes.flatMap((h) => [h[at], h[at + 2]!])])].filter((v) => v >= low && v <= high).sort((a, b) => a - b);
  const [xs, ys] = [edges(-width / 2, width / 2, 0), edges(-depth / 2, depth / 2, 1)];
  const open = (i: number, j: number) => {
    if (i < 0 || j < 0 || i >= xs.length - 1 || j >= ys.length - 1) return true;
    const [x, y] = [(xs[i]! + xs[i + 1]!) / 2, (ys[j]! + ys[j + 1]!) / 2];
    return holes.some((h) => x > h[0] && x < h[2] && y > h[1] && y < h[3]);
  };
  for (let i = 0; i < xs.length - 1; i++) {
    for (let j = 0; j < ys.length - 1; j++) {
      if (open(i, j)) continue;
      const [x0, x1, y0, y1] = [xs[i]!, xs[i + 1]!, ys[j]!, ys[j + 1]!];
      out.lid([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], height, ROOF);
      if (open(i, j - 1)) out.wall([x0, y0], [x1, y0], -1.5, height, brick);
      if (open(i + 1, j)) out.wall([x1, y0], [x1, y1], -1.5, height, brick);
      if (open(i, j + 1)) out.wall([x1, y1], [x0, y1], -1.5, height, brick);
      if (open(i - 1, j)) out.wall([x0, y1], [x0, y0], -1.5, height, brick);
    }
  }
  if (!shape.plain) fringe(out, rectangle(0, 0, width, depth), height, glazed ? BLUE : brick);
  for (const [x, y, w, d] of courts) {
    out.lid(rectangle(x, y, w, d), 0.2, PAVING);
    // The main hall lies behind the court, away from the front, and stands a little higher.
    const back = y - d / 2;
    const deep = Math.min(back + depth / 2 - 2, Math.max(6, d * 0.3));
    if (deep < 3) continue;
    out.box(x, back - deep / 2 - 1.2, w * 0.92, deep, height, height + 2.5, brick, ROOF);
    // Its door from the court, and the glazed front that the throne room had.
    if (shape.throne && w >= shape.throne) out.wall([x + w * 0.46, back + 0.12], [x - w * 0.46, back + 0.12], 0.2, height + 2.5, BLUE);
    out.wall([x + 2.2, back + 0.25], [x - 2.2, back + 0.25], 0.2, height * 0.6, SHADE);
    if (shape.throne && w >= shape.throne) palms(out, x, back + 0.3, w * 0.86, height);
  }
  if (glazed) animals(out, [width / 2, depth / 2 + 0.85], [-width / 2, depth / 2 + 0.85], [height * 0.3], glazed);
  // A plain length of wall has no door.
  if (!courts.length) return;
  // The gate in the front, between two towers.
  const gate = Math.min(22, width * 0.3);
  const at = shape.door ?? 0;
  if (!shape.plain) for (const side of [-1, 1]) out.box(at + side * gate * 0.36, depth / 2 + 1, gate * 0.28, 4, -1.5, height + 2, glazed ? BLUE : brick, ROOF);
  out.wall([at + gate * 0.12, depth / 2 + 0.2], [at - gate * 0.12, depth / 2 + 0.2], 0, height * 0.55, SHADE);
}

/** Buttresses on the outside of a wall around a ring, and stepped battlements on its edge. */
function fringe(out: Solids, ring: readonly Flat[], top: number, brick: Surface, low = -1.5): void {
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % ring.length]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    // Out of the wall lies to the right of the way round.
    const [nx, ny] = [uy, -ux];
    const piece = (from: number, to: number, inward: number, outward: number, z0: number, z1: number) => {
      const spot = (along: number, away: number): Flat => [a[0] + ux * along + nx * away, a[1] + uy * along + ny * away];
      out.prism([spot(from, outward), spot(to, outward), spot(to, -inward), spot(from, -inward)], z0, z1, brick);
    };
    const count = Math.max(2, Math.round(length / 9));
    for (let k = 0; k < count; k++) {
      const middle = ((k + 0.5) * length) / count;
      piece(middle - 1.8, middle + 1.8, 0, 0.8, low, top + 0.4);
    }
    const teeth = Math.max(3, Math.round(length / 4.2));
    for (let k = 0; k < teeth; k++) {
      const middle = ((k + 0.5) * length) / teeth;
      piece(middle - 1.1, middle + 1.1, 0.9, 0, top, top + 0.8);
      piece(middle - 0.5, middle + 0.5, 0.9, 0, top + 0.8, top + 1.6);
    }
  });
}

/** The palms with scrolls on the front of the throne room, as yellow stems. */
function palms(out: Solids, x: number, y: number, width: number, height: number): void {
  const count = Math.max(4, Math.round(width / 5));
  for (let i = 0; i <= count; i++) {
    const at = x + (0.5 - i / count) * width;
    if (Math.abs(at - x) < 3) continue;
    out.wall([at + 0.3, y], [at - 0.3, y], 2.5, height * 0.8, YELLOW);
    out.wall([at + 1, y], [at - 1, y], height * 0.8, height * 0.8 + 0.9, WHITE);
  }
}

/** Rows of animals on a wall from one point to another, seen from its right side: lions that walk, or bulls and dragons in turn. */
function animals(out: Solids, a: Flat, b: Flat, rows: readonly number[], which: 'lions' | 'beasts'): void {
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
  const spacing = which === 'lions' ? 4.2 : 3.4;
  const count = Math.floor(length / spacing);
  rows.forEach((z, row) => {
    const skin = which === 'lions' || row % 2 === 0 ? YELLOW : WHITE;
    for (let k = 0; k < count; k++) {
      const from = (length - count * spacing) / 2 + (k + 0.5) * spacing;
      const part = (x0: number, x1: number, z0: number, z1: number) =>
        out.wall([a[0] + ux * (from + x0) + uy * 0.08, a[1] + uy * (from + x0) - ux * 0.08], [a[0] + ux * (from + x1) + uy * 0.08, a[1] + uy * (from + x1) - ux * 0.08], z + z0, z + z1, skin);
      part(-0.8, 0.6, 0.55, 1);
      part(0.6, 1.05, 0.7, 1.3);
      for (const leg of [-0.75, -0.4, 0.2, 0.45]) part(leg, leg + 0.17, 0, 0.55);
      part(-1.1, -0.8, 0.85, 0.97);
    }
  });
}

/** Worn walls along the outside and the courts, over their rubble. */
function fallen(out: Solids, { width, depth, height, courts = [] }: Recipe, seed: number): void {
  ragged(out, rectangle(0, 0, width, depth), 0, height * 0.5, FALLEN, 2, seed + 11);
  courts.forEach(([x, y, w, d], i) => ragged(out, rectangle(x, y, w, d), 0, height * 0.35, FALLEN, 1.6, seed + 23 + i));
  out.lid(rectangle(0, 0, width - 1, depth - 1), 0.5, DUST);
}

/** Walls without roofs, `high` and `thick`: around the outside, the courts and rooms of about nine metres. `worn` is how uneven they are. */
function rooms(out: Solids, { width, depth, courts = [], baked }: Recipe, high: number, thick: number, seed: number, worn: number): void {
  const random = dice(seed + 5);
  const brick = baked ? BAKED : MUD;
  const inside = (x: number, y: number) => courts.some(([cx, cy, w, d]) => Math.abs(x - cx) < w / 2 && Math.abs(y - cy) < d / 2);
  const run = (a: Flat, b: Flat, wide = thick) => {
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 1) return;
    const [nx, ny] = [((b[1] - a[1]) / length) * (wide / 2), (-(b[0] - a[0]) / length) * (wide / 2)];
    out.prism([[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny]], -1.5, high * (1 - random() * worn), brick);
  };
  const ring = (x: number, y: number, w: number, d: number, wide: number) => {
    const r = rectangle(x, y, w, d);
    r.forEach((p, i) => run(p, r[(i + 1) % 4]!, wide));
  };
  out.lid(rectangle(0, 0, width, depth), 0.1, DUST);
  ring(0, 0, width, depth, thick * 1.5);
  for (const [x, y, w, d] of courts) {
    ring(x, y, w, d, thick);
    out.lid(rectangle(x, y, w, d), 0.2, PAVING);
  }
  const step = Math.max(8, Math.sqrt(width * depth) / 22);
  const [across, along] = [Math.max(2, Math.round(width / step)), Math.max(2, Math.round(depth / step))];
  const [sx, sy] = [width / across, depth / along];
  for (let i = 0; i < across; i++) {
    for (let j = 0; j < along; j++) {
      const [x, y] = [-width / 2 + i * sx, -depth / 2 + j * sy];
      if (i > 0 && !inside(x, y + sy / 2) && random() < 0.8) run([x, y], [x, y + sy], thick * 0.75);
      if (j > 0 && !inside(x + sx / 2, y) && random() < 0.8) run([x, y], [x + sx, y], thick * 0.75);
    }
  }
}

/** A temple tower: `tiers` of side and top, from below up, the last of which is the temple in blue glazed brick. */
function ziggurat(out: Solids, { stair, height, plain }: Recipe, tiers: readonly (readonly [number, number])[], look: Look, seed: number): void {
  const [side, first] = tiers[0]!;
  if (look === 'floor') {
    // The stump of mud brick that is left, in the ditch where the baked brick around it was dug out, which ground water fills.
    const core = side * 0.66;
    out.lid(rectangle(0, 0, side + 6, side + 6), 0.12, WATER);
    out.box(0, 0, core, core, -1.5, 1.6, FALLEN, DUST);
    if (stair) out.lid(rectangle(0, side / 2 + stair[1] / 2 + 3, stair[0] + 2, stair[1]), 0.12, WATER);
    return;
  }
  if (look === 'ruin') {
    // Half torn down: the lower steps, broken and worn.
    ragged(out, rectangle(0, 0, side, side), 0, first * 0.75, FALLEN, 5, seed + 7);
    out.box(0, 0, side - 8, side - 8, -1.5, first * 0.5, FALLEN, DUST);
    out.box(-side * 0.08, -side * 0.06, side * 0.55, side * 0.5, first * 0.5, first * 0.85, FALLEN, DUST);
    return;
  }
  let low = -1.5;
  tiers.forEach(([wide, top], i) => {
    const temple = i === tiers.length - 1;
    const brick = temple && !plain ? BLUE : i % 2 ? MUD : BAKED;
    out.box(0, 0, wide, wide, low, top, brick, temple ? ROOF : PAVING);
    if (!plain) fringe(out, rectangle(0, 0, wide, wide), top, brick, low);
    low = top;
  });
  const [last] = tiers[tiers.length - 1]!;
  const under = tiers[tiers.length - 2]?.[1] ?? 0;
  out.wall([2, last / 2 + 1], [-2, last / 2 + 1], under, under + (height - under) * 0.6, SHADE);
  if (!stair) return;
  // The middle stair stands far out of the front and leads to the second step; two more climb along the front from its corners.
  const [wide, away, reach] = stair;
  const steps = 26;
  const [from, to] = [side / 2 + away, tiers[1] ? tiers[1][0] / 2 : side / 2];
  for (let i = 0; i < steps; i++) {
    const [y0, y1] = [from + ((to - from) * i) / steps, from + ((to - from) * (i + 1)) / steps];
    out.box(0, (y0 + y1) / 2, wide, y0 - y1, -1.5, (reach * (i + 1)) / steps, BAKED, PAVING);
  }
  for (const hand of [-1, 1]) {
    const run = side / 2 - wide / 2;
    for (let i = 0; i < steps; i++) {
      const x = hand * (side / 2 - (run * (i + 0.5)) / steps);
      out.box(x, side / 2 + wide * 0.45, run / steps, wide * 0.9, -1.5, (first * (i + 1)) / steps, BAKED, PAVING);
    }
  }
}

/** A gate of the city in two parts, one before the other as the wall was double: four towers with the way between them. */
function gateway(out: Solids, { width, depth, height, glazed }: Recipe, look: Look, seed: number): void {
  const tower = width * 0.34;
  const x = width / 2 - tower / 2;
  const way = width - 2 * tower;
  // The front gate is lower and less deep than the one behind it.
  const parts = [{ y: depth * 0.36, deep: depth * 0.24, high: height * 0.78 }, { y: -depth * 0.2, deep: depth * 0.4, high: height }];
  out.lid(rectangle(0, 0, way, depth), 0.12, PAVING);
  for (const { y, deep, high } of parts) {
    if (look === 'ruin' || look === 'floor') {
      const stands = look === 'ruin' ? high * 0.55 : high * 0.5;
      for (const side of [-1, 1]) {
        if (look === 'ruin') ragged(out, rectangle(side * x, y, tower, deep), 0, stands, FALLEN, 2.4, seed + side);
        else {
          // The foundations with their animals in plain brick, which the excavators laid bare.
          out.box(side * x, y, tower, deep, -1.5, stands * (side > 0 ? 1 : 0.85), BAKED, DUST);
          if (glazed) beasts(out, side, x, y, tower, deep, [1.2, 3, 4.8].filter((z) => z + 1.4 < stands * 0.85), way);
        }
      }
      continue;
    }
    const brick = glazed ? BLUE : MUD;
    for (const side of [-1, 1]) {
      out.box(side * x, y, tower, deep, -1.5, high, brick, ROOF);
      fringe(out, rectangle(side * x, y, tower, deep), high, brick, high * 0.93);
      if (glazed) {
        beasts(out, side, x, y, tower, deep, [1.5, 3.6, 5.7, 7.8].filter((z) => z + 1.6 < high * 0.8), way);
        // Bands of yellow and white below the battlements and above the ground.
        for (const [z, skin] of [[0.6, YELLOW], [high * 0.86, WHITE], [high * 0.89, YELLOW]] as const) {
          out.wall([side * x + tower / 2, y + deep / 2 + 0.06], [side * x - tower / 2, y + deep / 2 + 0.06], z, z + 0.35, skin);
          out.wall([side * x - tower / 2, y - deep / 2 - 0.06], [side * x + tower / 2, y - deep / 2 - 0.06], z, z + 0.35, skin);
        }
      }
    }
    // The wall over the way stands on a round arch.
    const [spring, rise, bays] = [high * 0.38, way / 2, 8];
    const under = high * 0.92;
    for (let i = 0; i < bays; i++) {
      const [a, b] = [-way / 2 + (way * i) / bays, -way / 2 + (way * (i + 1)) / bays];
      const lift = (at: number) => spring + rise * Math.sqrt(Math.max(0, 1 - (at / (way / 2)) ** 2));
      const bottom = Math.min(under - 0.5, (lift(a) + lift(b)) / 2);
      out.box((a + b) / 2, y, b - a, deep * 0.7, bottom, under, brick, ROOF);
      out.lid([[a, y + deep * 0.35], [b, y + deep * 0.35], [b, y - deep * 0.35], [a, y - deep * 0.35]], bottom, SHADE);
    }
  }
}

/** The animals on a gate's tower: on its front and on the side of the way. */
function beasts(out: Solids, side: number, x: number, y: number, tower: number, deep: number, rows: readonly number[], way: number): void {
  animals(out, [side * x + tower / 2, y + deep / 2], [side * x - tower / 2, y + deep / 2], rows, 'beasts');
  const inner = (side * way) / 2;
  if (side > 0) animals(out, [inner, y + deep / 2], [inner, y - deep / 2], rows, 'beasts');
  else animals(out, [inner, y - deep / 2], [inner, y + deep / 2], rows, 'beasts');
}

/** Terraces on arches that climb from the front to the back, with trees on each. */
function gardens(out: Solids, { width, depth, height }: Recipe, count: number, seed: number): void {
  const random = dice(seed + 31);
  const arches = tone(MATERIAL.arcade, BAKED.colour, 6, height / count);
  for (let i = 0; i < count; i++) {
    const front = depth / 2 - (depth * i) / count;
    const top = (height * (i + 1)) / count;
    const y = (front - depth / 2) / 2;
    out.box(0, y, width, front + depth / 2, i ? (height * i) / count : -1.5, top, arches, LAWN);
    const strip = depth / count;
    for (let k = 0; k < Math.round(width / 7); k++) {
      const [tx, ty, r] = [-width / 2 + 3.5 + k * 7 + (random() - 0.5) * 3, front - strip * (0.35 + random() * 0.35), 1.6 + random() * 1.5];
      out.round(tx, ty, top, top + 2.4, 0.22, 0.18, SHADE, 5);
      out.dome(tx, ty, top + 2, r, r * 1.5, LEAVES, { sides: 7, rings: 3 });
    }
  }
}
