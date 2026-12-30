// Solids for things of Meroe that no other city has: the steep pyramids of Kush with a chapel at their foot, the temple on a
// platform outside the city, the water basin of the palace, kiosks, the workshops of the iron smelters and fields of grave
// mounds. landmarks.ts calls them. Sizes are those of the recipe in content/meroe/landmarks.yaml, and every height counts from the ground.

import { type Colour, MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const blocks = (colour: Colour): Surface => ({ material: MATERIAL.blocks, colour });
/** The brown sandstone of the hills, the same under a thin coat of plaster, burned brick, and mud brick. */
const STONE = blocks([162, 124, 92]);
const DARK = blocks([138, 102, 76]);
const COATED = plain([214, 186, 148]);
const EDGE = plain([222, 198, 164]);
const BRICK = blocks([160, 94, 68]);
const MUD = plain([158, 126, 92]);
const RUBBLE: Surface = { material: MATERIAL.sand, colour: [164, 126, 90] };
const SAND: Surface = { material: MATERIAL.sand, colour: [204, 170, 124] };
const FLOOR: Surface = { material: MATERIAL.terrace, colour: [196, 168, 130] };
const PLASTER = plain([228, 212, 184]);
const DOOR = plain([62, 46, 36]);
const WATER = plain([92, 128, 122]);
const TILE = plain([92, 142, 156]);
const RED = plain([170, 82, 58]);
const SOOT = plain([82, 62, 50]);

/** Four sides between one rectangle and a smaller one above it, with a flat top. */
function batter(out: Solids, x: number, y: number, [w0, d0]: Flat, low: number, [w1, d1]: Flat, high: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(x, y, w0, d0), rectangle(x, y, w1, d1)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    const [to, up, beside] = [foot[j]!, head[j]!, head[i]!];
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    out.quad([...from, low], [...to, low], [...up, high], [...beside, high], side, [[0, 0], [long, 0], [long, high - low], [0, high - low]]);
  });
  if (top) out.lid(head, high, top);
}

/** The share of the foot that the flat top of a pyramid is across. */
const TOP = 0.13;

/**
 * A pyramid of Kush, `side` across and `height` high, much steeper than Egypt's, with a flat top. Its faces are `stepped`, or smooth, or of `brick`. A
 * `chapel` (width, depth and height) with a small pylon stands against its front, unless it is null. A ruin keeps the share `left` of its height.
 */
export function kushite(out: Solids, { side, height, finish = 'stepped', chapel, bare, left = 0.6 }: Of<'kushite'>, look: Look, seed = 0): void {
  const whole = look === 'whole';
  const random = dice(seed + Math.round(side * 17));
  const face = finish === 'brick' ? (whole ? COATED : BRICK) : whole && !bare ? COATED : STONE;
  const until = height * (whole ? 1 : left);
  const at = (z: number) => side * (1 - (1 - TOP) * Math.min(1, z / height));
  const tall = finish === 'stepped' ? Math.max(0.7, height / 20) : height / 5;
  // A low plinth carries the lowest course.
  out.box(0, 0, side + 0.7, side + 0.7, -2, Math.min(0.35, until), whole && !bare ? EDGE : DARK);
  for (let z = 0.3; z < until - 0.05; ) {
    const next = Math.min(z + tall, until);
    const [wide, upper] = [at(z), at(next)];
    // In a ruin the last courses are broken off unevenly.
    const near = whole ? 0 : Math.max(0, 1 - (until - next) / (height * 0.16 + 0.1));
    const [dx, dy] = [(random() - 0.5) * wide * 0.3 * near, (random() - 0.5) * wide * 0.3 * near];
    const bite = 1 - near * (0.12 + random() * 0.26);
    const lean = finish === 'stepped' ? (wide - upper) * 0.25 : wide - upper;
    batter(out, dx, dy, [wide * bite, wide * bite], z, [(wide - lean) * bite, (wide - lean) * bite], next, face, whole && !bare ? face : near > 0 ? RUBBLE : STONE);
    z = next;
  }
  if (whole) {
    // Smooth bands run up the four edges, and a low drum stands on the top.
    if (finish === 'stepped') {
      const [foot, head, band] = [rectangle(0, 0, side, side), rectangle(0, 0, at(height), at(height)), Math.max(0.35, side * 0.035)];
      foot.forEach(([x, y], i) => {
        const [tx, ty] = head[i]!;
        const [sx, sy] = [Math.sign(x), Math.sign(y)];
        const low = [[x + sx * 0.06, y - sy * band], [x + sx * 0.06, y + sy * 0.06], [x - sx * band, y + sy * 0.06]] as const;
        const high = [[tx + sx * 0.04, ty - sy * band * 0.6], [tx + sx * 0.04, ty + sy * 0.04], [tx - sx * band * 0.6, ty + sy * 0.04]] as const;
        for (const k of [0, 1] as const) {
          const [a, b] = sx * sy > 0 ? [k, k + 1] : [k + 1, k];
          out.quad([...low[a]!, 0.3], [...low[b]!, 0.3], [...high[b]!, height], [...high[a]!, height], bare ? STONE : EDGE);
        }
      });
    }
    const r = at(height) * 0.3;
    out.round(0, 0, height, height + r * 0.6, r, r, bare ? STONE : EDGE, 10).disc(0, 0, height + r * 0.6, r, bare ? STONE : EDGE, 10);
  } else {
    // What fell from the top lies around the foot, except in front.
    const spread = side * (1 + (1 - left) * 0.42);
    const deep = Math.min(until * 0.7, side * 0.26 * (1 - left));
    if (deep > 0.25) batter(out, 0, -side * 0.05, [spread, spread], -1, [at(deep) * 0.98, at(deep) * 0.98], deep, RUBBLE, null);
    for (let i = 0; i < 9; i++) {
      const [a, far, size] = [random() * 2 * Math.PI, side * (0.56 + random() * 0.3), 0.3 + random() * 0.5];
      out.box(Math.cos(a) * far, Math.sin(a) * far, size, size * 0.8, -0.2, size * 0.7, STONE);
    }
  }
  if (chapel === null) return;
  const [w, d, h] = chapel ?? [side * 0.44, side * 0.42, side * 0.26 + 1];
  offering(out, side / 2, w, d, h, whole, whole && !bare ? COATED : STONE, seed);
}

/** The chapel for offerings before a pyramid, with the two towers of its pylon and its door to the front. */
function offering(out: Solids, front: number, w: number, d: number, h: number, whole: boolean, stone: Surface, seed: number): void {
  const [y, face] = [front + d / 2 - 0.3, front + d];
  if (!whole) {
    ragged(out, rectangle(0, y, w, d), 0, h * 0.72, STONE, -0.6, seed + 11, true, { gaps: 0.14 });
    for (const s of [-1, 1]) batter(out, s * w * 0.44, face, [w * 0.46, 1], -1, [w * 0.42, 0.8], h * (s > 0 ? 0.5 : 0.8), STONE, RUBBLE);
    return;
  }
  out.box(0, y, w, d, -1, h, stone);
  out.box(0, y, w + 0.35, d + 0.2, h, h + 0.22, stone);
  for (const s of [-1, 1]) {
    batter(out, s * w * 0.44, face + 0.2, [w * 0.5, 1.2], -1, [w * 0.43, 0.8], h * 1.28, stone);
    out.box(s * w * 0.44, face + 0.2, w * 0.47, 1, h * 1.28, h * 1.28 + 0.2, stone);
  }
  out.box(0, face + 0.2, w * 0.42, 0.9, h * 0.72, h * 0.95, stone);
  out.box(0, face + 0.45, w * 0.26, 0.5, 0, h * 0.7, DOOR);
}

/** Buildings of Meroe that no other city has, by their `form`. */
export function meroitic(out: Solids, shape: Of<'meroitic'>, look: Look, seed = 0): void {
  const whole = look === 'whole';
  switch (shape.form) {
    case 'podium': return podium(out, shape, whole, seed);
    case 'basin': return basin(out, shape, whole, seed);
    case 'kiosk': return kiosk(out, shape, whole, seed);
    case 'furnaces': return furnaces(out, shape, whole, seed);
    case 'tumuli': return tumuli(out, shape, seed);
  }
}

const column = (out: Solids, x: number, y: number, low: number, high: number, r: number, stone: Surface) => out.round(x, y, low, high, r, r * 0.9, stone, 8).disc(x, y, high, r * 0.9, stone, 8);

/** A temple on a walled platform: a ramp up to a gallery of columns, and in its middle nine steps up to a small house of the god under the open sky. */
function podium(out: Solids, { width: w, depth: d, height: h }: Of<'meroitic'>, whole: boolean, seed: number): void {
  const deck = 2;
  const stone = whole ? PLASTER : STONE;
  out.box(0, 0, w, d, -2, deck, stone, whole ? FLOOR : SAND);
  // The ramp.
  const run = 10;
  for (let i = 0; i < 10; i++) out.box(0, d / 2 + run * (1 - (i + 0.5) / 10), 3.6, run / 10, -1, (deck * (i + 1)) / 10, stone, FLOOR);
  const [cw, cd] = [w * 0.66, d * 0.76];
  const [nx, ny] = [10, 16];
  const top = deck + 4.4;
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    if (i && j && i < nx - 1 && j < ny - 1) continue;
    const [x, y] = [(i / (nx - 1) - 0.5) * cw, (j / (ny - 1) - 0.5) * cd];
    if (j === ny - 1 && Math.abs(x) < 1.6) continue;
    const keeps = whole ? 1 : ((i * 7 + j * 5 + seed) % 5) * 0.12;
    if (keeps > 0) column(out, x, y, deck, deck + 4.4 * keeps, 0.32, stone);
  }
  if (whole) {
    // The roof of the gallery rests on the columns and leaves the middle open.
    for (const s of [-1, 1]) {
      out.box((s * (cw + w)) / 4 - s * 0.1, 0, (w - cw) / 2 + 0.9, d, top, top + 0.5, stone);
      if (s < 0) out.box(0, (s * (cd + d)) / 4, cw, (d - cd) / 2 + 0.9, top, top + 0.5, stone);
    }
    for (const s of [-1, 1]) {
      out.box((s * w) / 2 - s * 0.3, 0, 0.6, d, deck, top, stone);
      batter(out, s * (w / 4 + 0.9), d / 2, [w / 2 - 1.8, 1.8], -1, [w / 2 - 2.6, 1.2], top + 1.2, stone);
    }
    out.box(0, -d / 2 + 0.3, w, 0.6, deck, top, stone);
  } else ragged(out, rectangle(0, 0, w, d), deck, deck + 0.9, STONE, -0.8, seed + 5, true, { gaps: 0.35 });
  // The house of the god on its own platform.
  const [iw, id, y] = [w * 0.38, d * 0.4, -d * 0.03];
  out.box(0, y, iw, id, deck, deck + 1.3, stone, whole ? TILE : SAND);
  for (let i = 0; i < 9; i++) out.box(0, y + id / 2 + 2.7 * (1 - (i + 0.5) / 9), 2.6, 0.3, deck, deck + (1.3 * (i + 1)) / 9, DARK);
  if (whole) {
    for (const s of [-1, 1]) {
      out.box(s * (iw / 2 - 0.4), y, 0.8, id, deck + 1.3, h, stone);
      batter(out, s * (iw / 4 + 0.6), y + id / 2 - 0.5, [iw / 2 - 1, 1.4], deck + 1.3, [iw / 2 - 1.4, 1], h + 1, stone);
    }
    out.box(0, y - id / 2 + 0.4, iw, 0.8, deck + 1.3, h, stone);
  } else ragged(out, rectangle(0, y, iw, id), deck + 1.3, deck + 2.2, STONE, -0.7, seed + 9, true, { gaps: 0.3 });
}

/** A basin sunk between rooms, with steps on one side, columns around it and spouts in its wall. */
function basin(out: Solids, { width: w, depth: d, height: h }: Of<'meroitic'>, whole: boolean, seed: number): void {
  const pool = 7.3;
  const deck = 1.2;
  const wall = whole ? PLASTER : BRICK;
  // The rooms stand around the open middle, and the floor lies raised, so that the basin shows below it.
  const ring = rectangle(0, 0, w, d);
  if (whole) {
    out.box(-w / 2 + 2.5, 0, 5, d, -1, h, wall, MUD).box(w / 2 - 2.5, 0, 5, d, -1, h, wall, MUD);
    out.box(0, -d / 2 + (d - pool - 8) / 4, w - 10, (d - pool - 8) / 2, -1, h, wall, MUD).box(0, d / 2 - (d - pool - 8) / 4, w - 10, (d - pool - 8) / 2, -1, h * 0.9, wall, MUD);
  } else ragged(out, ring, 0, 1.6, BRICK, -0.9, seed, true, { gaps: 0.28 });
  const reach = pool + 7.6;
  for (const s of [-1, 1]) {
    out.box((s * (pool + reach)) / 4, 0, (reach - pool) / 2, reach, -1, deck, wall, FLOOR);
    out.box(0, (s * (pool + reach)) / 4, pool, (reach - pool) / 2, -1, deck, wall, FLOOR);
  }
  out.lid(rectangle(0, 0, pool, pool), whole ? 0.75 : 0.2, whole ? WATER : FLOOR);
  for (let i = 0; i < 4; i++) out.box(pool / 2 - 0.25 - i * 0.4, 0, 0.5, pool * 0.6, 0, deck - 0.25 * i - 0.2, wall);
  for (const [x, y] of [...rectangle(0, 0, pool + 3.2, pool + 3.2), [0, pool / 2 + 1.6], [0, -pool / 2 - 1.6], [pool / 2 + 1.6, 0], [-pool / 2 - 1.6, 0]] as Flat[]) column(out, x, y, deck, whole ? h - 0.6 : deck + 0.8, 0.38, whole ? RED : STONE);
  if (whole) for (let i = 0; i < 6; i++) out.box((i / 5 - 0.5) * pool * 0.8, -pool / 2 - 0.1, 0.5, 0.4, deck, deck + 1, i % 2 ? TILE : RED);
}

/** A small open building on the way to a temple: columns joined by low walls under a light roof. */
function kiosk(out: Solids, { width: w, depth: d, height: h }: Of<'meroitic'>, whole: boolean, seed: number): void {
  const stone = whole ? PLASTER : STONE;
  const low = 1.1;
  for (const s of [-1, 1]) {
    out.box(s * (w / 2 - 0.4), 0, 0.8, d, -1, whole ? low : low * 0.7, stone);
    for (const t of [-1, 1]) out.box(s * (w / 4 + 0.5), t * (d / 2 - 0.4), w / 2 - 1, 0.8, -1, whole ? low : low * 0.5, stone);
  }
  for (const [i, x] of [-1, 1].entries()) for (let j = 0; j < 4; j++) {
    const share = whole ? 1 : ((i * 5 + j * 3 + seed) % 4) * 0.16;
    if (share > 0) column(out, x * (w / 2 - 0.4), (j / 3 - 0.5) * (d - 0.8), low * 0.5, low + (h - 0.5 - low) * share, 0.33, stone);
  }
  if (whole) out.box(0, 0, w + 0.5, d + 0.5, h - 0.5, h, stone);
}

/** Workshops of iron smelters: pits with a low wall and two clay furnaces each, with a heap of slag beside them. */
function furnaces(out: Solids, { width: w, depth: d, height: h, count = 2 }: Of<'meroitic'>, whole: boolean, seed: number): void {
  for (let i = 0; i < count; i++) {
    const x = ((i + 0.5) / count - 0.5) * w;
    const y = (((i * 7 + seed) % 5) / 4 - 0.5) * Math.max(0, d - 6);
    if (whole) {
      // Three walls and the mouths of the two furnaces, one at either end.
      out.box(x - 2.2, y, 0.4, 3.4, -0.5, 1.4, BRICK).box(x + 2.2, y, 0.4, 3.4, -0.5, 1.4, BRICK).box(x, y - 1.7, 4.8, 0.4, -0.5, 1.4, BRICK);
      for (const s of [-1, 1]) {
        out.round(x + s * 1.2, y, -0.2, h, 0.7, 0.42, MUD, 10).disc(x + s * 1.2, y, h - 0.1, 0.42, SOOT, 10);
        out.box(x + s * 1.2, y + 0.62, 0.4, 0.3, 0, 0.5, SOOT);
      }
    } else ragged(out, rectangle(x, y, 4.8, 3.6), 0, 0.7, BRICK, -0.4, seed + i, true, { gaps: 0.3 });
  }
}

/** `count` low mounds over graves, laid by chance within `width` and `depth`, up to `height`. */
function tumuli(out: Solids, { width: w, depth: d, height: h, count = 20 }: Of<'meroitic'>, seed: number): void {
  const random = dice(seed + Math.round(w * 3 + d));
  const cells = Math.max(1, Math.round(Math.sqrt((count * w) / d)));
  for (let i = 0; i < count; i++) {
    const rows = Math.ceil(count / cells);
    const x = (((i % cells) + 0.2 + random() * 0.6) / cells - 0.5) * w;
    const y = ((Math.floor(i / cells) + 0.2 + random() * 0.6) / rows - 0.5) * d;
    const tall = h * (0.45 + random() * 0.55);
    const r = Math.min(tall * (3.4 + random() * 1.6), (Math.min(w / cells, d / rows) / 2) * 1.1);
    out.round(x, y, -1, tall * 0.55, r * 1.25, r * 0.72, i % 3 ? SAND : RUBBLE, 10);
    out.round(x, y, tall * 0.55, tall, r * 0.72, r * 0.2, i % 3 ? SAND : RUBBLE, 10).disc(x, y, tall, r * 0.2, SAND, 10);
  }
}
