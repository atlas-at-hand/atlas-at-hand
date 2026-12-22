// Solids for the buildings of Hebron: the enclosure that Herod built over the Cave of Machpelah, with the churches and the mosque that
// later ages put into it, and its smaller sister at Mamre. landmarks.ts calls them. Sizes are those of the recipe in
// content/hebron/landmarks.yaml.

import { syrian } from './damascus';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** Herod's stone, gold with age, the paler one of the parapet and the halls, and the grey of flat roofs of stone. */
const HEROD: Surface = { material: MATERIAL.blocks, colour: [214, 193, 152] };
const SMOOTH: Surface = { material: MATERIAL.plain, colour: [220, 201, 162] };
const PALE: Surface = { material: MATERIAL.blocks, colour: [226, 215, 190] };
const ROOF: Surface = { material: MATERIAL.blocks, colour: [190, 180, 158] };
const BARK: Surface = { material: MATERIAL.plain, colour: [104, 88, 70] };
const CANVAS: Surface = { material: MATERIAL.plain, colour: [224, 220, 206] };

/** An old oak or terebinth: a thick trunk under a broad crown. */
function grown(out: Solids, x: number, y: number, z: number, high: number): void {
  const wide = high * 0.55;
  out.round(x, y, z - 1, z + high * 0.45, high * 0.09, high * 0.06, BARK, 8);
  out.round(x, y, z + high * 0.32, z + high * 0.55, wide * 0.55, wide, S.foliage, 11);
  out.round(x, y, z + high * 0.55, z + high * 0.8, wide, wide * 0.75, S.foliage, 11);
  out.round(x, y, z + high * 0.8, z + high, wide * 0.75, wide * 0.15, S.foliage, 11).disc(x, y, z + high, wide * 0.15, S.foliage, 11);
}

/**
 * A walled place of Herod's time without a roof, its walls `thick` and `height` high over the ground before them, plain below and
 * with flat pilasters above. The yard lies `floor` above that ground. Later ages gave it a `parapet` with merlons, a `hall`
 * across its back (depth, height of the aisles, and of the ridge of its nave, all over the yard; without a nave the roof is
 * flat), `rooms` under small domes over the cenotaphs, a `minaret` that high at two of its corners or at all four, a `cover` over
 * the yard, or a `basilica` (width, depth and height) that stands free at its back. A `tree` that high grows in the yard.
 */
export function haram(out: Solids, shape: Of<'haram'>, look: Look, seed: number): void {
  const { width: w, depth: d, height: h, thick: t, floor, parapet = 0, hall, rooms, minaret, cover, basilica, tree } = shape;
  const middle = rectangle(0, 0, w - t, d - t);
  if (look === 'ruin' || look === 'floor') {
    // What stands of the walls, and the paving between them.
    ragged(out, middle, floor, look === 'floor' ? floor + 0.7 : h, HEROD, t, seed, true, { least: 0.35, gaps: 0.05, foot: -2 });
    out.lid(rectangle(0, 0, w - t, d - t), floor, ROOF);
    if (basilica) {
      const [bw, bd] = basilica;
      const y = -d / 2 + t + bd / 2;
      ragged(out, rectangle(0, y, bw, bd), floor, floor + 1.8, PALE, 1, seed + 1);
      for (const side of [-1, 1]) ragged(out, [[side * bw * 0.22, y - bd * 0.42], [side * bw * 0.22, y + bd * 0.42]], floor, floor + 1, PALE, 0.7, seed + 2 + side, false);
    }
    return;
  }
  for (const side of [-1, 1]) {
    out.box((side * (w - t)) / 2, 0, t, d, -3, h, HEROD);
    out.box(0, (side * (d - t)) / 2, w - 2 * t, t, -3, h, HEROD);
  }
  if (tree) grown(out, 0, d * 0.12, floor, tree);
  // A low fence has no pilasters.
  if (h < 3) {
    out.lid(rectangle(0, 0, w - 2 * t, d - 2 * t), floor, S.grass);
    return;
  }
  // Pilasters on the upper part, sixteen on a long side and eight on a short one at Hebron, under a plain cornice.
  const low = Math.max(floor * 0.8, h * 0.4);
  const row = (length: number, place: (along: number) => [x: number, y: number], across: boolean): void => {
    const count = Math.max(4, Math.round(length / 3.8));
    for (let i = 0; i < count; i++) {
      const [x, y] = place(-length / 2 + (length * (i + 0.5)) / count);
      out.box(x, y, across ? 1.15 : 0.5, across ? 0.5 : 1.15, low, h - 0.8, SMOOTH);
    }
  };
  for (const side of [-1, 1]) {
    row(d - 5, (a) => [(side * w) / 2, a], false);
    row(w - 5, (a) => [a, (side * d) / 2], true);
    out.box((side * w) / 2, 0, 0.8, d + 0.8, h - 0.8, h, SMOOTH);
    out.box(0, (side * d) / 2, w + 0.8, 0.8, h - 0.8, h, SMOOTH);
  }
  if (parapet) {
    for (const side of [-1, 1]) {
      out.box(side * (w / 2 - 0.7), 0, 1, d - 0.4, h, h + parapet * 0.65, PALE);
      out.box(0, side * (d / 2 - 0.7), w - 0.4, 1, h, h + parapet * 0.65, PALE);
    }
    // Merlons in steps.
    const merlon = (x: number, y: number, across: boolean): void => {
      for (const [wide, from, to] of [[1.3, 0.65, 0.85], [0.6, 0.85, 1]] as const) out.box(x, y, across ? wide : 0.7, across ? 0.7 : wide, h + parapet * from, h + parapet * to, PALE);
    };
    for (let a = -d / 2 + 1.4; a < d / 2 - 1; a += 2.1) for (const side of [-1, 1]) merlon(side * (w / 2 - 0.7), a, false);
    for (let a = -w / 2 + 1.4; a < w / 2 - 1; a += 2.1) for (const side of [-1, 1]) merlon(a, side * (d / 2 - 0.7), true);
  }
  const [iw, id] = [w - 2 * t, d - 2 * t];
  out.lid(rectangle(0, 0, iw, id), floor, S.paving);
  const back = -id / 2;
  let yard = back;
  if (hall) {
    const [deep, aisle, ridge] = hall;
    const y = back + deep / 2;
    yard = back + deep;
    const face = patterned(PALE, MATERIAL.arcade, 5.4, aisle * 0.8);
    if (!ridge) out.box(0, y, iw, deep, floor, floor + aisle, face, ROOF);
    else {
      // The aisles under low roofs of stone, and the nave higher, with windows over them, under a gable of lead.
      const nave = iw * 0.47;
      out.box(0, y, iw, deep, floor, floor + aisle, face, ROOF);
      const eaves = floor + aisle + (ridge - aisle) * 0.55;
      out.box(0, y, nave, deep, floor + aisle, eaves, patterned(PALE, MATERIAL.arcade, deep / 3, (eaves - floor - aisle) * 0.95), null);
      out.gable(0, y, nave, deep, eaves, floor + ridge - eaves, S.lead, PALE, 0.35);
    }
  }
  const front = id / 2;
  if (rooms) {
    // Two blocks across the yard, before the hall and at the far end, each with two rooms of eight sides under low domes of lead.
    const [deep, high] = [Math.min(9.5, (front - yard) * 0.3), h - floor + 0.4];
    for (const y of [yard + deep / 2, front - deep / 2]) {
      out.box(0, y, iw, deep, floor, floor + high, patterned(PALE, MATERIAL.arcade, 4.6, high * 0.8), ROOF);
      for (const side of [-1, 1]) {
        out.round(side * iw * 0.25, y, floor + high, floor + high + 1.4, 3.2, 3.2, PALE, 8);
        out.dome(side * iw * 0.25, y, floor + high + 1.4, 3, 2.1, S.lead, { sides: 16, rings: 4 });
      }
    }
    // Low galleries along the open court between them.
    const [from, to] = [yard + deep, front - deep];
    for (const side of [-1, 1]) out.box(side * (iw / 2 - 2), (from + to) / 2, 4, to - from, floor, floor + 5.5, patterned(PALE, MATERIAL.arcade, 4, 4.6), ROOF);
    if (cover) out.gable(0, (from + to) / 2, iw - 8, to - from, floor + 6.2, 1.8, CANVAS, CANVAS, 0.2);
  }
  if (basilica) {
    const [bw, bd, bh] = basilica;
    const y = back + bd / 2;
    out.box(0, y, bw, bd, floor, floor + bh * 0.62, patterned(PALE, MATERIAL.windows, 4, bh * 0.5), null);
    out.gable(0, y, bw, bd, floor + bh * 0.62, bh * 0.16, S.tiles, PALE, 0.4);
    out.box(0, y, bw * 0.46, bd, floor, floor + bh * 0.84, patterned(PALE, MATERIAL.windows, 3.4, bh * 0.4), null);
    out.gable(0, y, bw * 0.46, bd, floor + bh * 0.84, bh * 0.16, S.tiles, PALE, 0.4);
  }
  if (minaret) {
    // One rises at the west corner and one at the east, and once there were two more.
    const corners = [[-1, 1], [1, -1], [1, 1], [-1, -1]].slice(0, minaret.count) as [number, number][];
    for (const [x, y] of corners) syrian(out, x * (w / 2 - 2.6), y * (d / 2 - 2.6), minaret.height, h, PALE);
  }
}
