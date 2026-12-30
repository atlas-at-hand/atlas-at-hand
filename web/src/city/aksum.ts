// Solids for the monuments of Aksum (aksumite): stelae carved as tall houses, whole or fallen, fields of plain ones, mansions of stone
// and timber around a pavilion with four towers, the five-aisled church and the smaller ones on its platform, tombs, and rows of
// thrones, and square rooms around a yard. landmarks.ts calls them. Sizes are those of the recipe in content/aksum/landmarks.yaml, and heights count from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'aksumite' }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** The grey syenite of the hills, dressed and rough, and the dark of its carved windows. */
const STONE = tone(MATERIAL.plain, [158, 154, 144]);
const CARVED = tone(MATERIAL.plain, [174, 170, 159]);
const ROUGH = tone(MATERIAL.plain, [136, 130, 118]);
const SHADE = tone(MATERIAL.plain, [66, 60, 54]);
/** Walls of field stones in clay between beams of wood, the ends of the beams, and flat roofs of earth. */
const WALL = tone(MATERIAL.bands, [178, 158, 128], 4, 3.2);
const RUBBLE = tone(MATERIAL.blocks, [150, 136, 114]);
const BEAM = tone(MATERIAL.plain, [112, 82, 58]);
const EARTH = tone(MATERIAL.terrace, [172, 150, 118]);
const FLOOR = tone(MATERIAL.terrace, [178, 166, 146]);
const THATCH = tone(MATERIAL.thatch, [152, 130, 90]);
const OCHRE = tone(MATERIAL.blocks, [190, 164, 122]);
const WHITE = tone(MATERIAL.plain, [226, 216, 196]);

/** A monument of Aksum `width` across its front and `depth` deep. */
export function aksumite(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'stela': return stela(out, shape);
    case 'fallen': return fallen(out, shape, seed);
    case 'field': return field(out, shape, seed);
    case 'palace': return palace(out, shape, look, seed);
    case 'basilica': return basilica(out, shape, look, seed);
    case 'zion': return zion(out, shape, look, seed);
    case 'tombs': return tombs(out, shape, look, seed);
    case 'slab': return slab(out, shape, seed);
    case 'door': return door(out, shape, look, seed);
    case 'thrones': return thrones(out, shape, look);
    case 'rooms': return rooms(out, shape, look, seed);
  }
}

/** The round head of a stela, from its shoulders at `low`: a half disc across the front, as thick as the stone. */
function head(out: Solids, x: number, y: number, width: number, depth: number, low: number, rise: number, surface: Surface): void {
  const rim = Array.from({ length: 9 }, (_, i): Flat => [x + (width / 2) * Math.cos((i * Math.PI) / 8), low + rise * Math.sin((i * Math.PI) / 8)]);
  for (let i = 0; i < 8; i++) {
    const [[ax, az], [bx, bz]] = [rim[i]!, rim[i + 1]!];
    out.quad([ax, y - depth / 2, az], [ax, y + depth / 2, az], [bx, y + depth / 2, bz], [bx, y - depth / 2, bz], surface);
    out.triangle([x, y + depth / 2, low], [bx, y + depth / 2, bz], [ax, y + depth / 2, az], surface);
    out.triangle([x, y - depth / 2, low], [ax, y - depth / 2, az], [bx, y - depth / 2, bz], surface);
  }
}

/** One stone standing upright. With `storeys` it is carved as a house of so many floors, with a false door, windows and the round ends of beams. */
function stela(out: Solids, { width, depth, height, storeys = 0 }: Recipe): void {
  const rise = width * 0.46;
  const body = height - rise;
  if (!storeys) {
    const [low, high] = [rectangle(0, 0, width, depth), rectangle(0, 0, width * 0.86, depth * 0.86)];
    low.forEach((a, i) => out.quad([...a, -1.5], [...low[(i + 1) % 4]!, -1.5], [...high[(i + 1) % 4]!, body], [...high[i]!, body], STONE));
    return head(out, 0, 0, width * 0.86, depth * 0.86, body, rise, STONE);
  }
  out.box(0, 0, width * 2, depth * 2.6, -1, 0.35, STONE);
  const floor = body / storeys;
  for (let i = 0; i < storeys; i++) {
    const share = 1 - (0.2 * i) / storeys;
    const [w, d, low, high] = [width * share, depth * share, i ? floor * i : -2, floor * (i + 1)];
    out.box(0, 0, w * 0.94, d * 0.9, low, high, STONE);
    // The corners stand out, as those of a real house in Aksum did.
    for (const x of [-1, 1]) for (const y of [-1, 1]) out.box(x * w * 0.4, y * d * 0.36, w * 0.2, d * 0.28, low, high, CARVED);
    // A row of beam ends under each floor.
    out.box(0, 0, w, d, high - floor * 0.09, high, CARVED);
    const foot = floor * i;
    for (const y of [-1, 1]) {
      for (const x of [-0.39, -0.13, 0.13, 0.39]) out.box(x * w, y * d * 0.5, w * 0.09, 0.12, high - floor * 0.24, high - floor * 0.12, CARVED);
      if (i === 0) {
        out.box(0, y * d * 0.45, w * 0.3, 0.1, foot + 0.35, foot + floor * 0.7, SHADE).box(0, y * d * 0.46, w * 0.22, 0.12, foot + 0.45, foot + floor * 0.62, STONE);
        out.box(w * 0.05, y * d * 0.47, w * 0.05, 0.16, foot + floor * 0.34, foot + floor * 0.4, CARVED);
      } else for (const x of [-0.13, 0.13]) out.box(x * w, y * d * 0.45, w * 0.15, 0.1, foot + floor * 0.3, foot + floor * 0.66, SHADE);
    }
    if (i) for (const x of [-1, 1]) out.box(x * w * 0.47, 0, 0.1, d * 0.2, foot + floor * 0.3, foot + floor * 0.66, SHADE);
  }
  // Two notches part the head from the house below it.
  out.box(0, 0, width * 0.66, depth * 0.7, body - 0.05, body + rise * 0.16, STONE);
  head(out, 0, 0, width * 0.8, depth * 0.74, body + rise * 0.14, rise * 0.86, CARVED);
}

/** A stela that fell and broke, with its foot at the back and its head to the front: `depth` is its length on the ground, `height` how thick it is. */
function fallen(out: Solids, { width, depth, height, storeys = 0 }: Recipe, seed: number): void {
  const random = dice(seed + 7);
  const parts = Math.max(3, Math.round(depth / 6.5));
  const long = depth / parts;
  let [x, y] = [0, -depth / 2];
  for (let i = 0; i < parts; i++) {
    const w = width * (1 - (0.2 * i) / parts);
    const thick = height * (1 - (0.22 * i) / parts) * (0.88 + random() * 0.12);
    const angle = (random() - 0.5) * 0.16;
    const length = long * (0.9 + random() * 0.05);
    const at = (across: number, ahead: number): Flat => [x + across * Math.cos(angle) + ahead * Math.sin(angle), y + ahead * Math.cos(angle) - across * Math.sin(angle)];
    const last = i === parts - 1;
    const end: Flat[] = last ? Array.from({ length: 7 }, (_, k): Flat => at((w / 2) * Math.cos((k * Math.PI) / 6), length - w / 2 + (w / 2) * Math.sin((k * Math.PI) / 6))) : [at(w / 2, length), at(-w / 2, length * 0.94)];
    out.prism([at(-w / 2, 0), at(w / 2, length * 0.05), ...end], -1, thick, storeys ? CARVED : STONE);
    if (storeys) {
      const floor = depth / storeys;
      for (let ahead = floor * 0.3; ahead < length - floor * 0.4; ahead += floor) {
        const band = (from: number, to: number, high: number, a: number, b: number, surface: Surface) => out.prism([at(a, from), at(b, from), at(b, to), at(a, to)], thick - 0.1, high, surface);
        band(ahead, ahead + 0.25, thick + 0.12, -w * 0.48, w * 0.48, STONE);
        for (const side of [-0.13, 0.13]) band(ahead + floor * 0.25, ahead + floor * 0.6, thick + 0.04, (side - 0.075) * w, (side + 0.075) * w, SHADE);
      }
    }
    x += Math.sin(angle) * long;
    y += long;
  }
}

/** Rough stones that mark graves, `count` of them up to `height`, most upright, some leaning over and some down. */
function field(out: Solids, { width, depth, height, count = 12 }: Recipe, seed: number): void {
  const random = dice(seed + 23);
  for (let i = 0; i < count; i++) {
    const [x, y] = [(random() - 0.5) * width, (random() - 0.5) * depth];
    const tall = height * (i ? 0.25 + random() * random() * 0.7 : 1);
    const [w, d] = [0.35 + tall * 0.11, 0.25 + tall * 0.06];
    const turn = (random() - 0.5) * 0.9;
    const ring = (share: number, dx = 0): Flat[] => rectangle(0, 0, w * share, d * share).map(([a, b]): Flat => [x + dx + a * Math.cos(turn) - b * Math.sin(turn), y + a * Math.sin(turn) + b * Math.cos(turn)]);
    if (i && random() < 0.22) {
      out.prism([[x - w / 2, y - tall / 2], [x + w / 2, y - tall / 2], [x + w * 0.4, y + tall / 2], [x - w * 0.3, y + tall / 2]], -1, d * 0.8, ROUGH);
      continue;
    }
    const lean = i && random() < 0.3 ? (random() - 0.5) * tall * 0.4 : 0;
    const [low, shoulder, top] = [ring(1), ring(0.86, lean * 0.8), ring(0.45, lean)];
    for (const [a, b, from, to] of [[low, shoulder, -2.5, tall * 0.86], [shoulder, top, tall * 0.86, tall]] as const) {
      a.forEach((p, k) => out.quad([...p, from], [...a[(k + 1) % 4]!, from], [...b[(k + 1) % 4]!, to], [...b[k]!, to], ROUGH));
    }
    out.lid(top, tall, ROUGH);
  }
}

/** A block of rooms with its corners standing out from its walls, rows of beam ends, narrow windows and a flat roof with a low wall around it. */
function house(out: Solids, x: number, y: number, width: number, depth: number, low: number, high: number): void {
  const thick = Math.min(1.1, width * 0.08);
  out.box(x, y, width - thick, depth - thick, low, high - 0.5, WALL, EARTH);
  const corner = Math.min(width, depth) * 0.26;
  for (const a of [-1, 1]) for (const b of [-1, 1]) out.box(x + a * (width - corner) / 2, y + b * (depth - corner) / 2, corner, corner, low, high, WALL, EARTH);
  for (let z = Math.max(low, 0) + 3; z < high; z += 3.6) {
    for (const side of [-1, 1]) {
      for (let a = -width / 2 + 0.8; a < width / 2; a += 2.4) out.box(x + a, y + side * depth / 2, 0.32, 0.5, z, z + 0.32, BEAM);
      for (let a = -depth / 2 + 0.8; a < depth / 2; a += 2.4) out.box(x + side * width / 2, y + a, 0.5, 0.32, z, z + 0.32, BEAM);
    }
  }
}

/** Steps up to the front, as far out as they are high. */
function stair(out: Solids, x: number, front: number, width: number, high: number, surface = STONE): void {
  const count = Math.max(2, Math.round(high / 0.45));
  for (let i = 0; i < count; i++) out.box(x, front + ((count - i) * 0.55) / 2, width, (count - i) * 0.55, -1, (high * (i + 1)) / count, surface);
}

/** A mansion: a pavilion with four towers on a stepped podium in the middle of a court, and ranges of rooms around it with a gate in front. */
function palace(out: Solids, { width, depth, height, side = Math.min(width, depth) * 0.36 }: Recipe, look: Look, seed: number): void {
  const range = Math.min(width, depth) * 0.13;
  const podium = Math.min(2.4, height * 0.18);
  const alone = width < side * 1.5;
  if (look !== 'whole') {
    const high = look === 'floor' ? 0.55 : 1.7;
    if (!alone) {
      ragged(out, rectangle(0, 0, width, depth), 0, high, RUBBLE, 0.9, seed, true, { least: 0.35, gaps: 0.08, part: 5 });
      ragged(out, rectangle(0, 0, width - range * 2, depth - range * 2), 0, high, RUBBLE, 0.8, seed + 3, true, { least: 0.35, gaps: 0.12, part: 5 });
      // The walls between the rooms of the ranges.
      for (const flank of [-1, 1]) {
        for (let a = -depth / 2 + range; a <= depth / 2 - range; a += range * 1.05) ragged(out, [[flank * width / 2, a], [flank * (width / 2 - range), a]], 0, high, RUBBLE, 0.7, seed + Math.round(a * 3) + flank, false, { least: 0.4, gaps: 0.1, part: 4 });
        for (let a = -width / 2 + range * 1.8; a <= width / 2 - range * 1.8; a += range * 1.05) ragged(out, [[a, flank * depth / 2], [a, flank * (depth / 2 - range)]], 0, high, RUBBLE, 0.7, seed + Math.round(a * 5) + flank, false, { least: 0.4, gaps: 0.1, part: 4 });
      }
    }
    if (look === 'floor') return ragged(out, rectangle(0, 0, side, side), 0, high, RUBBLE, 0.9, seed + 9, true, { least: 0.4, gaps: 0.06, part: 4 });
    out.box(0, 0, side, side, -1, podium * 0.4, STONE).box(0, 0, side - 1, side - 1, -1, podium * 0.8, RUBBLE, FLOOR);
    for (const at of [-0.5, -0.17, 0.17, 0.5]) {
      ragged(out, [[-side / 2 + 0.6, at * (side - 2)], [side / 2 - 0.6, at * (side - 2)]], podium * 0.8, podium * 0.8 + 1.2, RUBBLE, 0.8, seed + Math.round(at * 40), false, { least: 0.3, gaps: 0.14, part: 3, foot: 0 });
      ragged(out, [[at * (side - 2), -side / 2 + 0.6], [at * (side - 2), side / 2 - 0.6]], podium * 0.8, podium * 0.8 + 1.2, RUBBLE, 0.8, seed + 77 + Math.round(at * 40), false, { least: 0.3, gaps: 0.14, part: 3, foot: 0 });
    }
    return stair(out, 0, side / 2, side * 0.4, podium * 0.8);
  }
  if (!alone) {
    out.lid(rectangle(0, 0, width, depth), 0.12, FLOOR);
    const low = height * 0.42;
    house(out, 0, -depth / 2 + range / 2, width - range * 2, range, -1.5, low);
    for (const flank of [-1, 1]) {
      house(out, flank * (width / 2 - range / 2), 0, range, depth - range * 2, -1.5, low);
      house(out, flank * (width / 4 + side * 0.05), depth / 2 - range / 2, width / 2 - range - side * 0.1, range, -1.5, low);
      for (const back of [-1, 1]) house(out, flank * (width / 2 - range * 0.6), back * (depth / 2 - range * 0.6), range * 1.2, range * 1.2, -1.5, height * 0.62);
    }
  }
  for (let i = 0; i < 3; i++) out.box(0, 0, side + 1.8 - i * 0.6, side + 1.8 - i * 0.6, -1.5, (podium * (i + 1)) / 3, STONE);
  house(out, 0, 0, side * 0.92, side * 0.92, podium, height * 0.84);
  for (const a of [-1, 1]) for (const b of [-1, 1]) house(out, a * side * 0.35, b * side * 0.35, side * 0.3, side * 0.3, podium, height);
  out.box(0, side * 0.465, side * 0.1, 0.4, podium, podium + 2.8, SHADE);
  stair(out, 0, side / 2 + 0.9, side * 0.42, podium);
}

/** The platform of the great church, with its broad stair in front. */
function platform(out: Solids, width: number, depth: number, high: number): void {
  for (let i = 0; i < 4; i++) out.box(0, 0, width - i * 0.6, depth - i * 0.6, -1.5, (high * (i + 1)) / 4, i % 2 ? RUBBLE : STONE, FLOOR);
  stair(out, 0, depth / 2, width * 0.62, high);
}

const PLATFORM = 2.8;

/** A church of five aisles on a platform, the middle one highest, with flat roofs of earth beside it and a porch in front. */
function basilica(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const high = Math.min(PLATFORM, height * 0.25);
  platform(out, width, depth, high);
  const [w, d] = [width * 0.86, depth * 0.84];
  if (look !== 'whole') {
    ragged(out, rectangle(0, 0, w, d), high, high + height * 0.3, RUBBLE, 1.2, seed, true, { least: 0.2, gaps: 0.2, foot: 0 });
    for (const x of [-0.3, -0.12, 0.12, 0.3]) for (let y = -d * 0.4; y < d * 0.4; y += 5) if (dice(seed + Math.round(y * 9 + x * 70))() < 0.6) out.box(x * w, y, 1, 1, high, high + 0.7, STONE);
    return;
  }
  for (const [share, top] of [[1, 0.52], [0.62, 0.7], [0.26, 0.9]] as const) out.box(0, 0, w * share, d * (share < 1 ? 0.97 : 1), high, height * top, WALL, EARTH);
  out.gable(0, 0, w * 0.26, d * 0.97, height * 0.9, height * 0.1, THATCH, WALL, 0.5);
  for (const [share, top] of [[1, 0.52], [0.62, 0.7]] as const) {
    for (let y = -d * 0.46; y < d * 0.47; y += 3.4) for (const side of [-1, 1]) out.box(side * w * share / 2, y, 0.5, 0.35, height * top - 1, height * top - 0.65, BEAM).box(side * w * share / 2, y + 1.7, 0.16, 0.9, height * top - 3, height * top - 1.6, SHADE);
  }
  for (const x of [-0.36, 0, 0.36]) out.box(x * w, d / 2, w * 0.09, 0.3, high, high + 3.4, SHADE);
  out.box(0, d / 2 + 1.6, w * 0.98, 3.2, high + 4, high + 4.6, EARTH);
  for (const x of [-0.46, -0.24, -0.1, 0.1, 0.24, 0.46]) out.box(x * w, d / 2 + 2.8, 0.8, 0.8, high, high + 4, STONE);
}

/** The smaller churches on the old platform: a long house with battlements and a porch of pillars, or, before it, one under `thatch`. */
function zion(out: Solids, { width, depth, height, thatch }: Recipe, look: Look, seed: number): void {
  const high = Math.min(PLATFORM, height * 0.25);
  platform(out, width, depth, high);
  const [w, d, y] = [width * 0.44, depth * 0.6, -depth * 0.12];
  if (look !== 'whole') return ragged(out, rectangle(0, y, w, d), high, high + height * 0.35, RUBBLE, 1.1, seed, true, { least: 0.25, gaps: 0.15, foot: 0 });
  if (thatch) {
    out.box(0, y, w, d, high, height * 0.6, RUBBLE).gable(0, y, w, d, height * 0.6, height * 0.4, THATCH, RUBBLE, 1);
    return void out.box(0, y + d / 2, 1.8, 0.3, high, high + 2.8, SHADE);
  }
  out.box(0, y, w, d, high, height - 1, OCHRE, EARTH);
  // The porch across the front, one storey lower.
  const front = y + d / 2;
  out.box(0, front + 2.4, w, 4.8, height * 0.62, height * 0.72, OCHRE, EARTH);
  for (const x of [-0.46, -0.23, 0, 0.23, 0.46]) out.box(x * w, front + 4.3, 1.1, 1.1, high, height * 0.62, OCHRE);
  out.box(0, front, 2.4, 0.3, high, high + 3.4, SHADE);
  for (const x of [-0.3, 0.3]) out.box(x * w, front, 1.4, 0.3, high, high + 2.6, SHADE);
  const merlon = (x: number, at: number, foot: number) => out.box(x, at, 0.75, 0.75, foot, foot + 1, OCHRE);
  for (let x = -w / 2 + 0.4; x <= w / 2; x += 1.6) {
    merlon(x, y - d / 2 + 0.4, height - 1);
    merlon(x, front - 0.4, height - 1);
    merlon(x, front + 4.4, height * 0.72);
  }
  for (let at = y - d / 2 + 2; at < front - 1; at += 1.6) for (const side of [-1, 1]) merlon(side * (w / 2 - 0.4), at, height - 1);
  for (let at = y - d * 0.36; at < y + d * 0.4; at += d * 0.18) for (const side of [-1, 1]) out.box(side * w / 2, at, 0.16, 1, height * 0.5, height * 0.72, SHADE);
}

/** Two tombs side by side under one terrace: a broad stair, a porch and a small hall over each, and the ways down between them. */
function tombs(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const high = Math.min(2.6, height * 0.35);
  for (let i = 0; i < 3; i++) out.box(0, 0, width - i * 0.7, depth - i * 0.7, -1.5, (high * (i + 1)) / 3, STONE, FLOOR);
  stair(out, 0, depth / 2, width * 0.56, high);
  for (const [side, w, d] of [[-1, 0.27, 0.62], [1, 0.27, 0.74]] as const) {
    const [x, y] = [side * width * 0.3, -depth * 0.08];
    if (look !== 'whole') {
      ragged(out, rectangle(x, y, width * w, depth * d), high, high + 1.4, STONE, 0.9, seed + side, true, { least: 0.35, gaps: 0.12, part: 3.5, foot: 0 });
      for (const a of [-0.2, 0.2]) for (const b of [-0.25, 0.05]) out.box(x + a * width * w, y + b * depth * d, 0.6, 0.6, high, high + 0.6, CARVED);
    } else {
      house(out, x, y, width * w, depth * d, high, height);
      out.box(x, y + (depth * d) / 2 + 0.05, 1.3, 0.3, high, high + 2.4, SHADE);
      out.column(x, depth * 0.42, high, 2.8, STONE, 0.35).box(x, depth * 0.42, width * w * 0.8, 1.6, high + 2.8, high + 3.2, EARTH);
    }
    out.box(x - side * width * 0.19, depth * 0.3, 1.6, 4, high - 0.1, high + 0.04, SHADE);
  }
}

/** One huge flat stone over a tomb, on a ring of smaller ones, tilted since a stela fell on it. */
function slab(out: Solids, { width, depth, height }: Recipe, seed: number): void {
  const random = dice(seed + 5);
  for (let x = -width * 0.46; x < width * 0.47; x += 2.2) for (const y of [-1, 1]) out.box(x, y * depth * 0.42, 1.7, 1 + random() * 0.6, -1, height * 0.45, ROUGH);
  const [low, corners] = [height * 0.45, rectangle(0, 0, width, depth)];
  const tilt = ([x]: Flat) => (x / width) * height * 0.35;
  corners.forEach((a, i) => {
    const b = corners[(i + 1) % 4]!;
    out.quad([...a, low + tilt(a) - 0.2], [...b, low + tilt(b) - 0.2], [...b, height * 0.85 + tilt(b)], [...a, height * 0.85 + tilt(a)], STONE);
  });
  out.quad([...corners[0]!, height * 0.85 + tilt(corners[0]!)], [...corners[1]!, height * 0.85 + tilt(corners[1]!)], [...corners[2]!, height * 0.85 + tilt(corners[2]!)], [...corners[3]!, height * 0.85 + tilt(corners[3]!)], STONE);
}

/** The door of a tomb in a paved court: a granite frame with the square ends of beams, before a low block of dressed stone. */
function door(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  out.lid(rectangle(0, 0, width, depth), 0.12, FLOOR);
  const y = -depth * 0.2;
  const deep = depth * 0.5;
  if (look !== 'whole') ragged(out, rectangle(0, y, width * 0.8, deep), 0, height * 0.55, STONE, 0.8, seed, true, { least: 0.4, gaps: 0.1, part: 3 });
  else {
    out.box(0, y, width * 0.8, deep, -1, height * 0.9, STONE, FLOOR);
    for (const x of [-1, 1]) out.box(x * width * 0.36, y, width * 0.1, deep + 0.6, -1, height, CARVED);
  }
  const front = y + deep / 2 + 0.2;
  const w = Math.min(2.4, width * 0.3);
  out.box(0, front, w, 0.5, -0.5, height * 0.8, CARVED).box(0, front + 0.24, w * 0.5, 0.1, 0.1, height * 0.6, SHADE);
  for (const x of [-1, 1]) for (const z of [0.12, 0.62]) out.box(x * w * 0.38, front + 0.3, w * 0.2, 0.3, height * z, height * (z + 0.12), CARVED);
}

/** Stone chairs in a row, on steps, some under a roof on four pillars. Later only the steps and a few pillars are left. */
function thrones(out: Solids, { width, height, count = 6 }: Recipe, look: Look): void {
  const pitch = width / count;
  for (let i = 0; i < count; i++) {
    const x = (i + 0.5) * pitch - width / 2;
    const w = Math.min(2.4, pitch * 0.82);
    out.box(x, 0, w, 2.1, -0.6, 0.3, STONE).box(x, -0.1, w * 0.78, 1.6, 0.3, 0.6, CARVED);
    if (look === 'whole') {
      out.box(x, -0.2, w * 0.42, 0.8, 0.6, 1.1, CARVED).box(x, -0.6, w * 0.46, 0.18, 0.6, 2.1, CARVED);
      for (const side of [-1, 1]) out.box(x + side * w * 0.22, -0.2, 0.14, 0.8, 0.6, 1.5, CARVED);
    }
    if (look === 'whole' ? i % 2 : i === count - 1) {
      for (const a of [-1, 1]) for (const b of [-1, 1]) out.box(x + a * w * 0.34, b * 0.72 - 0.1, 0.2, 0.2, 0.3, height * 0.9, STONE);
      if (look === 'whole') out.box(x, -0.1, w * 0.84, 1.8, height * 0.9, height, WHITE);
    }
  }
}

/** Square rooms of field stones in clay around a yard, under flat roofs of earth. */
function rooms(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const random = dice(seed + 11);
  const deep = Math.min(5.5, Math.min(width, depth) * 0.34);
  out.lid(rectangle(0, 0, width, depth), 0.1, FLOOR);
  const block = (x: number, y: number, w: number, d: number) => {
    if (look !== 'whole') return ragged(out, rectangle(x, y, w, d), 0, look === 'floor' ? 0.5 : height * 0.3, RUBBLE, 0.7, seed + Math.round(x * 3 + y), true, { least: 0.3, gaps: 0.15, part: 3 });
    out.box(x, y, w, d, -1.5, height * (0.84 + random() * 0.16), RUBBLE, EARTH);
    // Doors open to the yard.
    if (w > d) out.box(x, y - Math.sign(y) * d / 2, 0.9, 0.16, 0, 1.9, SHADE);
    else out.box(x - Math.sign(x) * w / 2, y, 0.16, 0.9, 0, 1.9, SHADE);
  };
  const across = width / 2 - 0.4;
  for (const side of [-1, 1]) block(side * width / 4, -(depth - deep) / 2, across, deep);
  for (const side of [-1, 1]) block(side * (width - deep) / 2, deep / 2 - depth * 0.08, deep, depth - deep - depth * 0.2);
  // The first room of the back range reaches the full height.
  if (look === 'whole') out.box(-width / 4, -(depth - deep) / 2, deep * 0.9, deep * 0.9, 0, height, RUBBLE, EARTH);
}
