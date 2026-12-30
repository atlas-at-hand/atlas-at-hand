// Solids for what Abydos in Upper Egypt has that no other city of the atlas does: the tombs of the first kings with the small graves in rows around
// them, their walled enclosures by the town, the graves of boats, the sunken hall behind the temple of Seti I, a brewery with rows of vats, the crowded
// little chapels along the way of the procession, and a monastery under many domes. landmarks.ts calls them. Sizes are those of the recipe in
// content/abydos/landmarks.yaml, and every height counts from the ground.

import { type Colour, MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Abydene = Extract<Shape, { kind: 'abydene' }>;
type Flat = readonly [number, number];
type Draw = (out: Solids, shape: Abydene, look: Look, random: () => number, seed: number) => void;

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const sandy = (colour: Colour): Surface => ({ material: MATERIAL.sand, colour });
/** Mud brick under white plaster, bare, and as weather leaves it. */
const WASH = plain([228, 217, 192]);
const BRICK = plain([150, 122, 90]);
const WORN = plain([172, 143, 106]);
/** The new bricks that hold up old walls today. */
const MENDED = plain([164, 134, 98]);
const ROOF: Surface = { material: MATERIAL.terrace, colour: [196, 172, 132] };
const SAND = sandy([208, 184, 140]);
/** Sand that takes the colour of the ground around it. */
const DUST = sandy([190, 166, 126]);
const SPOIL = sandy([190, 162, 120]);
/** Ground red with the sherds of the pots that pilgrims left. */
const SHERDS = sandy([172, 122, 88]);
const DARK = plain([92, 74, 58]);
const SHADE = plain([62, 50, 42]);
const STELA = plain([216, 202, 172]);
const LIME = plain([232, 222, 200]);
const STONE: Surface = { material: MATERIAL.blocks, colour: [196, 172, 134] };
const GRANITE = plain([168, 124, 108]);
const WATER: Surface = { material: MATERIAL.water, colour: [70, 92, 74] };
const POT = plain([174, 112, 78]);
const MASH = plain([206, 180, 124]);
const SMOKE = plain([84, 68, 56]);

/** A round-topped slab that looks out of the front. */
function slab(out: Solids, x: number, y: number, wide: number, high: number, side: Surface): void {
  out.box(x, y, wide, wide * 0.24, -0.5, high * 0.78, side);
  out.box(x, y, wide * 0.8, wide * 0.24, high * 0.78, high * 0.92, side).box(x, y, wide * 0.46, wide * 0.24, high * 0.92, high, side);
}

/** A low vault from front to back over a box. */
function vaulted(out: Solids, x: number, y: number, w: number, d: number, low: number, rise: number, side: Surface): void {
  const parts = 5;
  const at = (i: number): Flat => [x + (w / 2) * Math.cos((i / parts) * Math.PI), low + rise * Math.sin((i / parts) * Math.PI)];
  for (let i = 0; i < parts; i++) {
    const [[a, za], [b, zb]] = [at(i), at(i + 1)];
    out.quad([a, y - d / 2, za], [a, y + d / 2, za], [b, y + d / 2, zb], [b, y - d / 2, zb], side);
  }
  for (const s of [-1, 1]) for (let i = 1; i + 1 <= parts; i++) {
    const [[a, za], [b, zb]] = [at(i - 1), at(i)];
    const edge = y + (s * d) / 2;
    if (s > 0) out.triangle([x, edge, low], [a, edge, za], [b, edge, zb], side);
    else out.triangle([x, edge, low], [b, edge, zb], [a, edge, za], side);
  }
}

/** The places of `count` small graves in rows that run around a rectangle, from the row nearest to it outwards. */
function around(count: number, w: number, d: number): { x: number; y: number; across: boolean }[] {
  const [long, wide] = [2.5, 1.7];
  const found = [];
  for (let row = 0; found.length < count && row < 12; row++) {
    const [a, b] = [w / 2 + 3 + row * (long + 0.5), d / 2 + 3 + row * (long + 0.5)];
    const [nx, ny] = [Math.floor((2 * a - 3) / wide), Math.floor((2 * b) / wide)];
    for (let i = 0; i < nx; i++) for (const s of [-1, 1]) {
      const x = (i - (nx - 1) / 2) * wide;
      // The way to the tomb stays open in front.
      if (s < 0 || Math.abs(x) > 3) found.push({ x, y: s * b, across: false });
    }
    for (let i = 0; i < ny; i++) for (const s of [-1, 1]) found.push({ x: s * a, y: (i - (ny - 1) / 2) * wide, across: true });
  }
  return found.slice(0, count);
}

/**
 * The tomb of a king under a low mound with a kerb, two slabs with his name before it, and `graves` small ones in rows around it. Once robbed it is a hollow
 * between banks of sand and, from the time of the pilgrims on, of sherds (`sherds`). Laid open (`floor`), it shows walls of brick around `rooms` across and along.
 */
const royal: Draw = (out, { width: w, depth: d, height: h, rooms: [nx, ny] = [1, 1], graves = 0, sherds, stelae = true }, look, random, seed) => {
  const rows = around(graves, w, d);
  if (look === 'whole') {
    out.box(0, 0, w + 1.6, d + 1.6, -1.5, h * 0.55, BRICK, SAND).box(0, 0, w - 0.6, d - 0.6, h * 0.5, h, SAND);
    if (stelae) for (const s of [-1, 1]) slab(out, s * Math.min(2.4, w * 0.24), d / 2 + 2, 1.1, 2.3, STELA);
    for (const { x, y, across } of rows) {
      const [a, b] = across ? [2.3, 1.5] : [1.5, 2.3];
      out.box(x, y, a, b, -1, 0.42, BRICK, SAND);
    }
    return;
  }
  const bank = (x: number, y: number, a: number, b: number, high: number) => {
    // Sand thrown out of the hollow, higher in some places than in others.
    const n = Math.max(2, Math.round(Math.max(a, b) / 6));
    for (let i = 0; i < n; i++) {
      const z = high * (0.5 + random() * 0.6);
      const [px, py, wide, deep] = a > b ? [x + ((i + 0.5) / n - 0.5) * a, y, a / n + 2.5, b * (0.8 + random() * 0.5)] : [x, y + ((i + 0.5) / n - 0.5) * b, a * (0.8 + random() * 0.5), b / n + 2.5];
      const [foot, head] = [rectangle(px, py, wide, deep), rectangle(px, py, wide * 0.4, deep * 0.3)];
      const side = sherds ? SHERDS : SPOIL;
      foot.forEach((from, k) => {
        const j = (k + 1) % 4;
        out.quad([...from, -0.6], [...foot[j]!, -0.6], [...head[j]!, z], [...head[k]!, z], side);
      });
      out.lid(head, z, side);
    }
  };
  if (look === 'ruin') {
    out.lid(rectangle(0, 0, w, d), 0.08, SPOIL);
    ragged(out, rectangle(0, 0, w, d), 0, 0.7, WORN, 1, seed, true, { least: 0.1, gaps: 0.5, part: 4 });
    bank(0, d / 2 + 5, w + 6, 5, 1.7);
    bank(0, -d / 2 - 5, w + 6, 5, 1.5);
    bank(w / 2 + 5, 0, 5, d + 4, 1.6);
    bank(-w / 2 - 5, 0, 5, d + 4, 1.4);
    return;
  }
  // Laid open: dark rooms between walls of brick, which stand up a little over the sand.
  out.lid(rectangle(0, 0, w, d), 0.1, DARK);
  for (const s of [-1, 1]) out.box(0, (s * (d + 1.2)) / 2, w + 2.4, 1.2, -1, h, MENDED).box((s * (w + 1.2)) / 2, 0, 1.2, d, -1, h, MENDED);
  for (let i = 1; i < nx; i++) out.box((i / nx - 0.5) * w, 0, 0.7, d, 0, h * 0.8, BRICK);
  for (let j = 1; j < ny; j++) out.box(0, (j / ny - 0.5) * d, w, 0.7, 0, h * 0.8, BRICK);
  for (const { x, y, across } of rows) if (random() < 0.7) {
    const [a, b] = across ? [2.3, 1.5] : [1.5, 2.3];
    out.box(x, y, a, b, -1, 0.24, BRICK, DARK);
  }
};

/**
 * The walled enclosure of a king: a wall `thick` metres deep with niches like a palace, under white plaster, a second and lower one around it (`outer`), two doors, and a
 * chapel inside. In a ruin the wall keeps about the share `left` of its height.
 */
const fort: Draw = (out, { width: w, depth: d, height: h, thick = 3, outer, chapel = true, graves = 0, left = 0.3 }, look, random, seed) => {
  const rim = outer ? 8 : 0;
  const [iw, id] = [w - 2 * rim, d - 2 * rim];
  if (look !== 'whole') {
    const wall = look === 'floor' ? MENDED : WORN;
    const inner = rectangle(0, 0, iw, id);
    out.lid(rectangle(0, 0, iw, id), 0.1, SAND);
    ragged(out, inner, 0, h * left, wall, -thick, seed, true, { least: left > 0.6 ? 0.86 : 0.35, gaps: left > 0.6 ? 0.03 : 0.14, part: 5 });
    if (outer) ragged(out, rectangle(0, 0, w, d), 0, h * left * 0.42, wall, -2, seed + 1, true, { least: 0.15, gaps: 0.3, part: 6 });
    // Sand lies against the foot of a wall that still stands.
    if (left > 0.5) for (const s of [-1, 1]) out.quad([-iw / 2, s * (id / 2 + 3), -0.4], [iw / 2, s * (id / 2 + 3), -0.4], [iw / 2, s * (id / 2), 1.6], [-iw / 2, s * (id / 2), 1.6], SPOIL)
      .quad([iw / 2, s * (id / 2 + 3), -0.4], [-iw / 2, s * (id / 2 + 3), -0.4], [-iw / 2, s * (id / 2), 1.6], [iw / 2, s * (id / 2), 1.6], SPOIL);
    return;
  }
  out.lid(rectangle(0, 0, w, d), 0.1, SAND);
  const door = 3.4;
  // Doors near both ends of the front.
  const doors = [-iw / 2 + thick + 5, iw / 2 - thick - 5];
  const front = (y: number, long: number, deep: number, high: number) => {
    const cuts = [-long / 2, doors[0]! - door / 2, doors[0]! + door / 2, doors[1]! - door / 2, doors[1]! + door / 2, long / 2];
    for (let i = 0; i < 6; i += 2) out.box((cuts[i]! + cuts[i + 1]!) / 2, y, cuts[i + 1]! - cuts[i]!, deep, -1.5, high, WASH, ROOF);
    for (const x of doors) out.box(x, y, door, deep, high * 0.42, high, WASH, ROOF).box(x, y, door, deep * 0.5, 0, high * 0.42, SHADE, null);
  };
  const ring = (rw: number, rd: number, deep: number, high: number) => {
    front(rd / 2 - deep / 2, rw, deep, high);
    out.box(0, -rd / 2 + deep / 2, rw, deep, -1.5, high, WASH, ROOF);
    for (const s of [-1, 1]) out.box((s * (rw - deep)) / 2, 0, deep, rd - 2 * deep, -1.5, high, WASH, ROOF);
  };
  if (outer) ring(w, d, 2, h * 0.42);
  ring(iw, id, thick, h);
  // Niches: a narrow shadow every few metres, and a wider one after every third.
  const niches = (long: number, place: (s: number, wide: number) => void) => {
    const n = Math.floor((long - 4) / 2.6);
    for (let i = 0; i < n; i++) place((i - (n - 1) / 2) * 2.6, i % 4 === 0 ? 1.1 : 0.5);
  };
  niches(iw, (s, wide) => {
    if (doors.every((x) => Math.abs(s - x) > door)) out.box(s, id / 2 + 0.04, wide, 0.1, 0.8, h * 0.82, SHADE);
    out.box(s, -id / 2 - 0.04, wide, 0.1, 0.8, h * 0.82, SHADE);
  });
  niches(id, (s, wide) => {
    for (const side of [-1, 1]) out.box(side * (iw / 2 + 0.04), s, 0.1, wide, 0.8, h * 0.82, SHADE);
  });
  if (chapel) out.box(iw * 0.3, id * 0.16, Math.min(16, iw * 0.2), Math.min(11, id * 0.22), 0, Math.min(4, h * 0.6), WASH, ROOF);
  for (const { x, y, across } of around(graves, w + 6, d + 6)) {
    const [a, b] = across ? [2.3, 1.5] : [1.5, 2.3];
    out.box(x, y, a, b, -1, 0.42, BRICK, SAND);
  }
  random();
};

/** Graves of boats side by side, each a boat's outline of whitewashed brick. `count` lie along the width, their bows to the front. */
const boats: Draw = (out, { width: w, depth: d, height: h, count = 14 }, look, random) => {
  const gap = w / count;
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * gap;
    const long = d * (0.84 + random() * 0.16);
    const wide = Math.min(gap * 0.72, 3.6);
    const hull = (share: number): Flat[] => [[0, -long / 2], [wide * 0.42, -long * 0.3], [wide * 0.5, 0], [wide * 0.4, long * 0.3], [0, long / 2], [-wide * 0.4, long * 0.3], [-wide * 0.5, 0], [-wide * 0.42, -long * 0.3]].map(([a, b]): Flat => [x + a! * share, b! * (0.94 + 0.06 * share)]);
    if (look === 'whole') out.prism(hull(1), -1, h, WASH, WASH);
    else if (look === 'ruin') out.prism(hull(0.9), -1, 0.16, SAND, SAND);
    else out.prism(hull(1), -1, 0.34, WORN, WORN).prism(hull(0.62), 0.2, 0.4, WASH, SAND);
  }
};

/**
 * The Osireion, a hall below the ground: an island with two rows of granite pillars in a ring of water, cells in its walls, a room before and behind it, and a passage `reach` metres long that
 * comes in from the left at the back. `sunk` is how far below the ground around it the floor of the hall lies. While it was covered (`whole`) only a mound with trees of the
 * temple showed. Dug out (`floor`), its roof is mostly gone.
 */
const osireion: Draw = (out, { width: w, depth: d, height: h, sunk = 9, reach = 110 }, look) => {
  if (look !== 'floor') {
    // The mound over the hall, with a low wall of brick around it.
    const [foot, head] = [rectangle(0, 0, w + 8, d + 6), rectangle(0, 0, w * 0.6, d * 0.6)];
    const high = look === 'whole' ? h : h * 0.3;
    foot.forEach((from, i) => {
      const j = (i + 1) % 4;
      out.quad([...from, -0.5], [...foot[j]!, -0.5], [...head[j]!, high], [...head[i]!, high], SAND);
    });
    out.lid(head, high, SAND);
    if (look === 'whole') out.box(-w / 2 - reach + 14, -d / 2 - 6, 7, 5, -1, 3, WASH, ROOF).box(-w / 2 - reach + 10.4, -d / 2 - 6, 0.1, 2, 0, 2.2, SHADE);
    return;
  }
  // The map's ground slopes into the pit over some metres, so sand is laid from the walls outwards over it.
  const bank = 8;
  for (const side of [-1, 1]) out.box(side * (w / 2 + 1.6 + bank / 2), -2, bank, d + 24, -1, 0.1, DUST);
  out.box(0, d / 2 + 1.6 + bank / 2, w + 3.2, bank, -1, 0.1, DUST).box(0, -d / 2 - 11, w + 3.2, 6, -1, 0.1, DUST);
  out.box(0, -d / 2 - 2.1, w + 3.2, 3, -1, 0.1, DUST);
  out.box(w / 4 + 2.3, -d / 2 - 5.8, w / 2 - 1.4, 4.6, -1, 0.1, DUST);
  const floor = -sunk;
  const [hw, hd] = [w - 9, d - 8];
  // Walls that hold the sand back around the pit, with a rim of new stone.
  for (const s of [-1, 1]) {
    out.box(0, s * (d / 2 + 0.8), w + 3.2, 1.6, floor - 1, 0.5, STONE, LIME).box(s * (w / 2 + 0.8), 0, 1.6, d, floor - 1, 0.5, STONE, LIME);
    out.box((s * (w + hw)) / 4, 0, (w - hw) / 2, d, floor - 1, floor + 5.6, STONE).box(0, (s * (d + hd)) / 4, hw, (d - hd) / 2, floor - 1, floor + 5.2, STONE);
    // The doors of the cells, six on each long side.
    for (let i = 0; i < 6; i++) out.box((s * hw) / 2 - s * 0.05, ((i - 2.5) * hd) / 6.4, 0.12, 1.3, floor + 0.4, floor + 2.6, SHADE);
  }
  out.lid(rectangle(0, 0, hw, hd), floor, WATER);
  const [iw, id] = [hw - 6, hd - 7];
  out.box(0, 0, iw, id, floor - 1, floor + 0.9, STONE);
  for (const s of [-1, 1]) {
    out.box(0, s * (id / 2 + 0.8), 2.2, 1.6, floor - 1, floor + 0.3, STONE);
    for (let i = 0; i < 5; i++) {
      const y = ((i - 2) * id) / 5.1;
      out.box((s * iw) / 3.4, y, 2.1, 2.3, floor + 0.9, floor + 5.1, GRANITE);
      // Beams of granite over the pillars, and a few slabs of the roof that are left on one side.
      if (i < 4) out.box((s * iw) / 3.4, y + id / 10.2, 1.9, id / 5.1 + 2, floor + 5.1, floor + 6.9, GRANITE);
    }
  }
  out.box(-hw / 2 + 1.6, -hd * 0.32, 5.2, 6, floor + 5.6, floor + 6.8, GRANITE);
  // The passage comes from the left behind the hall, open to the sky for most of its length, and turns towards the hall.
  const y = -d / 2 - 5;
  for (const s of [-1, 1]) out.box(-reach / 2 + 3, y + s * 2.3, reach, 1.2, -4, 0.7, STONE, LIME);
  out.lid(rectangle(-reach / 2 + 3, y, reach, 3.4), 0.12, DARK);
};

/** A brewery: `count` long sheds side by side, each with two rows of vats over fires, 40 in a row. Low walls of brick keep the wind off. */
const brewery: Draw = (out, { width: w, depth: d, height: h, count = 8 }, look, random, seed) => {
  const gap = w / count;
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * gap;
    const long = d * (0.7 + random() * 0.3);
    const wide = Math.min(4.4, gap * 0.74);
    if (look === 'ruin') {
      ragged(out, rectangle(x, 0, wide, long), 0, 0.3, WORN, 0.6, seed + i, true, { least: 0.2, gaps: 0.6, part: 5 });
      continue;
    }
    const high = look === 'whole' ? h : 0.35;
    for (const s of [-1, 1]) out.box(x + (s * wide) / 2, 0, 0.6, long, -1, high, look === 'whole' ? WASH : BRICK).box(x, (s * long) / 2, look === 'whole' ? wide * 0.3 : wide, 0.6, -1, high, BRICK);
    out.lid(rectangle(x, 0, wide, long), 0.1, SMOKE);
    const vats = Math.floor(long / 0.95);
    for (let j = 0; j < vats; j++) for (const s of [-1, 1]) {
      const y = (j - (vats - 1) / 2) * 0.95;
      const top = look === 'whole' ? 0.85 : 0.3;
      out.round(x + s * 0.55, y, 0, top, 0.3, 0.43, POT, 6).disc(x + s * 0.55, y, top - 0.06, 0.4, look === 'whole' ? MASH : SMOKE, 6);
    }
  }
};

/** How high the ground of a field of chapels lies at a place in it. */
function under(relief: number[][] | undefined, w: number, d: number): (x: number, y: number) => number {
  if (!relief?.length || !relief[0]?.length) return () => 0;
  const [rows, columns] = [relief.length - 1, relief[0].length - 1];
  return (x, y) => {
    const [r, c] = [Math.min(rows, Math.max(0, (y / d + 0.5) * rows)), Math.min(columns, Math.max(0, (x / w + 0.5) * columns))];
    const [i, j] = [Math.min(Math.floor(r), Math.max(0, rows - 1)), Math.min(Math.floor(c), Math.max(0, columns - 1))];
    const at = (a: number, b: number) => relief[Math.min(a, rows)]![Math.min(b, columns)]!;
    const [u, v] = [r - i, c - j];
    return at(i, j) * (1 - u) * (1 - v) + at(i, j + 1) * (1 - u) * v + at(i + 1, j) * u * (1 - v) + at(i + 1, j + 1) * u * v;
  };
}

/** Chapels of mud brick without a grave, close together and all looking to the front: a vaulted room for the slabs with the names of a family, some with a walled yard, some solid. */
const chapels: Draw = (out, { width: w, depth: d, height: h, count = 80, relief }, look, random) => {
  const ground = under(relief, w, d);
  const cell = Math.sqrt((w * d) / count);
  const [nx, ny] = [Math.max(1, Math.round(w / cell)), Math.max(1, Math.round(d / cell))];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const large = random() < 0.16;
    const size = cell * (large ? 0.8 : 0.34 + random() * 0.34);
    const [x, y] = [((i + 0.5) / nx - 0.5) * w + (random() - 0.5) * (cell - size) * 0.8, ((j + 0.5) / ny - 0.5) * d + (random() - 0.5) * (cell - size) * 0.8];
    const [throwing, tall] = [random(), h * (large ? 1 : 0.4 + random() * 0.35)];
    if (throwing > 0.93) continue;
    const down = out.shift(x, y, ground(x, y));
    if (look === 'whole') {
      const deep = large ? size * 0.55 : size;
      const back = large ? -size * 0.22 : 0;
      out.box(0, back, size, deep, -1.2, tall * 0.72, throwing < 0.5 ? WASH : BRICK);
      vaulted(out, 0, back, size, deep, tall * 0.72, tall * 0.28, throwing < 0.5 ? WASH : BRICK);
      if (throwing < 0.75) out.box(0, back + deep / 2 + 0.04, size * 0.34, 0.1, 0, tall * 0.5, throwing < 0.4 ? STELA : SHADE);
      if (large) {
        // The yard before the chapel, open in the middle of its front.
        const y0 = back + deep / 2 + (size - deep) / 2;
        for (const s of [-1, 1]) out.box((s * (size - 0.4)) / 2, y0, 0.4, size - deep, -1, tall * 0.4, WASH).box((s * size) / 3, size * 0.5 + back + deep / 2 - size * 0.05, size / 3, 0.4, -1, tall * 0.4, WASH);
      }
    } else if (look === 'floor' || throwing < 0.55) {
      const high = look === 'floor' ? 0.7 : 0.45;
      for (const s of [-1, 1]) out.box((s * size) / 2, 0, 0.45, size, -1, high * (0.5 + random()), WORN);
      out.box(0, -size / 2, size, 0.45, -1, high * (0.5 + random()), WORN);
    }
    down();
  }
};

/** A monastery of Upper Egypt: one block of vaulted rooms and churches without windows to the outside, with `rooms` domes across and along on its roof. */
const deir: Draw = (out, { width: w, depth: d, height: h, rooms: [nx, ny] = [4, 3] }, look, _random, seed) => {
  if (look !== 'whole') {
    ragged(out, rectangle(0, 0, w, d), 0, h * 0.4, WORN, -1, seed);
    return;
  }
  out.box(0, 0, w, d, -1.5, h, WASH, ROOF);
  out.box(0, d / 2 + 0.05, 1.6, 0.12, 0, 2.3, SHADE);
  const r = Math.min(w / nx, d / ny) * 0.38;
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const [x, y] = [((i + 0.5) / nx - 0.5) * w, ((j + 0.5) / ny - 0.5) * d];
    out.round(x, y, h, h + r * 0.3, r, r, WASH, 12).dome(x, y, h + r * 0.3, r, r * 0.9, WASH, { sides: 12, rings: 4 });
  }
  // The cross over the middle of the front.
  out.box(0, d / 2 - 1, 0.2, 0.2, h, h + 3.2, SHADE).box(0, d / 2 - 1, 1.2, 0.2, h + 2.2, h + 2.4, SHADE);
};

const FORMS: Record<Abydene['form'], Draw> = { royal, fort, boats, osireion, brewery, chapels, deir };

/** What is drawn for a recipe of the kind `abydene`. */
export function abydene(out: Solids, shape: Abydene, look: Look, seed = 0): void {
  FORMS[shape.form](out, shape, look, dice(seed + 7), seed);
}
