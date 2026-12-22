// Solids for the buildings of Uruk: temples and halls of the time of Uruk with a long hall between rows of rooms (tripartite), courts and
// halls of pillars set with cones of coloured clay (conecourt), the high terrace of the White Temple (anu), the temple of the Kassite king
// Karaindash with gods and goddesses of moulded brick (karaindash) and the Parthian temple of Gareus (gareus). landmarks.ts calls them.
// Sizes are those of the recipe in content/uruk/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number]): Surface => ({ material, colour });
/** Mud brick under a coat of clay, limewash, red wash, limestone, baked brick, earth roofs, floors, dust and shade. */
const MUD = tone(MATERIAL.plain, [201, 176, 134]);
const LIME = tone(MATERIAL.plain, [234, 229, 214]);
const RED = tone(MATERIAL.plain, [168, 92, 66]);
const STONE = tone(MATERIAL.blocks, [206, 196, 170]);
const BAKED = tone(MATERIAL.plain, [198, 164, 114]);
const ROOF = tone(MATERIAL.plain, [178, 154, 118]);
const FLOOR = tone(MATERIAL.terrace, [196, 176, 138]);
const DUST = tone(MATERIAL.sand, [186, 162, 124]);
const SHADE = tone(MATERIAL.plain, [66, 52, 40]);
/** The heads of the cones: red, black and the pale clay. */
const CONES = [tone(MATERIAL.plain, [150, 62, 44]), tone(MATERIAL.plain, [52, 46, 44]), tone(MATERIAL.plain, [226, 208, 172])] as const;

const SKINS = { mud: MUD, lime: LIME, red: RED, stone: STONE, cones: MUD } as const;

/** A strip of wall seen from the right side of its direction, from `s` to `t` metres along a line and a little before it. */
type Strip = (s: number, t: number, low: number, high: number, surface: Surface, before?: number) => void;

const strips = (out: Solids, a: Flat, b: Flat): { length: number; strip: Strip; spot: (along: number, away: number) => Flat } => {
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
  const spot = (along: number, away: number): Flat => [a[0] + ux * along + uy * away, a[1] + uy * along - ux * away];
  return { length, spot, strip: (s, t, low, high, surface, before = 0.08) => void out.wall(spot(s, before), spot(t, before), low, high, surface) };
};

/** A mosaic of cones on a stretch of wall: bands of colour, and rows of lozenges between them. */
function mosaic(out: Solids, a: Flat, b: Flat, low: number, high: number, before = 0.08): void {
  const { length, strip, spot } = strips(out, a, b);
  const [red, black, pale] = CONES;
  const tall = high - low;
  strip(0, length, low, low + tall * 0.1, black, before);
  strip(0, length, low + tall * 0.1, low + tall * 0.9, pale, before);
  strip(0, length, low + tall * 0.9, high, red, before);
  const count = Math.max(1, Math.round(length / 1.5));
  const half = length / count / 2;
  const [z0, z1] = [low + tall * 0.14, low + tall * 0.86];
  const rows = Math.max(1, Math.round((z1 - z0) / 2.4));
  for (let row = 0; row < rows; row++) {
    const [from, to] = [z0 + ((z1 - z0) * row) / rows, z0 + ((z1 - z0) * (row + 1)) / rows];
    for (let i = 0; i < count; i++) {
      const at = (2 * i + 1) * half;
      const point = (along: number, z: number) => [...spot(along, before + 0.05), z] as const;
      const colour = (i + row) % 2 ? red : black;
      out.quad(point(at, from), point(at + half * 0.86, (from + to) / 2), point(at, to), point(at - half * 0.86, (from + to) / 2), colour);
    }
  }
}

/** Shallow buttresses and the niches between them along every side of a rectangle, `every` so many metres. */
function buttressed(out: Solids, x: number, y: number, width: number, depth: number, low: number, high: number, skin: Surface, cones: boolean, every = 4.4): void {
  const ring = rectangle(x, y, width, depth);
  ring.forEach((a, k) => {
    const b = ring[(k + 1) % 4]!;
    const { length, spot } = strips(out, a, b);
    const count = Math.max(2, Math.round(length / every));
    const step = length / count;
    for (let i = 0; i <= count; i++) {
      const at = Math.min(length - 0.9, Math.max(0.9, i * step));
      out.prism([spot(at - 0.9, -0.3), spot(at - 0.9, 0.6), spot(at + 0.9, 0.6), spot(at + 0.9, -0.3)], low - 0.5, high, skin);
      if (cones && i < count) mosaic(out, spot(at + 1, 0), spot((i + 1) * step - 1, 0), low + (high - low) * 0.34, high - 0.6);
    }
  });
}

/**
 * A temple or a hall of the time of Uruk: a long hall that rises over the rows of rooms on both its sides, walls with niches and
 * buttresses, and doors in the long sides. `podium` is the height of what it stands on, `cross` gives the hall a wider head as in the
 * buildings with a plan like a T, and `skin` is what covers the walls.
 */
export function tripartite(out: Solids, { width, depth, height, podium = 0, skin = 'mud', cross, altar }: Of<'tripartite'>, look: Look, seed = 0): void {
  if (look === 'grass') return mounded(out, width, depth, 1.6, seed);
  const wall = SKINS[skin];
  const [rooms, cones] = [podium + height * 0.76, skin === 'cones'];
  if (podium) {
    out.box(0, 0, width + 5, depth + 5, -1.5, podium, skin === 'stone' ? STONE : MUD, FLOOR);
    for (const side of [1, -1]) for (let i = 0; i < 4; i++) out.box(0, side * (depth / 2 + 2.5 + (i + 0.5) * 0.7), 5, 0.7, -1.5, podium * (1 - (i + 1) / 5), MUD, FLOOR);
  }
  // The hall runs along the longer side.
  const along = width >= depth;
  const [long, short] = along ? [width, depth] : [depth, width];
  const hall = short * 0.36;
  const box = (l: number, s: number, dl: number, ds: number, low: number, high: number, side: Surface, top: Surface) => void (along ? out.box(l, s, dl, ds, low, high, side, top) : out.box(s, l, ds, dl, low, high, side, top));
  out.box(0, 0, width, depth, podium - 1.5, rooms, wall, ROOF);
  buttressed(out, 0, 0, width, depth, podium, rooms + 0.5, wall, cones);
  box(0, 0, long - 3, hall, rooms, podium + height, wall, ROOF);
  if (cross) box(long / 2 - hall * 0.75, 0, hall * 1.1, short * 0.86, rooms, podium + height, wall, ROOF);
  // Slits of windows high in the hall, over the roofs of the rooms.
  for (const side of [1, -1]) {
    const count = Math.max(2, Math.round(long / 6));
    for (let i = 0; i < count; i++) {
      const at = ((i + 0.5) / count - 0.5) * (long - (cross ? hall * 2.6 : 6)) - (cross ? hall * 0.6 : 0);
      box(at, side * (hall / 2), 0.7, 0.2, rooms + 0.6, podium + height - 0.6, SHADE, SHADE);
    }
    // Doors through the rows of rooms.
    for (const at of long > 30 ? [-long * 0.24, long * 0.08] : [-long * 0.1]) box(at, side * (short / 2 + 0.05), 1.8, 0.3, podium, podium + Math.min(3.4, height * 0.45), SHADE, SHADE);
  }
  // A table for offerings before the front.
  if (altar) out.box(0, depth / 2 + 4, 2.4, 1.6, -0.5, podium + 1, LIME);
}

/** Ground over fallen walls: a low mound with worn edges. */
function mounded(out: Solids, width: number, depth: number, high: number, seed: number): void {
  const random = dice(seed + 3);
  const rough = Array.from({ length: 14 }, () => 0.92 + random() * 0.14);
  const ring = (scale: number): Flat[] => circle(0, 0, 0.5, 14).map(([x, y], i): Flat => {
    const square = 0.92 / Math.max(Math.abs(x) * 2, Math.abs(y) * 2, 0.72);
    return [x * width * scale * square * rough[i]!, y * depth * scale * square * rough[i]!];
  });
  slope(out, ring(1.12), ring(0.8), -1.5, high * 0.7, DUST, null);
  slope(out, ring(0.8), ring(0.4), high * 0.7, high, DUST);
}

/** Sides that lean, from one ring up to another with as many corners. */
function slope(out: Solids, foot: readonly Flat[], head: readonly Flat[], low: number, high: number, sides: Surface, top: Surface | null = sides): void {
  foot.forEach((a, i) => {
    const j = (i + 1) % foot.length;
    const [b, c, d] = [foot[j]!, head[j]!, head[i]!];
    out.quad([a[0], a[1], low], [b[0], b[1], low], [c[0], c[1], high], [d[0], d[1], high], sides);
  });
  if (top) out.lid(head, high, top);
}

/**
 * A court with walls set with cones, or a hall of pillars. `pillars` are the rows, how many stand in each, and how thick they are, and with
 * `roofed` a roof lies on them. `benches` are steps to sit on all around a court that lay lower than the ground about it.
 */
export function conecourt(out: Solids, { width, depth, height, pillars, roofed, benches, square }: Of<'conecourt'>, look: Look, seed = 0): void {
  if (look === 'grass') return mounded(out, width, depth, 1, seed);
  out.lid(rectangle(0, 0, width, depth), 0.12, FLOOR);
  const thick = Math.min(2.4, Math.min(width, depth) * 0.12);
  const [w, d] = [width / 2, depth / 2];
  if (benches) {
    // The map's ground has no holes, so a low bank stands around it with the benches on its inner side.
    for (const [k, wide] of [[0, 3.2], [1, 1.7]] as const) {
      const [low, high] = [-1.5, benches * (k + 1) * 0.5];
      for (const side of [1, -1]) {
        out.box(0, side * (d - wide / 2), width, wide, low, high, CONES[2], FLOOR);
        out.box(side * (w - wide / 2), 0, wide, depth - 2 * wide, low, high, CONES[2], FLOOR);
      }
    }
    const [x, y] = [w - 3.2, d - 3.2];
    for (const [from, to] of [[[x, -y], [-x, -y]], [[x, y], [x, -y]], [[-x, -y], [-x, y]], [[-x, y], [x, y]]] as const) mosaic(out, from, to, 0.1, benches * 0.5);
    return;
  }
  const door = Math.min(3, width * 0.16);
  const walls: [number, number, number, number][] = [
    [0, -d + thick / 2, width, thick], [-w + thick / 2, 0, thick, depth - 2 * thick], [w - thick / 2, 0, thick, depth - 2 * thick],
    [-(w + door / 2) / 2, d - thick / 2, w - door / 2, thick], [(w + door / 2) / 2, d - thick / 2, w - door / 2, thick],
  ];
  for (const [x, y, dx, dy] of walls) out.box(x, y, dx, dy, -1.5, height, MUD, ROOF);
  buttressed(out, 0, -d + thick / 2, width, thick, 0, height, MUD, false);
  for (const side of [1, -1]) buttressed(out, side * (w - thick / 2), 0, thick, depth, 0, height, MUD, false);
  if (!roofed) {
    // The inner faces glitter with cones.
    const [x, y] = [w - thick, d - thick];
    for (const [from, to] of [[[x, -y], [-x, -y]], [[x, y], [x, -y]], [[-x, -y], [-x, y]], [[-x, y], [-door / 2, y]], [[door / 2, y], [x, y]]] as const) mosaic(out, from, to, 0.4, height * 0.8);
  }
  if (!pillars) {
    if (roofed) out.lid(rectangle(0, 0, width, depth), height, ROOF);
    return;
  }
  const [rows, count, wide] = pillars;
  for (let row = 0; row < rows; row++) {
    for (let i = 0; i < count; i++) {
      const [x, y] = [((i + 0.5) / count - 0.5) * (width - 2 * thick), ((row + 0.5) / rows - 0.5) * (depth - 2 * thick)];
      if (square) {
        out.box(x, y, wide, wide, -1.5, height, CONES[2], ROOF);
        rectangle(x, y, wide, wide).forEach((a, k, ring) => mosaic(out, a, ring[(k + 1) % 4]!, 0.4, height * 0.86));
      } else {
        for (let k = 0; k < 8; k++) out.round(x, y, k ? (height * k) / 8 : -1.5, (height * (k + 1)) / 8, wide / 2, wide / 2, CONES[k % 3]!, 12);
        out.disc(x, y, height, wide / 2, ROOF, 12);
      }
    }
  }
  if (roofed) out.box(0, 0, width, depth, height, height + 0.7, MUD, ROOF);
}

/**
 * The high terrace in the west of Uruk, `width` by `depth` at its foot and `top` at its head, up to `height`, with sides that lean and are cut
 * into flat grooves, a stair along its front, and a white `temple` on it. `ruin` and `grass` are the mound that was left, and `floor` that mound
 * with the walls of the temple dug free.
 */
export function anu(out: Solids, { width, depth, height, top, temple }: Of<'anu'>, look: Look, seed = 0): void {
  const [tw, td] = top;
  if (look !== 'whole') {
    const random = dice(seed + 7);
    const rough = Array.from({ length: 18 }, () => 0.9 + random() * 0.16);
    const ring = (w: number, d: number): Flat[] => rough.map((r, i) => {
      const angle = (i / 18) * 2 * Math.PI;
      const [x, y] = [Math.cos(angle), Math.sin(angle)];
      const square = Math.min(1.22, 1 / Math.max(Math.abs(x), Math.abs(y)));
      return [(x * square * w * r) / 2, (y * square * d * r) / 2];
    });
    slope(out, ring(width * 1.3, depth * 1.3), ring(width * 0.98, depth * 0.98), -1.5, height * 0.45, DUST, null);
    slope(out, ring(width * 0.98, depth * 0.98), ring(tw * 0.92, td * 0.92), height * 0.45, height * 0.92, DUST);
    if (look !== 'floor' || !temple) return;
    const [w, d] = temple;
    // The walls still stand up to 3 metres.
    out.lid(rectangle(0, 0, w, d), height * 0.93, FLOOR);
    ragged(out, rectangle(0, 0, w, d), height * 0.9, height * 0.92 + 2.6, MUD, 1.1, seed + 9);
    for (const x of [-0.18, 0.18]) ragged(out, [[-w / 2, x * d], [w / 2, x * d]], height * 0.9, height * 0.92 + 2, MUD, 0.8, seed + 11, false);
    return;
  }
  const [foot, head] = [rectangle(0, 0, width, depth), rectangle(0, 0, tw, td)];
  slope(out, foot, head, -1.5, height, MUD, FLOOR);
  // Flat buttresses that lean with the sides.
  foot.forEach((a, i) => {
    const [b, c, e] = [foot[(i + 1) % 4]!, head[(i + 1) % 4]!, head[i]!];
    const { length, spot } = strips(out, a, b);
    const upper = strips(out, e, c);
    const count = Math.round(length / 4);
    for (let k = 0; k < count; k++) {
      const [s, t] = [(k + 0.22) / count, (k + 0.78) / count];
      const at = (low: number, z: number, off: number, share: number) => [...(low ? spot(length * share, off) : upper.spot(upper.length * share, off)), z] as const;
      const [p, q, r, u] = [at(1, -1.5, 0.55, s), at(1, -1.5, 0.55, t), at(0, height - 0.9, 0.55, t), at(0, height - 0.9, 0.55, s)];
      const [p0, q0, r0, u0] = [at(1, -1.5, -0.2, s), at(1, -1.5, -0.2, t), at(0, height - 0.9, -0.2, t), at(0, height - 0.9, -0.2, s)];
      out.quad(p, q, r, u, MUD);
      out.quad(p0, p, u, u0, MUD);
      out.quad(q, q0, r0, r, MUD);
      out.quad(u, r, r0, u0, FLOOR);
    }
  });
  // The stair climbs along the front to its left corner.
  const steps = 22;
  const [from, to] = [width / 2 - 2, -tw / 2 + 5];
  for (let i = 0; i < steps; i++) {
    const z = (height * (i + 1)) / steps;
    const lean = ((depth - td) / 2) * (z / height);
    out.box(from + ((to - from) * (i + 0.5)) / steps, depth / 2 - lean + 0.6, Math.abs(to - from) / steps + 0.02, 3.6, Math.max(-1.5, z - 4), z, MUD, FLOOR);
  }
  if (!temple) return;
  const [w, d, high] = temple;
  const back = out.shift(0, 0, height);
  tripartite(out, { kind: 'tripartite', width: w, depth: d, height: high, podium: 0.5, skin: 'lime', altar: true }, 'whole', seed);
  back();
}

/** The small temple of Karaindash: towers at its corners, and in the niches of its walls gods and goddesses of moulded brick who pour water. */
export function karaindash(out: Solids, { width, depth, height }: Of<'karaindash'>): void {
  const [w, d] = [width / 2, depth / 2];
  out.box(0, 0, width, depth, -1.5, height, BAKED, ROOF);
  for (const x of [-1, 1]) for (const y of [-1, 1]) out.box(x * (w - 1.4), y * (d - 1.4), 4, 4, -1.5, height + 1, BAKED, ROOF);
  const ring = rectangle(0, 0, width, depth);
  ring.forEach((a, k) => {
    const { length, strip, spot } = strips(out, a, ring[(k + 1) % 4]!);
    const count = Math.max(3, Math.round((length - 7) / 1.7));
    const step = (length - 7) / count;
    for (let i = 0; i <= count; i++) {
      const at = 3.5 + i * step;
      out.prism([spot(at - 0.35, -0.2), spot(at - 0.35, 0.55), spot(at + 0.35, 0.55), spot(at + 0.35, -0.2)], -1.5, height, BAKED);
      if (i === count) continue;
      const middle = at + step / 2;
      strip(at + 0.35, at + step - 0.35, 0.3, 2.9, SHADE, 0.05);
      // A figure of about 2 metres: a skirt of mountain scales or of water, the body, the vase and the crown.
      strip(middle - 0.3, middle + 0.3, 0.6, 1.6, BAKED, 0.3);
      strip(middle - 0.24, middle + 0.24, 1.6, 2.1, BAKED, 0.3);
      strip(middle - 0.14, middle + 0.14, 2.1, 2.6, BAKED, 0.3);
      strip(middle - 0.1, middle + 0.1, 1.55, 1.8, CONES[2], 0.36);
    }
  });
  out.wall([1, d + 0.62], [-1, d + 0.62], 0, height * 0.5, SHADE);
}

/** The temple of Gareus: one room of baked brick with half columns, blind arches between them and a frieze, and six free columns before its front. */
export function gareus(out: Solids, { width, depth, height }: Of<'gareus'>, look: Look, seed = 0): void {
  const d = depth / 2;
  if (look === 'floor' || look === 'ruin' || look === 'grass') {
    // Its walls still stand more than 8 metres high.
    const left = look === 'grass' ? 0.4 : 0.77;
    out.lid(rectangle(0, 0, width, depth), 0.5, DUST);
    ragged(out, rectangle(0, 0, width, depth), 0, height * left, BAKED, 1.5, seed + 3, true, { least: 0.55, gaps: 0.06, part: 3 });
    if (look !== 'grass') for (let i = 0; i < 6; i++) out.round(((i + 0.5) / 6 - 0.5) * (width + 1), d + 3.4, -1, 0.7, 0.55, 0.55, BAKED, 10);
    return;
  }
  out.box(0, 0, width + 1.6, depth + 1.6, -1.5, 0.6, BAKED, FLOOR);
  out.box(0, 0, width, depth, 0, height, LIME, ROOF);
  rectangle(0, 0, width, depth).forEach((a, k, ring) => {
    const { length, strip, spot } = strips(out, a, ring[(k + 1) % 4]!);
    for (let i = 0; i < 4; i++) {
      const at = 0.6 + ((length - 1.2) * i) / 3;
      out.round(...spot(at, 0), 0.5, height * 0.72, 0.42, 0.38, LIME, 10);
      const [x, y] = spot(at, 0.15);
      out.box(x, y, 1.1, 1.1, height * 0.72, height * 0.78, LIME);
      if (i === 3) continue;
      const middle = at + (length - 1.2) / 6;
      strip(middle - 0.75, middle + 0.75, 1.6, height * 0.42, SHADE);
      // The round head of the niche.
      const arch = Array.from({ length: 7 }, (_, j) => (j / 6) * Math.PI);
      for (let j = 0; j < 6; j++) {
        const at3 = (angle: number) => [...spot(middle + Math.cos(angle) * 0.75, 0.08), height * 0.42 + Math.sin(angle) * 0.75] as const;
        out.triangle([...spot(middle, 0.08), height * 0.42], at3(arch[j]!), at3(arch[j + 1]!), SHADE);
      }
    }
    strip(0, length, height * 0.8, height * 0.9, RED, 0.12);
  });
  out.box(0, 0, width + 0.8, depth + 0.8, height * 0.92, height, LIME, ROOF);
  out.wall([0.9, d + 0.12], [-0.9, d + 0.12], 0.6, height * 0.55, SHADE);
  for (let i = 0; i < 6; i++) {
    const x = ((i + 0.5) / 6 - 0.5) * (width + 1);
    out.round(x, d + 3.4, -1, height * 0.72, 0.45, 0.4, LIME, 10);
    out.box(x, d + 3.4, 1.1, 1.1, height * 0.72, height * 0.78, LIME);
  }
  out.box(0, d + 3.4, width + 1.4, 1.1, height * 0.78, height * 0.9, LIME, ROOF);
  out.box(0, d + 1.7, width + 1.4, 3.6, height * 0.9, height * 0.94, LIME, ROOF);
}
