// Solids for the buildings of Bangkok: the halls of Thai temples under stacked roofs of glazed tiles (ubosot), the bell-shaped
// stupas (chedi), the towers of Khmer form (prang), and the cruciform halls and gates under a tall spire (prasat). landmarks.ts
// calls them. Sizes are those of the recipe in content/bangkok/landmarks.yaml, and `height` is always the top above the ground.

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: Colour): Surface => ({ material, colour });
/** Glazed tiles: orange with a green border on most halls, all green, deep blue, or gilt. */
const ROOFS: Record<string, [Surface, Surface]> = {
  orange: [tone(MATERIAL.tiles, [196, 92, 46]), tone(MATERIAL.tiles, [58, 118, 74])],
  green: [tone(MATERIAL.tiles, [60, 120, 78]), tone(MATERIAL.tiles, [196, 92, 46])],
  blue: [tone(MATERIAL.tiles, [44, 72, 128]), tone(MATERIAL.tiles, [196, 150, 60])],
  gold: [tone(MATERIAL.tiles, [204, 158, 62]), tone(MATERIAL.tiles, [58, 118, 74])],
  grey: [tone(MATERIAL.tiles, [118, 112, 104]), tone(MATERIAL.tiles, [96, 92, 86])],
};
/** Whitewashed brick, the white marble of Wat Benchamabophit, ochre plaster, and red-painted wood. */
const WALLS: Record<string, Colour> = { white: [236, 232, 222], marble: [242, 240, 234], ochre: [222, 190, 128], red: [150, 56, 44], gold: [206, 166, 72] };
const GOLD = S.gold;
/** The gables are carved and gilt on a red or blue ground, and seen from afar they read as gold. */
const GABLE = tone(MATERIAL.plain, [196, 150, 70]);
const BASE = tone(MATERIAL.plain, [214, 208, 196]);
const DARK = tone(MATERIAL.plain, [70, 52, 40]);
/** The tiles of broken porcelain that cover the prangs of Wat Arun, pale from afar, and the old plaster of others. */
const SURFACE: Record<string, Surface> = {
  white: tone(MATERIAL.plain, [234, 230, 220]),
  gold: GOLD,
  // Pale and mottled, as the broken porcelain of many colours reads from a little way off.
  tiled: tone(MATERIAL.sand, [226, 221, 210]),
  brick: tone(MATERIAL.plain, [168, 120, 92]),
  grey: tone(MATERIAL.plain, [186, 182, 172]),
  green: tone(MATERIAL.tiles, [76, 128, 92]),
  blue: tone(MATERIAL.tiles, [70, 96, 150]),
};

const wallOf = (name: string | undefined) => tone(MATERIAL.plain, WALLS[name ?? 'white'] ?? WALLS.white!);

/** Small gilt horns (chofa) at the top of a gable, front and back, along y. */
function finials(out: Solids, x: number, y: number, half: number, z: number, size: number): void {
  for (const side of [-1, 1]) {
    out.box(x, y + side * half, size * 0.25, size * 0.25, z - size * 0.2, z + size, GOLD);
  }
}

/**
 * A Thai hall: a body of whitewashed brick on a plinth, under a steep roof whose ridge runs from front to back. The roof
 * steps down in `tiers` towards both ends, and lower skirts run along the sides over a gallery of pillars (`gallery`).
 */
export function ubosot(out: Solids, { width, depth, height, tiers = 2, base = 1.2, wall, roof = 'orange', gallery = false, porch = 0 }: Of<'ubosot'>, look: Look): void {
  const [cover, border] = ROOFS[roof] ?? ROOFS.orange!;
  const walls = wallOf(wall);
  out.box(0, 0, width + (gallery ? 2 : 1), depth + porch + 1, -1.5, base, BASE);
  if (look === 'ruin') {
    // What fire and brick robbers leave of a hall: its walls broken to between a fifth and two thirds of the eaves, and the
    // stumps of the pillars that carried the roof in two rows inside, on the platform.
    const [w, d] = [width * 0.86, depth * 0.92];
    const top = base + Math.max(3.5, (height - base) * 0.38);
    ragged(out, rectangle(0, -porch / 2, w, d), base, base + (top - base) * 0.65, S.brick, 1.2, Math.round(width * 7 + depth));
    const random = dice(Math.round(width * 13 + depth * 3));
    const rows = Math.max(3, Math.round(d / 4.5));
    for (const side of [-1, 1]) {
      for (let k = 0; k < rows; k++) {
        if (random() < 0.15) continue;
        const y = -porch / 2 - d / 2 + (d * (k + 0.5)) / rows;
        out.round((side * w) / 4, y, base, base + (top - base) * (0.25 + random() * 0.75), 0.55, 0.5, S.brick, 8);
      }
    }
    return;
  }
  // The body is narrower where a gallery runs around it, and its eaves lie at about two fifths of the height.
  const body = gallery ? width * 0.72 : width * 0.9;
  const length = depth - (gallery ? width * 0.1 : 0);
  const eaves = base + Math.max(3.5, (height - base) * 0.38);
  const rise = Math.min(height - eaves, body * 0.9);
  out.box(0, -porch / 2, body, length, base, eaves, patterned(walls, MATERIAL.windows, 4.5, 6), null);
  if (gallery) {
    // Square pillars carry the skirts on all four sides.
    const posts = patterned(walls, MATERIAL.colonnade, 3.2, eaves - base);
    out.box(0, -porch / 2, width, depth, base, base + (eaves - base) * 0.75, posts, null);
  }
  // The main roof over the middle, and lower tiers of the same pitch towards the front and the back.
  const steps = Math.max(1, Math.round(tiers));
  const drop = Math.min(2.2, rise * 0.16);
  const step = Math.min(length * 0.14, 6);
  const middle = length - 2 * step * (steps - 1);
  out.gable(0, -porch / 2, body, middle, eaves, rise, cover, GABLE, 0.8);
  finials(out, 0, -porch / 2, middle / 2 + 0.6, eaves + rise, Math.min(3, rise * 0.18));
  for (let k = 1; k < steps; k++) {
    for (const side of [-1, 1]) {
      const at = -porch / 2 + side * (middle / 2 + step * (k - 0.5));
      out.gable(0, at, body, step + 0.4, eaves - k * drop, rise, k % 2 ? border : cover, GABLE, 0.8);
    }
  }
  if (porch > 0) {
    // A porch at the front under a roof of its own, lower still.
    const y = length / 2 - porch / 2 + porch / 2;
    out.box(0, y, body * 0.8, porch, base, eaves - steps * drop, patterned(walls, MATERIAL.colonnade, 3, eaves - base), null);
    out.gable(0, y, body * 0.8, porch, eaves - steps * drop, rise * 0.8, border, GABLE, 0.6);
  }
  // Skirts along both sides, a little below the eaves and reaching out over the gallery.
  const reach = gallery ? (width - body) / 2 + 1 : 1.2;
  const low = eaves - reach * 0.55;
  for (const side of [-1, 1]) {
    const [inner, outer] = [side * body / 2, side * (body / 2 + reach)];
    const [front, back] = [-porch / 2 + length / 2 + 0.6, -porch / 2 - length / 2 - 0.6];
    const [a, b] = side === 1 ? [back, front] : [front, back];
    out.quad([outer, a, low], [outer, b, low], [inner, b, eaves + 0.3], [inner, a, eaves + 0.3], border);
  }
}

/** A round stupa: square terraces, rings, a bell, a box on top and a spire of rings. With `mound` it stands on an artificial hill. */
export function chedi(out: Solids, { diameter, height, surface = 'white', redented = false, mound }: Of<'chedi'>, look: Look): void {
  const skin = SURFACE[surface] ?? SURFACE.white!;
  let z = 0;
  if (mound) {
    const [wide, high] = mound;
    // The hill: earth and trees on the slopes, walled at its foot since the 1940s.
    out.round(0, 0, -1.5, high * 0.4, wide / 2, wide * 0.38, tone(MATERIAL.foliage, [76, 104, 62]), 28);
    out.round(0, 0, high * 0.4, high, wide * 0.38, diameter * 0.75, tone(MATERIAL.foliage, [84, 110, 66]), 28);
    out.disc(0, 0, high, diameter * 0.75, BASE, 28);
    z = high;
  }
  const r = diameter / 2;
  const total = height - z;
  if (look === 'ruin') {
    out.round(0, 0, z - 1, z + total * 0.35, r, r * 0.6, S.brick, 16);
    return;
  }
  const sides = redented ? 12 : 24;
  // Three square terraces, each smaller, then round mouldings.
  for (let i = 0; i < 3; i++) {
    const side = diameter * (1 - i * 0.1);
    out.box(0, 0, side, side, z + (i ? total * 0.05 * i : -1.5), z + total * 0.05 * (i + 1), redented ? skin : BASE);
  }
  const ring = z + total * 0.15;
  out.round(0, 0, ring, ring + total * 0.05, r * 0.72, r * 0.66, skin, sides);
  out.round(0, 0, ring + total * 0.05, ring + total * 0.09, r * 0.62, r * 0.58, skin, sides);
  // The bell.
  const bell = ring + total * 0.09;
  const bellHigh = total * 0.3;
  out.round(0, 0, bell, bell + bellHigh * 0.45, r * 0.58, r * 0.5, skin, sides);
  out.dome(0, 0, bell + bellHigh * 0.45, r * 0.5, bellHigh * 0.55, skin, { sides, rings: 4 });
  // The box on top (harmika), and the spire.
  const top = bell + bellHigh;
  out.box(0, 0, r * 0.32, r * 0.32, top - 0.5, top + total * 0.04, skin);
  const spire = top + total * 0.04;
  out.round(0, 0, spire, spire + total * 0.22, r * 0.14, r * 0.06, skin, 12);
  out.round(0, 0, spire + total * 0.22, height, r * 0.06, 0.05, surface === 'white' ? GOLD : skin, 8);
}

/**
 * A tower of Khmer form: a stepped base of terraces with steep stairs, and a tall tower of square tiers that narrow into a
 * round head like a corn cob, with a spike on top. `satellites` smaller prangs stand at the corners of the lowest terrace.
 */
export function prang(out: Solids, { side, height, surface = 'tiled', satellites = 0, terraces = 3 }: Of<'prang'>, look: Look): void {
  const skin = SURFACE[surface] ?? SURFACE.tiled!;
  tower(out, 0, 0, side, height, skin, look, terraces);
  if (satellites > 0) {
    const off = side * 0.62;
    const corners: Flat[] = [[off, off], [-off, off], [-off, -off], [off, -off]];
    for (const [x, y] of corners.slice(0, satellites)) tower(out, x, y, side * 0.32, height * 0.42, skin, look, 2);
  }
}

function tower(out: Solids, x: number, y: number, side: number, height: number, skin: Surface, look: Look, terraces: number): void {
  // The terraces take about two fifths of the height.
  const base = height * 0.4;
  for (let i = 0; i < terraces; i++) {
    const w = side * (1 - i * 0.18);
    out.box(x, y, w, w, i ? (base * i) / terraces : -1.5, (base * (i + 1)) / terraces, skin);
    // The stairs up the middle of each side.
    for (const turn of [0, 1, 2, 3]) {
      const [ax, ay] = ([[0, 1], [1, 0], [0, -1], [-1, 0]] as const)[turn]!;
      const reach = w / 2;
      const stair = Math.max(1.2, w * 0.06);
      out.box(x + ax * (reach - 0.2), y + ay * (reach - 0.2), ax ? 0.6 : stair, ay ? 0.6 : stair, (base * i) / terraces, (base * (i + 1)) / terraces + 0.4, DARK, null);
    }
  }
  if (look === 'ruin') return;
  // The tower: stacked tiers that narrow, rounding at the top.
  const body = height * 0.5;
  const tiers = 7;
  let w = side * (1 - terraces * 0.18) * 0.9;
  for (let i = 0; i < tiers; i++) {
    const [low, high] = [base + (body * i) / tiers, base + (body * (i + 1)) / tiers];
    const next = w * (i < 3 ? 0.93 : 0.82);
    out.round(x, y, low, high, w * 0.62, next * 0.62, skin, 12);
    w = next;
  }
  const head = base + body;
  out.dome(x, y, head, w * 0.62, w * 0.9, skin, { sides: 12, rings: 3 });
  out.round(x, y, head + w * 0.8, height, Math.max(0.25, w * 0.08), 0.05, GOLD, 6);
}

/**
 * A hall under a tall spire: a cross of four gabled wings around a square middle, or one long body (`spires` along it), each
 * spire of shrinking tiers ending in a needle. `body` is the height of the walls. A European body has floors of windows and a
 * flat roof under the Thai roofs, as on the Chakri Maha Prasat.
 */
export function prasat(out: Solids, { width, depth, height, body, cross = true, spires = 1, wall, roof = 'orange', european = false }: Of<'prasat'>, look: Look): void {
  const [cover, border] = ROOFS[roof] ?? ROOFS.orange!;
  const walls = wallOf(wall);
  out.box(0, 0, width + 1, depth + 1, -1.5, 1.2, BASE);
  if (look === 'ruin') return;
  const rise = Math.min(width, depth) * 0.35;
  if (european) {
    out.box(0, 0, width, depth, 1.2, body, patterned(walls, MATERIAL.facade, 3.2, 5), S.concrete);
  } else if (cross) {
    const arm = Math.min(width, depth) * 0.4;
    out.box(0, 0, arm, depth, 1.2, body, patterned(walls, MATERIAL.windows, 4, 5), null);
    out.box(0, 0, width, arm, 1.2, body, patterned(walls, MATERIAL.windows, 4, 5), null);
    out.gable(0, 0, arm, depth, body, rise, cover, GABLE, 0.8);
    out.gableAcross(0, 0, width, arm, body, rise, border, GABLE, 0.8);
  } else {
    out.box(0, 0, width, depth, 1.2, body, patterned(walls, MATERIAL.windows, 4, 5), null);
    out.gable(0, 0, width, depth, body, rise, cover, GABLE, 0.8);
  }
  // The spires: a square drum, tiers of roofs that shrink, then a gilt needle.
  const count = Math.max(1, spires);
  const gap = count > 1 ? (width * 0.7) / (count - 1) : 0;
  for (let i = 0; i < count; i++) {
    const x = count > 1 ? -width * 0.35 + i * gap : 0;
    const big = count > 1 && i === (count - 1) / 2 ? 1 : count > 1 ? 0.8 : 1;
    const foot = european ? body : body + rise * 0.65;
    const tip = foot + (height - foot) * big;
    const side = Math.min(width / count, depth) * (european ? 0.32 : 0.36) * big;
    const tiers = 5;
    const stack = (tip - foot) * 0.55;
    out.box(x, 0, side, side, foot - 1, foot + stack * 0.15, walls);
    let s = side;
    for (let k = 0; k < tiers; k++) {
      const [low, high] = [foot + stack * 0.15 + (stack * 0.85 * k) / tiers, foot + stack * 0.15 + (stack * 0.85 * (k + 1)) / tiers];
      out.hip(x, 0, s, s, low, high - low, k % 2 ? border : cover, 0.6);
      s *= 0.8;
    }
    out.round(x, 0, foot + stack, tip, s * 0.45, 0.05, GOLD, 8);
  }
}

/** The two red teak posts of the Giant Swing, with the beam across their tops, on a stone plinth. */
export function swing(out: Solids, { width, height }: Of<'swing'>): void {
  const red = tone(MATERIAL.plain, [168, 46, 36]);
  out.box(0, 0, width + 4, 4, -1, 1.2, BASE);
  for (const side of [-1, 1]) out.round((side * width) / 2, 0, 0, height * 0.96, 0.6, 0.45, red, 8);
  out.box(0, 0, width + 2.4, 1, height * 0.93, height, red);
  // The braces at the foot.
  for (const side of [-1, 1]) for (const along of [-1, 1]) out.box((side * width) / 2, along * 1.2, 0.4, 2.4, 0, height * 0.28, red, null);
}

/** Wings standing around a middle, as on Bangkok's monuments of the 1930s and 1940s: `wings` slabs `height` high around a turret. */
export function wings(out: Solids, { diameter, height, wings: count, turret }: Of<'wings'>): void {
  const stone = tone(MATERIAL.plain, [226, 220, 206]);
  out.round(0, 0, -1, 1.5, diameter / 2 + 2, diameter / 2 + 2, BASE, 24);
  for (let i = 0; i < count; i++) {
    const a = (i / count) * Math.PI * 2 + Math.PI / count;
    const [x, y] = [Math.cos(a) * diameter * 0.3, Math.sin(a) * diameter * 0.3];
    // A slab reaching out from the middle, 3 m thick and a fifth of the width long.
    const [ux, uy] = [Math.cos(a), Math.sin(a)];
    const [vx, vy] = [-uy * 1.5, ux * 1.5];
    const long = diameter * 0.1;
    const corners: Flat[] = [[x - ux * long - vx, y - uy * long - vy], [x + ux * long - vx, y + uy * long - vy], [x + ux * long + vx, y + uy * long + vy], [x - ux * long + vx, y - uy * long + vy]];
    out.prism(corners, 1.5, height, stone);
  }
  out.round(0, 0, 1.5, turret, diameter * 0.12, diameter * 0.1, stone, 12);
  out.dome(0, 0, turret, diameter * 0.1, diameter * 0.06, GOLD, { sides: 12, rings: 2 });
}

/**
 * A fort of the city walls (pom): a solid bastion of whitewashed brick, battered a little, with a walk on top behind a
 * parapet of merlons shaped like leaves (bai sema), and a small watch pavilion under a tiled roof where `tower` is given.
 */
export function pom(out: Solids, { side, height, sides = 4, tower = 0, bastions = false }: Of<'pom'>, look: Look): void {
  // Whitewash weathered by rain, darker at the foot, and a floor of worn brick, so that the fort does not glare from above.
  const wash = tone(MATERIAL.plain, [216, 210, 198]);
  const foot = tone(MATERIAL.plain, [196, 190, 178]);
  const floor = tone(MATERIAL.plain, [150, 138, 122]);
  const ring = (r: number): Flat[] =>
    Array.from({ length: sides }, (_, i) => {
      const a = ((i + 0.5) / sides) * Math.PI * 2 + (sides === 4 ? 0 : Math.PI / 8 - Math.PI / sides);
      return [Math.cos(a) * r, Math.sin(a) * r] as Flat;
    });
  // The corners lie on a circle, so a square's sides are `side` long and an octagon is `side` across.
  const radius = (sides === 4 ? side / Math.SQRT2 : side / 2 / Math.cos(Math.PI / 8)) * (bastions ? 0.8 : 1);
  const core = ring(radius);
  // Arrowhead bastions at the corners, as Europeans built them: each a kite from the two sides to a point outside.
  const kites = bastions
    ? core.map((c, i) => {
        const [p, n] = [core[(i + sides - 1) % sides]!, core[(i + 1) % sides]!];
        return [
          [c[0] + (p[0] - c[0]) * 0.22, c[1] + (p[1] - c[1]) * 0.22], [c[0] * 1.35, c[1] * 1.35],
          [c[0] + (n[0] - c[0]) * 0.22, c[1] + (n[1] - c[1]) * 0.22], [c[0] * 0.8, c[1] * 0.8],
        ] as Flat[];
      })
    : [];
  for (const part of [core, ...kites]) {
    out.prism(part, -1.5, height * 0.45, foot, null);
    out.prism(part, height * 0.45, height, wash, floor);
  }
  if (look === 'ruin') return;
  // The parapet along the outer edge: a low wall with merlons on it, shaped like leaves.
  const parapet = (a: Flat, b: Flat) => {
    const long = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (long < 1) return;
    const [ux, uy] = [(b[0] - a[0]) / long, (b[1] - a[1]) / long];
    // Inward is the side of the middle.
    const s = ux * -a[1] - uy * -a[0] > 0 ? 1 : -1;
    const [ix, iy] = [-uy * s * 0.8, ux * s * 0.8];
    const at = (t: number, inner: number): Flat => [a[0] + ux * t + ix * inner, a[1] + uy * t + iy * inner];
    out.prism([at(0, 0), at(long, 0), at(long, 1), at(0, 1)], height, height + 0.8, wash);
    const count = Math.max(2, Math.floor(long / 2.2));
    for (let k = 0; k < count; k++) {
      const t = ((k + 0.5) / count) * long;
      out.prism([at(t - 0.5, 0), at(t + 0.5, 0), at(t + 0.5, 1), at(t - 0.5, 1)], height + 0.8, height + 1.6, wash);
    }
  };
  if (bastions) {
    core.forEach((_, i) => {
      const [k, next] = [kites[i]!, kites[(i + 1) % sides]!];
      parapet(k[0]!, k[1]!);
      parapet(k[1]!, k[2]!);
      parapet(k[2]!, next[0]!);
    });
  } else {
    core.forEach((c, i) => parapet(c, core[(i + 1) % sides]!));
  }
  if (tower > 0) {
    // A watch pavilion: an open hall on posts under a tiled roof, on a plinth.
    const wide = Math.min(side * 0.28, 8);
    out.box(0, 0, wide + 1, wide + 1, height, height + 1, wash);
    for (const [x, y] of rectangle(0, 0, wide - 0.6, wide - 0.6)) out.box(x, y, 0.5, 0.5, height + 1, tower - wide * 0.45, wash);
    out.hip(0, 0, wide + 1.2, wide + 1.2, tower - wide * 0.45, wide * 0.45, ROOFS.orange![0]);
  }
}
