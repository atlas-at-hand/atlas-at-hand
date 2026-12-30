// Solids for things of Jericho that no other city has (ariha), by their `form`: the stone tower with its stair, a house of the Neolithic town
// opened so that its red floors and plastered skulls show, Herod's sunken garden, the bath hall of Khirbat al-Mafjar and the shelter over its
// mosaic, the sugar mill, and monasteries on a cliff. landmarks.ts calls them. Sizes are those of the recipe in content/jericho/landmarks.yaml,
// and every height counts from the ground.

import { pillar } from './greek';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'ariha' }>;

const FIELDSTONE: Surface = { ...S.tuff, colour: [188, 174, 146] };
const LIMESTONE: Surface = { ...S.travertine, colour: [214, 200, 170] };
const MUD: Surface = { ...S.plaster, colour: [184, 154, 114] };
const CLAY: Surface = { ...S.plaster, material: MATERIAL.sand, colour: [190, 164, 126] };
/** The burnished lime of the floors, coloured with ochre. */
const RED: Surface = { ...S.plaster, colour: [170, 88, 68] };
const FACE: Surface = { ...S.marble, colour: [226, 208, 178] };
const WHITE: Surface = { ...S.plaster, colour: [228, 220, 202] };
const VAULT: Surface = { ...S.plaster, colour: [206, 188, 154] };
const ROSE: Surface = { ...S.plaster, colour: [196, 128, 96] };
const BLUE: Surface = { ...S.plaster, colour: [104, 122, 132] };
const OCHRE: Surface = { ...S.plaster, colour: [206, 170, 106] };
const METAL: Surface = { ...S.lead, colour: [212, 212, 206] };

export function ariha(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'tower': return tower(out, shape, look);
    case 'rooms': return rooms(out, shape, seed);
    case 'garden': return garden(out, shape, look, seed);
    case 'bath': return bath(out, shape, look, seed);
    case 'cover': return cover(out, shape);
    case 'mill': return mill(out, shape, look, seed);
    case 'cliff': return cliff(out, shape, look, seed);
  }
}

/** A cone of unhewn stones. A low door at its foot, on the town's side, leads to a stair of 22 steps that comes out in the middle of its top. Today iron bars close both. */
function tower(out: Solids, { width, depth, height }: Recipe, look: Look): void {
  const [foot, top] = [width / 2, depth / 2];
  const rings = 7;
  const at = (i: number) => foot + ((top - foot) * i) / rings;
  // Courses of stones, each a little proud of the one above.
  for (let i = 0; i < rings; i++) {
    const low = i ? (height * i) / rings : -3;
    out.round(0, 0, low, (height * (i + 1)) / rings, at(i) + 0.05, at(i + 1) + 0.02, { ...FIELDSTONE, colour: i % 2 ? [182, 168, 140] : [194, 180, 152] }, 22);
  }
  // Its top is a ring around the mouth of the stair, whose last steps show.
  const [half, long] = [0.55, top * 0.55];
  out.disc(0, 0, height, top, CLAY, 22);
  out.box(0, 0, half * 2 + 0.5, long * 2 + 0.5, height, height + 0.18, FIELDSTONE).box(0, 0, half * 2, long * 2, height, height + 0.2, S.dark);
  if (look !== 'whole') {
    for (let i = -3; i <= 3; i++) out.box(0, i * long * 0.28, half * 2.2, 0.08, height + 0.2, height + 0.28, S.iron).box(i * 0.14, foot - 0.05, 0.04, 0.5, 0, 1.7, S.iron);
  } else for (let i = 0; i < 4; i++) out.box(0, -long + 0.25 + i * 0.5, half * 1.8, 0.4, height, height + 0.24 - i * 0.008, FIELDSTONE);
  out.box(0, foot - 0.35, 1, 1, 0, 1.7, S.dark).box(0, foot - 0.3, 1.7, 1, 1.7, 2.05, FIELDSTONE);
  for (const side of [-1, 1]) out.box(side * 0.7, foot - 0.3, 0.4, 1, 0, 1.7, FIELDSTONE);
}

/** Rooms with rounded corners around a yard, drawn without their roofs. Skulls with faces of plaster stand in the largest. */
function rooms(out: Solids, { width, depth, height }: Recipe, seed: number): void {
  const [w, d] = [width / 2, depth / 2];
  const thick = 0.45;
  const high = height;
  out.box(0, 0, width, depth, -1.5, 0.1, MUD, CLAY);
  // Two large rooms behind, one after the other, small rooms for stores on the left, and the yard in front.
  const floor = (x0: number, y0: number, x1: number, y1: number, surface: Surface) => out.box((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, 0, 0.16, surface);
  floor(-w, -d, w * 0.95, -d * 0.35, RED);
  floor(-w * 0.35, -d * 0.35, w * 0.95, d * 0.2, RED);
  const wall = (x0: number, y0: number, x1: number, y1: number, tall = high) => out.box((x0 + x1) / 2, (y0 + y1) / 2, Math.abs(x1 - x0) + thick, Math.abs(y1 - y0) + thick, -1, tall, MUD);
  wall(-w, -d, w, -d);
  wall(-w, -d, -w, d);
  wall(w, -d, w, d * 0.2);
  wall(w, d * 0.2, w, d, high * 0.6);
  wall(-w, d, w * 0.2, d, high * 0.6);
  wall(w * 0.6, d, w, d, high * 0.6);
  // Between the rooms are wide doors with stumps of wall at their sides.
  for (const y of [-d * 0.35, d * 0.2]) {
    wall(-w * 0.35, y, 0, y);
    wall(w * 0.5, y, w, y);
  }
  wall(-w * 0.35, -d * 0.35, -w * 0.35, d * 0.55);
  wall(-w, d * 0.1, -w * 0.35, d * 0.1);
  out.round(w * 0.2, d * 0.65, 0, 0.25, 0.7, 0.7, FIELDSTONE, 10).disc(w * 0.2, d * 0.65, 0.26, 0.55, S.dark, 10);
  // Seven heads on a low shelf along the back wall: larger than in truth, or nobody would see them.
  out.box(w * 0.1, -d + 0.65, Math.min(6, width * 0.6), 0.7, 0, 0.55, WHITE);
  const random = dice(seed + 7);
  for (let i = 0; i < 7; i++) {
    const x = w * 0.1 + (i - 3) * 0.75;
    out.dome(x, -d + 0.65, 0.68, 0.2, 0.28, FACE, { sides: 8, rings: 3 }).round(x, -d + 0.65, 0.55, 0.68, 0.14, 0.2, FACE, 8);
    for (const eye of [-0.08, 0.08]) out.box(x + eye, -d + 0.85, 0.07, 0.04, 0.72, 0.78 + random() * 0.01, WHITE);
  }
}

/** A garden sunk below its banks: beds in rows, a wall of niches behind with a round flight of flower steps in its middle, and a hall of columns at each end. */
function garden(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const [w, d] = [width / 2, depth / 2];
  const ruin = look !== 'whole';
  out.box(0, 0, width, depth, -2, 0.1, FIELDSTONE, S.sand);
  const niches = 24;
  const step = (width * 0.86) / niches;
  const high = ruin ? height * 0.3 : height;
  if (ruin) ragged(out, [[-w, -d], [w, -d]], 0, high, FIELDSTONE, 1.2, seed + 3, false);
  else {
    out.box(0, -d + 0.4, width, 0.8, -1, high, WHITE);
    for (let i = 0; i <= niches; i++) {
      const x = (i - niches / 2) * step;
      if (Math.abs(x) < 9) continue;
      out.box(x, -d + 1.2, step * 0.34, 0.9, 0, high * 0.8, WHITE);
      if (i < niches && Math.abs(x + step / 2) > 9) out.box(x + step / 2, -d + 0.9, step * 0.6, 0.15, high * 0.14, high * 0.7, i % 2 ? ROSE : S.dark).box(x + step / 2, -d + 1.2, step * 0.66, 0.9, 0, high * 0.12, WHITE);
    }
    out.box(0, -d + 1.2, width * 0.86, 1, high * 0.8, high * 0.9, WHITE);
  }
  // The round flight in the middle was planted, step by step, as if for seats.
  const steps = ruin ? 3 : 6;
  for (let i = 0; i < steps; i++) out.round(0, -d - 1, 0, (high * (i + 1)) / steps, 10 - i * 1.3, 10 - i * 1.3, i % 2 && !ruin ? S.foliage : FIELDSTONE, 14, [0, 180]).lid(half(0, -d - 1, 10 - i * 1.3), (high * (i + 1)) / steps, ruin ? S.sand : S.foliage);
  if (ruin) return;
  for (let row = 0; row < 5; row++) out.box(0, -d + 12 + row * ((depth - 18) / 5), width * 0.72, 1.8, 0, 0.75, S.foliage);
  for (const side of [-1, 1]) {
    const x = side * (w - 4);
    for (let i = 0; i < 9; i++) pillar(out, x - side * 3.4, -d + 3 + (i * (depth - 6)) / 8, 0.1, height * 0.82, 0.42, LIMESTONE, 'corinthian', 8);
    out.box(x + side * 3.4, 0, 0.8, depth, 0, height * 0.86, WHITE).box(x, 0, 8, depth, height * 0.82, height * 0.95, WHITE, S.tiles);
  }
}

function half(x: number, y: number, r: number, sides = 14): [number, number][] {
  return Array.from({ length: sides + 1 }, (_, i) => [x + r * Math.cos((i * Math.PI) / sides), y + r * Math.sin((i * Math.PI) / sides)]);
}

/** Where the round bays of the bath hall stand: their middles, and the degrees their open side looks to. The porch is in front. */
function bays(r: number): readonly (readonly [number, number, number])[] {
  const third = r * 0.62;
  return [[third, r, 0], [-third, r, 0], [third, -r, 180], [0, -r, 180], [-third, -r, 180], [r, third, 270], [r, 0, 270], [r, -third, 270]];
}

/**
 * The great hall of the bath, `width` square: sixteen clusters of piers, vaults that rise in three steps to a dome in the middle, round bays on
 * three sides, a porch in front, a pool along the right side, and hot rooms on the left. A ruin keeps stumps of the piers around the mosaic.
 */
function bath(out: Solids, { width, height }: Recipe, look: Look, seed: number): void {
  const r = width / 2;
  const ruin = look !== 'whole';
  const bay = width / 5;
  out.box(0, 0, width + 2, width + 2, -2, 0.15, LIMESTONE);
  // The mosaic: each of the 25 bays has a pattern of its own.
  const random = dice(seed + 25);
  for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) {
    const [x, y] = [(i - 2) * bay, (j - 2) * bay];
    const [a, b] = random() < 0.5 ? [ROSE, OCHRE] : [BLUE, ROSE];
    out.box(x, y, bay * 0.94, bay * 0.94, 0.1, 0.2, a);
    out.disc(x, y, 0.23, bay * (i === 2 && j === 2 ? 0.46 : 0.36), b, 16).disc(x, y, 0.25, bay * 0.22, WHITE, 14).disc(x, y, 0.27, bay * 0.1, a, 10);
  }
  const piers = [-1.5, -0.5, 0.5, 1.5].flatMap((i) => [-1.5, -0.5, 0.5, 1.5].map((j) => [i * bay, j * bay] as const));
  const spring = height * 0.42;
  for (const [x, y] of piers) {
    const top = ruin ? 0.5 + random() * 1.3 : spring;
    out.box(x, y, 1.7, 1.7, 0, top, LIMESTONE).box(x, y, 2.3, 0.8, 0, top * 0.96, LIMESTONE).box(x, y, 0.8, 2.3, 0, top * 0.96, LIMESTONE);
  }
  // The pool along the right side.
  out.box(r - 1.6, 0, 3, width * 0.9, 0, 0.7, LIMESTONE, ruin ? LIMESTONE : S.water);
  const outer = rectangle(0, 0, width + 1.4, width + 1.4);
  const rooms = [[-r - 7, r * 0.55, 12, r * 0.8], [-r - 7, -r * 0.25, 12, r * 0.7], [-r - 17, r * 0.2, 7, r * 0.9]] as const;
  if (ruin) {
    ragged(out, outer, 0, 2.2, LIMESTONE, 1.2, seed + 1);
    for (const [x, y, from] of bays(r)) out.round(x, y, -1, 0.8 + random() * 0.9, 2.6, 2.6, LIMESTONE, 10, turned(from));
    for (const [x, y, wide, deep] of rooms) ragged(out, rectangle(x, y, wide, deep), 0, 1.6, FIELDSTONE, 0.8, seed + Math.round(x));
    return;
  }
  const low = height * 0.5;
  for (const [i, from] of outer.entries()) {
    const to = outer[(i + 1) % 4]!;
    out.wall(from, to, 0, low, patterned(LIMESTONE, MATERIAL.windows, 5, 6));
  }
  out.box(0, 0, width + 1.4, width + 1.4, low - 0.3, low, LIMESTONE, VAULT);
  for (const [x, y, from] of bays(r)) out.round(x, y, -1, low * 0.8, 2.9, 2.9, LIMESTONE, 12, turned(from)).dome(x, y, low * 0.8, 2.9, 2, VAULT, { sides: 12, rings: 4, range: turned(from) });
  // Vaults over the aisles, then a square with windows, and the dome over the middle bay.
  for (const by of [-1, 1]) for (const across of [false, true]) for (const lane of [1.6, 0.9]) {
    const undo = out.shift(0, 0, 0, across ? 90 : 0);
    barrel(out, by * bay * lane, 0, bay * 0.86, width * (lane > 1 ? 0.98 : 0.62), low, bay * 0.36, VAULT);
    undo();
  }
  out.box(0, 0, bay * 1.9, bay * 1.9, low, height * 0.68, patterned(LIMESTONE, MATERIAL.windows, 3, 4), VAULT);
  out.round(0, 0, height * 0.68, height * 0.78, bay * 0.72, bay * 0.72, patterned(LIMESTONE, MATERIAL.windows, 2, 3), 20).dome(0, 0, height * 0.78, bay * 0.72, height * 0.22, WHITE, { sides: 20 });
  // The porch, with the niche from which a prince of stucco looked down.
  out.box(0, r + 2.6, 7.5, 5, -1, low * 1.12, LIMESTONE, VAULT).box(0, r + 5.05, 3.4, 0.2, 0, low * 0.62, S.dark).box(0, r + 5.12, 1.5, 0.2, low * 0.72, low * 1.02, S.dark).box(0, r + 5.3, 0.6, 0.3, low * 0.74, low * 0.96, WHITE);
  for (let i = -4; i <= 4; i++) out.box(i * 0.85, r + 4.4, 0.5, 0.8, low * 1.12, low * 1.2, LIMESTONE);
  for (const [i, [x, y, wide, deep]] of rooms.entries()) {
    out.box(x, y, wide, deep, -1, low * 0.55, FIELDSTONE, VAULT);
    if (i < 2) out.dome(x, y, low * 0.55, Math.min(wide, deep) * 0.36, 2.2, VAULT, { sides: 14, rings: 4 });
  }
}

/** The degrees, anticlockwise from x, that a round bay takes when its open side looks to the hall. */
function turned(from: number): readonly [number, number] {
  return [from, from + 180];
}

function barrel(out: Solids, x: number, y: number, width: number, depth: number, low: number, rise: number, surface: Surface): void {
  const [sides, d] = [6, depth / 2];
  const at = (i: number, end: number) => [x + (width / 2) * Math.cos((i * Math.PI) / sides), y + end * d, low + rise * Math.sin((i * Math.PI) / sides)] as const;
  for (let i = 0; i < sides; i++) {
    out.quad(at(i, -1), at(i + 1, -1), at(i + 1, 1), at(i, 1), surface).quad(at(i, 1), at(i + 1, 1), at(i + 1, -1), at(i, -1), surface);
    for (const end of [-1, 1]) {
      const [a, b] = [at(i, end), at(i + 1, end)];
      out.triangle([x, y + end * d, low], end > 0 ? b : a, end > 0 ? a : b, surface);
    }
  }
}

/** The roof of 2021 over the mosaic: a low shell of pale metal on thin posts, open at the foot. */
function cover(out: Solids, { width, depth, height }: Recipe): void {
  const [across, along] = [14, 10];
  const at = (i: number, j: number) => {
    const [u, v] = [(i / across) * 2 - 1, (j / along) * 2 - 1];
    return [(u * width) / 2, (v * depth) / 2, height * 0.42 + height * 0.58 * Math.sqrt(Math.max(0, (1 - u * u) * (1 - v * v * 0.8)))] as const;
  };
  for (let i = 0; i < across; i++) for (let j = 0; j < along; j++) {
    const ring = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)] as const;
    out.quad(...ring, METAL).quad(ring[3], ring[2], ring[1], ring[0], WHITE);
  }
  for (const y of [-1, 1]) for (let i = 0; i <= 8; i++) out.box((i / 4 - 1) * (width / 2 - 0.6), y * (depth / 2 - 0.4), 0.35, 0.35, 0, height * 0.6, METAL);
  for (const x of [-1, 1]) out.box(x * (width / 2 - 0.3), 0, 0.3, depth - 1, height * 0.12, height * 0.42, S.glass);
}

/** A sugar mill on five steps cut in the slope: the channel at the back, the shaft down which the water falls, two vaulted rooms, and the boiling house with its furnace. */
function mill(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const [w, d] = [width / 2, depth / 2];
  const ruin = look !== 'whole';
  const step = depth / 5;
  const level = (i: number) => (height * 0.5 * (4 - i)) / 4;
  for (let i = 0; i < 5; i++) out.box(0, -d + step * (i + 0.5), width, step, -4, level(i) + 0.1, FIELDSTONE, CLAY);
  // The channel and the shaft.
  const top = level(0) + height * 0.45;
  if (ruin) ragged(out, [[-w * 0.3, -d - 4], [-w * 0.3, -d + step * 0.9]], 0, top * 0.75, FIELDSTONE, 1.6, seed + 1, false);
  else out.box(-w * 0.3, -d - 2, 1.8, step + 6, -4, top, FIELDSTONE).box(-w * 0.3, -d - 2, 0.7, step + 6, top - 0.1, top + 0.05, S.water);
  out.round(-w * 0.3, -d + step * 1.1, -2, ruin ? top * 0.7 : top + 0.3, 1.9, 1.7, FIELDSTONE, 12);
  // Mill room, second room, and the boiling house.
  const halls = [[-w * 0.42, 1.95, 0.42], [w * 0.18, 1.95, 0.42], [w * 0.05, 3.3, 0.8]] as const;
  for (const [n, [x, row, wide]] of halls.entries()) {
    const [y, deep, high] = [-d + step * row, step * 0.95, height * 0.3];
    const z = level(Math.floor(row));
    if (ruin) { ragged(out, rectangle(x, y, width * wide * 0.6, deep), z, z + high, FIELDSTONE, 0.9, seed + n * 3); continue; }
    out.box(x, y, width * wide * 0.6, deep, z - 1, z + high, FIELDSTONE, null);
    const undo = out.shift(x, y, 0, 90);
    barrel(out, 0, 0, deep, width * wide * 0.6, z + high, high * 0.7, VAULT);
    undo();
    out.box(x, y + deep / 2, 1.6, 0.3, z, z + high * 0.75, S.dark);
  }
  const z = level(4);
  out.round(w * 0.6, d - step * 0.7, 0, z + (ruin ? 1 : 2.6), 2, 1.8, S.brick, 14).disc(w * 0.6, d - step * 0.7, z + (ruin ? 1 : 2.6), 1.8, S.dark, 14);
  // Cones of clay in which the sugar set, in rows.
  if (!ruin) for (let i = 0; i < 24; i++) out.round(-w * 0.75 + (i % 8) * 0.8, d - 1.2 - Math.floor(i / 8) * 0.9, z, z + 0.6, 0.12, 0.28, S.brick, 6);
}

/**
 * A monastery that hangs on a cliff: a row of cells `width` long on a wall that reaches down the rock, with balconies of wood, a church with a
 * dome near the middle, and the mouths of caves above. Its back is in the cliff.
 */
function cliff(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const random = dice(seed + 40);
  const parts = Math.max(5, Math.round(width / 9));
  const wide = width / parts;
  const middle = Math.floor(parts * 0.45);
  for (let i = 0; i < parts; i++) {
    const x = (i + 0.5) * wide - width / 2;
    const deep = depth * (0.75 + random() * 0.25);
    const y = -depth / 2 + deep / 2;
    const tall = height * (0.55 + random() * 0.3);
    const foot = -height * 1.1;
    if (look === 'ruin') { ragged(out, rectangle(x, y, wide * 0.96, deep), 0, tall * 0.4, FIELDSTONE, 0.8, seed + i, true, { foot: foot * 0.5 }); continue; }
    out.box(x, y, wide, deep, foot, 0, FIELDSTONE);
    out.box(x, y, wide, deep, 0, tall, patterned(i % 3 ? LIMESTONE : WHITE, MATERIAL.windows, 2.6, 3.2), CLAY);
    if (look === 'whole' && random() < 0.6) out.box(x, y + deep / 2 + 0.6, wide * 0.7, 1.2, 3.1, 3.3, S.wood).box(x, y + deep / 2 + 1.15, wide * 0.7, 0.08, 3.3, 4.2, { ...S.wood, colour: [92, 130, 146] });
    if (i !== middle) continue;
    out.box(x, y, wide * 0.9, deep * 0.9, tall, height * 0.86, WHITE).round(x, y, height * 0.86, height * 0.94, wide * 0.3, wide * 0.3, WHITE, 14)
      .dome(x, y, height * 0.94, wide * 0.32, wide * 0.3, { ...S.lead, colour: [104, 148, 164] }, { sides: 14, rings: 5 }).box(x, y, 0.15, 0.15, height * 0.94, height * 0.94 + wide * 0.3 + 1.2, S.iron);
  }
}
