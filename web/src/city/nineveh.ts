// Solids for the buildings of Nineveh and Mosul that other cities' do not cover: Assyrian palaces and gates on a foot of dressed
// stone with winged bulls at the door (assyrian), the leaning minaret of the Great Mosque (hadba), and Mosul's tombs under a tall
// roof of eight or more sides on a cube of brick (mawsili). landmarks.ts calls them. The rooms, courts and battlements of the first
// are Babylon's (babylon.ts). Sizes are those of the recipe in content/nineveh/landmarks.yaml.

import { babylonian } from './babylon';
import { type Colour, MATERIAL, patterned, type Surface } from './materials';
import type { Look, Shape } from './model';
import { circle, dice, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
/** The grey-white gypsum of Mosul, its yellowish brick, and rubble. */
const MARBLE = plain([212, 208, 194]);
const PALE = plain([226, 222, 210]);
const BRICK = plain([198, 164, 114]);
const DARK = plain([164, 128, 86]);
const EARTH = plain([182, 158, 120]);
const SHADE = plain([64, 52, 42]);
const ROOF: Surface = { material: MATERIAL.terrace, colour: [196, 176, 142] };
const TILES = plain([84, 132, 142]);
const HEWN = patterned(MARBLE, MATERIAL.blocks, 1.4, 0.8);
/** How far the buttresses of babylon.ts stand out of a wall, in metres. */
const BUTTRESS = 0.8;

/**
 * A palace, temple or gate of the Assyrians: Babylon's rooms around `courts`, or a `gate` of two towers, with a `foot` of dressed
 * stone that many metres high, and winged bulls `bulls` metres high on both sides of the door. What fell looks as in Babylon.
 */
export function assyrian(out: Solids, { foot = 0, bulls = 0, ...rest }: Of<'assyrian'>, look: Look, seed = 0): void {
  // What stands of a fallen gate of Babylon is half as high as it was, but these left only stumps.
  const stump = rest.gate && (look === 'floor' ? 5 : look === 'ruin' ? 9 : 0);
  babylonian(out, { ...rest, kind: 'babylonian', height: stump ? Math.min(stump, rest.height) : rest.height }, look, seed);
  if (look !== 'whole' && look !== 'early') return;
  const { width, depth, height, gate, courts } = rest;
  const front = depth / 2;
  // The gate of babylon.ts is two parts one behind the other, and its way is what the towers leave.
  const way = gate ? width * 0.32 : Math.min(22, width * 0.3) * 0.24;
  const middle = gate ? 0 : (rest.door ?? 0);
  if (foot) {
    if (gate) {
      const tower = width * 0.34;
      for (const [y, deep] of [[depth * 0.36, depth * 0.24], [-depth * 0.2, depth * 0.4]] as const) {
        for (const side of [-1, 1]) out.box((side * (width - tower)) / 2, y, tower + 0.5, deep + 0.5, -1.5, foot, HEWN, MARBLE);
      }
    } else {
      // It covers the feet of the buttresses.
      const thick = BUTTRESS + 0.2;
      const [w, d] = [width / 2, depth / 2];
      for (const [x, y, wide, deep] of [[-w, 0, thick * 2, depth + thick * 2], [w, 0, thick * 2, depth + thick * 2], [0, -d, width, thick * 2]] as const) out.box(x, y, wide, deep, -1.5, foot, HEWN, MARBLE);
      // The front leaves the door open.
      const gap = courts?.length ? way / 2 + 0.6 : 0;
      const [left, right] = [middle - gap + w, w - middle - gap];
      if (left > 1) out.box(-w + left / 2, d, left, thick * 2, -1.5, foot, HEWN, MARBLE);
      if (right > 1) out.box(w - right / 2, d, right, thick * 2, -1.5, foot, HEWN, MARBLE);
    }
  }
  if (!bulls || !(gate || courts?.length)) return;
  const high = Math.min(bulls, height * 0.7);
  // They stand in the door with their breasts to whoever comes.
  const at = gate ? depth * 0.48 : front + 3.2;
  for (const side of [-1, 1]) bull(out, middle + side * (way / 2 + (gate ? 0 : high * 0.18)), at, high);
}

/** A winged bull of stone, `high` to its crown, that looks out of the front: legs and body of one block, wings, and a bearded head. */
function bull(out: Solids, x: number, y: number, high: number): void {
  const [wide, long] = [high * 0.28, high * 0.95];
  const back = y - long / 2;
  for (const leg of [-0.42, -0.14, 0.14, 0.42]) out.box(x, back + leg * long, wide, long * 0.13, -0.5, high * 0.4, PALE);
  out.box(x, back, wide * 0.7, long * 0.95, 0, high * 0.4, MARBLE);
  out.box(x, back, wide, long, high * 0.4, high * 0.68, PALE);
  // The wing runs back from the shoulder.
  out.box(x, back - long * 0.12, wide * 1.12, long * 0.66, high * 0.62, high * 0.86, MARBLE);
  out.box(x, y - long * 0.1, wide * 0.86, long * 0.2, high * 0.6, high * 0.9, PALE);
  out.box(x, y - long * 0.1, wide * 0.7, long * 0.16, high * 0.9, high, MARBLE);
}

/**
 * The minaret of the Great Mosque of Mosul, called al-Hadba, the hunchback: a tall square foot `width` wide and `base` high, and a
 * round shaft `diameter` across with seven bands of patterned brick, a balcony and a small dome up to `height`. It leans `lean`
 * metres at the top, to the left of its front. As a ruin only the foot stands, broken.
 */
export function hadba(out: Solids, { width, depth, base, diameter, height, lean = 0 }: Of<'hadba'>, look: Look, seed = 0): void {
  const random = dice(seed + 3);
  if (look === 'ruin') {
    out.box(0, 0, width, depth, -1.5, base * 0.55, patterned(BRICK, MATERIAL.carved, 0.9, 1.1), DARK);
    for (let i = 0; i < 9; i++) {
      const [x, y] = [(random() - 0.5) * width, (random() - 0.5) * depth];
      out.box(x, y, width * 0.24, depth * 0.24, base * 0.5, base * (0.6 + random() * 0.3), DARK);
    }
    for (let i = 0; i < 12; i++) {
      const [angle, away] = [random() * 2 * Math.PI, width * (0.6 + random() * 0.5)];
      out.box(Math.cos(angle) * away, Math.sin(angle) * away, 2.4, 2, -0.5, 0.5 + random() * 1.2, EARTH);
    }
    return;
  }
  // The foot: courses of plain brick, with a panel of lozenges on each side.
  out.box(0, 0, width, depth, -1.5, base * 0.42, BRICK, ROOF);
  out.box(0, 0, width * 0.97, depth * 0.97, base * 0.42, base * 0.94, patterned(BRICK, MATERIAL.carved, 1.2, 1.4), ROOF);
  out.box(0, 0, width, depth, base * 0.94, base, BRICK, ROOF);
  const r = diameter / 2;
  const balcony = height * 0.9;
  // It bends most in its upper half, as a hunched back does.
  const off = (z: number) => -lean * Math.max(0, (z - base) / (height - base)) ** 1.4;
  const wide = (z: number) => r * (1 - 0.16 * ((z - base) / (balcony - base)));
  const bands = 7;
  for (let i = 0; i < bands; i++) {
    const [z0, z1] = [base + ((balcony - base) * i) / bands, base + ((balcony - base) * (i + 1)) / bands];
    const at = off((z0 + z1) / 2);
    out.round(at, 0, z0, z1 - 0.7, wide(z0), wide(z1), patterned(i % 2 ? DARK : BRICK, MATERIAL.carved, 0.7 + (i % 3) * 0.35, 0.8 + (i % 2) * 0.5), 22);
    out.round(at, 0, z1 - 0.7, z1, wide(z1) * 1.05, wide(z1) * 1.05, BRICK, 22).disc(at, 0, z1, wide(z1) * 1.05, ROOF, 22);
  }
  const at = off(balcony);
  const top = wide(balcony);
  out.round(at, 0, balcony - 1.4, balcony, top, top * 1.45, BRICK, 20).disc(at, 0, balcony, top * 1.45, ROOF, 20);
  out.round(at, 0, balcony, balcony + 1, top * 1.45, top * 1.45, BRICK, 20);
  const head = off(height);
  out.round(head, 0, balcony, height - top * 0.62, top * 0.62, top * 0.62, PALE, 16);
  out.dome(head, 0, height - top * 0.62, top * 0.62, top * 0.62, PALE, { sides: 16, rings: 4 });
}

/**
 * A tomb of Mosul: a cube of brick with panels of ornament and `tiles` between them, `wall` high, and a tall roof of `sides` sides up
 * to `height`, plain or with ribs. Its door on the front has a frame of carved gypsum. As a ruin it is a heap with the feet of its walls.
 */
export function mawsili(out: Solids, { width, depth, wall, height, sides = 8, tiles }: Of<'mawsili'>, look: Look, seed = 0): void {
  if (look === 'ruin') {
    const random = dice(seed + 9);
    for (const [x, y, w, d] of [[0, -depth / 2, width, 1.4], [0, depth / 2, width, 1.4], [-width / 2, 0, 1.4, depth], [width / 2, 0, 1.4, depth]] as const) out.box(x, y, w, d, -1.5, wall * (0.1 + random() * 0.22), DARK);
    out.prism(circle(0, 0, Math.min(width, depth) * 0.46, 9), -1, 1.1, EARTH).prism(circle(0.6, -0.4, Math.min(width, depth) * 0.28, 7), 1, 2.1, EARTH);
    return;
  }
  out.box(0, 0, width, depth, -1.5, wall * 0.3, HEWN, ROOF);
  out.box(0, 0, width * 0.985, depth * 0.985, wall * 0.3, wall * 0.92, patterned(BRICK, MATERIAL.carved, 1, 1.2), ROOF);
  out.box(0, 0, width, depth, wall * 0.92, wall, BRICK, ROOF);
  if (tiles) for (const [x, y, w, d] of [[0, 0, width + 0.12, depth * 0.985], [0, 0, width * 0.985, depth + 0.12]] as const) out.box(x, y, w, d, wall * 0.84, wall * 0.89, TILES);
  // The drum and the tall roof.
  const r = Math.min(width, depth) * 0.47;
  const drum = wall + (height - wall) * 0.16;
  out.prism(circle(0, 0, r, sides), wall, drum, BRICK, ROOF);
  const ring = circle(0, 0, r * 1.04, sides);
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % ring.length]!;
    out.triangle([a[0], a[1], drum], [b[0], b[1], drum], [0, 0, height], i % 2 ? BRICK : DARK);
  });
  const door = depth / 2 + 0.15;
  out.wall([1.9, door], [-1.9, door], 0, Math.min(4.6, wall * 0.6), PALE).wall([1, door + 0.1], [-1, door + 0.1], 0, Math.min(3.2, wall * 0.42), SHADE);
}
