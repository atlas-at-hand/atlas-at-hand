// Solids for the buildings of Damascus: the Umayyad Mosque inside the walls of the Roman temple court, and the square
// stone minarets of Syria. landmarks.ts and cairo.ts call them. Sizes are those of the recipe in
// content/damascus/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The pale limestone of the Roman walls and the Umayyad arcades, the marble of the court, and the lead of the roofs. */
const LIMESTONE: Surface = { material: MATERIAL.blocks, colour: [214, 199, 168] };
const PAVING: Surface = { material: MATERIAL.terrace, colour: [222, 214, 196] };
const LEAD: Surface = S.lead;

/**
 * The Umayyad Mosque: the Roman court's walls with a tower at each corner, a court in front with arcades on three
 * sides, and at the back a prayer hall of three aisles under parallel gabled roofs, cut in the middle by a higher
 * transept under the Dome of the Eagle. The front looks away from Mecca.
 */
export function umayyad(out: Solids, shape: Of<'umayyad'>, look: Look): void {
  const { width, depth, height, court: [cw, cd], hall, dome } = shape;
  const back = -depth / 2 + hall / 2;
  const front = depth / 2 - (depth - hall - cd) / 2;
  const wall = patterned(LIMESTONE, MATERIAL.blocks, 0, 0);
  // The Roman walls of the inner court.
  const thick = 2.4;
  const outer = rectangle(0, 0, width, depth);
  outer.forEach((from, i) => {
    const to = outer[(i + 1) % 4]!;
    out.wall(from, to, -2, height, wall).wall(to, from, -2, height, wall);
  });
  for (const [x, y] of rectangle(0, 0, width - thick, depth - thick)) out.box(x, y, 7, 7, -2, height + 3, wall, LIMESTONE);
  if (look === 'ruin') return;
  // The court, paved, with arcades of two storeys around it on three sides.
  const side = (width - cw) / 2;
  const north = depth - hall - cd;
  const arcade = patterned(LIMESTONE, MATERIAL.arcade, 4.4, height * 0.8);
  out.lid(rectangle(0, front - north / 2 - cd / 2, cw, cd), 0.2, PAVING);
  out.box(0, depth / 2 - north / 2, width - thick, north - thick, -1, height * 0.82, arcade, LEAD);
  for (const sign of [-1, 1]) out.box(sign * (width / 2 - side / 2), front - north / 2 - cd / 2, side - thick, cd, -1, height * 0.82, arcade, LEAD);
  // The prayer hall: three aisles along the back wall, each under its own roof of lead.
  const aisle = hall / 3;
  const hallWide = width - thick;
  out.box(0, back, hallWide, hall, -1, height * 0.9, patterned(LIMESTONE, MATERIAL.arcade, 5.2, height * 0.7), null);
  for (let i = 0; i < 3; i++) out.gableAcross(0, -depth / 2 + aisle * (i + 0.5), hallWide, aisle, height * 0.9, aisle * 0.32, LEAD, LIMESTONE, 0.3);
  // The transept, higher and across the aisles, with its gabled front over the court.
  const span = Math.max(dome.diameter, 14);
  out.box(0, back, span, hall + 2, -1, height * 1.25, patterned(LIMESTONE, MATERIAL.arcade, span / 3, height), null);
  out.gable(0, back, span, hall + 2, height * 1.25, span * 0.3, LEAD, LIMESTONE, 0.3);
  // The Dome of the Eagle on an octagonal drum over the middle of the transept.
  const r = dome.diameter / 2;
  const drum = height * 1.25 + span * 0.3 + 1;
  out.round(0, back, height * 1.25, drum + 3, r * 1.08, r * 1.04, patterned(LIMESTONE, MATERIAL.arcade, r * 0.8, 2.4), 8);
  out.dome(0, back, drum + 3, r, Math.max(2, dome.top - drum - 3), LEAD, { sides: 24 });
}

/**
 * A square minaret of stone, as the first ones of Syria were and as the Ayyubids and Mamluks of Damascus kept them:
 * a plain shaft, a balcony on corbels, and a small lantern with a pointed cap.
 */
export function syrian(out: Solids, x: number, y: number, height: number, low: number, stone: Surface): void {
  const side = Math.min(6.5, Math.max(3, height / 7));
  const shaft = height * 0.78;
  out.box(x, y, side, side, low - 3, shaft, patterned(stone, MATERIAL.blocks, 0, 0));
  // The balcony on its corbels, with a low parapet.
  out.box(x, y, side * 1.3, side * 1.3, shaft, shaft + 0.6, stone);
  out.box(x, y, side * 1.28, side * 1.28, shaft + 0.6, shaft + 1.6, patterned(stone, MATERIAL.arcade, side * 0.4, 0.8), null);
  const lantern = height * 0.92;
  out.round(x, y, shaft + 0.6, lantern, side * 0.42, side * 0.4, patterned(stone, MATERIAL.arcade, side * 0.35, (lantern - shaft) * 0.7), 8);
  out.round(x, y, lantern, lantern + 0.4, side * 0.5, side * 0.5, stone, 8);
  out.round(x, y, lantern + 0.4, height, side * 0.46, 0.08, LEAD, 8);
  out.round(x, y, height, height + 1.2, 0.12, 0.04, S.bronze, 5);
}

/**
 * The Minaret of Jesus: a square shaft of the Ayyubids, and on it an octagonal Ottoman one ending in a tall pointed
 * cap of lead.
 */
export function needle(out: Solids, x: number, y: number, height: number, low: number, stone: Surface): void {
  const side = Math.min(7, Math.max(3.4, height / 11));
  const square = height * 0.5;
  out.box(x, y, side, side, low - 3, square, patterned(stone, MATERIAL.blocks, 0, 0));
  out.box(x, y, side * 1.22, side * 1.22, square, square + 1.2, patterned(stone, MATERIAL.arcade, side * 0.4, 1), stone);
  const shaft = height * 0.74;
  const r = side * 0.36;
  out.round(x, y, square + 1.2, shaft, r, r * 0.94, patterned(stone, MATERIAL.arcade, r * 0.8, (shaft - square) * 0.3), 8);
  out.round(x, y, shaft, shaft + 0.5, r * 1.6, r * 1.6, stone, 8).round(x, y, shaft + 0.5, shaft + 1.4, r * 1.55, r * 1.55, patterned(stone, MATERIAL.arcade, r, 0.8), 8);
  out.round(x, y, shaft + 1.4, height * 0.8, r * 0.82, r * 0.8, stone, 8);
  out.round(x, y, height * 0.8, height, r * 0.9, 0.06, LEAD, 8);
  out.round(x, y, height, height + 1.4, 0.12, 0.04, S.bronze, 5);
}
