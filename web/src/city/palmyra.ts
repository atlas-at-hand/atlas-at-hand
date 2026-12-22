// Solids for the buildings of Palmyra (palmyrene): the Temple of Bel with its stepped battlements, small temples and house
// tombs behind porches of six columns, streets between rows of columns, courts with halls around them, tower tombs, the
// stairs down to tombs under the ground, the tetrapylon, the arch that hides a bend of the street, and the theatre.
// landmarks.ts calls them. Sizes are those of the recipe in content/palmyra/landmarks.yaml, and heights count from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'palmyrene' }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** The golden limestone of the hills, new and worn, its blocks, the grey field stone of the oldest towers, and pink granite from Egypt. */
const STONE = tone(MATERIAL.plain, [226, 204, 162]);
const WORN = tone(MATERIAL.plain, [208, 180, 134]);
const BLOCKS = tone(MATERIAL.blocks, [220, 196, 152]);
const OLD_BLOCKS = tone(MATERIAL.blocks, [202, 174, 130]);
const FIELD = tone(MATERIAL.blocks, [176, 154, 120]);
const GRANITE = tone(MATERIAL.plain, [184, 138, 120]);
const FLOOR = tone(MATERIAL.terrace, [212, 194, 158]);
const DUST = tone(MATERIAL.sand, [206, 180, 136]);
const ROOF = tone(MATERIAL.plain, [190, 166, 126]);
const SHADE = tone(MATERIAL.plain, [84, 66, 48]);
const WATER = tone(MATERIAL.water, [84, 122, 120]);
const LAID = tone(MATERIAL.plain, [198, 190, 172]);

/**
 * A building of Palmyra `width` across its front and `depth` deep. `whole` is how it stood when new, `ruin` what was left of
 * it, with the share `standing` of its columns, `floor` its foundations or its rubble, and `castle` a ruin that people live in.
 */
export function palmyrene(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'bel': return bel(out, shape, look, seed);
    case 'temple': return temple(out, shape, look, seed);
    case 'street': return street(out, shape, look, seed);
    case 'court': return court(out, shape, look, seed);
    case 'tower': return tower(out, shape, look, seed);
    case 'hypogeum': return hypogeum(out, shape);
    case 'tetrapylon': return tetrapylon(out, shape, look, seed);
    case 'arch': return arch(out, shape, look, seed);
    case 'theatre': return theatre(out, shape, look, seed);
    case 'market': return market(out, shape, look, seed);
    case 'row': return row(out, shape, look, seed);
  }
}

/** A column with its base and a basket of leaves on top. A `stump` has lost its upper part. */
function pillar(out: Solids, x: number, y: number, low: number, high: number, radius: number, stone: Surface = STONE, stump = false): void {
  out.box(x, y, radius * 2.7, radius * 2.7, low - 0.6, low + radius * 0.6, stone);
  if (stump) return void out.round(x, y, low + radius * 0.6, low + high, radius, radius * 0.96, stone, 7).disc(x, y, low + high, radius * 0.96, stone, 7);
  const cap = radius * 2.4;
  out.round(x, y, low + radius * 0.6, low + high - cap, radius, radius * 0.87, stone, 7);
  out.round(x, y, low + high - cap, low + high - cap * 0.18, radius * 0.87, radius * 1.4, stone === GRANITE ? STONE : stone, 7);
  out.box(x, y, radius * 2.8, radius * 2.8, low + high - cap * 0.18, low + high, stone === GRANITE ? STONE : stone);
}

/** Battlements in steps along a ring that runs anticlockwise, one about every `gap` metres. */
function merlons(out: Solids, ring: readonly Flat[], top: number, size: number, gap: number, stone: Surface): void {
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % ring.length]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    const count = Math.max(2, Math.round(length / gap));
    for (let k = 0; k < count; k++) {
      const middle = ((k + 0.5) * length) / count;
      for (let step = 0; step < 3; step++) {
        const half = (size * (3 - step)) / 6;
        const spot = (along: number, inward: number): Flat => [a[0] + ux * along - uy * inward, a[1] + uy * along + ux * inward];
        out.prism([spot(middle - half, 0), spot(middle + half, 0), spot(middle + half, 0.5), spot(middle - half, 0.5)], top + (size * step) / 3, top + (size * (step + 1)) / 3, stone);
      }
    }
  });
}

/** Fallen blocks over a patch of ground. */
function rubble(out: Solids, width: number, depth: number, high: number, seed: number, stone: Surface = WORN): void {
  const random = dice(seed + 17);
  const count = Math.min(90, Math.round((width * depth) / 9) + 6);
  for (let i = 0; i < count; i++) {
    const [x, y] = [(random() + random() - 1) * width * 0.5, (random() + random() - 1) * depth * 0.5];
    const near = 1 - Math.max(Math.abs(x) / width, Math.abs(y) / depth) * 1.7;
    const size = 0.8 + random() * 2;
    out.box(x, y, size, size * (0.5 + random()), -1, 0.3 + high * near * (0.4 + random() * 0.6), stone);
  }
}

/** Three broad steps under a building. */
function steps(out: Solids, x: number, y: number, width: number, depth: number, high: number, stone: Surface = STONE): void {
  for (let i = 0; i < 3; i++) out.box(x, y, width + (2 - i) * 1.1, depth + (2 - i) * 1.1, i === 0 ? -4 : 0, (high * (i + 1)) / 3, stone);
}

/** Walls with flat pilasters and tall windows, seen from outside and inside, without a roof if `open`. */
function cella(out: Solids, x: number, y: number, width: number, depth: number, low: number, high: number, open: boolean, stone: Surface): void {
  const ring = rectangle(x, y, width, depth);
  const thick = 1.4;
  if (open) {
    for (const [cx, cy, w, d] of [[x - width / 2 + thick / 2, y, thick, depth], [x + width / 2 - thick / 2, y, thick, depth], [x, y - depth / 2 + thick / 2, width - 2 * thick, thick]] as const) out.box(cx, cy, w, d, low, high, stone);
    const side = width / 2 - thick - 2.2;
    for (const flank of side > 0.5 ? [-1, 1] : []) out.box(x + flank * (2.2 + side / 2), y + depth / 2 - thick / 2, side, thick, low, high, stone);
    out.box(x, y + depth / 2 - thick / 2, Math.min(4.4, width - 2 * thick), thick, low + (high - low) * 0.7, high, stone);
  } else {
    out.prism(ring, low, high, stone);
    out.wall([x + 1.9, y + depth / 2 + 0.06], [x - 1.9, y + depth / 2 + 0.06], low, low + (high - low) * 0.62, SHADE);
  }
  const count = Math.max(2, Math.round(depth / 4.5));
  for (const flank of [-1, 1]) {
    for (let i = 0; i <= count; i++) out.box(x + flank * (width / 2 + 0.12), y + (i / count - 0.5) * (depth - 1), 0.35, 0.9, low, high, stone);
    const at = x + flank * (width / 2 + 0.08);
    const [from, to]: [number, number] = flank > 0 ? [y - 0.8, y + 0.8] : [y + 0.8, y - 0.8];
    out.wall([at, from], [at, to], low + (high - low) * 0.52, low + (high - low) * 0.78, SHADE);
  }
}

/**
 * The Temple of Bel. Its long side is its front, with the door off the middle, and columns stand all around it under a beam
 * with stepped battlements. In 2015 it was blown up, and only the frame of the door is left over the podium.
 */
function bel(out: Solids, { width, depth, height, standing = 0.2 }: Recipe, look: Look, seed: number): void {
  const [base, high] = [2.2, height * 0.74];
  const [w, d] = [width - 2.4, depth - 2.4];
  const [long, short] = [15, 8];
  const door = w * 0.1;
  const radius = high / 19;
  steps(out, 0, 0, width, depth, base, look === 'whole' ? STONE : WORN);
  // The ramp before the door.
  out.box(door, depth / 2 + 5, 12, 10, -2, base * 0.6, FLOOR).box(door, depth / 2 + 1.5, 10, 3, -2, base, FLOOR);
  const frame = (stone: Surface) => {
    const [y, tall] = [d / 2, height * 0.86];
    for (const side of [-1, 1]) out.box(door + side * 3.3, y, 1.9, 2, base, tall, stone);
    out.box(door, y, 8.5, 2, tall - 2.6, tall, stone);
  };
  if (look === 'floor') {
    out.box(0, 0, width * 0.94, depth * 0.94, base, base + 0.1, DUST);
    rubble(out, width * 0.9, depth * 0.8, 3.8, seed);
    return frame(WORN);
  }
  const broken = look !== 'whole';
  const stone = broken ? WORN : STONE;
  const [roomWide, roomDeep] = [w - (w / (long - 1)) * 2.2, d - (d / (short - 1)) * 2.4];
  const spots: [number, number, number][] = [];
  for (let i = 0; i < long; i++) for (const side of [-1, 1]) spots.push([(i / (long - 1) - 0.5) * w, (side * d) / 2, side < 0 ? Math.abs(i / (long - 1) - 0.35) : 2 + i]);
  for (let i = 1; i < short - 1; i++) for (const side of [-1, 1]) spots.push([(side * w) / 2, (i / (short - 1) - 0.5) * d, 1 + i]);
  // The columns of the back stood the longest.
  const kept = broken ? [...spots].sort((a, b) => a[2] - b[2]).slice(0, Math.round(spots.length * standing)) : spots;
  for (const [x, y] of kept) {
    // Before the door there are no columns but the frame of the gate.
    if (y > 0 && Math.abs(x - door) < 4) continue;
    pillar(out, x, y, base, high, radius, stone);
    if (broken && kept.some(([a, b]) => b === y && y < 0 && Math.abs(a - x - w / (long - 1)) < 0.1)) out.box(x + w / (long - 1) / 2, y, w / (long - 1) + radius * 2, radius * 2.2, base + high, base + high + height * 0.09, stone);
  }
  const top = base + high;
  const room = height * (broken ? 0.82 : 0.86);
  const walls: [number, number, number, number][] = [[0, -roomDeep / 2 + 0.9, roomWide, 1.8], [-roomWide / 2 + 0.9, 0, 1.8, roomDeep], [roomWide / 2 - 0.9, 0, 1.8, roomDeep]];
  const [left, right] = [door - 3 + roomWide / 2, roomWide / 2 - door - 3];
  walls.push([-roomWide / 2 + left / 2, roomDeep / 2 - 0.9, left, 1.8], [roomWide / 2 - right / 2, roomDeep / 2 - 0.9, right, 1.8]);
  for (const [x, y, a, b] of walls) out.box(x, y, a, b, base, room, broken ? OLD_BLOCKS : BLOCKS);
  out.box(door, roomDeep / 2 - 0.9, 6, 1.8, base + (room - base) * 0.75, room, broken ? OLD_BLOCKS : BLOCKS);
  frame(stone);
  if (broken) {
    // People lived around it, and its hall was their mosque under a flat roof.
    if (look === 'castle') out.lid(rectangle(0, 0, roomWide, roomDeep), room - 1, ROOF);
    else out.lid(rectangle(0, 0, roomWide, roomDeep), base + 0.2, FLOOR);
    return;
  }
  out.box(0, 0, w + radius * 3, d + radius * 3, top, top + height * 0.1, STONE, ROOF);
  merlons(out, rectangle(0, 0, w + radius * 3, d + radius * 3), top + height * 0.1, height * 0.1, 3.4, STONE);
}

/** A temple or a house tomb behind a porch of columns under a gable. With `around` the columns go around it. */
function temple(out: Solids, { width, depth, height, columns = 6, around, base = 1, standing = 1 }: Recipe, look: Look, seed: number): void {
  const [high, radius] = [height, height / 19];
  const stone = look === 'whole' ? STONE : WORN;
  steps(out, 0, 0, width, depth, base, stone);
  if (look === 'floor') return void rubble(out, width * 0.9, depth * 0.9, height * 0.3 + 0.6, seed);
  const [w, d] = [width - radius * 3, depth - radius * 3];
  const gap = w / (columns - 1);
  const porch = Math.min(depth * 0.3, gap * 1.6);
  const spots: Flat[] = Array.from({ length: columns }, (_, i): Flat => [(i / (columns - 1) - 0.5) * w, d / 2]);
  if (around) {
    const along = Math.max(3, Math.round(d / gap));
    for (let j = 1; j <= along; j++) for (const side of [-1, 1]) spots.push([(side * w) / 2, d / 2 - (j * d) / along]);
    for (let i = 1; i < columns - 1; i++) spots.push([(i / (columns - 1) - 0.5) * w, -d / 2]);
  }
  const broken = look !== 'whole';
  const random = dice(seed + 3);
  spots.forEach(([x, y]) => {
    if (!broken || random() < standing) pillar(out, x, y, base, high, radius, stone);
    else pillar(out, x, y, base, high * (0.08 + random() * 0.3), radius, stone, true);
  });
  const [roomWide, back, front] = around ? [w - gap * 1.8, -d / 2 + gap, d / 2 - gap * 1.4] : [w + radius, -depth / 2 + 0.4, d / 2 - porch];
  const beam = high * 0.17;
  if (broken && standing < 0.6) ragged(out, rectangle(0, (front + back) / 2, roomWide, front - back), base, base + high * 0.6, OLD_BLOCKS, 1, seed + 5);
  else cella(out, 0, (front + back) / 2, roomWide, front - back, base, base + high, broken, stone);
  if (broken) {
    if (standing >= 0.6) out.box(0, d / 2, w + radius * 3, radius * 2.3, base + high, base + high + beam, stone);
    return;
  }
  out.box(0, 0, w + radius * 3, d + radius * 3, base + high, base + high + beam, STONE, null);
  out.gable(0, 0, w + radius * 3, d + radius * 3, base + high + beam, w * 0.19, ROOF, STONE, radius);
}

/**
 * A street between two rows of columns with roofed walks behind them, along its depth. `street` is the way between the rows
 * and `walk` how deep each walk is. The ground rises by `slope` metres from its front to its back. `laid` leaves the way
 * between the rows unpaved, as most of Palmyra's was, for camels.
 */
function street(out: Solids, { width, depth, height, street: way = width * 0.5, walk = 6, spacing = 3.4, slope = 0, standing = 0.4 }: Recipe, look: Look, seed: number): void {
  const count = Math.max(2, Math.round(depth / spacing));
  const radius = height / 20;
  const beam = height * 0.13;
  const random = dice(seed + 7);
  const ground = (y: number) => (-y / depth) * slope;
  const piece = depth / count;
  for (const side of [-1, 1]) {
    const x = side * (way / 2 + radius);
    const wall = side * (way / 2 + walk);
    let row = 0.5;
    let before = false;
    for (let i = 0; i <= count; i++) {
      const y = depth / 2 - i * piece;
      const z = ground(y);
      if (look === 'whole') {
        pillar(out, x, y, z, height, radius);
        // The brackets halfway up held statues of bronze.
        if (i % 2 === 0) out.box(x - side * (radius + 0.35), y, 0.8, 0.7, z + height * 0.62, z + height * 0.67, STONE);
        if (i % 2 === 0 && random() < 0.4) out.box(x - side * (radius + 0.4), y, 0.45, 0.5, z + height * 0.67, z + height * 0.67 + 1.7, SHADE);
      } else {
        // Whole stretches stand and others lie, so chance walks along the row.
        row = Math.min(1, Math.max(0, row + (random() - 0.5) * 0.36));
        const up = look === 'ruin' && row < standing;
        if (up) pillar(out, x, y, z, height, radius, WORN);
        else if (random() < 0.45) pillar(out, x, y, z, height * (0.06 + random() * 0.22), radius, WORN, true);
        else if (random() < 0.3) out.box(x + (random() - 0.5) * 6, y, 0.95, 2 + random() * 3, z - 0.3, z + 0.75, WORN);
        if (up && before) beamed(out, x, y + piece / 2, piece + radius * 2, radius * 2.2, z + height, z + height + beam, WORN);
        before = up;
      }
    }
    if (look !== 'whole') continue;
    // The beam, the roof of the walk, and the wall of shops behind it, in short lengths that follow the ground.
    const parts = Math.max(1, Math.round(depth / 24));
    for (let k = 0; k < parts; k++) {
      const [y0, y1] = [depth / 2 - (k * depth) / parts, depth / 2 - ((k + 1) * depth) / parts];
      const z = ground((y0 + y1) / 2);
      const middle = (y0 + y1) / 2;
      const long = y0 - y1;
      beamed(out, x, middle, long, radius * 2.4, z + height, z + height + beam, STONE);
      const inner = Math.min(Math.abs(x), Math.abs(wall));
      out.box((x + wall) / 2, middle, Math.abs(wall) - inner, long, z + height + beam * 0.2, z + height + beam * 0.6, STONE, ROOF);
      out.box((x + wall) / 2, middle, Math.abs(wall) - inner, long, z - 2, z + 0.35, FLOOR);
      out.box(wall + side * 0.5, middle, 1, long, z - 2, z + height + beam * 0.4, BLOCKS);
      const doors = Math.max(1, Math.round(long / 5.5));
      for (let j = 0; j < doors; j++) {
        const y = y1 + ((j + 0.5) * long) / doors;
        const [from, to] = side > 0 ? [y + 1.2, y - 1.2] : [y - 1.2, y + 1.2];
        out.wall([wall - side * 0.06, from], [wall - side * 0.06, to], z + 0.35, z + 3.6, SHADE);
      }
    }
  }
}

function beamed(out: Solids, x: number, y: number, long: number, wide: number, low: number, high: number, stone: Surface): void {
  out.box(x, y, wide, long, low, high, stone);
}

/**
 * A court behind a wall with halls of columns along its sides: the precinct of a temple, the agora, a market or the yard of the
 * baths. `walk` is how deep the halls are, `rows` how many rows of columns they have, and `gate` how wide the porch before the
 * front is. `pool` is a basin of water in the middle, and `sides` names which sides have halls.
 */
function court(out: Solids, { width, depth, height, walk = 8, rows = 1, gate = 0, pool, spacing = 4, standing = 0.15, base = 0, doors = 1, wall: rise = height * 1.15, plain }: Recipe, look: Look, seed: number): void {
  const stone = look === 'whole' ? STONE : WORN;
  const random = dice(seed + 9);
  const [w, d] = [width / 2, depth / 2];
  out.lid(rectangle(0, 0, width - 1, depth - 1), base + 0.25, look === 'whole' ? FLOOR : DUST);
  if (base) out.box(0, 0, width, depth, -4, base, look === 'whole' ? BLOCKS : OLD_BLOCKS, null);
  if (look === 'floor') ragged(out, rectangle(0, 0, width, depth), base, base + Math.min(1.6, height * 0.3), OLD_BLOCKS, 1.1, seed + 13);
  else {
    const ring = rectangle(0, 0, width, depth);
    ring.forEach((a, i) => {
      const b = ring[(i + 1) % 4]!;
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
      const run = (from: number, to: number, high: number) => {
        const spot = (along: number, inward: number): Flat => [a[0] + ux * along - uy * inward, a[1] + uy * along + ux * inward];
        out.prism([spot(from, 0), spot(to, 0), spot(to, 1.2), spot(from, 1.2)], base - 2, base + high, look === 'whole' ? BLOCKS : OLD_BLOCKS);
      };
      // The front has its doors: a wide one in the middle and smaller ones beside it.
      const holes = i === 2 ? Array.from({ length: doors }, (_, k) => [length / 2 + (k - (doors - 1) / 2) * 9, k === (doors - 1) / 2 ? 2.6 : 1.5] as const) : [];
      let at = 0;
      for (const [middle, half] of holes) {
        run(at, middle - half, rise);
        at = middle + half;
      }
      if (look === 'ruin' && !plain) {
        // Its wall stands to different heights.
        const parts = Math.max(2, Math.round((length - at) / 24));
        for (let k = 0; k < parts; k++) run(at + ((length - at) * k) / parts, at + ((length - at) * (k + 1)) / parts, rise * (0.35 + random() * 0.65));
      } else run(at, length, rise);
      if (plain) return;
      // Flat pilasters outside, as on the wall around Bel.
      const count = Math.round(length / 9);
      for (let k = 1; k < count; k++) {
        const middle = (k * length) / count;
        if (holes.some(([hole, half]) => Math.abs(hole - middle) < half + 1) || (look === 'ruin' && random() < 0.4)) continue;
        const spot = (along: number, away: number): Flat => [a[0] + ux * along + uy * away, a[1] + uy * along - ux * away];
        out.prism([spot(middle - 0.6, 0.4), spot(middle + 0.6, 0.4), spot(middle + 0.6, 0), spot(middle - 0.6, 0)], base - 1, base + rise * (look === 'whole' ? 0.98 : 0.4), stone);
      }
    });
  }
  const radius = height / 20;
  const hall = (from: Flat, to: Flat, inward: Flat) => {
    const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const count = Math.max(2, Math.round(length / spacing));
    for (let r = 1; r <= rows; r++) {
      const away = (walk * r) / rows;
      let row = 0.5;
      for (let i = 0; i <= count; i++) {
        const [x, y] = [from[0] + ((to[0] - from[0]) * i) / count + inward[0] * away, from[1] + ((to[1] - from[1]) * i) / count + inward[1] * away];
        if (Math.abs(x) > w - walk + 0.1 && Math.abs(y) > d - walk + 0.1 && r === rows) continue;
        row = Math.min(1, Math.max(0, row + (random() - 0.5) * 0.4));
        if (look === 'whole') pillar(out, x, y, base, height, radius);
        else if (look !== 'floor' && row < standing) pillar(out, x, y, base, height, radius, WORN);
        else if (random() < 0.35) pillar(out, x, y, base, height * (0.05 + random() * 0.15), radius, WORN, true);
      }
    }
    if (look !== 'whole') return;
    const roof: Flat[] = [from, to, [to[0] + inward[0] * (walk + radius), to[1] + inward[1] * (walk + radius)], [from[0] + inward[0] * (walk + radius), from[1] + inward[1] * (walk + radius)]];
    out.prism(roof, base + height, base + height * 1.12, STONE, ROOF);
  };
  if (walk > 0) {
    hall([-w, -d], [w, -d], [0, 1]);
    hall([w, -d], [w, d], [-1, 0]);
    hall([w, d], [-w, d], [0, -1]);
    hall([-w, d], [-w, -d], [1, 0]);
  }
  if (pool) {
    out.box(0, 0, pool[0] + 2, pool[1] + 2, base - 1, base + 0.6, stone, FLOOR);
    out.lid(rectangle(0, 0, pool[0], pool[1]), base + 0.65, look === 'whole' ? WATER : DUST);
  }
  if (gate && look !== 'floor') {
    // The porch with its stair, eight columns under a gable.
    const [deep, tall] = [9, height * 1.12];
    steps(out, 0, d + deep / 2 + 3, gate, deep, Math.max(1.4, base), stone);
    const low = Math.max(1.4, base);
    if (look === 'whole') {
      for (let i = 0; i < 8; i++) if (i !== 3 && i !== 4) pillar(out, (i / 7 - 0.5) * (gate - 2), d + deep, low, tall, tall / 19);
      for (const side of [-1, 1]) pillar(out, side * gate * 0.08, d + deep, low, tall, tall / 17);
      out.box(0, d + deep / 2, gate, deep + 2, low + tall, low + tall * 1.12, STONE, null).gable(0, d + deep / 2, gate, deep + 2, low + tall * 1.12, gate * 0.13, ROOF, STONE, 0.4);
    }
    for (const side of [-1, 1]) out.box(side * (gate / 2 - 2), d + 1.6, 4, 3.2, base - 2, low + tall * (look === 'whole' ? 1 : 0.8), look === 'whole' ? BLOCKS : OLD_BLOCKS);
  }
}

/** A tomb of several floors, each side a little narrower at the top, on a stepped foot. A niche with a couch looks from its front. */
function tower(out: Solids, { width, height, plain }: Recipe, look: Look, seed: number): void {
  const stone = plain ? FIELD : look === 'whole' ? BLOCKS : OLD_BLOCKS;
  const r = width / 2;
  if (look === 'floor') {
    ragged(out, rectangle(0, 0, width * 1.1, width * 1.1), 0, 2.2, stone, 1.4, seed + 1);
    return rubble(out, width * 1.9, width * 1.9, Math.min(3.2, height * 0.16), seed, stone);
  }
  const foot = Math.min(3, height * 0.17);
  for (let i = 0; i < 3; i++) out.box(0, 0, width * (1.24 - i * 0.07), width * (1.24 - i * 0.07), i === 0 ? -5 : 0, (foot * (i + 1)) / 3, stone);
  const [top, narrow] = [look === 'ruin' ? height * (0.55 + dice(seed)() * 0.3) : height, 0.93];
  const share = (z: number) => 1 - ((1 - narrow) * (z - foot)) / (height - foot);
  const [a, b] = [rectangle(0, 0, width, width), rectangle(0, 0, width * share(top), width * share(top))];
  a.forEach((p, i) => {
    const j = (i + 1) % 4;
    out.quad([...p, foot], [...a[j]!, foot], [...b[j]!, top], [...b[i]!, top], stone, [[0, 0], [width, 0], [width, top - foot], [0, top - foot]]);
  });
  out.lid(b, top - 0.3, ROOF);
  const face = (z: number) => r * share(z) + 0.08;
  // Its door, with the frame around it.
  out.box(0, face(foot + 1.5), 2.6, 0.3, foot - 0.5, foot + 3.2, look === 'whole' ? STONE : WORN);
  out.wall([0.75, face(foot + 1.5) + 0.2], [-0.75, face(foot + 1.5) + 0.2], foot - 0.4, foot + 2.4, SHADE);
  if (look === 'ruin') {
    const random = dice(seed + 2);
    for (let i = 0; i < 6; i++) out.box((random() - 0.5) * width * 0.8, (random() - 0.5) * width * 0.8, 1.6, 1.4, top - 0.4, top + random() * 1.7, stone);
    return;
  }
  if (height > 11 && !plain) {
    // The balcony with the owner on his couch, under an arch.
    const z = height * 0.52;
    out.box(0, face(z) + 0.3, 3.6, 0.8, z - 0.5, z, STONE).wall([1.3, face(z) + 0.04], [-1.3, face(z) + 0.04], z, z + 2.3, SHADE);
    out.box(0, face(z) + 0.2, 2.2, 0.5, z, z + 0.8, STONE).box(0, face(z) + 0.2, 3.5, 0.6, z + 2.3, z + 2.8, STONE);
  }
  for (const flank of [-1, 1]) for (const z of [height * 0.4, height * 0.62, height * 0.82]) {
    const x = flank * (r * share(z) + 0.05);
    const [from, to] = flank > 0 ? [-0.25, 0.25] : [0.25, -0.25];
    out.wall([x, from], [x, to], z, z + 1, SHADE);
  }
  out.box(0, 0, width * narrow + 0.9, width * narrow + 0.9, top - 0.9, top, look === 'whole' ? STONE : WORN);
}

/** A tomb under the ground: a stair cut into the rock, down to a door of stone. Only the way in shows. */
function hypogeum(out: Solids, { width, depth }: Recipe): void {
  const count = 8;
  // Low walls hold the sand back on three sides.
  for (const side of [-1, 1]) out.box((side * (width + 0.8)) / 2, 0, 0.8, depth, -1, 0.9, WORN);
  out.box(0, -depth / 2 - 0.4, width + 1.6, 0.8, -1, 1.3, WORN);
  for (let i = 0; i < count; i++) {
    const shade = 1 - (i / count) * 0.62;
    const colour = [LAID.colour[0] * shade, LAID.colour[1] * shade * 0.97, LAID.colour[2] * shade * 0.92].map(Math.round) as unknown as Surface['colour'];
    out.box(0, depth / 2 - ((i + 0.5) * depth) / count, width, depth / count, -1, 0.42 - i * 0.03, { ...LAID, colour });
  }
  out.box(0, -depth / 2 + 0.3, width * 0.7, 0.5, 0, 1.1, STONE).wall([width * 0.2, -depth / 2 + 0.6], [-width * 0.2, -depth / 2 + 0.6], 0.2, 0.95, SHADE);
}

/** Four groups of four granite columns, each group on a foot and under a roof of its own, with a statue between the columns. */
function tetrapylon(out: Solids, { width, height, standing = 1, granite }: Recipe, look: Look, seed: number): void {
  const [side, foot, high] = [width * 0.27, height * 0.16, height * 0.62];
  const at = width / 2 - side / 2 - 0.8;
  const random = dice(seed + 4);
  steps(out, 0, 0, width, width, 0.9, WORN);
  const groups: Flat[] = [[at, at], [-at, at], [-at, -at], [at, -at]];
  groups.forEach(([x, y], i) => {
    out.box(x, y, side, side, 0.9, 0.9 + foot, WORN);
    const whole = i < Math.round(standing * 4);
    const reach = side / 2 - 0.75;
    for (const [dx, dy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) {
      const [px, py] = [x + dx * reach, y + dy * reach];
      if (whole) pillar(out, px, py, 0.9 + foot, high, high / 19, granite ? GRANITE : STONE);
      else if (standing > 0 || (dx === 1 && dy === 1 && i === 0)) {
        // One old column stood alone until the others were set up again.
        const one = dx === 1 && dy === 1 && i === 0;
        pillar(out, px, py, 0.9 + foot, one ? high : high * (0.1 + random() * 0.2), high / 19, GRANITE, !one);
      }
    }
    if (whole) {
      out.box(x, y, side * 1.05, side * 1.05, 0.9 + foot + high, height * 0.97, STONE).box(x, y, side * 1.2, side * 1.2, height * 0.93, height, STONE);
      out.box(x, y, 1.5, 1.5, 0.9 + foot, 0.9 + foot + 1.6, STONE);
      if (look === 'whole') out.round(x, y, 0.9 + foot + 1.6, 0.9 + foot + 4.4, 0.55, 0.3, SHADE, 7);
    } else rubble(out, 0.1, 0.1, 0.1, seed + i);
  });
  if (standing < 1) rubble(out, width * 0.9, width * 0.9, 2.2, seed + 8);
}

/**
 * The arch where the street bends: two fronts of three gates each, `bend` degrees apart, so that it looks square to both
 * streets. The front looks along the first street, and the back, turned by the bend, along the second.
 */
function arch(out: Solids, { width, depth, height, bend = 30, standing = 1 }: Recipe, look: Look, seed: number): void {
  const stone = look === 'whole' ? STONE : WORN;
  const turn = (bend * Math.PI) / 180 / 2;
  const main = width * 0.36;
  const small = width * 0.14;
  const pier = (width - main - 2 * small) / 4;
  // The edges of its piers from left to right.
  const edges = [0, pier, pier + small, 2 * pier + small, 2 * pier + small + main, 3 * pier + small + main, 3 * pier + 2 * small + main, width].map((v) => v - width / 2);
  const spot = (x: number, back: boolean): Flat => {
    const a = back ? -turn : turn;
    return [x * Math.cos(a), (back ? -1 : 1) * (depth / 2) + x * Math.sin(a) * (back ? 1 : -1)];
  };
  const body = (from: number, to: number, low: number, high: number) => out.prism([spot(from, true), spot(to, true), spot(to, false), spot(from, false)], low, high, stone);
  if (look === 'floor') {
    // Its two middle piers are all that stands since 2015.
    body(edges[2]!, edges[3]!, -2, height * 0.42);
    body(edges[4]!, edges[5]!, -2, height * 0.5);
    body(edges[0]!, edges[1]!, -2, height * 0.16);
    return rubble(out, width * 1.2, depth * 2.4, 3, seed);
  }
  for (let i = 0; i < 8; i += 2) body(edges[i]!, edges[i + 1]!, -2, height * (i === 0 || i === 6 ? 0.55 : 0.62));
  const vault = (from: number, to: number, spring: number, crown: number) => {
    // The stone over an opening, in steps along the curve of its arch.
    const [middle, half] = [(from + to) / 2, (to - from) / 2];
    for (let k = 0; k < 8; k++) {
      const [x0, x1] = [from + ((to - from) * k) / 8, from + ((to - from) * (k + 1)) / 8];
      const away = Math.abs((x0 + x1) / 2 - middle) / half;
      const low = spring + half * Math.sqrt(1 - away * away);
      const ring = [spot(x0, true), spot(x1, true), spot(x1, false), spot(x0, false)];
      out.prism(ring, low, crown, stone);
      out.lid([...ring].reverse(), low, stone);
    }
  };
  vault(edges[1]!, edges[2]!, height * 0.32, height * 0.55);
  vault(edges[5]!, edges[6]!, height * 0.32, height * 0.55);
  vault(edges[3]!, edges[4]!, height * 0.46, height * (look === 'whole' ? 0.84 : 0.8));
  if (look === 'whole') {
    body(edges[2]!, edges[3]!, height * 0.62, height * 0.84);
    body(edges[4]!, edges[5]!, height * 0.62, height * 0.84);
    body(edges[2]!, edges[5]!, height * 0.84, height);
    for (const [from, to] of [[0, 2], [5, 7]] as const) body(edges[from]!, edges[to]!, height * 0.55, height * 0.62);
  } else if (standing < 1) rubble(out, width, depth * 2, 1.6, seed);
}

/** The theatre: a half ring of seats behind a round floor, and the wall of its stage with doors, niches and columns. */
function theatre(out: Solids, { width, height, stage = [46, 10, 9], standing = 1 }: Recipe, look: Look, seed: number): void {
  const [r, inner] = [width / 2, 11.8];
  const broken = look !== 'whole';
  const stone = broken ? WORN : STONE;
  const range = [178, 362] as const;
  const seats: Surface = { material: MATERIAL.seats, colour: stone.colour, a: 1, b: 1 };
  if (look === 'grass') {
    // Sand filled it up to the lintels of the stage.
    out.round(0, 0, 1.2, 1.2, r * 0.7, 0.1, DUST, 30, range).round(0, 0, -1, 1.2, r, r * 0.7, DUST, 30, range);
  } else {
    out.disc(0, 0, 0.3, inner, FLOOR, 28);
    // Twelve rows of seats, and the ground behind them where upper rows were planned and never built.
    out.round(0, 0, height, 1.2, r, inner, seats, 36, range).round(0, 0, 0.3, 1.2, inner, inner, stone, 36, range).round(0, 0, -3, height, r, r, broken ? OLD_BLOCKS : BLOCKS, 36, range);
    for (const a of [Math.PI, 0]) {
      const c = Math.cos(a);
      out.quad([c * inner, 0.3, -3], [c * r, 0.3, -3], [c * r, 0.3, height], [c * inner, 0.3, 1.2], stone).quad([c * r, 0.3, -3], [c * inner, 0.3, -3], [c * inner, 0.3, 1.2], [c * r, 0.3, height], stone);
    }
  }
  const [wide, deep, high] = stage;
  const y = inner + 2;
  out.box(0, y + deep / 2, wide, deep, -2, 1.3, stone);
  const top = look === 'whole' ? high * 1.5 : high;
  const front = y + deep;
  // The wall steps back at the great door in the middle, which was blown up in 2017.
  const parts: [number, number, number][] = [[-wide * 0.38, wide * 0.24, 0], [-wide * 0.17, wide * 0.18, 1.6], [0, wide * 0.16, 3.4], [wide * 0.17, wide * 0.18, 1.6], [wide * 0.38, wide * 0.24, 0]];
  const random = dice(seed + 6);
  parts.forEach(([x, w, back], i) => {
    const gone = standing < 1 && i === 2;
    const tall = gone ? 1.6 : broken ? top * (0.75 + random() * 0.25) : top;
    out.box(x, front + back, w, 1.6, -2, tall, stone);
    if (gone) return void rubble(out, 0.1, 0.1, 0.1, seed);
    out.wall([x - 1.1, front + back - 0.86], [x + 1.1, front + back - 0.86], 1.3, Math.min(tall, high) * 0.62, SHADE);
    for (const side of [-1, 1]) for (const part of w > 7 ? [0.4, 0.22] : [0.4]) if (!broken || random() < 0.7) pillar(out, x + side * w * part, front + back - 2, 1.3, high * 0.66, high * 0.66 / 18, stone);
    out.box(x, front + back - 1.5, w, 2, 1.3 + high * 0.66, 1.3 + high * 0.78, stone);
  });
  if (standing < 1) {
    const kept = out.shift(0, front + 1, 0);
    rubble(out, wide * 0.4, 9, 2.4, seed + 21);
    kept();
  }
}

/** A row of columns across the front with a beam on top, before a gate or a fountain. The wall behind it is there if `wall` says how high. */
function row(out: Solids, { width, depth, height, columns = 4, base = 0.6, wall, granite, standing = 1 }: Recipe, look: Look, seed: number): void {
  const whole = look === 'whole';
  const stone = granite ? GRANITE : whole ? STONE : WORN;
  const radius = granite ? height / 19.2 : height / 19;
  const random = dice(seed + 11);
  out.box(0, 0, width, depth, -2, base, whole ? FLOOR : WORN);
  for (let i = 0; i < columns; i++) {
    const x = (i / (columns - 1) - 0.5) * (width - radius * 4);
    if (whole || random() < standing) pillar(out, x, depth / 2 - radius * 2, base, height, radius, stone);
    else pillar(out, x, depth / 2 - radius * 2, base, height * (0.08 + random() * 0.2), radius, stone, true);
  }
  if (whole) out.box(0, depth / 2 - radius * 2, width, radius * 2.6, base + height, base + height * 1.13, STONE);
  if (!wall) return;
  if (!whole) return ragged(out, rectangle(0, -depth / 2 + 0.8, width, 1.6), 0, wall * 0.4, OLD_BLOCKS, 0.8, seed + 2);
  out.box(0, -depth / 2 + 0.8, width, 1.6, 0, wall, BLOCKS);
  // Niches with statues, and the basin before them.
  for (let i = 0; i < 5; i++) {
    const x = (i / 4 - 0.5) * width * 0.78;
    out.wall([x + 0.9, -depth / 2 + 1.65], [x - 0.9, -depth / 2 + 1.65], base + 1.4, base + 4.2, SHADE);
  }
  out.lid(rectangle(0, -depth / 6, width * 0.8, depth * 0.3), base + 0.1, WATER);
}

/** A row of small shops of reused stone along a lane, as the Umayyads built them into the great street. */
function market(out: Solids, { width, depth, height, rows = 2 }: Recipe, look: Look, seed: number): void {
  const count = Math.max(2, Math.round(depth / 5));
  const deep = Math.min(5, width / 2.6);
  for (let r = 0; r < rows; r++) {
    const side = r % 2 ? 1 : -1;
    const x = rows === 1 ? 0 : side * (width / 2 - deep / 2);
    if (look !== 'whole') {
      ragged(out, rectangle(x, 0, deep, depth), 0, look === 'floor' ? 0.8 : 1.4, OLD_BLOCKS, 0.7, seed + r);
      for (let i = 1; i < count; i++) out.box(x, (i / count - 0.5) * depth, deep, 0.6, -1, 0.5 + ((seed + i * 7) % 5) * 0.12, OLD_BLOCKS);
      continue;
    }
    out.box(x, 0, deep, depth, -2, height, OLD_BLOCKS, ROOF);
    const face = x - side * (deep / 2 + 0.05);
    for (let i = 0; i < count; i++) {
      const y = ((i + 0.5) / count - 0.5) * depth;
      const [from, to] = side > 0 ? [y + 1.1, y - 1.1] : [y - 1.1, y + 1.1];
      out.wall([face, from], [face, to], 0, height * 0.7, SHADE);
    }
  }
}
