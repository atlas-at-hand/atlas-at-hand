// Solids for Mohenjo-daro: houses and great buildings of baked brick under flat roofs of earth (harappan), the wells
// that stand like towers once the ground around them is dug away (khuhi), and the Buddhist stupa of the Kushan age
// (thul). landmarks.ts calls them. Sizes are those of the recipe in content/mohenjo_daro/landmarks.yaml, and every height
// counts from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number]): Surface => ({ material, colour });
/** Baked brick, the mud over beams and reeds of the roofs, floors of brick, and mud brick with its plaster of clay. */
const BRICK = tone(MATERIAL.plain, [172, 112, 80]);
const ROOF = tone(MATERIAL.plain, [172, 148, 114]);
const PAVING = tone(MATERIAL.terrace, [186, 134, 104]);
const MUD = tone(MATERIAL.plain, [188, 160, 122]);
/** Bricks that salt has bleached and the excavators set right again, and the bare earth between them. */
const DUG = tone(MATERIAL.plain, [184, 132, 104]);
const EARTH = tone(MATERIAL.sand, [190, 164, 132]);
const TIMBER = tone(MATERIAL.blocks, [128, 98, 68]);
const DARK = tone(MATERIAL.plain, [58, 42, 34]);
const WATER = tone(MATERIAL.water, [74, 118, 118]);
/** The scrub and dust on a mound that nobody lives on. */
const SCRUB = tone(MATERIAL.grass, [150, 132, 96]);

/** A low upright wall between two points, `thick` metres through. */
function run(out: Solids, a: Flat, b: Flat, thick: number, low: number, high: number, surface: Surface): void {
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (length < 0.4) return;
  const [nx, ny] = [((b[1] - a[1]) / length) * (thick / 2), (-(b[0] - a[0]) / length) * (thick / 2)];
  out.prism([[a[0] + nx, a[1] + ny], [b[0] + nx, b[1] + ny], [b[0] - nx, b[1] - ny], [a[0] - nx, a[1] - ny]], low, high, surface);
}

/** The walls of a rectangle. */
function ring(out: Solids, x: number, y: number, width: number, depth: number, thick: number, low: number, high: number, surface: Surface): void {
  const corners = rectangle(x, y, width - thick, depth - thick);
  corners.forEach((p, i) => run(out, p, corners[(i + 1) % 4]!, thick, low, high, surface));
}

/**
 * A building of baked brick `width` across its front and `depth` deep, up to `height`, on a platform `plinth` high: rooms
 * around a `court`, with an `upper` floor over that share of its depth at the back. A `pool` is a tank in the court with a
 * verandah of piers around it, `piers` are rows of them that carry one great roof, and `blocks` are solid masses of brick in
 * rows with passages between them, with a store of timber on top. A `gate` is a way that wide between two towers. `ruin` is
 * what is left after the people went, `grass` the mound over it, and `floor` the walls that the excavators laid bare.
 */
export function harappan(out: Solids, shape: Of<'harappan'>, look: Look, seed = 0): void {
  const { width, depth, height, plinth = 0.6, court, pool, piers, blocks, gate } = shape;
  if (look === 'grass') {
    out.prism(rectangle(0, 0, width + 3, depth + 3), -2, 0.4, SCRUB);
    out.prism(rectangle(0, 0, width * 0.86, depth * 0.86), 0.4, 1, SCRUB);
    return;
  }
  if (look === 'ruin') {
    out.prism(rectangle(0, 0, width, depth), -2, plinth * 0.7, MUD);
    ragged(out, rectangle(0, 0, width, depth), 0, height * 0.6, BRICK, 1.2, seed + 3);
    if (court) ragged(out, rectangle(0, 0, court[0], court[1]), 0, height * 0.5, BRICK, 1, seed + 7);
    return;
  }
  if (look === 'floor') return dug(out, shape, seed);
  if (!gate) out.box(0, 0, width + 0.8, depth + 0.8, -2.5, plinth, BRICK, PAVING);
  if (blocks) {
    masses(out, shape, plinth, plinth + 1.5, BRICK);
    // The store of timber over the blocks, with its beams showing, under a roof of mud on reeds.
    out.box(0, 0, width - 1, depth - 1, plinth + 1.5, height, { ...TIMBER, material: MATERIAL.timber, a: 2.4, b: 3 }, ROOF);
    return;
  }
  if (piers) {
    // A low wall around rows of piers, and one flat roof on them. The way in is at the front.
    const [across, along] = piers;
    ring(out, 0, 0, width, depth, 1.2, plinth, height - 1.6, BRICK);
    for (let i = 0; i < across; i++) {
      for (let j = 0; j < along; j++) out.box(-width / 2 + ((i + 0.5) * width) / across, -depth / 2 + ((j + 0.5) * depth) / along, 1.5, 0.95, plinth, height - 0.6, BRICK, null);
    }
    out.box(0, 0, width + 0.8, depth + 0.8, height - 0.6, height, ROOF);
    out.box(0, depth / 2, Math.min(7, width * 0.3), 0.6, plinth, plinth + 2.4, DARK);
    return;
  }
  if (gate) {
    // Two towers with the street between them, and beams across it.
    const side = (width - gate) / 2;
    for (const s of [-1, 1]) out.box(s * (gate / 2 + side / 2), 0, side, depth, 0, height, BRICK, ROOF);
    out.box(0, 0, gate + 0.4, depth * 0.7, height * 0.62, height * 0.86, BRICK, ROOF);
    return;
  }
  if (!court) {
    out.box(0, 0, width, depth, plinth, height, BRICK, ROOF);
    out.box(0, depth / 2 + 0.05, 1.1, 0.2, plinth, plinth + 2.1, DARK);
    return;
  }
  const [cw, cd] = court;
  const [side, back] = [(width - cw) / 2, (depth - cd) / 2];
  const low = shape.upper ? plinth + (height - plinth) * 0.56 : height;
  const whole = shape.upper ?? 0;
  // The front, the back and the two sides of the court. The back carries the upper floor, and the sides as far as it reaches.
  out.box(0, depth / 2 - back / 2, width, back, plinth, whole > 0.99 ? height : low, BRICK, ROOF);
  out.box(0, -depth / 2 + back / 2, width, back, plinth, height, BRICK, ROOF);
  for (const s of [-1, 1]) {
    const long = Math.max(0, Math.min(cd, depth * whole - back));
    const x = s * (cw / 2 + side / 2);
    if (long > 0.5) out.box(x, -cd / 2 + long / 2, side, long, plinth, height, BRICK, ROOF);
    if (cd - long > 0.5) out.box(x, cd / 2 - (cd - long) / 2, side, cd - long, plinth, low, BRICK, ROOF);
  }
  // Doors stood on the lanes, never on the great streets, and were small.
  out.box(0, depth / 2 + 0.05, Math.min(2.4, width * 0.06 + 0.8), 0.2, plinth, plinth + 2.2, DARK);
  if (pool) tank(out, shape, plinth, plinth + 3.4, true);
}

/** The tank in its court: a floor around the water, stairs at both ends, and a verandah of piers around it. */
function tank(out: Solids, { court, pool }: Of<'harappan'>, floor: number, high: number, full: boolean): void {
  const [cw, cd] = court!;
  const [pw, pd, deep] = pool!;
  const deck = 1.6;
  const level = Math.max(0.12, floor - deep);
  for (const s of [-1, 1]) {
    out.box(0, s * (pd / 2 + (cd - pd) / 4), cw, (cd - pd) / 2, level - 1, floor + 0.05, PAVING);
    out.box(s * (pw / 2 + (cw - pw) / 4), 0, (cw - pw) / 2, pd, level - 1, floor + 0.05, PAVING);
    // The stairs, with treads that were of wood set in bitumen.
    const steps = 6;
    for (let i = 0; i < steps; i++) out.box(0, s * (pd / 2 - 0.2 - i * 0.4), pw * 0.62, 0.42, level - 0.5, floor - ((i + 1) * (floor - level)) / (steps + 1), PAVING);
  }
  out.lid(rectangle(0, 0, pw, pd), full ? floor - 0.7 : level, full ? WATER : PAVING);
  // Piers around the deck, with the roof of the verandah on them while the bath was in use.
  const [w, d] = [pw / 2 + deck, pd / 2 + deck];
  for (const [n, long, at] of [[5, 2 * w, (t: number): Flat => [t, d]], [5, 2 * w, (t: number): Flat => [t, -d]], [8, 2 * d, (t: number): Flat => [w, t]], [8, 2 * d, (t: number): Flat => [-w, t]]] as const) {
    for (let i = 0; i <= n; i++) {
      const [x, y] = at(-long / 2 + (i * long) / n);
      out.box(x, y, 1, 0.9, floor, full ? high - 0.3 : floor + 1.4 + ((i * 7) % 4) * 0.25, full ? BRICK : DUG);
    }
  }
  if (!full) return;
  for (const s of [-1, 1]) {
    out.box(0, s * ((cd / 2 + d) / 2), cw, cd / 2 - d + 1, high - 0.3, high, ROOF);
    out.box(s * ((cw / 2 + w) / 2), 0, cw / 2 - w + 1, 2 * d, high - 0.3, high, ROOF);
  }
}

/** The solid masses of brick, with the passages between them. */
function masses(out: Solids, { width, depth, blocks }: Of<'harappan'>, low: number, high: number, surface: Surface, seed = 0): void {
  const [across, along] = blocks!;
  const random = dice(seed + 17);
  const gap = 0.75;
  for (let i = 0; i < across; i++) {
    for (let j = 0; j < along; j++) {
      out.box(-width / 2 + ((i + 0.5) * width) / across, -depth / 2 + ((j + 0.5) * depth) / along, width / across - gap, depth / along - gap,
        low - 1, seed ? low + (high - low) * (0.7 + 0.3 * random()) : high, surface);
    }
  }
}

/** What the excavators laid bare: walls as high as they stand, with the rooms between them. */
function dug(out: Solids, shape: Of<'harappan'>, seed: number): void {
  const { width, depth, court, pool, piers, blocks, plinth = 0.6 } = shape;
  const random = dice(seed + 5);
  const high = Math.min(2.6, 1 + shape.height * 0.18);
  const low = pool ? plinth : 0.1;
  out.prism(rectangle(0, 0, width, depth), -2, low, DUG, EARTH);
  if (blocks) return masses(out, shape, low, low + 1.5, DUG, seed + 1);
  const wall = (a: Flat, b: Flat, thick = 0.8) => run(out, a, b, thick, -1, low + high * (0.55 + random() * 0.45), DUG);
  const around = (w: number, d: number, thick: number) => rectangle(0, 0, w, d).forEach((p, i, all) => wall(p, all[(i + 1) % 4]!, thick));
  around(width - 1.2, depth - 1.2, 1.2);
  if (piers) {
    const [across, along] = piers;
    for (let i = 0; i < across; i++) {
      for (let j = 0; j < along; j++) out.box(-width / 2 + ((i + 0.5) * width) / across, -depth / 2 + ((j + 0.5) * depth) / along, 1.5, 0.95, low, low + 0.4 + random() * 0.9, DUG);
    }
    return;
  }
  const step = 4.6;
  const [cw, cd] = court ?? [0, 0];
  if (court) {
    around(cw + 0.8, cd + 0.8, 0.9);
    if (!pool) out.lid(rectangle(0, 0, cw, cd), low + 0.05, PAVING);
    for (let x = -width / 2 + step; x < width / 2 - 2; x += step * (0.8 + random() * 0.4)) {
      for (const s of [-1, 1]) if (Math.abs(x) < cw / 2) wall([x, (s * cd) / 2], [x, (s * depth) / 2 - s]);
    }
    for (let y = -depth / 2 + step; y < depth / 2 - 2; y += step * (0.8 + random() * 0.4)) for (const s of [-1, 1]) wall([(s * cw) / 2, y], [(s * width) / 2 - s, y]);
    if (pool) tank(out, shape, plinth, plinth + 3, false);
    return;
  }
  for (let x = -width / 2 + step; x < width / 2 - 2; x += step * (0.8 + random() * 0.5)) wall([x, -depth / 2 + 1], [x, depth / 2 - 1]);
  for (let y = -depth / 2 + step; y < depth / 2 - 2; y += step * (0.8 + random() * 0.5)) wall([-width / 2 + 1, y], [width / 2 - 1, y]);
}

/** A well of wedge-shaped bricks. The excavators dug the ground away around it, so that its shaft stands up like a tower. */
export function khuhi(out: Solids, { diameter, height }: Of<'khuhi'>): void {
  const r = diameter / 2;
  out.round(0, 0, -2, height, r, r, DUG, 14);
  const [inner, steps] = [r * 0.66, 14];
  // The rim, and the dark shaft inside it.
  for (let i = 0; i < steps; i++) {
    const [a, b] = [(i / steps) * 2 * Math.PI, ((i + 1) / steps) * 2 * Math.PI];
    out.quad([r * Math.cos(a), r * Math.sin(a), height], [r * Math.cos(b), r * Math.sin(b), height], [inner * Math.cos(b), inner * Math.sin(b), height], [inner * Math.cos(a), inner * Math.sin(a), height], DUG);
  }
  out.disc(0, 0, height - 0.02, inner, DARK, steps);
}

/**
 * The Buddhist stupa: a plinth of bricks from the old city, `width` by `depth` and `plinth` high with a stair up its front, a
 * drum of mud brick `diameter` across, and its dome with a parasol up to `height`. In ruins only a stump of the drum is left on
 * the plinth, and `grass` is the mound before anyone dug.
 */
export function thul(out: Solids, { width, depth, plinth, diameter, height }: Of<'thul'>, look: Look): void {
  const r = diameter / 2;
  if (look === 'grass') {
    out.round(0, 0, -2, plinth * 0.75, Math.max(width, depth) * 0.62, r * 1.15, SCRUB, 18);
    out.round(0, 0, plinth * 0.75, plinth + 1.2, r * 1.15, r * 0.4, SCRUB, 18);
    out.disc(0, 0, plinth + 1.2, r * 0.4, SCRUB, 18);
    return;
  }
  const whole = look !== 'ruin' && look !== 'floor';
  const face = whole ? MUD : DUG;
  out.box(0, 0, width, depth, -2, plinth, face, whole ? PAVING : EARTH);
  // The stair climbs from the front to the plinth.
  const steps = 10;
  for (let i = 0; i < steps; i++) out.box(0, depth / 2 + (steps - i - 0.5) * 0.7, Math.min(5, width * 0.35), 0.72, -2, (plinth * (i + 1)) / (steps + 1), face);
  if (!whole) {
    out.round(0, 0, plinth, plinth + 2.5, r, r * 0.96, DUG, 24).disc(0, 0, plinth + 2.5, r * 0.96, EARTH, 24);
    return;
  }
  const drum = plinth + (height - plinth) * 0.28;
  const dome = drum + (height - plinth) * 0.48;
  out.round(0, 0, plinth, drum, r, r, face, 24);
  out.dome(0, 0, drum, r, dome - drum, face, { sides: 24, rings: 6 });
  out.box(0, 0, r * 0.5, r * 0.5, dome - 0.4, dome + 1, face);
  out.column(0, 0, dome + 1, height - dome - 1, TIMBER, 0.14);
  for (let i = 0; i < 3; i++) out.round(0, 0, dome + 1.4 + i * 0.7, dome + 1.55 + i * 0.7, r * (0.3 - i * 0.07), r * (0.24 - i * 0.07), MUD, 12);
}
