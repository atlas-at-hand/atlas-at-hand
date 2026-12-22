// Solids for things of Ephesus that no other city has: the fronts of the library, the fountains and the small temple on the
// street, with columns in pairs that carry gables in two or three storeys (aedicula), and the rows of tombs and sarcophagi along
// the harbour canal and the roads (necropolis). landmarks.ts calls them. Sizes are those of the recipe in
// content/ephesus/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const MARBLE: Surface = { material: MATERIAL.plain, colour: [232, 224, 206] };
const BLOCKS: Surface = { material: MATERIAL.blocks, colour: [214, 202, 178] };
const RUBBLE: Surface = { material: MATERIAL.blocks, colour: [178, 164, 140] };

/** How high each storey of a front is, as shares of the whole: the upper ones are lower. */
export const storeys = (count: number): number[] => {
  const parts = Array.from({ length: count }, (_, i) => 1 - i * 0.2);
  const all = parts.reduce((a, b) => a + b, 0);
  return parts.map((p) => p / all);
};

/** A gable of stone `rise` high over a pair of columns, from the wall at `y` out to `y + deep`. */
function gable(out: Solids, x: number, y: number, wide: number, deep: number, low: number, rise: number): void {
  const [a, b, front] = [x - wide / 2, x + wide / 2, y + deep];
  out.triangle([b, front, low], [a, front, low], [x, front, low + rise], MARBLE);
  out.quad([a, front, low], [a, y, low], [x, y, low + rise], [x, front, low + rise], MARBLE);
  out.quad([b, y, low], [b, front, low], [x, front, low + rise], [x, y, low + rise], MARBLE);
}

/**
 * A front `width` wide with columns in `pairs` that stand out before it in `storeys`, up to `height`, on steps `podium` high.
 * The upper pairs stand over the gaps of the lower ones, as at the Library of Celsus. A closed `hall` fills the depth behind
 * it, `wings` come forward at both ends with a basin of `water` between them, and an `arch` opens in the gable over the middle.
 * `early` is a front that stands alone before the open walls of its hall, and `ruin` the lower part of it.
 */
export function aedicula(out: Solids, { width, depth, height, storeys: count = 2, pairs = 4, podium = 1, hall, wings = 0, arch, water }: Of<'aedicula'>, look: Look, seed = 0): void {
  const porch = Math.min(2.4, width * 0.14);
  const thick = Math.min(1.4, width * 0.08);
  // The wall of the front stands behind its columns, and behind its wings where it has them.
  const wall = depth / 2 - wings - porch - thick;
  const random = dice(seed + 5);
  out.box(0, (wall - depth / 2) / 2, width, wall + depth / 2, -3, podium * 0.9, RUBBLE, S.paving);
  const treads = Math.max(1, Math.min(9, Math.round(podium / 0.28)));
  if (wings) out.box(0, wall + thick / 2 + porch / 2, width, thick + porch, -3, podium, BLOCKS, S.paving);
  else for (let i = 0; i < treads; i++) out.box(0, wall + ((thick + porch) * (1 - i / treads / 2)) / 2, width, (thick + porch) * (1 - i / treads / 2), -3, (podium * (i + 1)) / treads, BLOCKS, S.paving);
  if (wings) {
    for (const side of [-1, 1]) out.box(side * (width / 2 - porch / 2), depth / 2 - wings / 2, porch, wings, -3, podium, BLOCKS, S.paving);
    const inner = width - porch * 2;
    out.box(0, depth / 2 - 0.3, inner, 0.6, -3, 1.1, BLOCKS);
    if (water && look !== 'ruin' && look !== 'floor') out.lid(rectangle(0, depth / 2 - wings / 2, inner, wings), 0.8, S.water);
  }
  if (look === 'floor') return;

  if (hall) {
    const deep = wall + depth / 2;
    if (look === 'whole') {
      out.box(0, (wall - depth / 2) / 2, width * 0.96, deep, podium * 0.9, height * 0.9, BLOCKS);
      out.hip(0, (wall - depth / 2) / 2, width * 0.96, deep, height * 0.9, height * 0.1, S.tiles, 0.3);
    } else ragged(out, rectangle(0, (wall - depth / 2) / 2, width * 0.94, deep), podium * 0.9, look === 'early' ? height * 0.5 : height * 0.3, RUBBLE, 1.2, seed + 1);
  }

  if (look === 'ruin') {
    ragged(out, [[-width / 2, wall + thick], [width / 2, wall + thick]], podium, podium + height * 0.3, BLOCKS, thick, seed + 2, false);
    for (let i = 0; i < pairs * 2; i++) {
      const x = ((i + 0.5) / (pairs * 2) - 0.5) * width * 0.94;
      if (random() < 0.6) out.column(x, wall + thick + porch * 0.7, podium, height * (0.05 + random() * 0.2), MARBLE, Math.min(0.42, width / 40));
    }
    return;
  }

  const shares = storeys(count);
  let low = podium;
  for (const [level, share] of shares.entries()) {
    const tall = (height - podium) * share;
    const beam = tall * 0.14;
    const columns = tall - beam - (level === count - 1 ? tall * 0.14 : 0.35);
    out.box(0, wall + thick / 2, width, thick, low, low + tall - (level === count - 1 ? tall * 0.14 : 0), MARBLE);
    // The lower pairs stand at the ends, and every second row is moved to the gaps between them.
    const [n, step] = [level % 2 ? pairs - 1 : pairs, width / pairs];
    const wide = step * 0.62;
    const radius = Math.min(0.42, columns / 17, wide / 5);
    for (let i = 0; i < n; i++) {
      const x = (i - (n - 1) / 2) * step;
      const open = arch && level === count - 1 && Math.abs(x) < 0.1;
      for (const side of [-1, 1]) {
        out.box(x + side * (wide / 2 - radius), wall + thick + porch - radius * 1.6, radius * 2.8, radius * 2.8, low, low + 0.35, MARBLE);
        out.column(x + side * (wide / 2 - radius), wall + thick + porch - radius * 1.6, low + 0.35, columns, MARBLE, radius);
      }
      out.box(x, wall + thick + porch / 2, wide + radius, porch, low + 0.35 + columns, low + 0.35 + columns + beam, MARBLE);
      const rise = Math.min(tall * 0.13, wide * 0.3);
      if (level > 0 || count === 1) {
        if (!open) gable(out, x, wall + thick, wide + radius, porch, low + 0.35 + columns + beam, rise);
      }
      // A niche with a statue behind each pair.
      out.box(x, wall + thick + 0.04, wide * 0.42, 0.1, low + tall * 0.12, low + tall * 0.62, S.dark);
      out.box(x, wall + thick + 0.35, wide * 0.16, 0.4, low + tall * 0.12, low + tall * 0.46, MARBLE);
      if (open) out.round(x, wall + thick + porch / 2, low + 0.35 + columns + beam, low + 0.35 + columns + beam + rise, wide * 0.5, wide * 0.2, MARBLE, 12);
    }
    if (!wings) {
      // Doors below and windows above, in the gaps between the pairs.
      for (let i = 0; i < pairs - 1 + (level % 2); i++) {
        const x = (i - (pairs - 2 + (level % 2)) / 2) * step;
        if (Math.abs(x) > width / 2 - 0.8) continue;
        out.box(x, wall + thick + 0.05, step * 0.26, 0.1, low + (level ? tall * 0.22 : 0), low + tall * (level ? 0.6 : 0.56), S.dark);
      }
    }
    for (const side of wings ? [-1, 1] : []) {
      const x = side * (width / 2 - porch / 2);
      out.box(side * (width / 2 - thick / 2), depth / 2 - wings / 2, thick, wings, low, low + tall - (level === count - 1 ? tall * 0.14 : 0), MARBLE);
      const each = Math.max(1, Math.round(wings / 3.4));
      for (let i = 0; i < each; i++) out.column(side * (width / 2 - porch + radius), depth / 2 - ((i + 0.5) * wings) / each, low, columns + 0.35, MARBLE, radius);
      out.box(x, depth / 2 - wings / 2, porch, wings, low + 0.35 + columns, low + 0.35 + columns + beam, MARBLE);
    }
    low += tall;
  }
}

/**
 * Tombs along both sides of a way or a canal `length` long and `gap` wide: small vaulted houses for the dead `height` high with
 * sarcophagi between them, in `rows` on each side. The way runs to the right of the front.
 */
export function necropolis(out: Solids, { length, gap, height, rows = 1 }: Of<'necropolis'>, look: Look, seed = 0): void {
  const random = dice(seed + 11);
  const step = height * 2.6;
  for (const side of [-1, 1]) {
    for (let row = 0; row < rows; row++) {
      for (let along = -length / 2 + step / 2; along < length / 2; along += step) {
        const [throw_, x, y] = [random(), along + (random() - 0.5) * step * 0.4, side * (gap / 2 + height * (0.9 + row * 2))];
        const wide = height * (1 + random() * 0.6);
        if (throw_ < 0.45) {
          if (look === 'ruin') ragged(out, rectangle(x, y, wide, height * 1.2), 0, height * 0.45, RUBBLE, 0.5, seed + Math.round(along));
          else {
            out.box(x, y, wide, height * 1.2, -2, height * 0.7, BLOCKS);
            out.gable(x, y, wide, height * 1.2, height * 0.7, height * 0.3, S.tiles, BLOCKS, 0.15);
            out.box(x, y - side * height * 0.6, wide * 0.3, 0.12, 0, height * 0.45, S.dark);
          }
        } else if (throw_ < 0.9 || look !== 'ruin') {
          // A chest of marble on a base, under a lid like a roof.
          out.box(x, y, 2.6, 1.6, -1, 0.5, RUBBLE).box(x, y, 2.2, 1.1, 0.5, 1.5, MARBLE);
          if (look !== 'ruin' || random() < 0.4) out.gable(x, y, 2.3, 1.2, 1.5, 0.5, patterned(MARBLE, MATERIAL.plain, 0, 0), MARBLE, 0.05);
        }
      }
    }
  }
}

/**
 * A church on the plan of a cross under six domes, as Justinian built Saint John's: four `dome` metres wide in a row over the
 * nave `nave` wide and the chancel, and one over each arm of the transept, which is `width` across. `depth` counts from the court
 * in front, `atrium` deep, to the back, `height` is that of the walls and `top` that of the domes. `early` is one that has lost its
 * domes, and `ruin` its lower walls with some columns.
 */
export function crossdomes(out: Solids, { width, depth, nave, height, dome, top, atrium }: Of<'crossdomes'>, look: Look, seed = 0): void {
  const [front, back] = [depth / 2, -depth / 2];
  const face = front - atrium;
  const bay = dome * 1.24;
  const crossing = back + bay * 1.5;
  const body = face - back;
  out.lid(rectangle(0, 0, nave, depth), 0.25, S.paving).lid(rectangle(0, crossing, width, bay * 1.5), 0.25, S.paving);
  if (look === 'floor') return;
  if (look === 'ruin') {
    const random = dice(seed + 7);
    ragged(out, rectangle(0, (face + back) / 2, nave, body), 0, height * 0.32, RUBBLE, 1.4, seed + 1);
    ragged(out, rectangle(0, crossing, width, bay * 1.4), 0, height * 0.32, RUBBLE, 1.4, seed + 2);
    ragged(out, rectangle(0, face + atrium / 2, nave * 0.9, atrium), -1, 2.4, BLOCKS, 1, seed + 3);
    for (const side of [-1, 1]) {
      for (let y = crossing + bay; y < face - 3; y += 4.2) if (random() < 0.55) out.column((side * bay) / 2, y, 0.3, random() < 0.5 ? 5.2 : 1.6, MARBLE, 0.36);
      for (const y of [crossing - bay / 2, crossing + bay / 2]) out.box((side * bay) / 2, y, 2.6, 2.6, 0, 3 + random() * 3, S.brick);
    }
    return;
  }
  const windows = patterned({ ...RUBBLE, colour: [198, 172, 142] }, MATERIAL.bands, 3.4, height * 0.5);
  // The court in front, with a covered walk on three sides.
  const walk = 5;
  for (const side of [-1, 1]) out.box(side * (nave / 2 - walk / 2), face + atrium / 2, walk, atrium, -4, height * 0.36, patterned(MARBLE, MATERIAL.colonnade, 3, height * 0.36), S.tiles);
  out.box(0, front - walk / 2, nave - walk * 2, walk, -4, height * 0.36, patterned(MARBLE, MATERIAL.colonnade, 3, height * 0.36), S.tiles);
  // The aisles, and the higher cross of nave and transept over them.
  out.box(0, (face + back) / 2, nave, body, -3, height * 0.66, windows, S.tiles);
  out.box(0, crossing, width, bay * 1.42, -3, height * 0.66, windows, S.tiles);
  out.box(0, (face + back) / 2, bay, body, height * 0.66, height, windows, S.tiles);
  out.box(0, crossing, width * 0.94, bay, height * 0.66, height, windows, S.tiles);
  out.round(0, back, -2, height * 0.7, bay * 0.42, bay * 0.42, windows, 16, [180, 360]).dome(0, back, height * 0.7, bay * 0.42, bay * 0.34, S.tiles, { sides: 16, range: [180, 360] });
  for (const x of [-0.26, 0, 0.26]) out.box(x * nave, face + 0.05, 2.4, 0.2, 0.2, 4.6, S.dark);
  if (look === 'early') return;
  const arm = (width * 0.94 - bay) / 4 + bay / 2;
  const domes: [number, number][] = [[0, back + bay / 2], [0, crossing], [0, crossing + bay], [0, crossing + bay * 2], [-arm, crossing], [arm, crossing]];
  for (const [i, [x, y]] of domes.entries()) out.dome(x, y, height - 0.2, dome / 2, (top - height + 0.2) * (i === 1 ? 1 : 0.84), S.lead, { sides: 20 });
}
