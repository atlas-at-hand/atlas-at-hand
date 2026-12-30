// Solids for things of Delphi that no other city has: the small treasuries with their porches, the round building of Marmaria, the
// tall columns and pillars that carried a gift, the rows of bronze statues, the stadium with its banks of unequal height, the
// springs and the mouth of the cave. landmarks.ts calls them. Sizes are those of the recipe in content/delphi/landmarks.yaml, and
// every height counts from the ground.

import { crepis, pillar } from './greek';
import { loft } from './london';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, rectangle, type Solids } from './solids';

type Ring = readonly (readonly [number, number])[];
type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const MARBLE: Surface = { ...S.marble, colour: [236, 228, 210] };
const POROS: Surface = { ...S.travertine, colour: [206, 188, 152] };
const GREY: Surface = { material: MATERIAL.blocks, colour: [172, 166, 152], a: 1.4, b: 0.6 };
const RUBBLE: Surface = { ...S.travertine, colour: [190, 178, 154] };
const ROCK: Surface = { ...S.travertine, material: MATERIAL.plain, colour: [142, 136, 118] };
const BLUE: Surface = { ...S.marble, colour: [74, 98, 130] };
const RED: Surface = { ...S.marble, colour: [150, 74, 58] };
const PALE_TILES: Surface = { ...S.tiles, colour: [222, 212, 190] };
const BRONZE: Surface = { ...S.bronze, colour: [146, 112, 62] };
const EARTH: Surface = { material: MATERIAL.sand, colour: [186, 166, 132] };

/** Someone who stands: a long robe, shoulders and a head. */
function person(out: Solids, x: number, y: number, z: number, tall: number, stuff: Surface): void {
  if (tall > 5) return colossus(out, x, y, z, tall, stuff);
  out.round(x, y, z, z + tall * 0.52, tall * 0.13, tall * 0.1, stuff, 6).round(x, y, z + tall * 0.52, z + tall * 0.82, tall * 0.1, tall * 0.13, stuff, 6);
  out.round(x, y, z + tall * 0.82, z + tall * 0.86, tall * 0.13, tall * 0.05, stuff, 6).round(x, y, z + tall * 0.86, z + tall, tall * 0.065, tall * 0.05, stuff, 6);
}

/** A giant of bronze: a young man with a bow, as far as one can tell from a distance. */
function colossus(out: Solids, x: number, y: number, z: number, tall: number, stuff: Surface): void {
  const at = (share: number) => z + tall * share;
  for (const side of [-1, 1]) {
    const leg = x + side * tall * 0.055;
    out.round(leg, y, z, at(0.27), tall * 0.032, tall * 0.045, stuff, 10).round(leg, y, at(0.27), at(0.5), tall * 0.045, tall * 0.062, stuff, 10);
    // The upper arm hangs down, and the lower arm reaches forward.
    out.round(x + side * tall * 0.15, y, at(0.58), at(0.82), tall * 0.026, tall * 0.036, stuff, 10);
    out.box(x + side * tall * 0.15, y + tall * 0.09, tall * 0.045, tall * 0.2, at(0.56), at(0.605), stuff);
  }
  out.round(x, y, at(0.47), at(0.62), tall * 0.1, tall * 0.082, stuff, 12).round(x, y, at(0.62), at(0.78), tall * 0.082, tall * 0.118, stuff, 12).round(x, y, at(0.78), at(0.84), tall * 0.118, tall * 0.045, stuff, 12);
  out.round(x, y, at(0.84), at(0.87), tall * 0.035, tall * 0.035, stuff, 10).round(x, y, at(0.87), at(0.93), tall * 0.042, tall * 0.058, stuff, 10).round(x, y, at(0.93), at(1), tall * 0.058, tall * 0.02, stuff, 10);
  out.box(x - tall * 0.15, y + tall * 0.19, tall * 0.014, tall * 0.02, at(0.4), at(0.8), stuff);
}

/** A horse that looks ahead, `tall` at its head, on its hind legs if it is `rearing`. */
function horse(out: Solids, x: number, y: number, z: number, tall: number, stuff: Surface, rearing = false): void {
  const w = tall * 0.17;
  const lift = rearing ? tall * 0.28 : 0;
  for (const side of [-1, 1]) {
    out.box(x + side * w * 0.6, y - tall * 0.34, w * 0.34, w * 0.4, z, z + tall * 0.45, stuff);
    out.box(x + side * w * 0.6, y + tall * 0.32, w * 0.34, w * 0.4, z + lift * 1.3, z + tall * 0.45 + lift, stuff);
  }
  out.box(x, y - tall * 0.2, w * 1.6, tall * 0.42, z + tall * 0.4, z + tall * 0.68 + lift * 0.2, stuff).box(x, y + tall * 0.18, w * 1.6, tall * 0.4, z + tall * 0.42 + lift * 0.7, z + tall * 0.7 + lift, stuff);
  out.box(x, y + tall * 0.42, w * 0.9, tall * 0.2, z + tall * 0.6 + lift, z + tall * 0.95 + lift, stuff).box(x, y + tall * 0.55, w * 0.8, tall * 0.24, z + tall * 0.82 + lift, z + tall + lift, stuff);
}

/** A cauldron on three legs, `tall` high with its ring handles. */
function cauldron(out: Solids, x: number, y: number, z: number, tall: number, stuff: Surface): void {
  const r = tall * 0.3;
  for (let i = 0; i < 3; i++) {
    const a = ((i * 120 + 90) * Math.PI) / 180;
    out.round(x + r * 0.95 * Math.cos(a), y + r * 0.95 * Math.sin(a), z, z + tall * 0.72, tall * 0.035, tall * 0.045, stuff, 5);
  }
  out.round(x, y, z + tall * 0.48, z + tall * 0.6, r * 0.45, r * 0.9, stuff, 10).round(x, y, z + tall * 0.6, z + tall * 0.76, r * 0.9, r * 1.05, stuff, 10).disc(x, y, z + tall * 0.75, r, S.dark, 10);
  for (const side of [-1, 1]) out.box(x + side * r * 0.9, y, tall * 0.035, tall * 0.2, z + tall * 0.76, z + tall, stuff);
}

/**
 * A treasury: one room behind a porch, on low steps under a gable, `height` metres to its eaves. Two columns stand between the ends of its walls,
 * in the `order` of a Doric, an Ionic or an Aeolic house, or two maidens who carry the beam, or with `plain` there is only a door. `prostyle` counts
 * the columns of a porch that stands free. `stands` is the share of its walls' height that is left in a ruin, or nothing but its foundation.
 */
export function treasury(out: Solids, { width, depth, height, order, step = 0.6, stone: from, prostyle, painted, stands = 0 }: Of<'treasury'>, look: Look): void {
  const stone = from === 'poros' ? POROS : MARBLE;
  if (look === 'ruin' || look === 'floor') {
    out.box(0, 0, width + 0.8, depth + 0.8, -7, 0.3, GREY, RUBBLE);
    if (look === 'ruin') ragged(out, rectangle(0, 0, width, depth), 0, Math.max(0.9, height * stands), stands ? stone : RUBBLE, 0.7, Math.round(width * 31 + depth * 7), true, { foot: -2, part: 2.5, gaps: 0.1 });
    return;
  }
  crepis(out, width, depth, step, from === 'poros' ? POROS : GREY);
  const beam = (height - step) * 0.2;
  const [top, eaves] = [height - beam, height];
  const high = top - step;
  const thick = Math.min(0.75, width * 0.11);
  const [w, d] = [width - 0.3, depth - 0.3];
  const porch = order === 'plain' ? 0 : prostyle ? width * 0.42 : depth * 0.27;
  const blocks = patterned(stone, MATERIAL.blocks, 1.3, 0.55);
  // The room, and the ends of its side walls that hold the porch.
  out.box(0, -porch / 2, w, d - porch, step, top, blocks);
  if (!prostyle) for (const side of [-1, 1]) if (porch) out.box(side * (w - thick) / 2, d / 2 - porch / 2, thick, porch, step, top, blocks);
  const wall = d / 2 - porch;
  out.box(0, wall + 0.02, Math.min(2, w * 0.3), 0.16, step, step + high * 0.72, BRONZE);
  if (porch) {
    const count = prostyle ?? 2;
    const gap = prostyle ? (w - 0.8) / (count - 1) : (w - thick * 2) / 3;
    const y = d / 2 - (order === 'maidens' ? 0.55 : 0.4);
    for (let i = 0; i < count; i++) {
      const x = (i - (count - 1) / 2) * gap;
      if (order === 'maidens') {
        out.box(x, y, 0.85, 0.85, step, step + high * 0.22, stone);
        person(out, x, y, step + high * 0.22, high * 0.62, stone);
        out.round(x, y, step + high * 0.83, step + high * 0.9, 0.18, 0.26, stone, 8).round(x, y, step + high * 0.9, step + high, 0.28, 0.48, stone, 8);
      } else if (order === 'aeolic') {
        out.round(x, y, step, step + high * 0.82, high / 17, high / 21, stone, 10).round(x, y, step + high * 0.82, top, high / 20, high / 8, stone, 12);
      } else pillar(out, x, y, step, high, high / (order === 'ionic' ? 17 : 11), stone, order === 'ionic' ? 'ionic' : 'doric', 10);
    }
  }
  out.box(0, 0, width, depth, top, eaves, stone);
  if (order === 'doric') {
    const [a, b] = [Math.max(4, Math.round(width / 1.1)), Math.max(4, Math.round(depth / 1.1))];
    const bars = painted ? BLUE : stone;
    for (let i = 0; i <= a; i++) for (const end of [-1, 1]) out.box((i / a - 0.5) * (width - 0.3), (end * depth) / 2, 0.34, 0.12, top + beam * 0.45, top + beam * 0.92, bars);
    for (let i = 0; i <= b; i++) for (const side of [-1, 1]) out.box((side * width) / 2, (i / b - 0.5) * (depth - 0.3), 0.12, 0.34, top + beam * 0.45, top + beam * 0.92, bars);
  } else if (order !== 'plain') {
    // A band of figures runs around the building.
    out.box(0, 0, width + 0.08, depth + 0.08, top + beam * 0.4, top + beam * 0.88, painted ? BLUE : { ...stone, colour: [216, 204, 180] });
    const figures = Math.round((width + depth) / 0.9);
    for (let i = 0; i < figures; i++) {
      const along = ((i + 0.5) / figures) * (width + depth);
      for (const flip of [-1, 1]) {
        if (along < width) out.box(flip * (along - width / 2), flip * (depth / 2 + 0.07), 0.3, 0.1, top + beam * 0.43, top + beam * 0.85, stone);
        else out.box(flip * (width / 2 + 0.07), flip * (along - width - depth / 2), 0.1, 0.3, top + beam * 0.43, top + beam * 0.85, stone);
      }
    }
  }
  const rise = width * 0.14;
  out.box(0, 0, width + 0.5, depth + 0.5, eaves, eaves + 0.12, painted ? RED : stone);
  out.gable(0, 0, width, depth, eaves + 0.12, rise, from === 'poros' ? S.tiles : PALE_TILES, stone, 0.25);
  if (order === 'plain') return;
  // Ornaments on the corners and the peak of the front.
  for (const [x, z] of [[-width / 2, eaves], [width / 2, eaves], [0, eaves + rise]] as const) out.box(x, depth / 2 + 0.05, 0.28, 0.2, z, z + 0.85, stone);
}

/**
 * A round building with columns around a round room `room` across, under a roof that comes to a point at `height`. `standing` columns with their
 * beam are what is left in a ruin, or were put up again.
 */
export function peripteros(out: Solids, { diameter, height, columns, room, step = 0.9, stone: from, standing = 0, ionic }: Of<'peripteros'>, look: Look): void {
  const stone = from === 'poros' ? POROS : MARBLE;
  const r = diameter / 2;
  const line = r - 0.6;
  const high = (height - step) * 0.62;
  const top = step + high;
  const beam = high * 0.24;
  const down = look === 'ruin' || look === 'floor';
  for (let i = 0; i < 3; i++) {
    const edge = r + (2 - i) * step * 0.4;
    out.round(0, 0, i === 0 ? -7 : 0, (step * (i + 1)) / 3, edge, edge, stone, 32).disc(0, 0, (step * (i + 1)) / 3, edge, stone, 32);
  }
  const count = down ? (look === 'ruin' ? standing : 0) : columns;
  for (let i = 0; i < count; i++) {
    const a = ((i / columns) * 360 * Math.PI) / 180;
    pillar(out, line * Math.cos(a), line * Math.sin(a), step, high, high / (ionic ? 17 : 13), stone, ionic ? 'ionic' : 'doric', 9);
  }
  if (down) {
    if (room) ragged(out, circle(0, 0, room / 2, 16), step, step + (standing ? 1.6 : 0.6), stone, 0.6, Math.round(diameter * 17));
    if (count > 1) out.round(0, 0, top, top + beam, line + 0.45, line + 0.45, stone, 3 * (count - 1), [0, ((count - 1) * 360) / columns]).round(0, 0, top + beam, top, line - 0.45, line - 0.45, stone, 3 * (count - 1), [0, ((count - 1) * 360) / columns]);
    if (count > 1) out.round(0, 0, top + beam, top + beam, line + 0.6, line - 0.45, stone, 3 * (count - 1), [0, ((count - 1) * 360) / columns]);
    return;
  }
  if (room) {
    out.round(0, 0, step, top + beam, room / 2, room / 2, patterned(stone, MATERIAL.blocks, 1.4, 0.6), 24);
    out.box(0, room / 2 - 0.1, 1.9, 0.4, step, step + high * 0.7, BRONZE);
  }
  out.round(0, 0, top, top + beam, line + 0.5, line + 0.5, stone, 40).round(0, 0, top, top, Math.max(room, 1) / 2, line + 0.5, stone, 40);
  for (let i = 0; i < columns * 2; i++) {
    const a = (i / columns) * Math.PI;
    out.box((line + 0.5) * Math.cos(a), (line + 0.5) * Math.sin(a), 0.34, 0.34, top + beam * 0.45, top + beam * 0.92, stone);
  }
  out.round(0, 0, top + beam, top + beam * 1.12, line + 0.85, line + 0.85, stone, 40);
  out.round(0, 0, top + beam * 1.12, height, line + 0.85, 0.15, from === 'poros' ? S.tiles : PALE_TILES, 40).round(0, 0, height - 0.3, height + 0.6, 0.18, 0.3, stone, 6);
}

/**
 * A gift on a tall shaft: `foot` metres wide and deep, up to `height` with its `gift` on top, which is `crown` high. The shaft is a round Ionic
 * `column`, a square `pillar`, a stem with leaves of `acanthus`, or three bronze `snakes` wound around each other. A ruin keeps `stump` metres of it.
 */
export function votive(out: Solids, { height, foot: [wide, deep], shaft, gift, crown, stump = 1.6 }: Of<'votive'>, look: Look): void {
  const snakes = shaft === 'snakes';
  const base = snakes ? 0.9 : Math.min(1.4, height * 0.12);
  const under = height - crown;
  const broken = look !== 'whole';
  const stone = shaft === 'pillar' ? { ...MARBLE, colour: [226, 218, 200] as const } : MARBLE;
  for (let i = 0; i < 2; i++) out.box(0, 0, wide + 0.7 - i * 0.4, deep + 0.7 - i * 0.4, i ? 0 : -6, (base * (i + 1)) / 2, GREY);
  const end = broken ? Math.min(stump, under) : under;
  if (end > base) {
    if (shaft === 'pillar') {
      out.box(0, 0, wide, deep, base, end, patterned(stone, MATERIAL.blocks, 1.5, 0.75), stone);
      if (!broken) out.box(0, 0, wide + 0.12, deep + 0.12, under - 1.1, under - 0.5, { ...stone, colour: [198, 184, 158] }).box(0, 0, wide + 0.6, deep + 0.6, under - 0.4, under, stone);
    } else if (snakes) {
      // The coils of three bodies, which show as ridges that climb around it.
      const turns = Math.round((end - base) / 0.24);
      const r = wide * 0.13;
      for (let i = 0; i < turns; i++) {
        const [a, b] = [base + ((end - base) * i) / turns, base + ((end - base) * (i + 1)) / turns];
        const s = 1 - (i / turns) * 0.25;
        out.round(0, 0, a, (a + b) / 2, r * s * 0.82, r * s * 1.12, BRONZE, 10).round(0, 0, (a + b) / 2, b, r * s * 1.12, r * s * 0.82, BRONZE, 10);
      }
    } else {
      const r = wide * 0.36;
      out.round(0, 0, base, base + r * 0.6, r * 1.3, r * 1.05, stone, 14).round(0, 0, base + r * 0.6, end, r, broken ? r * 0.96 : r * 0.84, stone, 16);
      if (broken) out.disc(0, 0, end, r * 0.96, stone, 16);
      if (shaft === 'acanthus') for (let z = base + 1.6; z < end - 0.4; z += Math.max(1.7, height / 7)) out.round(0, 0, z - 0.7, z, r * 0.95, r * 1.45, stone, 12);
      if (!broken && shaft === 'column') out.box(0, 0, r * 2.9, r * 2.1, under - r * 0.9, under - r * 0.25, stone).box(0, 0, r * 2.6, r * 2.6, under - r * 0.25, under, stone);
    }
  }
  if (broken) return;
  const z = under;
  if (gift === 'sphinx') {
    // It sits on its hind legs, with a woman's head and wings that curl up.
    const t = crown;
    out.box(0, -t * 0.12, t * 0.26, t * 0.78, z, z + t * 0.12, stone).box(0, -t * 0.28, t * 0.3, t * 0.38, z + t * 0.1, z + t * 0.42, stone).box(0, t * 0.02, t * 0.26, t * 0.4, z + t * 0.28, z + t * 0.62, stone);
    for (const side of [-1, 1]) {
      out.box(side * t * 0.09, t * 0.2, t * 0.09, t * 0.1, z, z + t * 0.5, stone);
      out.box(side * t * 0.17, -t * 0.1, t * 0.05, t * 0.4, z + t * 0.45, z + t * 0.75, stone).box(side * t * 0.18, -t * 0.2, t * 0.05, t * 0.26, z + t * 0.7, z + t * 0.95, stone);
    }
    out.round(0, t * 0.2, z + t * 0.6, z + t * 0.82, t * 0.09, t * 0.1, stone, 8).round(0, t * 0.2, z + t * 0.82, z + t, t * 0.12, t * 0.08, stone, 8);
  } else if (gift === 'rider') {
    horse(out, 0, 0, z, crown * 0.8, BRONZE, true);
    person(out, 0, -crown * 0.06, z + crown * 0.42, crown * 0.58, BRONZE);
  } else if (gift === 'chariot') {
    for (const x of [-1.5, -0.5, 0.5, 1.5]) horse(out, (x * crown) / 5, crown * 0.24, z, crown * 0.62, S.gold);
    out.box(0, -crown * 0.42, crown * 0.5, crown * 0.3, z + crown * 0.14, z + crown * 0.4, S.gold);
    person(out, 0, -crown * 0.42, z + crown * 0.3, crown * 0.7, S.gold);
  } else if (gift === 'dancers') {
    for (let i = 0; i < 3; i++) {
      const a = ((i * 120 + 90) * Math.PI) / 180;
      person(out, crown * 0.13 * Math.cos(a), crown * 0.13 * Math.sin(a), z, crown * 0.62, stone);
    }
    cauldron(out, 0, 0, z + crown * 0.5, crown * 0.5, BRONZE);
  } else if (gift === 'tripod') cauldron(out, 0, 0, snakes ? z - crown * 0.12 : z, crown, snakes ? S.gold : BRONZE);
  else if (gift === 'bull') {
    out.box(0, 0, crown * 0.42, crown * 1.1, z + crown * 0.42, z + crown * 0.86, BRONZE).box(0, crown * 0.7, crown * 0.3, crown * 0.36, z + crown * 0.55, z + crown * 0.95, BRONZE);
    for (const side of [-1, 1]) {
      for (const y of [-0.45, 0.42]) out.box(side * crown * 0.15, y * crown, crown * 0.1, crown * 0.12, z, z + crown * 0.45, BRONZE);
      out.box(side * crown * 0.2, crown * 0.78, crown * 0.16, crown * 0.05, z + crown * 0.92, z + crown, BRONZE);
    }
  } else person(out, 0, 0, z, crown, gift === 'gold' ? S.gold : BRONZE);
}

/**
 * A row of bronze statues, `figures` of them and `tall` metres high, on a base `width` by `depth` and `height` high: straight, or with `round`
 * along the back of a half circle that is open to the front. `horses` counts those among them. A ruin keeps the base, and lost its bronzes long ago.
 */
export function exvoto(out: Solids, { width, depth, height, figures, tall, round, horses = 0 }: Of<'exvoto'>, look: Look): void {
  const bare = look !== 'whole';
  const r = width / 2;
  const spots: [number, number][] = [];
  if (round) {
    const inner = r - 1.5;
    out.disc(0, 0, 0.12, inner, S.paving, 24);
    const wall = bare ? height + 0.35 : height + 0.9;
    out.round(0, 0, height, height, r, inner, GREY, 18, [180, 360]).round(0, 0, height, -1, inner, inner, GREY, 18, [180, 360]).round(0, 0, -5, wall, r, r, GREY, 18, [180, 360]);
    out.round(0, 0, wall, height, r - 0.45, r - 0.45, GREY, 18, [180, 360]).round(0, 0, wall, wall, r, r - 0.45, GREY, 18, [180, 360]);
    for (let i = 0; i < figures; i++) {
      const a = Math.PI + ((i + 0.5) / figures) * Math.PI;
      spots.push([(r - 1) * Math.cos(a), (r - 1) * Math.sin(a)]);
    }
  } else {
    out.box(0, 0, width + 0.5, depth + 0.5, -5, height * 0.4, GREY).box(0, 0, width, depth, 0, height, GREY, MARBLE);
    const rows = depth > 3.4 && figures > 8 ? 2 : 1;
    const each = Math.ceil(figures / rows);
    for (let i = 0; i < figures; i++) {
      const row = Math.floor(i / each);
      spots.push([((i % each) + 0.5) * (width / each) - width / 2, rows === 1 ? 0 : (0.5 - row) * depth * 0.5]);
    }
  }
  if (bare) return;
  const stuff = [BRONZE, { ...BRONZE, colour: [122, 104, 66] as const }, { ...BRONZE, colour: [164, 124, 66] as const }];
  spots.forEach(([x, y], i) => (i < horses ? horse(out, x, y, height, tall, stuff[i % 3]!) : person(out, x, y, height, tall * (0.94 + ((i * 7) % 5) * 0.03), stuff[i % 3]!)));
}

/**
 * The stadium on its terrace: a track `track` wide and long between `rows` of stone seats on the uphill side, which is on the right of one who looks out
 * of its entrance if `uphill` is 1, and fewer rows on the other, with the round end behind. `arch` is the gate of four pillars that Roman times
 * added. Early on the banks are of earth.
 */
export function stadion(out: Solids, { track: [wide, long], rows: [many, few], height, uphill = 1, arch }: Of<'stadion'>, look: Look): void {
  const early = look === 'early';
  const grown = look === 'grass';
  const stone: Surface = { ...S.travertine, colour: look === 'ruin' ? [186, 178, 160] : [214, 204, 182] };
  const seat = early ? patterned(EARTH, MATERIAL.seats, 1, 1) : grown ? S.grass : patterned(stone, MATERIAL.seats, 1, 1);
  const deep = 0.72;
  const each = height / many;
  const half = wide / 2;
  out.box(0, 0, wide, long, -4, 0.15, EARTH, grown ? S.grass : EARTH);
  out.round(0, -long / 2, -4, 0.15, half, half, EARTH, 18, [180, 360]).disc(0, -long / 2, 0.15, half, grown ? S.grass : EARTH, 24);
  const podium = early || grown ? 0.3 : 1.3;
  for (const side of [-1, 1]) {
    const count = side === uphill ? many : few;
    const [inner, outer] = [side * half, side * (half + count * deep)];
    const rise = podium + count * each;
    const [y0, y1] = [-long / 2, long / 2];
    const slope = [[inner, y0, podium], [inner, y1, podium], [outer, y1, rise], [outer, y0, rise]] as const;
    if (side > 0) out.quad(slope[1], slope[0], slope[3], slope[2], seat).quad(slope[0], slope[1], slope[2], slope[3], seat);
    else out.quad(slope[0], slope[1], slope[2], slope[3], seat).quad(slope[1], slope[0], slope[3], slope[2], seat);
    out.box(side * (half + 0.15), 0, 0.3, long, 0, podium, stone);
    // The wall that holds the lower side up, and the edge of the upper one.
    out.box(outer + side * 0.6, 0, 1.2, long, -6, rise + (side === uphill ? 0 : 0.2), early || grown ? EARTH : GREY, early || grown ? S.grass : GREY);
    for (const end of [y1]) out.triangle([inner, end, 0], [outer, end, 0], [outer, end, rise], stone).triangle([outer, end, 0], [inner, end, 0], [outer, end, rise], stone).triangle([inner, end, 0], [outer, end, rise], [inner, end, podium], stone).triangle([outer, end, rise], [inner, end, 0], [inner, end, podium], stone);
    // Stairs between the blocks of seats.
    if (!early && !grown) for (let i = 1; i < 12; i++) out.box(side * (half + (count * deep) / 2), y0 + (long * i) / 12, count * deep, 0.7, podium * 0.4, (podium + rise) / 2 + 0.05, stone, null);
  }
  // The round end has as many rows as the lower side.
  const [r, rise] = [half + few * deep, podium + few * each];
  out.round(0, -long / 2, rise, podium, r, half, seat, 20, [180, 360]).round(0, -long / 2, podium, 0, half, half, stone, 20, [180, 360]).round(0, -long / 2, -6, rise + 0.2, r + 1.2, r + 1.2, early || grown ? EARTH : GREY, 20, [180, 360]);
  out.round(0, -long / 2, rise + 0.2, rise + 0.2, r + 1.2, r, early || grown ? S.grass : GREY, 20, [180, 360]);
  if (!arch) return;
  const [y, tall, ruin] = [long / 2 + 5, 6.2, look !== 'whole'];
  for (const [i, x] of [-1.5, -0.5, 0.5, 1.5].entries()) {
    const px = x * (wide * 0.27);
    out.box(px, y, 1.15, 1.15, -4, ruin ? [3.2, 3.9, 4.1, 2.6][i]! : tall * 0.72, stone);
  }
  if (ruin) return;
  out.box(0, y, wide * 0.27 * 3 + 2.4, 1.3, tall * 0.94, tall * 1.12, stone);
  for (const x of [-1, 0, 1]) {
    // Three round arches from pillar to pillar.
    const span = wide * 0.27;
    const inside = (span - 1.15) / 2;
    for (let i = 0; i < 6; i++) {
      const [a, b] = [(i * Math.PI) / 6, ((i + 1) * Math.PI) / 6];
      const [p, q] = [Math.cos(a) * inside, Math.cos(b) * inside];
      out.box(x * span + (p + q) / 2, y, Math.abs(p - q) + 0.02, 1.1, tall * 0.72 + Math.min(Math.sin(a), Math.sin(b)) * tall * 0.2, tall * 0.94, stone);
    }
    for (const side of [-1, 1]) out.box(x * span + side * (inside + 0.3), y, 0.6, 1.1, tall * 0.72, tall * 0.94, stone);
  }
}

/**
 * The fountain of Castalia, looking out from the foot of the cliff. `court` is the older one: a paved yard with benches before a wall with
 * spouts. `rock` is the later one: a front cut into the cliff with niches for gifts above a basin and steps. `pool` is a round bath in the
 * ground, `width` across, with two steps down to the water.
 */
export function castalia(out: Solids, { width, depth, height, form }: Of<'castalia'>, look: Look): void {
  const down = look !== 'whole';
  if (form === 'pool') {
    out.round(0, 0, -1, height, width / 2 + 0.7, width / 2 + 0.7, GREY, 32);
    out.lid(circle(0, 0, width / 2 - 0.1, 32), height + 0.02, down ? RUBBLE : GREY).lid(circle(0, 0, width / 2 - 0.8, 32), height + 0.05, down ? S.grass : S.water);
    return;
  }
  if (form === 'court') {
    out.lid(rectangle(0, 0, width, depth), 0.12, S.paving);
    out.box(0, -depth / 2 - 0.6, width + 1.6, 1.2, -4, down ? 1.4 : height, GREY);
    for (const side of [-1, 1]) out.box(side * (width / 2 + 0.4), 0, 0.8, depth, -3, down ? 0.7 : height * 0.45, GREY).box(side * (width / 2 - 0.35), 0, 0.7, depth * 0.8, 0, 0.5, MARBLE);
    out.box(0, -depth / 2 + 0.7, width * 0.86, 1.4, 0, 0.6, GREY, down ? RUBBLE : S.water);
    if (!down) for (const x of [-0.3, -0.1, 0.1, 0.3]) out.box(x * width, -depth / 2 + 0.1, 0.35, 0.35, 1.1, 1.45, BRONZE);
    return;
  }
  // The cliff around the cutting.
  const random = dice(41);
  for (let i = 0; i < 9; i++) {
    const x = (i / 8 - 0.5) * (width + 9);
    out.box(x, -2.4 - random(), (width + 9) / 8 + 0.4, 4.5, -4, height * (1.05 + random() * 0.5), ROCK);
  }
  out.box(0, -0.35, width, 1.1, -3, height, patterned({ ...GREY, colour: [188, 176, 156] }, MATERIAL.plain, 0, 0), ROCK);
  for (const [x, w, h] of [[-0.3, 1.2, 1.7], [0, 1.5, 2.2], [0.3, 1, 1.5]] as const) out.box(x * width, 0.22, w, 0.08, height * 0.45, height * 0.45 + h, S.dark);
  out.box(0, 1.1, width * 0.78, 1.8, -1, 0.75, GREY, down ? RUBBLE : S.water);
  for (let i = 0; i < 4; i++) out.box(0, depth / 2 - 0.2 + (i - 1.5) * 0.5, width * 0.8, 0.5, -2, 0.62 - i * 0.14, GREY);
}

/** The mouth of a cave: a low dark arch `width` wide and `height` high in a face of rock that is `depth` deep. */
export function grotto(out: Solids, { width, depth, height }: Of<'grotto'>): void {
  const random = dice(Math.round(width * 100));
  // A hump of rock that leans back into the slope, flat where the mouth is, rougher the higher it goes.
  const ring = (share: number, back: number): Ring => Array.from({ length: 22 }, (_, i): [number, number] => {
    const a = (i / 22) * 2 * Math.PI;
    const r = share * (0.8 + random() * 0.4);
    return [Math.cos(a) * width * 1.35 * r, Math.min(Math.sin(a) * depth * 0.8 * r - back, -back * 0.3)];
  });
  loft(out, [[-8, ring(1.15, depth * 0.2)], [height * 0.35, ring(1, depth * 0.28)], [height * 0.62, ring(0.82, depth * 0.36)], [height * 0.85, ring(0.56, depth * 0.46)], [height, ring(0.26, depth * 0.55)]], ROCK, ROCK);
  // The mouth is a low arch, dark inside.
  const mouth: Ring = Array.from({ length: 9 }, (_, i) => (i / 8) * Math.PI).map((a) => [Math.cos(a) * width * 0.36, Math.sin(a) * height * 0.42]);
  for (const [i, [x, z]] of mouth.slice(1).entries()) {
    const [x1, z1] = mouth[i]!;
    out.box((x + x1) / 2, -depth * 0.12, Math.abs(x1 - x) + 0.05, depth * 0.3, -1, Math.max((z + z1) / 2, 0.8), S.dark);
  }
  for (let i = 0; i < 12; i++) out.box((random() - 0.5) * width * 2.2, 1 + random() * 5, 0.8 + random() * 2, 0.8 + random() * 1.6, -2, 0.3 + random() * 0.9, ROCK);
}
