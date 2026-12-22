// Solids for the buildings of Antioch (antiochene): Constantine's church of eight sides, the church in the shape of a cross over the
// river, the wall with an arch that held back the mountain stream (the Iron Gate), the face of the Charonion in its rock, the front of
// the cave church of St Peter, a fountain wall of columns and niches, and houses that an earthquake brought down. landmarks.ts calls
// them. Sizes are those of the recipe in content/antioch/landmarks.yaml, and heights count from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'antiochene' }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** The pale limestone of Mount Silpius, new and worn, its rock, walls of stone between bands of brick, and broken concrete. */
const STONE = tone(MATERIAL.blocks, [222, 208, 178]);
const WORN = tone(MATERIAL.blocks, [184, 170, 142]);
const SMOOTH = tone(MATERIAL.plain, [226, 214, 188]);
const ROCK = tone(MATERIAL.plain, [170, 156, 130]);
const BANDED = tone(MATERIAL.bands, [198, 170, 138], 5, 5);
const WINDOWS = tone(MATERIAL.windows, [222, 208, 178], 5, 9);
const SHADE = tone(MATERIAL.plain, [66, 56, 46]);
const GOLD = tone(MATERIAL.plain, [226, 178, 74]);
const TILES = tone(MATERIAL.tiles, [176, 98, 68]);
const WATER = tone(MATERIAL.water, [84, 122, 120]);
const FLOOR = tone(MATERIAL.terrace, [206, 190, 160]);
const CONCRETE = tone(MATERIAL.plain, [172, 168, 162]);
const BROKEN = tone(MATERIAL.plain, [146, 140, 132]);
const PLASTER = [tone(MATERIAL.plain, [206, 186, 150]), tone(MATERIAL.plain, [196, 150, 122]), tone(MATERIAL.plain, [214, 208, 196])];

/** A building of Antioch `width` across its front and `depth` deep. */
export function antiochene(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'octagon': return octagon(out, shape, look, seed);
    case 'cross': return cross(out, shape, look);
    case 'dam': return dam(out, shape, look, seed);
    case 'bust': return bust(out, shape);
    case 'cave': return cave(out, shape, look);
    case 'nymphaeum': return nymphaeum(out, shape, look, seed);
    case 'fallen': return fallen(out, shape, seed);
  }
}

/** An octagon with a flat side at its front, `r` from its middle to its sides. */
const eight = (r: number, y = 0): Flat[] => Array.from({ length: 8 }, (_, i) => {
  const angle = ((i + 0.5) * Math.PI) / 4;
  return [(r * Math.cos(angle)) / Math.cos(Math.PI / 8), y + (r * Math.sin(angle)) / Math.cos(Math.PI / 8)];
});

/** A roof that leans from the ring `outer` up to the ring `inner`, both with as many corners. */
function skirt(out: Solids, outer: readonly Flat[], low: number, inner: readonly Flat[], high: number, roof: Surface): void {
  outer.forEach((a, i) => {
    const j = (i + 1) % outer.length;
    out.quad([...a, low], [...outer[j]!, low], [...inner[j]!, high], [...inner[i]!, high], roof);
  });
}

/** Fallen blocks over a patch of ground, high in the middle. */
function rubble(out: Solids, width: number, depth: number, high: number, seed: number, stones: readonly Surface[]): void {
  const random = dice(seed + 29);
  const count = Math.min(110, Math.round((width * depth) / 8) + 8);
  for (let i = 0; i < count; i++) {
    const [x, y] = [(random() + random() - 1) * width * 0.5, (random() + random() - 1) * depth * 0.5];
    const near = 1 - Math.max(Math.abs(x) / width, Math.abs(y) / depth) * 1.7;
    const size = 0.9 + random() * 2.2;
    out.box(x, y, size, size * (0.5 + random()), -1, 0.3 + high * near * (0.4 + random() * 0.6), stones[Math.floor(random() * stones.length)]!);
  }
}

/** The Great Church: eight sides, a ring of two storeys around a high middle, a porch, and the gilded dome that gave it its name. */
function octagon(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const r = width / 2;
  const back = -(depth - width) / 2;
  if (look !== 'whole') {
    out.lid(eight(r, back), 0.3, FLOOR);
    ragged(out, eight(r, back), 0, height * 0.2, WORN, 2.2, seed + 3);
    return rubble(out, width, width, 4, seed, [WORN, SMOOTH]);
  }
  const [outer, inner] = [eight(r, back), eight(r * 0.56, back)];
  out.prism(eight(r + 2.4, back), -3, 0.5, SMOOTH);
  out.prism(outer, 0.4, height * 0.42, WINDOWS, null);
  skirt(out, outer, height * 0.42, inner, height * 0.53, TILES);
  out.prism(inner, height * 0.45, height * 0.7, WINDOWS, SMOOTH);
  // The dome stands on the eight walls of the middle.
  out.dome(0, back, height * 0.7, r * 0.53, height * 0.27, GOLD, { sides: 32, rings: 8 });
  out.round(0, back, height * 0.965, height, 0.5, 0.2, GOLD, 6);
  // A choir at the back, and the hall before the doors.
  const front = back + r;
  const deep = depth / 2 - front;
  out.box(0, front + deep / 2 - 0.5, width * 0.62, deep + 1, -2, height * 0.24, STONE, TILES);
  for (let i = -3; i <= 3; i++) out.column(i * width * 0.09, depth / 2 + 1.4, 0, height * 0.2, SMOOTH);
  out.box(0, depth / 2 + 0.8, width * 0.62, 3.4, height * 0.2, height * 0.24, SMOOTH, TILES);
}

/** Four halls that meet at a square over a grave, seen in the ground outside Antioch. In a ruin only its floors are left. */
function cross(out: Solids, { width, depth, height, nave = 11 }: Recipe, look: Look): void {
  const [side, high] = [nave * 1.45, height * 0.55];
  const arms: [number, number, boolean][] = [[(width + side) / 4, (width - side) / 2, true], [-(width + side) / 4, (width - side) / 2, true], [(depth + side) / 4, (depth - side) / 2, false], [-(depth + side) / 4, (depth - side) / 2, false]];
  if (look !== 'whole') {
    out.box(0, 0, side, side, -1, 0.5, WORN, FLOOR);
    for (const [at, long, across] of arms) out.box(across ? at : 0, across ? 0 : at, across ? long : nave, across ? nave : long, -1, 0.5, WORN, FLOOR);
    return;
  }
  for (const [at, long, across] of arms) {
    const [x, y, w, d] = across ? [at, 0, long, nave] as const : [0, at, nave, long] as const;
    out.box(x, y, w, d, -2, high, WINDOWS);
    if (across) out.gableAcross(x, y, w, d, high, nave * 0.28, TILES, STONE);
    else out.gable(x, y, w, d, high, nave * 0.28, TILES, STONE);
  }
  out.box(0, 0, side, side, -2, height * 0.78, WINDOWS);
  out.hip(0, 0, side, side, height * 0.78, height * 0.22, TILES);
  out.box(0, depth / 2 + 0.05, 2.6, 0.2, 0, 4, SHADE);
}

/** The wall across the gorge: a dam below, an arch for the stream, and the city wall over it. In a ruin its middle is gone. */
function dam(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const gate = Math.min(2.5, width * 0.1);
  const foot = height * 0.42;
  const broken = look !== 'whole';
  // From the bed of the stream up into the rock on both sides.
  if (!broken) {
    for (const flank of [-1, 1]) out.box(flank * (width / 4 + gate / 4), 0, width / 2 - gate / 2, depth, -8, height, BANDED);
    out.box(0, 0, gate, depth, foot, height, BANDED).box(0, 0, gate, depth * 0.4, -8, foot - 5, STONE).box(0, 0, gate, depth * 0.3, foot - 5, foot, SHADE);
    for (let x = -width / 2 + 1.5; x < width / 2; x += 3) out.box(x, depth / 2 - 0.4, 1.6, 0.8, height, height + 1.6, STONE);
    return;
  }
  const random = dice(seed + 7);
  for (const flank of [-1, 1]) {
    for (let i = 0; i < 4; i++) {
      const wide = (width / 2 - gate) / 4;
      const share = 0.34 + 0.16 * i + random() * 0.14;
      out.box(flank * (gate + wide * (i + 0.5)), 0, wide + 0.05, depth * (0.8 + random() * 0.2), -8, height * Math.min(1, share), BANDED);
    }
  }
  out.box(0, 0, gate * 2, depth * 0.8, -8, foot * 0.35, WORN);
}

/** A head and shoulders under a veil, cut into the face of the rock, with a small figure on its shoulder. */
function bust(out: Solids, { width, depth, height }: Recipe): void {
  // The niche in the rock behind it.
  out.prism([[-width / 2, -depth / 2], [width / 2, -depth / 2], [width * 0.4, depth * 0.05], [-width * 0.4, depth * 0.05]], -3, height * 1.15, ROCK);
  out.round(0, depth * 0.05, -2, height * 0.34, width * 0.34, width * 0.27, ROCK, 14);
  out.dome(0, depth * 0.05, height * 0.34, width * 0.27, height * 0.12, ROCK, { sides: 14, rings: 4 });
  out.round(0, depth * 0.12, height * 0.34, height * 0.5, width * 0.12, width * 0.12, WORN, 12);
  out.round(0, depth * 0.12, height * 0.48, height * 0.78, width * 0.15, width * 0.19, WORN, 14);
  out.dome(0, depth * 0.12, height * 0.78, width * 0.21, height * 0.2, ROCK, { sides: 14, rings: 5 });
  out.box(width * 0.3, depth * 0.16, width * 0.12, width * 0.1, height * 0.3, height * 0.62, WORN);
}

/** The cave of St Peter in its cliff: a dark mouth, and before it the front of pale stone with three doors and round windows. */
function cave(out: Solids, { width, depth, height }: Recipe, look: Look): void {
  const face = depth / 2;
  const cliff: Flat[] = [[-width * 0.95, -depth / 2], [width * 0.95, -depth / 2], [width * 0.8, face - 2.4], [-width * 0.85, face - 1.6]];
  out.prism(cliff, -4, height * 1.35, ROCK);
  out.box(0, face - 1.4, width * 0.8, 1.2, 0, height * 0.72, SHADE);
  if (look === 'early') return;
  const front: Flat = [width / 2, face];
  out.box(0, face - 0.6, width, 1.2, -3, height * 0.78, SMOOTH);
  out.triangle([-front[0], face, height * 0.78], [front[0], face, height * 0.78], [0, face, height], SMOOTH);
  out.triangle([front[0], face - 1.2, height * 0.78], [-front[0], face - 1.2, height * 0.78], [0, face - 1.2, height], SMOOTH);
  for (const flank of [-1, 1]) {
    out.quad([flank * front[0], face, height * 0.78], [flank * front[0], face - 1.2, height * 0.78], [0, face - 1.2, height], [0, face, height], SMOOTH);
    out.quad([0, face, height], [0, face - 1.2, height], [flank * front[0], face - 1.2, height * 0.78], [flank * front[0], face, height * 0.78], SMOOTH);
  }
  // Three doors under pointed arches, with pierced round windows over them.
  for (const [x, wide, high] of [[0, 2.4, 0.42], [-width * 0.32, 1.7, 0.34], [width * 0.32, 1.7, 0.34]] as const) {
    out.wall([x + wide / 2, face + 0.06], [x - wide / 2, face + 0.06], 0, height * high, SHADE);
    out.triangle([x + wide / 2, face + 0.06, height * high], [x - wide / 2, face + 0.06, height * high], [x, face + 0.06, height * high + wide * 0.7], SHADE);
    out.box(x, face + 0.05, wide * 0.55, 0.1, height * (high + 0.2), height * (high + 0.2) + wide * 0.55, SHADE);
  }
  // The terrace before it, over the slope.
  out.box(0, face + 5, width * 1.5, 10, -6, 0.15, FLOOR);
}

/** A fountain wall of two rows of columns with niches between them, curved around its basin. */
function nymphaeum(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const [half, base] = [width / 2, height * 0.12];
  const spot = (t: number, r: number): Flat => [half * r * Math.cos(Math.PI * t), depth * 0.42 - depth * 0.86 * r * Math.sin(Math.PI * t)];
  const bays = Math.max(6, Math.round(width / 4));
  const ring = Array.from({ length: bays + 1 }, (_, i) => spot(i / bays, 1));
  if (look !== 'whole') {
    ragged(out, ring, 0, height * 0.35, WORN, 1.6, seed, false);
    return rubble(out, width * 0.8, depth * 0.7, 2, seed, [WORN, SMOOTH]);
  }
  for (let i = 0; i < bays; i++) {
    const [a, b, c, d] = [ring[i]!, ring[i + 1]!, spot((i + 1) / bays, 0.93), spot(i / bays, 0.93)];
    out.prism([a, d, c, b], -2, height, STONE);
    // A niche with a statue in every bay, on both storeys.
    const [p, q] = [spot((i + 0.28) / bays, 0.925), spot((i + 0.72) / bays, 0.925)];
    for (const [low, high] of [[base, height * 0.44], [height * 0.56, height * 0.88]] as const) {
      out.wall(p, q, low, high, SHADE);
      const [x, y] = spot((i + 0.5) / bays, 0.91);
      out.round(x, y, low, low + (high - low) * 0.75, 0.42, 0.3, SMOOTH, 6);
    }
  }
  for (let i = 0; i <= bays; i++) {
    const [x, y] = spot(i / bays, 0.87);
    out.column(x, y, base, height * 0.38, SMOOTH, 0.42).column(x, y, height * 0.54, height * 0.38, SMOOTH, 0.36);
    out.box(x, y, 1.5, 1.5, -1, base, SMOOTH).box(x, y, 1.4, 1.4, height * 0.5, height * 0.54, SMOOTH).box(x, y, 1.4, 1.4, height * 0.92, height * 0.96, SMOOTH);
  }
  out.box(0, depth * 0.36, width * 0.86, depth * 0.28, -1, 0.9, SMOOTH, WATER);
}

/** A house after an earthquake: floors of concrete that lie on each other, or, of `stone`, stumps of walls and a heap of blocks. */
function fallen(out: Solids, { width, depth, height, stone }: Recipe, seed: number): void {
  if (stone) {
    ragged(out, rectangle(0, 0, width, depth), 0, height, WORN, 1.1, seed);
    return rubble(out, width * 0.95, depth * 0.95, height * 0.5, seed, [WORN, SMOOTH, TILES]);
  }
  const random = dice(seed + 11);
  const floors = Math.max(3, Math.round(height / 0.9));
  const parts = Math.max(1, Math.round(width / 16));
  for (let p = 0; p < parts; p++) {
    const long = width / parts;
    const [lean, sink] = [(random() - 0.5) * 0.24, 0.65 + random() * 0.35];
    for (let i = 0; i < floors; i++) {
      const low = (i * height * sink) / floors;
      const [w, d] = [(long * (1 - (0.3 * i) / floors)) / 2, (depth * (1.25 - (0.4 * i) / floors)) / 2];
      const x = -width / 2 + long * (p + 0.5) + (random() - 0.5) * 3;
      const y = (random() - 0.5) * 3 + i * lean * 1.5;
      const tip = (random() - 0.5) * 0.12 + lean;
      const at = (dx: number, dy: number): Flat => [x + dx, y + dy];
      const z = (dx: number, dy: number, up: number): number => Math.max(-1, low + up + dx * tip * 0.35 + dy * tip);
      const [a, b, c, e] = [at(-w, -d), at(w, -d), at(w, d), at(-w, d)];
      const top = (up: number) => [[...a, z(-w, -d, up)], [...b, z(w, -d, up)], [...c, z(w, d, up)], [...e, z(-w, d, up)]] as const;
      const [under, over] = [top(0), top(0.35)];
      out.quad(...over, CONCRETE);
      for (let k = 0; k < 4; k++) out.quad(under[k]!, under[(k + 1) % 4]!, over[(k + 1) % 4]!, over[k]!, BROKEN);
    }
  }
  rubble(out, width * 1.15, depth * 1.6, height * 0.45, seed, [CONCRETE, BROKEN, ...PLASTER]);
}
