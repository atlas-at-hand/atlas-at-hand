// Solids for the temples and tombs of Thebes in Egypt: a gate between two sloping towers (bekhen), halls and courts of papyrus
// columns (papyrus), chapels and gateways under a hollow moulding (naos), a temple on terraces below a cliff (djeser), seated or
// standing giants (colossi), avenues of sphinxes (sphinxes), doors of tombs in a hillside (hypogeum) and rows of vaulted
// storerooms (vaults). landmarks.ts calls them. Sizes are those of the recipe in content/thebes/landmarks.yaml.

import { type Colour, MATERIAL, type Surface } from './materials';
import type { EgyptianStone as Stone, Look, Shape, Side } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const blocks = (colour: Colour): Surface => ({ material: MATERIAL.blocks, colour });
/** Each stone whitewashed and painted while a building was in use, and as it looks bare today. */
const STONES: Record<Stone, { fresh: Surface; bare: Surface }> = {
  sandstone: { fresh: plain([226, 208, 170]), bare: blocks([204, 174, 128]) },
  limestone: { fresh: plain([238, 228, 204]), bare: blocks([222, 202, 164]) },
  mudbrick: { fresh: plain([206, 186, 150]), bare: plain([158, 130, 96]) },
  granite: { fresh: plain([176, 120, 104]), bare: plain([166, 122, 106]) },
  quartzite: { fresh: plain([176, 92, 66]), bare: plain([176, 100, 74]) },
};
const ROOF: Surface = { material: MATERIAL.terrace, colour: [204, 184, 146] };
const FLOOR: Surface = { material: MATERIAL.terrace, colour: [208, 188, 150] };
const DUST: Surface = { material: MATERIAL.sand, colour: [198, 172, 128] };
const SHADE = plain([58, 46, 38]);
/** The bands of blue, red and green on capitals and mouldings, and the poles of cedar with their cloth. */
const BLUE = plain([78, 116, 142]);
const RED = plain([168, 76, 56]);
const GREEN = plain([96, 132, 92]);
const POLE = plain([124, 82, 54]);
const ROCK: Surface = { material: MATERIAL.sand, colour: [208, 180, 134] };

const stoneOf = (stone: Stone = 'sandstone', look: Look): Surface => (look === 'whole' || look === 'early' ? STONES[stone].fresh : STONES[stone].bare);

/** Four sides that lean inwards from one rectangle to a smaller one above it, with a flat top. */
function batter(out: Solids, x: number, y: number, [w0, d0]: Flat, low: number, [w1, d1]: Flat, high: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(x, y, w0, d0), rectangle(x, y, w1, d1)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    const [to, up, beside] = [foot[j]!, head[j]!, head[i]!];
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    out.quad([...from, low], [...to, low], [...up, high], [...beside, high], side, [[0, 0], [long, 0], [long, high - low], [0, high - low]]);
  });
  if (top) out.lid(head, high, top);
}

/** The hollow moulding that crowns every Egyptian wall: a painted band and an edge that stands out. */
function cornice(out: Solids, x: number, y: number, w: number, d: number, z: number, tall: number, stone: Surface, painted: boolean): void {
  out.box(x, y, w + tall * 0.2, d + tall * 0.2, z - tall, z - tall * 0.7, painted ? RED : stone, null);
  batter(out, x, y, [w, d], z - tall * 0.7, [w + tall * 0.9, d + tall * 0.9], z, painted ? BLUE : stone, ROOF);
}

/**
 * A pylon: two towers whose sides lean inwards, `width` over both and `depth` thick, with a `gate` between them as wide and high as its two numbers
 * say. `masts` poles with cloth stand before each tower. `left` and `right` are the shares of their height that the towers reached or kept,
 * the left one being on the left of one who comes to the gate.
 */
export function bekhen(out: Solids, { width, depth, height, gate: [wide, tall], masts = 0, left, right, stone }: Of<'bekhen'>, look: Look, seed = 0): void {
  const face = stoneOf(stone, look);
  const whole = look === 'whole';
  const tower = (width - wide) / 2 - Math.min(3, wide * 0.4);
  const random = dice(seed + 5);
  // One who comes to the gate looks against the front, so the left tower stands at positive x.
  for (const [side, share] of [[1, left ?? (whole ? 1 : 0.6)], [-1, right ?? (whole ? 1 : 0.6)]] as const) {
    if (share <= 0) continue;
    const x = side * (width / 2 - tower / 2);
    const high = height * share;
    const lean = (z: number): Flat => [tower - (z / height) * height * 0.09, depth - (z / height) * height * 0.13];
    if (share > 0.97) {
      batter(out, x, 0, lean(0), -3, lean(high), high, face, null);
      cornice(out, x, 0, ...lean(high), high, Math.min(2.4, height * 0.09), face, whole);
    } else {
      // Broken or never finished: courses of uneven height along the tower.
      const parts = Math.max(3, Math.round(tower / 6));
      batter(out, x, 0, lean(0), -3, lean(high * 0.72), high * 0.72, face);
      const [w, d] = lean(high * 0.72);
      for (let i = 0; i < parts; i++) out.box(x - w / 2 + (w * (i + 0.5)) / parts, 0, w / parts, d, high * 0.7, high * (0.74 + random() * 0.26), face);
    }
    for (let i = 0; whole && i < masts; i++) {
      const at = x + (tower * 0.8 * (i + 0.5)) / masts - tower * 0.4;
      out.round(at, depth / 2 + 0.7, 0, height * 1.22, 0.42, 0.24, POLE, 5);
      out.box(at + 1.3, depth / 2 + 0.7, 2.2, 0.12, height * 1.02, height * 1.2, RED);
    }
  }
  if (tall <= 0) return;
  // The gate itself, lower than the towers.
  const jamb = Math.max(1.4, wide * 0.32);
  const deep = depth * 0.92;
  const top = tall + jamb * 0.9;
  const kept = whole || (left ?? 0.6) > 0.3 || (right ?? 0.6) > 0.3;
  for (const s of [-1, 1]) out.box(s * (wide / 2 + jamb / 2), 0, jamb, deep, -2, kept ? tall : tall * 0.45, face);
  if (kept) {
    out.box(0, 0, wide + jamb * 2, deep, tall, top, face, null);
    cornice(out, 0, 0, wide + jamb * 2, deep, top + 1.2, 1.4, face, whole);
  }
}

/** A papyrus column: a shaft on a round base, with an open flower (`open`) or a closed bud for a capital and a slab on it. */
function reed(out: Solids, x: number, y: number, low: number, high: number, face: Surface, painted: boolean, open = false, radius = 0): void {
  const tall = high - low;
  const r = radius || Math.max(0.35, tall / 10.5);
  const sides = r > 1.2 ? 10 : 7;
  const neck = high - tall * (open ? 0.17 : 0.24);
  out.round(x, y, low, low + r * 0.3, r * 1.35, r * 1.35, face, sides).disc(x, y, low + r * 0.3, r * 1.35, face, sides);
  out.round(x, y, low + r * 0.3, neck, r * 0.94, r * 0.86, face, sides);
  if (open) out.round(x, y, neck, high - r * 0.35, r * 0.88, r * 1.7, painted ? GREEN : face, sides).disc(x, y, high - r * 0.35, r * 1.7, face, sides);
  else {
    out.round(x, y, neck, neck + tall * 0.07, r * 0.88, r * 1.16, painted ? BLUE : face, sides);
    out.round(x, y, neck + tall * 0.07, high - r * 0.35, r * 1.16, r * 0.78, face, sides);
  }
  out.box(x, y, r * 1.5, r * 1.5, high - r * 0.45, high, face);
}

/** The same number between 0 and 1 for the same column, so that the ones that fall later stand until then. */
function hash(i: number, seed: number): number {
  const v = Math.sin((i + 1) * 12.9898 + (seed % 997) * 0.731) * 43758.5453;
  return v - Math.floor(v);
}

/**
 * A hall or a court of columns, `width` by `depth` over walls `height` high. A hall has `columns` across and along under a flat roof, and with `nave` so many
 * of its middle rows are higher, up to the second number, over windows of stone bars. With `court` the columns stand in that many rows around an open middle, on
 * the `sides` given or on all. `square` ones are pillars, `osirides` have the king's figure before them, and `tables` of offerings fill the
 * middle. `open` sides have no wall, and with `roof: false` a hall never had one. As a ruin the share `standing` of the columns is left and the share `walls` of the walls.
 */
export function papyrus(out: Solids, shape: Of<'papyrus'>, look: Look, seed = 0): void {
  const { width, depth, height, columns: [nx, ny], nave, court, sides = ['front', 'right', 'back', 'left'], square, osirides, tables, open = [], roof = true, standing = 0.3, walls = 0.2, thick = 1.8, stone } = shape;
  const whole = look === 'whole';
  const face = stoneOf(stone, look);
  const [w, d] = [width - 2 * thick, depth - 2 * thick];
  const [gapX, gapY] = [w / nx, d / ny];
  const beam = Math.max(0.8, height * 0.09);
  const high = height - beam - 0.6;
  out.lid(rectangle(0, 0, width, depth), 0.14, look === 'ruin' ? DUST : FLOOR);

  // Walls along the four sides.
  const lines: Record<Side, [Flat, Flat]> = {
    front: [[-width / 2, depth / 2], [width / 2, depth / 2]], back: [[width / 2, -depth / 2], [-width / 2, -depth / 2]],
    left: [[-width / 2, -depth / 2], [-width / 2, depth / 2]], right: [[width / 2, depth / 2], [width / 2, -depth / 2]],
  };
  for (const side of ['front', 'right', 'back', 'left'] as const) {
    if (open.includes(side)) continue;
    const across = side === 'front' || side === 'back';
    const sign = side === 'front' || side === 'right' ? 1 : -1;
    const long = across ? width : depth;
    if (whole || walls > 0.85) {
      const door = across ? Math.min(5, long * 0.14) : 0;
      const z = whole ? height : height * walls;
      const parts = door ? [[-(long + door) / 4, (long - door) / 2], [(long + door) / 4, (long - door) / 2]] : [[0, long]];
      for (const [at, run] of parts as [number, number][]) {
        if (across) out.box(at, sign * (depth / 2 - thick / 2), run, thick, -1.5, z, face, ROOF);
        else out.box(sign * (width / 2 - thick / 2), at, thick, run, -1.5, z, face, ROOF);
      }
      if (door) out.box(0, sign * (depth / 2 - thick / 2), door, thick, height * 0.7, z, face, ROOF);
    } else if (walls > 0) ragged(out, lines[side], 0, height * walls, face, thick, seed + sides.length + side.length, false);
  }

  const middle = (i: number) => (nave ? Math.abs(i - (nx - 1) / 2) < nave[0] / 2 : false);
  const inCourt = (i: number, j: number) => !court || (sides.includes('left') && i < court) || (sides.includes('right') && i >= nx - court) || (sides.includes('back') && j < court) || (sides.includes('front') && j >= ny - court);
  // A hall under its roof hides its columns, except where a side is open.
  const hidden = whole && !court && roof && open.length === 0;
  const kept: boolean[][] = [];
  for (let i = 0; i < nx; i++) {
    kept.push([]);
    for (let j = 0; j < ny; j++) {
      const stands = inCourt(i, j) && !hidden && (whole || hash(i * 31 + j, seed) < standing);
      kept[i]!.push(stands);
      const [x, y] = [-w / 2 + gapX * (i + 0.5), -d / 2 + gapY * (j + 0.5)];
      if (!stands) {
        if (!whole && inCourt(i, j) && hash(i * 17 + j, seed + 3) < 0.6) out.round(x, y, 0, 0.5 + hash(i + j * 7, seed) * 0.7, Math.min(gapX, gapY) * 0.24, Math.min(gapX, gapY) * 0.23, face, 7).disc(x, y, 0.5 + hash(i + j * 7, seed) * 0.7, Math.min(gapX, gapY) * 0.23, face, 7);
        continue;
      }
      const top = middle(i) ? nave![1] - beam - 0.6 : high;
      if (square) {
        const side = Math.min(gapX, gapY) * 0.36;
        out.box(x, y, side, side, 0, top, face);
        if (osirides) {
          // The king like Osiris, wrapped, before the pillar on the side of the court.
          const [ox, oy] = court ? (i < court ? [1, 0] : i >= nx - court ? [-1, 0] : j < court ? [0, 1] : [0, -1]) : [0, 1];
          out.box(x + ox * side * 0.75, y + oy * side * 0.75, side * 0.62, side * 0.62, 0, top * 0.72, face).box(x + ox * side * 0.75, y + oy * side * 0.75, side * 0.42, side * 0.42, top * 0.72, top * 0.92, whole ? RED : face);
        }
      } else reed(out, x, y, 0, top, face, whole, middle(i), Math.min(Math.min(gapX, gapY) * 0.3, middle(i) ? top / 11 : top / 8));
      // The beams of stone over the columns, also where the roof is gone.
      if (j > 0 && kept[i]![j - 1] && (whole || standing > 0.5)) out.box(x, y - gapY / 2, Math.min(gapX, gapY) * 0.34, gapY + 1, top, top + beam, face);
    }
  }
  if (whole && roof) {
    if (court) {
      const [bx, by] = [gapX * court + thick, gapY * court + thick];
      const strip = (x: number, y: number, a: number, b: number) => out.box(x, y, a, b, height - 0.7, height, face, ROOF).box(x, y, a, b, height - 0.72, height - 0.7, SHADE);
      if (sides.includes('left')) strip(-width / 2 + bx / 2, 0, bx, depth);
      if (sides.includes('right')) strip(width / 2 - bx / 2, 0, bx, depth);
      if (sides.includes('back')) strip(0, -depth / 2 + by / 2, width, by);
      if (sides.includes('front')) strip(0, depth / 2 - by / 2, width, by);
    } else {
      out.box(0, 0, width, depth, height - 0.7, height, face, ROOF);
      cornice(out, 0, 0, width, depth, height + 0.8, 1.4, face, true);
      if (nave) {
        const over = gapX * nave[0] + 1.4;
        for (const s of [-1, 1]) {
          out.box((s * over) / 2, 0, 1, depth, height, nave[1], face, ROOF);
          // Windows of stone bars between the two roofs.
          for (let j = 0; j < ny; j++) out.box((s * (over + 1.06)) / 2, -d / 2 + gapY * (j + 0.5), 0.08, gapY * 0.6, height + (nave[1] - height) * 0.3, nave[1] - 1.2, SHADE);
        }
        out.box(0, 0, over + 1, depth, nave[1] - 0.8, nave[1], face, ROOF);
      }
    }
  }
  if (tables) {
    const [cols, rows] = [Math.floor((w * 0.62) / 7), Math.floor((d * 0.72) / 7)];
    for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) {
      if (!whole && hash(i * 13 + j, seed) > standing) continue;
      out.box((i - (cols - 1) / 2) * 7, (j - (rows - 1) / 2) * 7, 2.4, 2.4, 0, whole ? 1.5 : 0.7, face);
    }
  }
}

/**
 * A chapel, a shrine or the closed rooms at the back of a temple: walls under a hollow moulding, a door in front and, with `columns`, a porch of so many
 * columns. `gate` is a doorway one walks through instead, as wide and high as its two numbers. `plinth` lifts it. A ruin keeps the share `walls` of its height.
 */
export function naos(out: Solids, { width, depth, height, columns = 0, gate, plinth = 0, walls = 0.35, stone }: Of<'naos'>, look: Look, seed = 0): void {
  const face = stoneOf(stone, look);
  const whole = look === 'whole';
  if (gate) {
    const jamb = (width - gate[0]) / 2;
    const z = whole ? height : Math.max(gate[1] * 0.3, height * walls);
    for (const s of [-1, 1]) out.box(s * (gate[0] / 2 + jamb / 2), 0, jamb, depth, -2, Math.min(z, gate[1]), face);
    if (z > gate[1] + 0.5) {
      out.box(0, 0, width, depth, gate[1], z - 0.4, face, null);
      cornice(out, 0, 0, width, depth, z + 0.4, Math.min(2, height * 0.09), face, whole);
    }
    return;
  }
  if (plinth) out.box(0, 0, width + 2, depth + 2, -1.5, plinth, face, FLOOR);
  const porch = columns ? Math.min(depth * 0.3, height * 0.8) : 0;
  const body = depth - porch;
  if (!whole) {
    if (walls > 0.85) out.box(0, -porch / 2, width, body, plinth - 1, plinth + height * walls, face, DUST).box(0, body / 2 - porch / 2 + 0.06, Math.min(3, width * 0.24), 0.14, plinth, plinth + height * 0.55, SHADE);
    else {
      out.lid(rectangle(0, 0, width, depth), plinth + 0.15, DUST);
      ragged(out, rectangle(0, -porch / 2, width, body), plinth, plinth + height * walls, face, -1.4, seed + 11);
      if (width > 14) ragged(out, [[-width / 2, -porch / 2], [width / 2, -porch / 2]], plinth, plinth + height * walls * 0.8, face, 1.2, seed + 12, false);
    }
  } else {
    batter(out, 0, -porch / 2, [width, body], plinth - 1, [width - height * 0.05, body - height * 0.05], plinth + height - 0.4, face, null);
    cornice(out, 0, -porch / 2, width - height * 0.05, body - height * 0.05, plinth + height, Math.min(1.4, height * 0.14), face, true);
    out.box(0, body / 2 - porch / 2 + 0.05, Math.min(3, width * 0.24), 0.16, plinth, plinth + height * 0.6, SHADE);
  }
  for (let i = 0; i < columns; i++) {
    if (!whole && walls < 0.6 && hash(i, seed) > walls * 1.6) continue;
    reed(out, -width / 2 + (width * (i + 0.5)) / columns, depth / 2 - porch * 0.32, plinth, plinth + height * 0.88, face, whole, true);
  }
  if (columns && (whole || walls > 0.85)) out.box(0, depth / 2 - porch / 2, width, porch + 0.4, plinth + height * 0.88, plinth + height, face, ROOF);
}

/**
 * A temple on terraces below a cliff. `terraces` come from the front to the back, each with how deep it runs and how high its porch of square pillars stands,
 * and `width` is that of the pillars. A ramp `ramp` wide climbs from each to the next. The highest one is `top` deep and holds a court with rooms at its back. `tomb` is instead a
 * square mass, side and height, among columns, as Mentuhotep had it. A ruin keeps the share `standing` of its pillars.
 */
export function djeser(out: Solids, { width, terraces, top, ramp, tomb, standing = 0.4, stone = 'limestone' }: Of<'djeser'>, look: Look, seed = 0): void {
  const face = stoneOf(stone, look);
  const whole = look === 'whole';
  const total = terraces.reduce((sum, [deep]) => sum + deep, top);
  let [front, floor] = [total / 2, 0];
  terraces.forEach(([deep, high], level) => {
    const back = front - deep;
    // The porch: two rows of pillars before the wall that holds the next terrace.
    const count = Math.round(width / 5.2);
    const porch = Math.min(7, high * 1.1);
    out.box(0, (back - total / 2) / 2, width, back + total / 2, floor - 3, floor + high, face, FLOOR);
    for (let i = 0; i < count; i++) {
      const x = -width / 2 + (width * (i + 0.5)) / count;
      if (Math.abs(x) < ramp * 0.62) continue;
      for (const row of [0.4, 0.95]) {
        const up = whole || hash(i * 5 + row * 10 + level * 91, seed) < standing;
        out.box(x, back + porch * row, 1.1, 1.1, floor, up ? floor + high - 0.8 : floor + 0.7, face);
      }
    }
    if (whole || standing > 0.9) for (const s of [-1, 1]) out.box((s * (width + ramp * 1.24)) / 4, back + porch / 2 + 0.2, (width - ramp * 1.24) / 2, porch + 0.6, floor + high - 0.8, floor + high + (whole ? 0.7 : 0.1), face, FLOOR);
    // The ramp starts in the middle of the court before it.
    const run = Math.min(deep * 0.55, high * 7);
    const [a, b] = [back + run, back - 0.1];
    out.quad([ramp / 2, a, floor], [-ramp / 2, a, floor], [-ramp / 2, b, floor + high], [ramp / 2, b, floor + high], FLOOR);
    for (const s of [-1, 1]) {
      const x = (s * ramp) / 2;
      const [p, q, r] = [[x, a, floor], [x, b, floor], [x, b, floor + high]] as const;
      if (s > 0) out.triangle(p, r, q, face).triangle(p, q, r, face);
      else out.triangle(p, q, r, face).triangle(p, r, q, face);
    }
    floor += high;
    front = back;
  });
  const wall = 6;
  if (tomb) {
    const [side, high] = tomb;
    const y = -total / 2 + top / 2;
    batter(out, 0, y, [side, side], floor - 1, [side * 0.9, side * 0.9], floor + (whole ? high : high * 0.35), face, FLOOR);
    for (let i = 0; i < 9; i++) for (const [x, dy] of [[-side * 0.5 - 3 + (i * (side + 6)) / 8, side / 2 + 3], [-side / 2 - 3, side / 2 + 3 - (i * (side + 6)) / 8], [side / 2 + 3, side / 2 + 3 - (i * (side + 6)) / 8]] as Flat[]) {
      const up = whole || hash(i * 7 + Math.round(x), seed) < standing;
      out.box(x, y + dy, 0.9, 0.9, floor, up ? floor + 4.4 : floor + 0.8, face);
    }
  } else {
    const deep = top * 0.85;
    const y = -total / 2 + deep / 2;
    if (whole || standing > 0.9) {
      for (const s of [-1, 1]) out.box(s * (width / 2 - 1), y, 2, deep, floor, floor + wall, face, ROOF);
      out.box(0, y - deep / 2 + 3, width, 6, floor, floor + wall + 1, face, ROOF).box(0, y - deep / 2 + 6.1, 3, 0.2, floor, floor + wall * 0.6, SHADE);
    } else ragged(out, rectangle(0, y, width, deep), floor, floor + wall * 0.5, face, -1.5, seed + 2);
  }
}

/** A king on his throne, looking out of the front, `tall` metres high from the foot of his base, with the lower part `left` as a ruin. */
function seated(out: Solids, x: number, tall: number, face: Surface, cloth: Surface, left = 1): void {
  const u = tall / 18;
  const upTo = (z: number) => z <= tall * left + 0.01;
  out.box(x, 0.6 * u, 6 * u, 10 * u, -1, 3.2 * u, face);
  out.box(x, -1.6 * u, 5.2 * u, 4.6 * u, 3.2 * u, 7.6 * u, face);
  for (const s of [-1, 1]) {
    out.box(x + s * 1.25 * u, 3.4 * u, 1.8 * u, 1.8 * u, 3.2 * u, 8 * u, face);
    out.box(x + s * 1.25 * u, 1.6 * u, 2 * u, 5.4 * u, 7.4 * u, 9.2 * u, face);
  }
  if (!upTo(13 * u)) return void out.box(x, -1.4 * u, 4.4 * u, 2.6 * u, 7.6 * u, Math.max(8.2 * u, tall * left), face);
  out.box(x, -1.4 * u, 4.2 * u, 2.8 * u, 7.6 * u, 13.6 * u, face);
  for (const s of [-1, 1]) out.box(x + s * 2.5 * u, -1.2 * u, 1.2 * u, 2 * u, 8.6 * u, 13.4 * u, face);
  if (!upTo(tall * 0.98)) return;
  batter(out, x, -1.3 * u, [4.2 * u, 2.6 * u], 13.4 * u, [2.6 * u, 2.4 * u], 17.6 * u, cloth);
  out.box(x, 0.1 * u, 1.9 * u, 1 * u, 13.9 * u, 16.9 * u, face);
}

/** Giants in a row, `spacing` metres from middle to middle, on their thrones or `standing`. As a ruin the share `left` of their height. */
export function colossi(out: Solids, { count, spacing, height, standing, left = 0.6, stone = 'quartzite' }: Of<'colossi'>, look: Look, seed = 0): void {
  const whole = look === 'whole';
  const face = stoneOf(stone, look);
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * spacing;
    const share = whole ? 1 : left >= 1 ? 1 : left * (0.8 + hash(i, seed) * 0.4);
    if (!standing) {
      seated(out, x, height, face, whole ? plain([196, 156, 84]) : face, share);
      continue;
    }
    const u = height / 10;
    out.box(x, 0, 2.6 * u, 3.4 * u, -1, 0.9 * u, face).box(x - 0.55 * u, 0, 0.8 * u, 1 * u, 0.9 * u, 5 * u * Math.min(1, share * 1.4), face).box(x + 0.55 * u, 0.8 * u, 0.8 * u, 1 * u, 0.9 * u, 5 * u * Math.min(1, share * 1.4), face);
    if (share < 0.7) continue;
    out.box(x, 0, 2.2 * u, 1.3 * u, 4.8 * u, 7.8 * u, face).box(x, 0, 1.7 * u, 1.2 * u, 7.8 * u, 9 * u, face).box(x, 0, 0.9 * u, 0.9 * u, 9 * u, 10 * u, face);
  }
}

/** Two rows of sphinxes that face each other across a paved way `gap` wide along `path`, `spacing` metres apart, with the heads of rams or of men. A ruin keeps the share `left`. */
export function sphinxes(out: Solids, { path, gap, spacing, ram, left = 0.6, paved = true }: Of<'sphinxes'>, look: Look, seed = 0): void {
  const whole = look === 'whole';
  const face = stoneOf('sandstone', look);
  let [n, rest] = [0, spacing / 2];
  for (let i = 0; i + 1 < path.length; i++) {
    const [a, b] = [path[i]!, path[i + 1]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 0.5) continue;
    const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    const across = (t: number, s: number): Flat => [a[0] + ux * t + uy * s, a[1] + uy * t - ux * s];
    if (paved) {
      const half = gap / 2 - 1.6;
      out.lid([across(0, half), across(length, half), across(length, -half), across(0, -half)], 0.22, FLOOR);
    }
    for (; rest < length; rest += spacing) for (const side of [-1, 1]) {
      n += 1;
      const stands = whole || hash(n, seed) < left;
      // Along its body `f` points to the middle of the way.
      const piece = (f0: number, f1: number, wide: number, low: number, high: number) => {
        const corner = (f: number, s: number): Flat => across(rest + s, side * (gap / 2 + 2 - f));
        const ring = [corner(f0, -wide / 2), corner(f1, -wide / 2), corner(f1, wide / 2), corner(f0, wide / 2)];
        out.prism(side > 0 ? ring.reverse() : ring, low, high, face);
      };
      piece(-2, 2.1, 1.35, -0.5, 1);
      if (!stands) continue;
      piece(-1.8, 0.7, 0.95, 1, 1.95);
      piece(0.7, 1.9, 0.9, 1, 1.3);
      piece(0.3, ram ? 1.5 : 1.05, ram ? 0.6 : 0.75, 1.75, 2.75);
    }
    rest -= length;
  }
}

/** The doors of `count` tombs in a hillside, `spacing` metres apart, each between two low walls that hold the slope, with a yard `court` metres deep. */
export function hypogeum(out: Solids, { width, height, count = 1, spacing = 12, court = 8, stone }: Of<'hypogeum'>, look: Look, seed = 0): void {
  const face = stone ? stoneOf(stone, look) : ROCK;
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * spacing;
    const sink = count > 1 ? hash(i, seed) * 1.2 : 0;
    out.box(x, -1.6, width * 2.6, 3.2, -4, height + 1.3 - sink, face, ROCK);
    out.box(x, 0.06, width, 0.2, 0, height - sink * 0.6, SHADE);
    for (const s of [-1, 1]) {
      const wall = s * (width * 1.15 + 0.4);
      const steps = 3;
      for (let k = 0; k < steps; k++) out.box(x + wall, (court * (k + 0.5)) / steps, 0.7, court / steps, -3, (height + 0.6) * (1 - (k + 0.4) / steps), face);
    }
  }
}

/** Storerooms side by side under long vaults of mud brick, in two blocks across the depth. As a ruin their walls and a few of the vaults. */
export function vaults(out: Solids, { width, depth, height, count }: Of<'vaults'>, look: Look, seed = 0): void {
  const face = stoneOf('mudbrick', look);
  const each = width / count;
  const [springs, r] = [height * 0.55, each / 2];
  for (let i = 0; i < count; i++) for (const s of [-1, 1]) {
    const x = -width / 2 + each * (i + 0.5);
    const [run, y] = [depth / 2 - 2, s * (depth / 4 + 1)];
    const left = look === 'whole' ? 1 : hash(i * 3 + s, seed);
    const wall = springs * (left > 0.6 ? 1 : 0.35 + left * 0.8);
    for (const side of [-1, 1]) out.box(x + side * (r - 0.4), y, 0.8, run, -1, wall, face);
    if (left < 0.72) continue;
    for (let k = 0; k < 6; k++) {
      const at = (m: number): Flat => [x + Math.cos((m / 6) * Math.PI) * r, springs + Math.sin((m / 6) * Math.PI) * (height - springs)];
      const [[x0, z0], [x1, z1]] = [at(k), at(k + 1)];
      out.quad([x0, y - run / 2, z0], [x0, y + run / 2, z0], [x1, y + run / 2, z1], [x1, y - run / 2, z1], face);
    }
    for (const end of [-1, 1]) {
      const ring = Array.from({ length: 7 }, (_, m): [number, number, number] => [x + Math.cos((m / 6) * Math.PI) * r, y + (end * run) / 2, springs + Math.sin((m / 6) * Math.PI) * (height - springs)]);
      for (let m = 1; m < 6; m++) {
        if (end > 0) out.triangle(ring[0]!, ring[m + 1]!, ring[m]!, face);
        else out.triangle(ring[0]!, ring[m]!, ring[m + 1]!, face);
      }
      out.box(x, y + end * (run / 2 - 0.3), each * 0.9, 0.6, -1, springs, face);
    }
  }
}
