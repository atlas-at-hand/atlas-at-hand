// Solids for the buildings of Volubilis (volubilitan): the basilica with its two apses, the arch of Caracalla with its chariot,
// the Capitol on its high stair, the arcades along the main street, the gates of the town wall, an olive press and the burial
// mound. landmarks.ts calls them. Sizes are those of the recipe in content/volubilis/landmarks.yaml, and heights count from the ground.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'volubilitan' }>;
type Flat = readonly [number, number];

/** The grey limestone of the Zerhoun, new and weathered to buff, its blocks, and walls of field stone. */
const STONE: Surface = { material: MATERIAL.plain, colour: [204, 194, 170] };
const WORN: Surface = { material: MATERIAL.plain, colour: [184, 170, 140] };
const BLOCKS: Surface = { material: MATERIAL.blocks, colour: [198, 186, 160] };
const OLD: Surface = { material: MATERIAL.blocks, colour: [178, 162, 132] };
const RUBBLE: Surface = { material: MATERIAL.blocks, colour: [164, 148, 120] };
const FLOOR: Surface = { ...S.paving, colour: [190, 178, 152] };
const TILES: Surface = { ...S.tiles, colour: [176, 118, 88] };
const EARTH: Surface = { material: MATERIAL.grass, colour: [140, 132, 84] };

/** A building of Volubilis `width` across its front and `depth` deep, `whole` or as a `ruin`, with the share `standing` of its columns or arches. */
export function volubilitan(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'basilica': return basilica(out, shape, look, seed);
    case 'arch': return arch(out, shape, look, seed);
    case 'capitol': return capitol(out, shape, look, seed);
    case 'arcade': return arcade(out, shape, look, seed);
    case 'gate': return gate(out, shape, look, seed);
    case 'press': return press(out, shape);
    case 'yard': return yard(out, shape, look, seed);
    case 'mound': return mound(out, shape, seed);
  }
}

/**
 * A wall along x at `y` with round arches cut through it. Each opening is its middle, its width and the height of its top. The
 * wall reaches from `from` to `to` and up to `high`.
 */
function pierced(out: Solids, from: number, to: number, y: number, thick: number, high: number, openings: readonly (readonly [at: number, wide: number, top: number])[], stone: Surface): void {
  let x = from;
  for (const [at, wide, top] of [...openings].sort((a, b) => a[0] - b[0])) {
    const [left, right] = [at - wide / 2, at + wide / 2];
    if (left > x) out.box((x + left) / 2, y, left - x, thick, -2, high, stone);
    x = right;
    const parts = wide > 4 ? 10 : 6;
    const spring = top - wide / 2;
    for (let i = 0; i < parts; i++) {
      // The round head of the opening, in steps that close in on it.
      const [a, b] = [left + (i / parts) * wide, left + ((i + 1) / parts) * wide];
      const off = Math.min(Math.abs(a - at), Math.abs(b - at));
      const low = spring + Math.sqrt(Math.max(0, (wide / 2) ** 2 - off ** 2));
      out.box((a + b) / 2, y, b - a, thick, low, high, stone);
      out.quad([a, y + thick / 2, low], [b, y + thick / 2, low], [b, y - thick / 2, low], [a, y - thick / 2, low], stone);
    }
  }
  if (to > x) out.box((x + to) / 2, y, to - x, thick, -2, high, stone);
}

/** Two halls of columns beside a high nave between two apses. Its long front opens to the forum through eight arches. */
function basilica(out: Solids, { width, depth, height, standing = 0 }: Recipe, look: Look, seed: number): void {
  const front = depth / 2;
  const nave = depth * 0.5;
  const doors = Array.from({ length: 8 }, (_, i) => [(i - 3.5) * width * 0.098, width * 0.062, height * 0.4] as const);
  out.lid(rectangle(0, 0, width - 1, depth - 1), 0.4, FLOOR);
  if (look === 'whole') {
    const side = height * 0.55;
    pierced(out, -width / 2, width / 2, front - 0.5, 1, side, doors, BLOCKS);
    // The dark of the hall behind the arches.
    out.wall([width / 2 - 1, front - 3], [-width / 2 + 1, front - 3], 0, side, S.dark);
    const windows = patterned(BLOCKS, MATERIAL.windows, 5.5, side * 0.8);
    const ring = rectangle(0, 0, width, depth);
    ring.forEach((a, i) => { if (i !== 2) out.wall(a, ring[(i + 1) % 4]!, -2, side, windows); });
    out.hip(0, 0, width, depth, side, (depth - nave) * 0.19, TILES);
    out.box(0, 0, width * 0.94, nave, side, height * 0.82, patterned(BLOCKS, MATERIAL.windows, 4.4, height * 0.24), null);
    out.gableAcross(0, 0, width * 0.94, nave, height * 0.82, height * 0.18, TILES, BLOCKS);
    return;
  }
  const random = dice(seed + 3);
  if (standing > 0.5) pierced(out, -width / 2, width / 2, front - 0.5, 1, height * 0.56, doors, OLD);
  else {
    // Piers and corners of the front, some with a part of their arch.
    for (const [at, wide] of doors) if (random() < standing * 1.6) out.box(at + wide * 0.79, front - 0.5, width * 0.034, 1, -2, height * (0.12 + random() * 0.36), OLD);
    for (const x of [-1, 1]) for (const y of [-1, 1]) if (random() < standing * 1.9) out.box(x * (width / 2 - 1), y * (front - 1), 2, 2, -2, height * (0.3 + random() * 0.3), OLD);
  }
  const low = standing > 0.5 ? 0.24 : 0.14;
  ragged(out, [[-width / 2, front], [-width / 2, -front], [width / 2, -front], [width / 2, front]], 0, height * low, RUBBLE, 1, seed + 5, false);
  for (const end of [-1, 1]) {
    const half = Array.from({ length: 9 }, (_, i): Flat => {
      const t = ((i / 8) * 180 - 90) * (Math.PI / 180);
      return [end * (width * 0.37 + Math.cos(t) * nave * 0.4), Math.sin(t) * nave * 0.4];
    });
    ragged(out, end > 0 ? half : [...half].reverse(), 0, height * low, OLD, 0.8, seed + 7 + end, false, { gaps: 0.05, part: 3 });
  }
  const columns = 7;
  for (const y of [-nave / 2, nave / 2]) {
    for (let i = 0; i < columns; i++) {
      const up = random() < standing;
      const x = (i / (columns - 1) - 0.5) * width * 0.62;
      if (up) out.column(x, y, 0.3, height * 0.42, WORN, 0.42);
      else if (random() < 0.7) out.round(x, y, 0, 0.6 + random() * 1.5, 0.42, 0.42, WORN, 8).disc(x, y, 0.6, 0.42, WORN, 8);
    }
  }
}

/** An arch with one opening between piers with niches and pairs of columns. Whole it carries a chariot of bronze with six horses. */
function arch(out: Solids, { width, depth, height, standing = 1 }: Recipe, look: Look, seed: number): void {
  const wide = width * 0.31;
  const stone = look === 'whole' ? BLOCKS : OLD;
  if (standing < 0.5) {
    // The two piers after the earthquake, with the fallen blocks around them.
    const random = dice(seed + 11);
    for (const side of [-1, 1]) {
      const x = side * (width / 2 - (width - wide) / 4);
      out.box(x, 0, (width - wide) / 2, depth, -2, height * (0.32 + random() * 0.1), stone);
      out.box(x + side * 1.2, 0, (width - wide) / 4, depth * 0.8, -2, height * (0.45 + random() * 0.16), stone);
    }
    for (let i = 0; i < 46; i++) {
      const [x, y] = [(random() - 0.5) * width * 1.5, (random() - 0.5) * depth * 3.4];
      out.box(x, y, 0.7 + random() * 0.9, 0.6 + random() * 0.6, -0.4, 0.35 + random() * 0.7, WORN);
    }
    return;
  }
  const crown = look === 'whole' ? height * 0.66 : height * 0.93;
  const top = crown * 0.86;
  pierced(out, -width / 2, width / 2, 0, depth, crown, [[0, wide, top]], stone);
  out.box(0, 0, width * 1.02, depth * 1.1, crown, crown + height * 0.03, STONE);
  const pier = width / 2 - (width - wide) / 4;
  for (const face of [-1, 1]) {
    for (const side of [-1, 1]) {
      // A niche for a statue between two free columns on one foot.
      const x = side * pier;
      const y = face * (depth / 2 + 0.55);
      out.box(x, y, (width - wide) / 2.3, 1.1, -1, crown * 0.18, stone);
      const [a, b] = [x - face * 0.75, x + face * 0.75];
      out.wall([b, face * (depth / 2 + 0.04)], [a, face * (depth / 2 + 0.04)], crown * 0.24, crown * 0.6, S.dark);
      for (const off of [-1, 1]) {
        if (look === 'whole' || off === side) out.column(x + off * (width - wide) * 0.15, y, crown * 0.18, crown * 0.62, STONE, width * 0.018);
      }
    }
  }
  if (look !== 'whole') return void out.box(-width * 0.1, 0, width * 0.62, depth * 0.94, crown, height, stone);
  out.box(0, 0, width * 0.97, depth * 0.96, crown, height, BLOCKS);
  // The emperor and his mother in a chariot behind six horses.
  out.box(0, -depth * 0.2, 2, 1.6, height, height + 1.3, S.bronze);
  for (const x of [-0.45, 0.45]) out.round(x, -depth * 0.2, height + 1.3, height + 2.9, 0.34, 0.16, S.bronze, 7);
  for (let i = 0; i < 6; i++) {
    const x = (i - 2.5) * 0.95;
    out.box(x, depth * 0.24, 0.5, 1.9, height + 0.8, height + 1.6, S.bronze);
    out.box(x, depth * 0.24 + 1, 0.36, 0.6, height + 1.3, height + 2.3, S.bronze);
    for (const y of [-0.7, 0.7]) out.box(x, depth * 0.24 + y, 0.4, 0.2, height, height + 0.8, S.bronze);
  }
}

/** A temple on a podium `base` high behind a stair of thirteen steps, with four columns before its hall and two more at the sides. */
function capitol(out: Solids, { width, depth, height, base = 3, standing = 0 }: Recipe, look: Look, seed: number): void {
  const whole = look === 'whole';
  const stair = base * 1.5;
  const [back, front] = [-depth / 2, depth / 2 - stair];
  const middle = (back + front) / 2;
  out.box(0, middle, width, front - back, -3, base, whole ? BLOCKS : OLD, FLOOR);
  for (let i = 0; i < 13; i++) out.box(0, front + (stair * (i + 0.5)) / 13, width * 0.86, stair / 13, -2, base * (1 - i / 13), whole ? STONE : WORN);
  const radius = height / 19;
  const w = width / 2 - radius * 1.6;
  const spots: Flat[] = [-1, -1 / 3, 1 / 3, 1].map((x) => [x * w, front - radius * 1.8] as const);
  const gap = (2 * w) / 3;
  spots.push([-w, front - radius * 1.8 - gap], [w, front - radius * 1.8 - gap]);
  const hall = front - gap * 1.75;
  const random = dice(seed + 17);
  for (const [x, y] of spots) {
    if (whole || random() < standing) out.column(x, y, base, height, whole ? STONE : WORN, radius);
    else out.round(x, y, base, base + 0.8, radius, radius, WORN, 8).disc(x, y, base + 0.8, radius, WORN, 8);
  }
  if (!whole) return void ragged(out, rectangle(0, (back + hall) / 2, width * 0.92, hall - back), base, base + height * (standing > 0.5 ? 0.5 : 0.2), OLD, 0.7, seed + 19, true, { gaps: 0.04, part: 4, foot: base - 1 });
  out.box(0, (back + hall) / 2, width * 0.92, hall - back, base, base + height, BLOCKS, null);
  out.wall([1.3, hall + 0.06], [-1.3, hall + 0.06], base, base + height * 0.55, S.dark);
  const over = base + height;
  out.box(0, middle, width, front - back, over, over + height * 0.17, STONE);
  out.gable(0, middle, width, front - back, over + height * 0.17, width * 0.2, TILES, STONE, 0.4);
}

/** A covered walk along a street, behind an arcade on square piers, with doors of shops in the wall behind it. */
function arcade(out: Solids, { width, depth, height, standing = 0.2, slope = 0 }: Recipe, look: Look, seed: number): void {
  const count = Math.max(2, Math.round(width / 4.4));
  const step = width / count;
  const front = depth / 2 - 0.4;
  const random = dice(seed + 23);
  // The ground rises by `slope` metres from its left end to its right, so it is built in short lengths, each on its own level.
  const parts = Math.max(1, Math.round(width / 18));
  const ground = (x: number) => (x / width) * slope;
  if (look === 'whole') {
    for (let k = 0; k < parts; k++) {
      const [a, b] = [-width / 2 + (k * width) / parts, -width / 2 + ((k + 1) * width) / parts];
      const back = out.shift(0, 0, ground((a + b) / 2));
      const bays = Math.max(2, Math.round((b - a) / step));
      const bay = (b - a) / bays;
      pierced(out, a, b, front, 0.7, height, Array.from({ length: bays }, (_, i) => [a + (i + 0.5) * bay, bay - 0.9, height * 0.82] as const), BLOCKS);
      out.lid([[a, -depth / 2], [b, -depth / 2], [b, depth / 2], [a, depth / 2]], 0.3, FLOOR);
      out.wall([b, -depth / 2 + 0.05], [a, -depth / 2 + 0.05], 0, height, BLOCKS);
      for (let i = 0; i < bays; i++) out.wall([a + (i + 0.8) * bay, -depth / 2 + 0.12], [a + (i + 0.2) * bay, -depth / 2 + 0.12], 0.3, height * 0.62, S.dark);
      out.quad([a, depth / 2 + 0.4, height], [b, depth / 2 + 0.4, height], [b, -depth / 2, height * 1.3], [a, -depth / 2, height * 1.3], TILES);
      for (const x of [a, b]) out.triangle([x, depth / 2, height], [x, -depth / 2, height * 1.3], [x, -depth / 2, height], BLOCKS).triangle([x, depth / 2, height], [x, -depth / 2, height], [x, -depth / 2, height * 1.3], BLOCKS);
      back();
    }
    return;
  }
  let row = 0.5;
  let before = false;
  for (let i = 0; i <= count; i++) {
    const x = -width / 2 + i * step;
    const z = ground(x);
    row = Math.min(1, Math.max(0, row + (random() - 0.5) * 0.7));
    const up = row < standing;
    if (up) out.box(x, front, 0.8, 0.7, z - 1, z + height * 0.68, WORN);
    else if (random() < 0.7) out.box(x, front, 0.8, 0.7, z - 1, z + height * (0.08 + random() * 0.3), WORN);
    if (up && before && random() < 0.5) {
      // Here and there an arch was put back between two piers.
      const back = out.shift(0, 0, z);
      pierced(out, x - step, x, front, 0.7, height, [[x - step / 2, step - 0.8, height * 0.86]], WORN);
      back();
    }
    before = up;
  }
}

/** A gate of the town wall between two round towers, with one way for carts and, where it has three `openings`, two for people. */
function gate(out: Solids, { width, depth, height, openings = 1, standing = 1 }: Recipe, look: Look, seed: number): void {
  const tower = depth * 0.62;
  const inner = width - 2 * tower;
  const ways = openings === 3
    ? ([[0, inner * 0.36, height * 0.66], [-inner * 0.35, inner * 0.17, height * 0.42], [inner * 0.35, inner * 0.17, height * 0.42]] as const)
    : openings === 2 ? ([[-inner * 0.24, inner * 0.34, height * 0.6], [inner * 0.24, inner * 0.34, height * 0.6]] as const) : ([[0, inner * 0.55, height * 0.62]] as const);
  const whole = look === 'whole';
  const stone = whole ? BLOCKS : OLD;
  if (whole || standing > 0.5) pierced(out, -inner / 2 - 0.5, inner / 2 + 0.5, 0, depth * 0.36, height * (whole ? 0.88 : 0.78), ways, stone);
  else for (const side of [-1, 1]) out.box(side * (inner / 2 - 0.4), 0, 1.4, depth * 0.36, -2, height * 0.3, stone);
  const random = dice(seed + 29);
  for (const side of [-1, 1]) {
    const x = side * (width / 2 - tower);
    const top = whole ? height : height * (standing > 0.5 ? 0.5 : 0.2) * (0.7 + random() * 0.5);
    out.round(x, 0, -2, top, tower, tower, whole ? BLOCKS : RUBBLE, 18).disc(x, 0, top, tower, whole ? FLOOR : RUBBLE, 18);
    if (whole) for (let i = 0; i < 9; i++) out.box(x + Math.cos((i / 9) * 2 * Math.PI) * (tower - 0.35), Math.sin((i / 9) * 2 * Math.PI) * (tower - 0.35), 0.8, 0.8, top, top + 0.9, stone);
  }
}

/** An olive press as it was built again for visitors: the round mill, the beam between its posts, and the tank for the oil. */
function press(out: Solids, { width, depth, height }: Recipe): void {
  ragged(out, rectangle(0, 0, width, depth), 0, height * 0.6, RUBBLE, 0.5, 41, true, { gaps: 0.05, part: 3 });
  out.lid(rectangle(0, 0, width - 0.6, depth - 0.6), 0.2, FLOOR);
  const mill = -width * 0.28;
  out.round(mill, depth * 0.1, 0, 0.9, 1.1, 1.1, WORN, 14).disc(mill, depth * 0.1, 0.9, 1.1, S.dark, 14);
  out.box(mill, depth * 0.1, 0.35, 1.7, 0.9, 1.9, WORN).box(mill, depth * 0.1, 2.6, 0.14, 1.3, 1.44, S.wood);
  for (const y of [-0.45, 0.45]) out.box(width * 0.02, y, 0.3, 0.3, 0, height, S.wood);
  out.box(width * 0.22, 0, width * 0.44, 0.35, 1.3, 1.7, S.wood);
  out.round(width * 0.16, 0, 0.2, 1.2, 0.6, 0.6, S.wood, 10);
  out.round(width * 0.42, 0, 0, 0.8, 0.5, 0.5, WORN, 10).disc(width * 0.42, 0, 0.8, 0.5, WORN, 10);
  out.box(width * 0.2, -depth * 0.32, 2, 1.3, 0, 0.5, WORN, S.water);
}

/** Long low rooms with flat roofs of clay around a paved yard, with one gate in front. */
function yard(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const wing = Math.min(5.4, width * 0.24, depth * 0.27);
  const [w, d] = [width / 2, depth / 2];
  out.lid(rectangle(0, 0, width - 1, depth - 1), 0.2, FLOOR);
  if (look !== 'whole') {
    const high = look === 'floor' ? 0.9 : height;
    ragged(out, rectangle(0, 0, width, depth), 0, high, RUBBLE, 0.7, seed + 43, true, { gaps: 0.06, part: 3 });
    ragged(out, rectangle(0, 0, width - 2 * wing, depth - 2 * wing), 0, high, RUBBLE, 0.6, seed + 47, true, { gaps: 0.16, part: 3 });
    return;
  }
  const wall = patterned(RUBBLE, MATERIAL.windows, 6.5, height * 1.5);
  const roof: Surface = { ...S.paving, colour: [172, 150, 116] };
  for (const side of [-1, 1]) out.box(side * (w - wing / 2), 0, wing, depth, -2, height, RUBBLE, roof);
  out.box(0, -d + wing / 2, width - 2 * wing, wing, -2, height * 0.94, RUBBLE, roof);
  // The front wing with its gateway.
  const half = (width - 2 * wing - 3) / 2;
  for (const side of [-1, 1]) out.box(side * (1.5 + half / 2), d - wing / 2, half, wing, -2, height * 0.94, RUBBLE, roof);
  out.box(0, d - wing / 2, 3, wing, height * 0.68, height * 1.08, RUBBLE, roof);
  // Doors and small windows to the yard.
  const inner = rectangle(0, 0, width - 2 * wing - 0.1, depth - 2 * wing - 0.1);
  inner.forEach((a, i) => { if (i !== 2) out.wall(inner[(i + 1) % 4]!, a, 0, height * 0.9, wall); });
}

/** An uneven mound of earth and stones, longer one way than the other. */
function mound(out: Solids, { width, depth, height }: Recipe, seed: number): void {
  const random = dice(seed + 31);
  const [sides, rings] = [22, 6];
  const bumps = Array.from({ length: sides }, () => 0.93 + random() * 0.14);
  const at = (i: number, j: number): [number, number, number] => {
    const t = ((i % sides) / sides) * 2 * Math.PI;
    const out1 = 1 - j / rings;
    const r = out1 * bumps[i % sides]!;
    // Wider at one end, as an egg.
    const egg = 1 + 0.12 * Math.sin(t);
    return [Math.cos(t) * r * (width / 2) * egg, Math.sin(t) * r * (depth / 2), j === 0 ? -1 : height * (1 - out1 ** 2) ** 0.8];
  };
  for (let j = 0; j < rings; j++) {
    for (let i = 0; i < sides; i++) {
      const [a, b, c, d] = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)];
      out.triangle(a, b, c, EARTH);
      if (j < rings - 1) out.triangle(a, c, d, EARTH);
    }
  }
}
