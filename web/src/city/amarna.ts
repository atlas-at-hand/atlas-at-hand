// Solids for what Amarna has that no other Egyptian city of the atlas does: temples of the Aten whose courts lie open to the sun and
// are full of offering tables, the bridge between the king's palace and his house, estates behind walls with their granaries, wells
// and garden shrines, a village of equal houses for workmen, platforms with ramps in the desert, tablets cut into the cliffs, and the
// graves of ordinary people. landmarks.ts calls them. Sizes are those of the recipe in content/amarna/landmarks.yaml, and every height
// counts from the ground.

import { type Colour, MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Akhet = Extract<Shape, { kind: 'akhet' }>;
type Flat = readonly [number, number];
type Draw = (out: Solids, shape: Akhet, look: Look, random: () => number, seed: number) => void;

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
/** Walls of mud brick under plaster, whitewash and paint while they were lived in, and as they look bare. */
const MUD = plain([198, 174, 136]);
const WASH = plain([226, 212, 184]);
const BRICK = plain([150, 122, 90]);
const ROOF: Surface = { material: MATERIAL.terrace, colour: [196, 172, 132] };
const YARD: Surface = { material: MATERIAL.terrace, colour: [204, 182, 142] };
const LIME = plain([238, 230, 210]);
const CUT: Surface = { material: MATERIAL.blocks, colour: [222, 206, 172] };
const ROCK: Surface = { material: MATERIAL.sand, colour: [206, 180, 138] };
const SAND: Surface = { material: MATERIAL.sand, colour: [204, 180, 138] };
const EARTH: Surface = { material: MATERIAL.sand, colour: [166, 138, 102] };
const SHADE = plain([62, 50, 42]);
const RED = plain([168, 78, 58]);
const BLUE = plain([82, 120, 146]);
const GREEN = plain([98, 134, 92]);
/** Mats of reed over a room. */
const MAT = plain([182, 158, 112]);
const POLE = plain([122, 82, 54]);

/** Four sides that lean inwards, with a flat top. */
function batter(out: Solids, x: number, y: number, w: number, d: number, low: number, high: number, lean: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(x, y, w, d), rectangle(x, y, Math.max(0.05, w - 2 * lean), Math.max(0.05, d - 2 * lean))];
  foot.forEach((a, i) => {
    const j = (i + 1) % 4;
    out.quad([...a, low], [...foot[j]!, low], [...head[j]!, high], [...head[i]!, high], side);
  });
  if (top) out.lid(head, high, top);
}

/** A wall around a rectangle with a gap for the gate in the front, `at` metres right of the middle. */
function ring(out: Solids, w: number, d: number, high: number, thick: number, side: Surface, gate = 3, at = 0): void {
  out.box(0, -d / 2 + thick / 2, w, thick, -2, high, side);
  for (const s of [-1, 1]) {
    out.box((s * (w - thick)) / 2, 0, thick, d - 2 * thick, -2, high, side);
    const [from, to] = s < 0 ? [-w / 2, at - gate / 2] : [at + gate / 2, w / 2];
    if (to - from > 0.3) out.box((from + to) / 2, d / 2 - thick / 2, to - from, thick, -2, high, side);
  }
}

/** Two towers with a way between them that is open to the sky, as all gates in the temples of the Aten were, and poles with cloth before them. */
function gateway(out: Solids, y: number, wide: number, deep: number, high: number, way: number, masts: number, stone: Surface): void {
  const tower = (wide - way) / 2;
  for (const s of [-1, 1]) {
    const x = s * (way / 2 + tower / 2);
    batter(out, x, y, tower, deep, -2, high, Math.min(deep * 0.16, high * 0.07), stone, null);
    out.box(x, y, tower - deep * 0.2, deep * 0.82, high, high + 0.35, RED, null).box(x, y, tower, deep, high + 0.35, high + 1, BLUE, ROOF);
    for (let i = 0; i < masts; i++) {
      const at = x + (tower * 0.8 * (i + 0.5)) / masts - tower * 0.4;
      out.round(at, y + deep / 2 + 0.5, 0, high * 1.3, 0.32, 0.18, POLE, 5).box(at + 0.9, y + deep / 2 + 0.5, 1.6, 0.1, high * 1.1, high * 1.28, RED);
    }
  }
}

/** Offering tables in rows on a piece of ground, but for a way through the middle. */
function tables(out: Solids, x: number, y: number, w: number, d: number, gap: number, side: Surface, high: number, way: number, share: number, random: () => number): void {
  const [nx, ny] = [Math.floor(w / gap), Math.floor(d / gap)];
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
    const at: Flat = [(i - (nx - 1) / 2) * gap, y + (j - (ny - 1) / 2) * gap];
    if (Math.abs(at[0]) < way / 2 || random() > share) continue;
    out.box(x + at[0], at[1], gap * 0.46, gap * 0.46, 0, high * (share < 1 ? 0.5 + random() * 0.5 : 1), side);
  }
}

/** A column like a bundle of papyrus, painted. */
function reed(out: Solids, x: number, y: number, high: number, side: Surface, painted: boolean): void {
  const r = Math.max(0.3, high / 11);
  out.round(x, y, 0, high * 0.72, r * 0.95, r * 0.85, side, 7).round(x, y, high * 0.72, high * 0.95, r * 1.2, r * 0.8, painted ? GREEN : side, 7).box(x, y, r * 1.6, r * 1.6, high * 0.95, high, side);
}

/** A heap of what fell, with uneven sides. */
function heaped(out: Solids, x: number, y: number, w: number, d: number, high: number, side: Surface, random: () => number): void {
  const n = 14;
  const at = (share: number, wob: number[]) => wob.map((v, i): Flat => [x + (Math.cos((i * 2 * Math.PI) / n) * w * share * v) / 2, y + (Math.sin((i * 2 * Math.PI) / n) * d * share * v) / 2]);
  const wob = Array.from({ length: n }, () => 0.86 + random() * 0.28);
  const rings = [[1.12, -1], [0.98, 0.02], [0.72, high * 0.7], [0.34, high]].map(([share, z]) => ({ points: at(share!, wob), z: z! }));
  for (let k = 0; k + 1 < rings.length; k++) rings[k]!.points.forEach((a, i) => {
    const j = (i + 1) % n;
    out.quad([...a, rings[k]!.z], [...rings[k]!.points[j]!, rings[k]!.z], [...rings[k + 1]!.points[j]!, rings[k + 1]!.z], [...rings[k + 1]!.points[i]!, rings[k + 1]!.z], side);
  });
  out.lid(rings.at(-1)!.points, high, side);
}

/**
 * A temple of the Aten without a roof: `courts` one behind the other between walls, each behind a gate, and full of offering tables. `porch` puts
 * a court with rows of columns first. Once its stones were carried away only sand and gypsum were left (`ruin`). Today new blocks show its plan
 * (`floor`), with so many `columns` put up again.
 */
const sunlit: Draw = (out, { width: w, depth: d, height: h, courts = 2, porch, masts = 0, gap = 2.4, columns = 0 }, look, random, seed) => {
  const thick = 2.2;
  const each = d / courts;
  if (look !== 'whole') {
    const laid = look === 'floor';
    out.lid(rectangle(0, 0, w, d), 0.1, laid ? YARD : SAND);
    const [side, high] = laid ? [LIME, 0.45] : [ROCK, 0.7];
    const lines: Flat[][] = [rectangle(0, 0, w, d)];
    for (let i = 1; i < courts; i++) lines.push([[-w / 2, d / 2 - i * each], [w / 2, d / 2 - i * each]]);
    if (laid) {
      ring(out, w, d, high, 1.4, side, 5);
      for (let i = 1; i < courts; i++) for (const s of [-1, 1]) out.box((s * (w + 5)) / 4, d / 2 - i * each, (w - 5) / 2, 1.6, -1, high, side);
    } else lines.forEach((line, i) => ragged(out, line, 0, high, side, 1.6, seed + i, i === 0, { least: 0.1, gaps: 0.45, part: 5 }));
    for (let i = 0; i < columns; i++) reed(out, ((i % 2 ? 1 : -1) * (Math.floor(i / 2) + 1.2) * w) / 9, d / 2 - each - 3, h * 0.95, LIME, false);
    return;
  }
  out.lid(rectangle(0, 0, w, d), 0.14, YARD);
  for (const s of [-1, 1]) out.box((s * (w - thick)) / 2, 0, thick, d, -2, h, LIME, ROOF);
  out.box(0, -d / 2 + thick / 2, w, thick, -2, h, LIME, ROOF);
  for (let i = 0; i < courts; i++) {
    const front = d / 2 - i * each;
    // The gates grow lower towards the back.
    gateway(out, front - 2, w + (i ? 0 : 3), i ? 3 : 4.6, h * (i ? 1.25 - i * 0.03 : 1.6), Math.min(6, w * 0.2), i ? 0 : masts, LIME);
    const [y, deep] = [front - each / 2 - 1.5, each - 9];
    if (porch && i === 0) {
      for (const s of [-1, 1]) {
        for (let j = 0; j < 4; j++) for (const k of [0.62, 0.86]) reed(out, (s * w * k) / 2, y + ((j - 1.5) * deep) / 4, h * 0.95, LIME, true);
        out.box((s * w * 0.76) / 2, y, w * 0.2, deep, h * 0.95, h * 1.08, LIME, ROOF);
      }
      continue;
    }
    tables(out, 0, y, w - 7, deep, gap, LIME, 0.95, Math.min(5, w * 0.16), 1, random);
    // The altar with steps in the middle of the court.
    out.box(0, y - deep * 0.18, 3.4, 3.4, 0, 1.7, LIME).box(0, y - deep * 0.18 + 2.7, 1.8, 2, 0, 0.85, LIME);
  }
};

/** Fields of offering tables of brick beside a temple, with a platform and its stair in the middle if there is `stair`. */
const altars: Draw = (out, { width, depth, height, gap = 4, stair }, look, random) => {
  const whole = look === 'whole';
  tables(out, 0, 0, width, depth, gap, whole ? WASH : BRICK, whole ? height : height * 0.5, stair ? 14 : 0, whole ? 1 : 0.3, random);
  if (!stair) return;
  const high = whole ? 2 : 0.6;
  out.box(0, 0, 9, 12, -1, high, whole ? WASH : BRICK, YARD);
  if (whole) for (let i = 0; i < 6; i++) out.box(0, 6.4 + i * 0.8, 3.4, 0.8, -1, high * (1 - (i + 0.5) / 6), WASH);
};

/** The covered bridge over the Royal Road: `width` long, `depth` wide, on two piers of brick, with a ramp down at each end. */
const bridge: Draw = (out, { width: w, depth: d, height: h }, look, random) => {
  const [road, pier, deck] = [w * 0.14, w * 0.1, h * 0.62];
  if (look !== 'whole') {
    for (const s of [-1, 1]) for (let i = 0; i < 3; i++) out.box(s * (road / 2 + pier / 2) + (i - 1) * pier * 0.33, 0, pier * 0.33, d * (0.8 + random() * 0.2), -2, h * (0.14 + random() * 0.22), BRICK);
    return;
  }
  for (const s of [-1, 1]) {
    const [near, far] = [road / 2 + pier, road / 2 + pier + w * 0.09];
    out.box(s * (road / 2 + pier / 2), 0, pier, d, -2, deck, WASH, null);
    // Beyond the way for those on foot the ramp comes down.
    out.box(s * (far + w * 0.02), 0, w * 0.04, d, -2, deck, WASH, null);
    const run = w / 2 - far - w * 0.04;
    const [a, b] = [s * (far + w * 0.04), s * (far + w * 0.04 + run)];
    const corners: Flat[] = s > 0 ? [[a, d / 2], [a, -d / 2], [b, -d / 2], [b, d / 2]] : [[a, -d / 2], [a, d / 2], [b, d / 2], [b, -d / 2]];
    const [p, q, r, t] = [corners[0]!, corners[1]!, corners[2]!, corners[3]!];
    out.quad([...p, deck], [...q, deck], [...r, 0], [...t, 0], ROOF);
    for (const e of [-1, 1]) {
      const y = (e * d) / 2;
      const [m, n] = e * s > 0 ? [b, a] : [a, b];
      const z = (x: number) => (x === a ? deck + 1 : 0.8);
      out.quad([m, y, -1], [n, y, -1], [n, y, z(n)], [m, y, z(m)], WASH).quad([n, y, -1], [m, y, -1], [m, y, z(m)], [n, y, z(n)], WASH);
    }
    out.box((s * (near + far)) / 2, 0, far - near + 0.2, d, deck - 0.9, deck, POLE, ROOF);
  }
  out.box(0, 0, road + 0.2, d, deck - 1.1, deck, POLE, ROOF);
  // The gallery on it, open above, with a room over the road.
  const long = w * 0.6;
  for (const e of [-1, 1]) out.box(0, e * (d / 2 - 0.4), long, 0.8, deck, deck + 2.6, WASH);
  out.box(0, 0, road + pier * 2, d, deck, h, WASH, ROOF).box(0, 0, road + pier * 2 + 0.6, d + 0.6, h, h + 0.7, BLUE, ROOF);
  for (const e of [-1, 1]) out.box(0, (e * d) / 2, road * 0.6, 0.12, deck + 1, h - 0.7, RED);
};

/** A house of the city: rooms around a higher hall with small windows under its roof, and a stair to the terrace. */
function house(out: Solids, x: number, y: number, w: number, d: number, high: number, rich: boolean): void {
  const [low, side] = [high * 0.64, rich ? WASH : MUD];
  out.box(x, y, w, d, -2, low, side, ROOF).box(x, y, w * 0.98, d * 0.98, low, low + 0.5, side, ROOF);
  out.box(x - w * 0.04, y, w * 0.5, d * 0.46, low, high, side, ROOF);
  for (const s of [-1, 1]) for (let i = 0; i < 3; i++) out.box(x - w * 0.04 + (i - 1) * w * 0.14, y + s * d * 0.232, w * 0.05, 0.1, low + 0.9, high - 0.5, SHADE);
  // The upper room over the front, open to the north wind behind two posts.
  out.box(x + w * 0.24, y + d * 0.34, w * 0.44, d * 0.24, low, high * 0.96, side, ROOF).box(x + w * 0.24, y + d * 0.465, w * 0.3, 0.1, low + 0.8, high * 0.84, SHADE);
  // The porch and the door, its frame of limestone painted yellow.
  out.box(x - w * 0.3, y + d / 2 + 1.1, 3.4, 2.4, -1, low * 0.86, side, ROOF).box(x - w * 0.3, y + d / 2 + 2.34, 1.9, 0.14, 0, low * 0.74, plain([224, 192, 112])).box(x - w * 0.3, y + d / 2 + 2.42, 1.2, 0.12, 0, low * 0.62, SHADE);
}

/** Storerooms for grain, round under a dome. */
function silo(out: Solids, x: number, y: number, r: number, high: number): void {
  out.round(x, y, -1, high * 0.5, r, r * 0.94, WASH, 12).dome(x, y, high * 0.5, r * 0.94, high * 0.5, WASH, { sides: 12, rings: 4 });
}

/**
 * The estate of a rich family behind a wall: the `house` (its width and depth), `silos` for grain, sheds along the back, a well, and with
 * `shrine` a chapel with a small gate of its own in the garden. A ruin keeps low walls, more sharply cut where it was dug out (`floor`).
 */
const estate: Draw = (out, { width: w, depth: d, height: h, house: [hw, hd] = [w * 0.4, d * 0.4], silos = 3, shrine }, look, random, seed) => {
  const at: Flat = [-w / 2 + hw / 2 + w * 0.12, -d * 0.02];
  if (look !== 'whole') {
    const dug = look === 'floor';
    const [side, high] = [dug ? BRICK : EARTH, dug ? 1.3 : 0.8];
    const wear = { least: dug ? 0.45 : 0.12, gaps: dug ? 0.06 : 0.3, part: 4 };
    out.lid(rectangle(...at, hw + 3, hd + 3), 0.1, SAND);
    ragged(out, rectangle(0, 0, w, d), 0, high * 0.7, side, 0.7, seed, true, wear);
    ragged(out, rectangle(...at, hw, hd), 0, high, side, 0.7, seed + 1, true, wear);
    ragged(out, rectangle(...at, hw * 0.5, hd * 0.46), 0, high, side, 0.6, seed + 2, true, wear);
    for (const s of [-1, 1]) for (const e of [-0.24, 0.24]) ragged(out, [[at[0] + s * hw * 0.25, at[1] + hd * e], [at[0] + s * hw * 0.5, at[1] + hd * e]], 0, high * 0.8, side, 0.5, seed + 3 + s + e * 10, false, wear);
    for (let i = 0; i < silos; i++) out.round(w / 2 - 3.4, -d / 2 + 5 + i * 3.6, -1, high * (0.3 + random() * 0.4), 1.4, 1.4, side, 10).disc(w / 2 - 3.4, -d / 2 + 5 + i * 3.6, high * 0.3, 1.36, SAND, 10);
    return;
  }
  const gate = w * 0.24;
  ring(out, w, d, 2.7, 0.7, MUD, 3, gate);
  for (const s of [-1, 1]) out.box(gate + s * 2.1, d / 2, 1.3, 1.6, -1, 3.8, WASH);
  house(out, ...at, hw, hd, h, true);
  for (let i = 0; i < silos; i++) silo(out, w / 2 - 3.4, -d / 2 + 5 + i * 3.6, 1.5, 3.4);
  // Kitchens, stables and the rooms of the servants along the back wall, some of them open yards.
  const rooms = Math.max(2, Math.round((w * 0.72) / 5));
  for (let i = 0; i < rooms; i++) {
    const [x, wide] = [-w / 2 + 1 + (w * 0.72 * (i + 0.5)) / rooms, (w * 0.72) / rooms];
    if (random() < 0.24) out.box(x + wide / 2, -d / 2 + 2.8, 0.4, 4, -1, 1.9, MUD);
    else out.box(x, -d / 2 + 2.8, wide, 4.2, -1, 2.4 + random() * 0.6, MUD, ROOF);
  }
  const well: Flat = [w * 0.3, 0];
  out.round(...well, -1, 0.7, 1.5, 1.5, MUD, 12).disc(...well, 0.72, 1.2, SHADE, 12);
  if (!shrine) return;
  const [x, y] = [w * 0.18, d * 0.26];
  for (const s of [-1, 1]) batter(out, x + s * 2, y + 4.6, 2.2, 1.2, -1, 3.6, 0.15, WASH);
  out.box(x, y, 5.4, 6.4, -1, 0.9, WASH, YARD).box(x, y - 1.4, 4.6, 3, 0.9, 3.5, WASH, ROOF).box(x, y + 0.14, 1.4, 0.1, 0.9, 2.8, SHADE).box(x, y + 3.6, 1.8, 1, -1, 0.5, WASH);
  for (const s of [-1, 1]) reed(out, x + s * 1.8, y + 2, 3.2, WASH, true);
};

/** A village inside a square wall: `rows` of houses, all alike, each five metres wide, along straight lanes. One larger house stands at the corner. */
const village: Draw = (out, { width: w, depth: d, height: h, rows = 6 }, look, random, seed) => {
  const whole = look === 'whole';
  const each = (w - 2) / rows;
  const deep = each - 2.1;
  const count = Math.floor((d - 4) / 5.2);
  if (whole) ring(out, w, d, h * 0.95, 0.8, MUD, 2.4, w * 0.28);
  else ragged(out, rectangle(0, 0, w, d), 0, 1.3, look === 'floor' ? BRICK : EARTH, 0.8, seed, true, { least: 0.3, gaps: 0.12, part: 5 });
  for (let i = 0; i < rows; i++) for (let j = 0; j < count; j++) {
    const [x, y] = [-w / 2 + 1 + each * (i + 0.5) + 1, (j - (count - 1) / 2) * 5.2];
    if (whole) {
      const [low, mid] = [h * (0.62 + random() * 0.08), h * (0.8 + random() * 0.08)];
      const s = i % 2 ? 1 : -1;
      // The front room, partly under mats, the living room, and the kitchen with its stair behind.
      out.box(x + s * deep * 0.34, y, deep * 0.32, 5, -1, low, MUD, random() < 0.4 ? MAT : ROOF);
      out.box(x, y, deep * 0.36, 5, -1, mid, MUD, ROOF);
      out.box(x - s * deep * 0.34, y, deep * 0.32, 5, -1, random() < 0.35 ? h : low, MUD, ROOF);
      continue;
    }
    const side = look === 'floor' ? BRICK : EARTH;
    const wear = { least: look === 'floor' ? 0.45 : 0.1, gaps: look === 'floor' ? 0.08 : 0.35, part: 3 };
    ragged(out, rectangle(x, y, deep, 4.9), 0, look === 'floor' ? 1.5 : 0.8, side, 0.4, seed + i * 31 + j, true, wear);
    for (const s of [-1, 1]) ragged(out, [[x + (s * deep) / 6, y - 2.4], [x + (s * deep) / 6, y + 2.4]], 0, look === 'floor' ? 1.4 : 0.7, side, 0.35, seed + i * 31 + j + s * 500, false, wear);
  }
};

/** A platform with ramps on all sides, or on the front and back only (`ramps` 2), and with a kiosk of columns on it if `kiosk`. */
const dais: Draw = (out, { width: w, depth: d, height: h, ramps = 4, kiosk }, look, random) => {
  if (look !== 'whole') return heaped(out, 0, 0, w * 1.2, d * 1.2, h * 0.4, EARTH, random);
  out.box(0, 0, w, d, -1, h, WASH, YARD);
  const [run, wide] = [h * 5, Math.min(4, w * 0.3)];
  for (const [ux, uy] of ([[0, 1], [0, -1], [1, 0], [-1, 0]] as Flat[]).slice(0, ramps)) {
    const [half, side] = [ux ? w / 2 : d / 2, wide / 2];
    const p = (along: number, across: number): Flat => [ux * along + uy * across, uy * along - ux * across];
    const [a, b, c, e] = [p(half, -side), p(half, side), p(half + run, side), p(half + run, -side)];
    out.quad([...a, h], [...e, 0], [...c, 0], [...b, h], YARD).quad([...a, h], [...b, h], [...c, 0], [...e, 0], YARD);
    for (const [m, n] of [[a, e], [b, c]] as [Flat, Flat][]) out.triangle([...m, 0], [...n, 0], [...m, h], WASH).triangle([...n, 0], [...m, 0], [...m, h], WASH);
  }
  if (!kiosk) return;
  const [nx, ny] = [Math.max(2, Math.round(w / 5)), Math.max(2, Math.round(d / 5))];
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) if (i === 0 || j === 0 || i === nx - 1 || j === ny - 1) out.box(-w * 0.42 + (i * w * 0.84) / (nx - 1), -d * 0.42 + (j * d * 0.84) / (ny - 1), 0.7, 0.7, h, h + 4, WASH);
  out.box(0, 0, w * 0.5, d * 0.5, h, h + 4.1, WASH, ROOF).box(0, 0, w * 0.92, d * 0.92, h + 4, h + 4.6, BLUE, ROOF);
};

/** Someone standing, `tall` metres high, broken off at the share `left`. */
function figure(out: Solids, x: number, y: number, tall: number, side: Surface, left = 1): void {
  const z = (share: number) => Math.min(share, left) * tall;
  out.box(x, y, tall * 0.26, tall * 0.2, -0.5, z(0.5), side);
  if (left > 0.5) out.box(x, y, tall * 0.34, tall * 0.2, z(0.5), z(0.82), side);
  if (left > 0.85) out.box(x, y, tall * 0.17, tall * 0.18, z(0.82), z(1), side);
}

/**
 * A tablet cut into the cliff, round at the top, that says where the city ends: the sun and the king's family above, lines of writing below.
 * So many `statues` stand on each side of its foot, and `stair` is one of our time. `lost` is the hole that thieves or powder left. The rock around it is drawn with it.
 */
/** A worn lump of the cliff, `wide` and `deep` from its middle, that goes on into the slope below it. */
const boulder = (out: Solids, x: number, y: number, wide: number, deep: number, high: number, random: () => number): void => {
  const bumps = Array.from({ length: 11 }, () => 0.82 + random() * 0.3);
  const ring = (share: number, z: number): [number, number, number][] => bumps.map((bump, i) => {
    const angle = (i * 2 * Math.PI) / bumps.length;
    return [x + Math.cos(angle) * wide * share * bump, y + Math.sin(angle) * deep * share * bump, z * (0.94 + 0.1 * bump)];
  });
  const rings = [ring(1.25, -9), ring(1.08, 0), ring(0.98, high * 0.5), ring(0.78, high * 0.85), ring(0.42, high)];
  const top: [number, number, number] = [x, y, high * 1.02];
  for (const [i, low] of rings.entries()) for (let k = 0; k < bumps.length; k++) {
    const next = (k + 1) % bumps.length;
    const over = rings[i + 1];
    if (!over) out.triangle(low[k]!, low[next]!, top, ROCK);
    else out.triangle(low[k]!, low[next]!, over[next]!, ROCK).triangle(low[k]!, over[next]!, over[k]!, ROCK);
  }
};
/** Doors of tombs or quarries, each in a face that was cut smooth into the foot of a slope. */
const tomb: Draw = (out, { width: w, height: h, count = 1, gap = 14 }, _look, random) => {
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * gap;
    const high = h + 1 + random() * 0.8;
    for (const s of [-1, 1]) boulder(out, x + s * (w * 1.6 + 2.4), -4.6, 3.6, 4.6, high * (0.5 + random() * 0.25), random);
    boulder(out, x, -9, w * 2 + 4, 8, high + 0.4, random);
    out.box(x, -2, w * 2.8, 3, -6, high, ROCK).box(x, -0.46, w * 2.6, 0.1, -3, high - 0.3, CUT).box(x, -0.4, w, 0.12, -0.2, h * 0.82, SHADE);
  }
};
const stela: Draw = (out, { width: w, height: h, statues = 1, stair, lost }, look, random) => {
  const whole = look === 'whole';
  const [side, tall] = [w / 2 + 2.6 + statues * 1.5, h + 2.2];
  // The face that was cut back into the slope, with the rough rock around it.
  out.box(0, -3.1, w + 1.2, 4, -9, h + 0.5, ROCK);
  boulder(out, 0, -11.5, side * 1.9, 9, tall, random);
  for (const s of [-1, 1]) {
    boulder(out, s * side * 0.95, -6.5, side * 0.7, 5.2, tall * (0.55 + random() * 0.2), random);
    boulder(out, s * side * 1.7, -7 - random() * 2, side * 0.8, 6, tall * (0.2 + random() * 0.2), random);
  }
  batter(out, 0, 0.9, side * 2, 4.6, -9, 0, 0.5, ROCK);
  if (lost) {
    out.box(0, -1.08, w * 1.15, 0.12, 0.2, h, SHADE);
    for (let i = 0; i < 9; i++) out.box((random() - 0.5) * side * 1.7, 0.4 + random() * 2, 0.6 + random(), 0.6 + random(), -0.5, 0.3 + random() * 0.9, ROCK);
    return;
  }
  const face = whole ? LIME : CUT;
  const y = -1;
  const spring = h - w * 0.36;
  out.box(0, y, w, 0.24, 0, spring, face, null);
  const arch = Array.from({ length: 13 }, (_, i): Flat => [Math.cos((i * Math.PI) / 12) * (w / 2), spring + Math.sin((i * Math.PI) / 12) * w * 0.36]);
  for (let i = 1; i < 12; i++) out.triangle([arch[0]![0], y + 0.12, arch[0]![1]], [arch[i + 1]![0], y + 0.12, arch[i + 1]![1]], [arch[i]![0], y + 0.12, arch[i]![1]], face);
  const lines = Math.round(spring / 0.42);
  const ink = plain(whole ? [176, 156, 122] : [196, 172, 132]);
  for (let i = 0; i < lines; i++) if (whole || random() < 0.7) out.box(0, y + 0.13, w * 0.88 * (whole ? 1 : 0.5 + random() * 0.5), 0.04, 0.4 + i * 0.4, 0.52 + i * 0.4, ink);
  // The disc with its rays, and the family below it with their arms raised.
  const sun = h - w * 0.13;
  for (let i = 0; i < 10; i++) {
    const [a, b] = [(i * Math.PI) / 5, ((i + 1) * Math.PI) / 5];
    out.triangle([0, y + 0.16, sun], [Math.cos(b) * w * 0.07, y + 0.16, sun + Math.sin(b) * w * 0.07], [Math.cos(a) * w * 0.07, y + 0.16, sun + Math.sin(a) * w * 0.07], whole ? RED : ink);
  }
  for (const [x, size] of [[-0.24, 0.2], [-0.34, 0.15], [0.24, 0.2], [0.34, 0.15]] as Flat[]) out.box(x * w, y + 0.14, w * 0.05, 0.06, spring + 0.1, spring + 0.1 + size * w, ink);
  for (let i = 0; i < statues; i++) for (const s of [-1, 1]) figure(out, s * (w / 2 + 1 + i * 1.5), 0, 2.6 - i * 0.5, whole ? LIME : CUT, whole ? 1 : 0.55 + random() * 0.3);
  if (stair) for (let i = 0; i < 24; i++) out.box(0, 3.4 + i * 1.1, 2.4, 1.1, -14, -0.3 * (i + 1), CUT);
};

/**
 * Graves dug in rows in the sand of a wadi, `count` of them, each under a low heap of sand and stones, a few with a stone set up. Robbers opened
 * most of them, and hollows are left (`ruin`).
 */
/** How high the ground lies at a place of a field with the heights `relief`, blended between them. */
const under = (relief: number[][] | undefined, across: number, along: number): number => {
  if (!relief) return 0;
  const [r, c] = [along * (relief.length - 1), across * (relief[0]!.length - 1)];
  const [r0, c0] = [Math.min(Math.floor(r), relief.length - 2), Math.min(Math.floor(c), relief[0]!.length - 2)];
  const row = (i: number) => relief[i]![c0]! * (1 - c + c0) + relief[i]![c0 + 1]! * (c - c0);
  return row(r0) * (1 - r + r0) + row(r0 + 1) * (r - r0);
};
const graves: Draw = (out, { width, depth, count = 120, relief }, look, random) => {
  for (let i = 0; i < count; i++) {
    const [across, along, long] = [random(), random(), 1.5 + random() * 0.8];
    const [x, y, z] = [(across - 0.5) * width, (along - 0.5) * depth, under(relief, across, along)];
    if (look === 'whole') {
      batter(out, x, y, long * 0.55, long * 1.2, z - 0.6, z + 0.34 + random() * 0.2, 0.28, random() < 0.7 ? EARTH : ROCK);
      if (random() < 0.05) out.prism([[x - 0.35, y + long * 0.62], [x - 0.35, y + long * 0.5], [x + 0.35, y + long * 0.5], [x + 0.35, y + long * 0.62]].reverse() as [number, number][], z, z + 1, LIME);
    } else if (random() < 0.6) {
      // The sand that was thrown out lies around the hole.
      out.round(x, y, z - 0.8, z + 0.2, long * 0.95, long * 0.62, SAND, 9).disc(x, y, z + 0.06, long * 0.62, EARTH, 9);
    }
  }
};

/** Long blocks of storerooms and workshops, `rows` of them with lanes between. */
const stores: Draw = (out, { width: w, depth: d, height: h, rows = 3 }, look, _random, seed) => {
  const each = d / rows;
  const rooms = Math.max(3, Math.round(w / 4.4));
  for (let i = 0; i < rows; i++) {
    const [y, deep] = [-d / 2 + each * (i + 0.5), each * 0.72];
    for (let j = 0; j < rooms; j++) {
      const [x, wide] = [-w / 2 + (w * (j + 0.5)) / rooms, w / rooms];
      if (look !== 'whole') {
        ragged(out, [[x - wide / 2, y - deep / 2], [x - wide / 2, y + deep / 2]], 0, look === 'floor' ? 1.1 : 0.7, look === 'floor' ? BRICK : EARTH, 0.6, seed + i * 71 + j, false, { least: 0.2, gaps: 0.3, part: 4 });
        continue;
      }
      // Low vaults of brick side by side, with the door in the front.
      out.box(x, y, wide, deep, -1, h * 0.62, MUD, null);
      const bow = Array.from({ length: 6 }, (_, k): Flat => [x + Math.cos((k * Math.PI) / 5) * (wide / 2), h * 0.62 + Math.sin((k * Math.PI) / 5) * h * 0.38]);
      for (let k = 0; k < 5; k++) out.quad([bow[k]![0], y - deep / 2, bow[k]![1]], [bow[k]![0], y + deep / 2, bow[k]![1]], [bow[k + 1]![0], y + deep / 2, bow[k + 1]![1]], [bow[k + 1]![0], y - deep / 2, bow[k + 1]![1]], MUD);
      for (const e of [-1, 1]) for (let k = 1; k < 5; k++) {
        const [a, b, c] = [bow[0]!, bow[k]!, bow[k + 1] ?? bow[k]!].map(([bx, bz]) => [bx, y + (e * deep) / 2, bz] as const) as [readonly [number, number, number], readonly [number, number, number], readonly [number, number, number]];
        if (e > 0) out.triangle(a, c, b, MUD);
        else out.triangle(a, b, c, MUD);
      }
      out.box(x, y + deep / 2, wide * 0.36, 0.14, 0, h * 0.5, SHADE);
    }
    if (look !== 'whole') ragged(out, [[-w / 2, y - deep / 2], [w / 2, y - deep / 2]], 0, look === 'floor' ? 1.1 : 0.7, look === 'floor' ? BRICK : EARTH, 0.6, seed + i, false);
  }
};

/** Offices and workshops of mud brick in `rows`: rooms under flat roofs, open courts between them, and a stair to some of the roofs. */
const offices: Draw = (out, shape, look, random, seed) => {
  if (look !== 'whole') return stores(out, shape, look, random, seed);
  const { width: w, depth: d, height: h, rows = 3 } = shape;
  const [each, units] = [d / rows, Math.max(2, Math.round(w / 9))];
  const wide = w / units;
  for (let i = 0; i < rows; i++) for (let j = 0; j < units; j++) {
    const [x, y, deep] = [-w / 2 + wide * (j + 0.5), -d / 2 + each * (i + 0.5), each * 0.8];
    const high = h * (0.8 + random() * 0.2);
    // The front half of every third house or so is a court behind a wall.
    const open = random() < 0.36;
    const back = open ? deep * 0.52 : deep;
    out.box(x, y - (deep - back) / 2, wide - 0.2, back, -1, high, MUD, ROOF);
    if (open) for (const s of [-1, 1]) out.box(x + s * (wide / 2 - 0.35), y + back / 2, 0.5, deep - back, -1, h * 0.6, MUD);
    const front = y + deep / 2;
    if (open) for (const s of [-1, 1]) out.box(x + s * (wide * 0.29), front - 0.25, wide * 0.4, 0.5, -1, h * 0.6, MUD);
    else out.box(x, front, 1.2, 0.14, 0, high * 0.58, SHADE);
    if (random() < 0.4) out.box(x + wide * 0.16, y - deep * 0.24, wide * 0.5, deep * 0.34, high, high + h * 0.46, MUD, ROOF);
  }
};

const FORMS: Record<Akhet['form'], Draw> = { sunlit, altars, bridge, estate, village, dais, stela, graves, stores, offices, tomb };

/** One of the FORMS above, as large as the recipe says. */
export function akhet(out: Solids, shape: Akhet, look: Look, seed = 0): void {
  FORMS[shape.form](out, shape, look, dice(seed + 53), seed);
}
