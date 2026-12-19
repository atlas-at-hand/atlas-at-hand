// Solids for the buildings of Córdoba: the Great Mosque's prayer halls with naves under rows of tiled gables, its
// minaret and the bell tower built around it, and the water wheels of the Guadalquivir. landmarks.ts calls them. Sizes
// are those of the recipe in content/cordoba/landmarks.yaml.

import { maghrebi } from './fez';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The golden calcarenite of the mosque's walls, the red of its curved tiles, and the whitewash of later chapels. */
const STONE: Surface = { material: MATERIAL.blocks, colour: [206, 172, 120] };
const TILES: Surface = { material: MATERIAL.tiles, colour: [170, 102, 72] };
const LEAD: Surface = { material: MATERIAL.plain, colour: [150, 148, 140] };

/**
 * A prayer hall of the Great Mosque: `naves` running from the front to the back wall towards Mecca, each under its own
 * gabled roof of red tiles, inside walls of stone with buttresses every `buttresses` metres, ribbed domes over the bays
 * before the mihrab, and a square minaret. The front, towards the court, is +y.
 */
export function mezquita(out: Solids, shape: Of<'mezquita'>, look: Look): void {
  const { width, depth, height, naves, buttresses = 0, outer = 'both', domes = [], minaret } = shape;
  const ring = rectangle(0, 0, width, depth);
  const face = patterned(STONE, MATERIAL.arcade, 5.5, Math.min(height, 8));
  ring.forEach((from, i) => out.wall(from, ring[(i + 1) % 4]!, -3, height, i % 2 === 0 ? STONE : face));
  if (buttresses > 0) {
    // Buttresses along the long sides that face outwards, a little higher than the wall, as on the mosque's east and west fronts.
    for (const side of outer === 'both' ? [-1, 1] : outer === 'left' ? [-1] : [1]) {
      for (let y = -depth / 2 + buttresses / 2; y < depth / 2; y += buttresses) out.box(side * (width / 2 + 0.9), y, 1.8, 2.2, -3, height + 0.8, STONE);
    }
  }
  if (look === 'ruin') return;
  const nave = width / naves;
  for (let i = 0; i < naves; i++) out.gable(-width / 2 + nave * (i + 0.5), 0, nave, depth, height, nave * 0.3, TILES, STONE, 0.2);
  for (const { at, diameter, top } of domes) {
    const r = diameter / 2;
    out.box(at[0], at[1], diameter + 1, diameter + 1, height - 1, height + 1.8, STONE);
    out.round(at[0], at[1], height + 1.8, height + 1.8 + r * 0.5, r, r, patterned(STONE, MATERIAL.arcade, r / 1.6, r * 0.5), 8);
    out.dome(at[0], at[1], height + 1.8 + r * 0.5, r, Math.max(0.5, top - height - 1.8 - r * 0.5), TILES, { sides: 8, rings: 2 });
  }
  if (minaret) maghrebi(out, minaret.at[0], minaret.at[1], minaret.height, STONE, minaret.side);
}

/**
 * The bell tower that encased the minaret from 1593 to 1617: a square shaft of stone, a belfry of arches, a smaller
 * clock stage and a lantern under a cupola with a figure of the archangel Raphael on top. Before, the minaret itself.
 */
export function campanario(out: Solids, { side, height, minaret }: Of<'campanario'>): void {
  if (minaret) return maghrebi(out, 0, 0, height, STONE, side);
  const shaft = height * 0.6;
  out.box(0, 0, side, side, -3, shaft, STONE);
  const bells = height * 0.74;
  out.box(0, 0, side * 0.92, side * 0.92, shaft, bells, patterned(STONE, MATERIAL.arcade, side / 3, (bells - shaft) * 0.8), S.paving);
  const clock = height * 0.84;
  out.box(0, 0, side * 0.7, side * 0.7, bells, clock, patterned(STONE, MATERIAL.arcade, side / 3, (clock - bells) * 0.8), S.paving);
  const lantern = height * 0.92;
  out.box(0, 0, side * 0.45, side * 0.45, clock, lantern, patterned(STONE, MATERIAL.arcade, side / 5, (lantern - clock) * 0.8), null);
  out.dome(0, 0, lantern, side * 0.26, (height - lantern) * 0.6, LEAD, { sides: 8, rings: 2 });
  out.round(0, 0, lantern + (height - lantern) * 0.55, height, 0.35, 0.2, S.bronze, 5);
}

/**
 * A water wheel standing in the river beside its mill: a ring `diameter` across and `width` wide on its axle, with
 * spokes, turned so that its face looks along x.
 */
export function noria(out: Solids, { diameter, width }: Of<'noria'>): void {
  const r = diameter / 2;
  const axle = r - 1.5;
  const sides = 20;
  const spot = (a: number, radius: number, x: number): [number, number, number] => [x, radius * Math.cos(a), axle + radius * Math.sin(a)];
  for (let i = 0; i < sides; i++) {
    const [a, b] = [(i / sides) * 2 * Math.PI, ((i + 1) / sides) * 2 * Math.PI];
    // The rim, seen from outside and inside, and its two faces.
    for (const [r0, r1] of [[r, r], [r - 0.6, r - 0.6]] as const) {
      out.quad(spot(a, r0, -width / 2), spot(b, r1, -width / 2), spot(b, r1, width / 2), spot(a, r0, width / 2), S.wood);
      out.quad(spot(a, r0, width / 2), spot(b, r1, width / 2), spot(b, r1, -width / 2), spot(a, r0, -width / 2), S.wood);
    }
    for (const x of [-width / 2, width / 2]) {
      out.quad(spot(a, r - 0.6, x), spot(b, r - 0.6, x), spot(b, r, x), spot(a, r, x), S.wood);
      out.quad(spot(a, r, x), spot(b, r, x), spot(b, r - 0.6, x), spot(a, r - 0.6, x), S.wood);
    }
    if (i % 2 === 0) {
      // A spoke from the axle to the rim.
      const [c, s] = [Math.cos(a), Math.sin(a)];
      out.quad([0, 0.15 * -s, axle + 0.15 * c], [0, (r - 0.6) * c - 0.15 * s, axle + (r - 0.6) * s + 0.15 * c],
        [0, (r - 0.6) * c + 0.15 * s, axle + (r - 0.6) * s - 0.15 * c], [0, 0.15 * s, axle - 0.15 * c], S.wood);
      out.quad([0, 0.15 * s, axle - 0.15 * c], [0, (r - 0.6) * c + 0.15 * s, axle + (r - 0.6) * s - 0.15 * c],
        [0, (r - 0.6) * c - 0.15 * s, axle + (r - 0.6) * s + 0.15 * c], [0, 0.15 * -s, axle + 0.15 * c], S.wood);
    }
  }
  // The stone piers that carry the axle.
  for (const x of [-width / 2 - 1, width / 2 + 1]) out.box(x, 0, 1.4, 2.4, -2, axle + 0.4, STONE);
}
