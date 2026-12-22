// Solids for things of Minoan Crete and of Candia that no other city has: palaces and houses of plastered walls, flat roofs and
// red columns that narrow downwards (minoan), the walled pits of the west court (kouloura), the stepped place beside the north
// entrance (theatral), the great horns of the shrines (horns), and the fountain of eight lobes with four lions (lobed).
// landmarks.ts calls them. Sizes are those of the recipe in content/knossos/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];
type Block = readonly [x: number, y: number, width: number, depth: number, height: number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** The gypsum and limestone of the lowest courses, the plaster above with its windows, the red of beams and columns, and roofs of earth. */
const STONE = tone(MATERIAL.blocks, [206, 196, 174]);
const PLASTER = tone(MATERIAL.windows, [226, 212, 182], 4, 3.4);
const PLAIN = tone(MATERIAL.plain, [226, 212, 182]);
const EARLY = tone(MATERIAL.windows, [208, 186, 148], 5, 3.4);
const RED = tone(MATERIAL.plain, [158, 58, 42]);
const BLACK = tone(MATERIAL.plain, [44, 38, 36]);
const ROOF = tone(MATERIAL.plain, [190, 172, 138]);
const PAVING = tone(MATERIAL.terrace, [198, 188, 166]);
/** Evans's concrete, painted to look like plaster and timber, and the pale slabs of its roofs. */
const CONCRETE = tone(MATERIAL.plain, [206, 192, 164]);
const SLAB = tone(MATERIAL.terrace, [186, 178, 160]);
const BURNED = tone(MATERIAL.plain, [120, 82, 62]);
const CLEARED = tone(MATERIAL.sand, [190, 172, 138]);
const GRASS = tone(MATERIAL.grass, [128, 130, 84]);
const WHITE = tone(MATERIAL.plain, [232, 224, 204]);
const MARBLE = tone(MATERIAL.plain, [222, 214, 196]);
const WATER = tone(MATERIAL.water, [84, 128, 132]);

/** A column of painted wood: thinner at its foot than under its black cushion. */
function column(out: Solids, x: number, y: number, low: number, high: number, colour: Surface = RED): void {
  const r = Math.min(0.55, (high - low) * 0.13);
  out.round(x, y, low, high - r * 1.5, r * 0.78, r, colour, 8);
  out.round(x, y, high - r * 1.5, high - r * 0.5, r, r * 1.6, colour === RED ? BLACK : RED, 8);
  out.box(x, y, r * 3.3, r * 3.3, high - r * 0.5, high, BLACK);
}

/** Two horns on a common foot, `width` across along x and `height` high. */
function pair(out: Solids, x: number, y: number, low: number, width: number, height: number, surface: Surface, thick = width * 0.22): void {
  const foot = height * 0.3;
  out.box(x, y, width, thick, low, low + foot, surface);
  for (const side of [-1, 1]) {
    const [o, i] = [x + (side * width) / 2, x + side * width * 0.2];
    const tip = x + side * width * 0.47;
    const [f, b] = [y + thick / 2, y - thick / 2];
    const [z, top] = [low + foot, low + height];
    // A horn is a wedge that leans outwards.
    const [l, r] = side > 0 ? [i, o] : [o, i];
    out.triangle([l, b, z], [r, b, z], [tip, b, top], surface).triangle([r, f, z], [l, f, z], [tip, f, top], surface);
    out.quad([r, b, z], [r, f, z], [tip, f, top], [tip, b, top], surface).quad([l, f, z], [l, b, z], [tip, b, top], [tip, f, top], surface);
  }
}

/**
 * A palace, a villa or a town house of the Minoans on a ground `width` by `depth`. `blocks` are its parts, each from its middle
 * with its own width, depth and height; without them it is one block up to `height`. `court` is a paved court at a place of its
 * own size, `wells` are light wells in the roofs, `columns` rows of columns that hold a roof slab, and `horns` stand on the edge of the
 * highest roofs. `relief` is the raised plaster bull behind the columns of the north entrance. `early` is a building of the first
 * palaces, `ruin` what a fire left, `grass` the mound over it, `floor` the footings that were cleared, and `castle` those
 * footings with the parts in `restored` that Evans had built up in concrete.
 */
export function minoan(out: Solids, shape: Of<'minoan'>, look: Look, seed = 0): void {
  const { width, depth, height, court, relief } = shape;
  const blocks: readonly Block[] = shape.blocks ?? [[0, 0, width, depth, height]];
  if (look === 'grass') {
    for (const [x, y, w, d] of blocks) out.prism(rectangle(x, y, w + 2, d + 2), -1.5, 0.7, GRASS);
    return;
  }
  if (look === 'ruin') {
    blocks.forEach(([x, y, w, d, h], i) => {
      ragged(out, rectangle(x, y, w, d), 0, Math.min(5, h * 0.55), BURNED, 1.1, seed + i * 7 + 3);
      out.lid(rectangle(x, y, w - 1, d - 1), 0.5, BURNED);
    });
    return;
  }
  if (court) out.box(court[0], court[1], court[2], court[3], -1.5, 0.25, PAVING);
  if (look === 'floor' || look === 'castle') {
    blocks.forEach((block, i) => footings(out, block, seed + i));
    if (look === 'castle') for (const [x, y, w, d, h, low = 0] of shape.restored ?? []) {
      if (low) {
        // A floor on posts, as over a stair or a porch.
        out.box(x, y, w, d, h - 0.6, h, CONCRETE, SLAB);
        for (const p of [-1, 1]) for (const q of [-1, 1]) column(out, x + p * (w / 2 - 0.7), y + q * (d / 2 - 0.7), 0, h - 0.6);
      } else {
        out.box(x, y, w, d, -1.5, h, CONCRETE, SLAB);
        out.box(x, y, w + 0.3, d + 0.3, h - 0.55, h - 0.2, RED);
      }
    }
    if (look === 'castle' && relief) bull(out, shape);
    if (look === 'castle') for (const row of shape.columns ?? []) colonnade(out, row, CONCRETE);
    return;
  }
  const early = look === 'early';
  const wall = early ? EARLY : PLASTER;
  const top = Math.max(...blocks.map((b) => b[4]));
  blocks.forEach(([x, y, w, d, high]) => {
    const h = early ? Math.max(3.4, high * 0.72) : high;
    out.box(x, y, w + 0.4, d + 0.4, -1.5, 1.1, STONE);
    out.box(x, y, w, d, 1.1, h, wall, ROOF);
    // Beams of timber show as red bands at each floor, and a low edge runs around the roof.
    if (!early) for (let z = 3.4; z < h - 1; z += 3.4) out.box(x, y, w + 0.12, d + 0.12, z, z + 0.3, RED, null);
    out.box(x, y, w + 0.5, d + 0.5, h - 0.35, h, early ? STONE : WHITE, ROOF);
    if (shape.horns && !early && high >= top - 0.5) {
      const across = Math.max(1, Math.floor(w / 5));
      for (let i = 0; i < across; i++) for (const side of [-1, 1]) pair(out, x - w / 2 + ((i + 0.5) * w) / across, y + side * (d / 2 - 0.4), h, 1.5, 1.2, WHITE, 0.4);
    }
  });
  for (const [x, y, w, d] of shape.wells ?? []) {
    const under = blocks.find((b) => Math.abs(x - b[0]) < b[2] / 2 && Math.abs(y - b[1]) < b[3] / 2);
    const h = under ? (early ? Math.max(3.4, under[4] * 0.72) : under[4]) : height;
    out.box(x, y, w + 1, d + 1, h, h + 0.6, PLAIN, null);
    out.lid(rectangle(x, y, w, d), h + 0.1, BLACK);
  }
  if (relief) bull(out, shape);
  for (const row of shape.columns ?? []) colonnade(out, row, PLAIN);
}

/** Columns in a row from its middle, along x or along y, under a slab at `height`. */
function colonnade(out: Solids, { at: [x, y], length, count, along, height, low = 0 }: NonNullable<Of<'minoan'>['columns']>[number], slab: Surface): void {
  out.box(x, y, along ? 2.4 : length, along ? length : 2.4, height - 0.7, height, slab, ROOF);
  for (let i = 0; i < count; i++) {
    const t = -length / 2 + ((i + 0.5) * length) / count;
    column(out, x + (along ? 0 : t), y + (along ? t : 0), low, height - 0.7);
  }
}

/** The bull in raised plaster on the wall behind a portico over the north entrance, seen from the passage. */
function bull(out: Solids, { width, height }: Of<'minoan'>): void {
  const x = -width / 2 + 2.2;
  out.box(x - 1.4, 0, 0.5, 9, 0, height, PLAIN);
  out.box(x, 0, 3.6, 10, -1, height * 0.42, STONE);
  out.box(x, 0, 3.6, 10, height - 0.6, height, WHITE, ROOF);
  for (const y of [-4, -1.3, 1.3, 4]) column(out, x + 1.2, y, height * 0.42, height - 0.6);
  // Its body, its neck and head, and a horn, red against the pale wall.
  const z = height * 0.42;
  out.box(x - 1.05, -0.6, 0.3, 4.4, z + 0.8, z + 2.1, RED);
  out.box(x - 1.05, 2.2, 0.35, 1.5, z + 1.3, z + 2.5, RED);
  out.box(x - 1.05, 3, 0.35, 0.8, z + 2.3, z + 2.7, WHITE);
}

/** The footings of rooms: low walls of stone along the outside and between rooms of about five metres. */
function footings(out: Solids, [x, y, w, d]: Block, seed: number): void {
  const random = dice(seed * 13 + 5);
  const low = 0.7 + random() * 0.5;
  const run = (px: number, py: number, pw: number, pd: number) => out.box(x + px, y + py, pw, pd, -1, low * (0.7 + random() * 0.7), STONE);
  out.lid(rectangle(x, y, w, d), 0.08, CLEARED);
  for (const side of [-1, 1]) {
    run(0, side * (d / 2 - 0.5), w, 1);
    run(side * (w / 2 - 0.5), 0, 1, d);
  }
  const [across, along] = [Math.max(1, Math.round(w / 5.5)), Math.max(1, Math.round(d / 5.5))];
  for (let i = 1; i < across; i++) {
    const reach = d * (0.55 + random() * 0.45);
    run(-w / 2 + (i * w) / across, (random() < 0.5 ? -1 : 1) * (d - reach) * 0.5, 0.8, reach);
  }
  for (let i = 1; i < along; i++) {
    const reach = w * (0.45 + random() * 0.55);
    run((random() < 0.5 ? -1 : 1) * (w - reach) * 0.5, -d / 2 + (i * d) / along, reach, 0.8);
  }
}

/** A round pit walled with rubble, `diameter` across, seen as a low rim around dark earth. `floor` is one that was cleared, and `early` one still covered. */
export function kouloura(out: Solids, { diameter, height }: Of<'kouloura'>, look: Look): void {
  const r = diameter / 2;
  if (look === 'grass') return;
  out.round(0, 0, -1, height, r, r, STONE, 20);
  // The inner face of the rim, and its top.
  const [outer, inner] = [circle(0, 0, r, 20), circle(0, 0, r - 0.6, 20)];
  outer.forEach((p, i) => {
    const q = outer[(i + 1) % 20]!;
    const [s, t] = [inner[i]!, inner[(i + 1) % 20]!];
    out.quad([p[0], p[1], height], [q[0], q[1], height], [t[0], t[1], height], [s[0], s[1], height], STONE);
  });
  out.disc(0, 0, 0.12, r - 0.6, look === 'whole' ? CLEARED : BLACK, 20);
  if (look !== 'whole') out.disc(r * 0.1, -r * 0.15, 0.2, r * 0.5, CLEARED, 12);
}

/**
 * The stepped place beside the north entrance: a paved floor `width` by `depth` with rows of shallow steps on its east side (right)
 * and on its south side (behind), up to `height`, and a square bastion between them. A raised walk crosses it.
 */
export function theatral(out: Solids, { width, depth, height }: Of<'theatral'>, look: Look): void {
  if (look === 'grass') return;
  const [side, back] = [width * 0.36, depth * 0.3];
  const [w, d] = [width - side, depth - back];
  const [fx, fy] = [-side / 2, back / 2];
  out.box(fx, fy, w, d, -1.5, 0.15, PAVING);
  out.box(fx, fy, w, 1.2, 0, 0.35, STONE);
  const rows = 12;
  for (let i = 0; i < rows; i++) {
    const [x0, z] = [width / 2 - side + (side * i) / rows, (height * (i + 1)) / rows];
    const x1 = width / 2;
    out.box((x0 + x1) / 2, fy, x1 - x0, d, -1.5, z, STONE, PAVING);
  }
  for (let i = 0; i < 6; i++) {
    const y1 = -depth / 2 + back - (back * i) / 6;
    out.box(fx, (y1 - depth / 2) / 2, w, y1 + depth / 2, -1.5, (height * 0.6 * (i + 1)) / 6, STONE, PAVING);
  }
  out.box(width / 2 - side / 2, -depth / 2 + back / 2, side, back, -1.5, height + (look === 'floor' ? 0.3 : 1.2), STONE);
}

/** A great pair of horns of limestone, on a low step. */
export function horns(out: Solids, { width, height }: Of<'horns'>): void {
  out.box(0, 0, width + 1, width * 0.22 + 1, -1, 0.3, STONE);
  pair(out, 0, 0, 0.3, width, height, WHITE);
}

/** A fountain in eight lobes: a low rim around the water, four lions on a pillar in the middle, and the bowl on their backs. */
export function lobed(out: Solids, { diameter, height, statue }: Of<'lobed'>): void {
  const lobe = diameter * 0.19;
  const at = (i: number): Flat => [Math.cos((i * Math.PI) / 4) * (diameter / 2 - lobe), Math.sin((i * Math.PI) / 4) * (diameter / 2 - lobe)];
  out.disc(0, 0, 0.25, diameter / 2 + 1.6, PAVING, 24).round(0, 0, -1, 0.25, diameter / 2 + 1.6, diameter / 2 + 1.6, PAVING, 24);
  for (let i = 0; i < 8; i++) {
    const [x, y] = at(i);
    out.round(x, y, 0, 1.35, lobe, lobe, MARBLE, 12, [i * 45 - 100, i * 45 + 100]);
    out.disc(x, y, 1.1, lobe - 0.15, WATER, 12);
  }
  out.disc(0, 0, 1.12, diameter / 2 - lobe, WATER, 16);
  out.box(0, 0, 1.3, 1.3, 0, height * 0.45, MARBLE);
  for (const [x, y, w, d] of [[1, 0, 1.2, 0.7], [-1, 0, 1.2, 0.7], [0, 1, 0.7, 1.2], [0, -1, 0.7, 1.2]] as const) {
    out.box(x, y, w, d, height * 0.45, height * 0.78, MARBLE);
    out.box(x * 1.5, y * 1.5, 0.75, 0.75, height * 0.55, height * 0.9, MARBLE);
  }
  out.round(0, 0, height * 0.8, height, 0.7, diameter * 0.21, MARBLE, 16).disc(0, 0, height * 0.97, diameter * 0.21, WATER, 16);
  if (statue) out.round(0, 0, height, height + 1, 0.5, 0.4, MARBLE, 8).round(0, 0, height + 1, height + 3, 0.45, 0.2, MARBLE, 8);
}
