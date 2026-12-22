// Solids for Varanasi: the flights of steps down to the Ganges, the palaces that stand over them on blank walls, temples
// under clustered spires, and the great stupa, the terraced mound and the lion pillar of Sarnath. landmarks.ts calls them.
// Sizes are those of the recipe in content/varanasi/landmarks.yaml.

import { chhatri } from './delhi';
import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const blocks = (colour: Colour): Surface => ({ material: MATERIAL.blocks, colour });
/** The buff sandstone of Chunar, of which the ghats, the palaces and Ashoka's pillar are made, and its shade on the risers. */
const CHUNAR: Colour = [208, 184, 150];
const TREAD = plain([212, 192, 162]);
const RISER = plain([164, 142, 114]);
/** The red and white bands painted on some ghats. */
const BANDS = [plain([176, 72, 56]), plain([226, 214, 194])] as const;
const STEEL = plain([134, 132, 128]);
const STRAW = plain([198, 162, 104]);
const BAMBOO = plain([128, 100, 66]);
const COLOURS: Record<NonNullable<Of<'nagara'>['colour']>, Colour> = { stone: [198, 174, 142], red: [168, 62, 46], white: [232, 226, 214], ochre: [212, 146, 78], gold: [198, 174, 142] };
const FACES: Record<NonNullable<Of<'mahal'>['colour']>, Colour> = { chunar: CHUNAR, red: [184, 104, 78], cream: [226, 206, 166], white: [230, 224, 210] };
const BRICK: Colour = [164, 104, 76];

/**
 * A ghat: steps over the whole width from the lane at its back down into the river at its front, in flights with a
 * landing after each. Heights count from the water. `platforms` round bastions stand out of the steps, with the straw
 * umbrellas of the priests on and beside them where there are `umbrellas`, and `shrines` small spires. `stripes` paints
 * the steps in red and white.
 */
export function ghat(out: Solids, { width, depth, height, platforms = 0, umbrellas = 0, shrines = 0, stripes }: Of<'ghat'>): void {
  const random = dice(Math.round(width * 31 + depth * 7 + height * 3));
  const count = Math.max(6, Math.round(height / 0.45));
  const landings = Math.max(1, Math.round(count / 9));
  const wide = Math.min(2.6, (depth * 0.3) / landings);
  const run = (depth - landings * wide) / count;
  const rise = height / count;
  const half = width / 2;
  let [y, z] = [-depth / 2, height];
  const strip = (to: number, tread: Surface) => {
    out.quad([-half, y, z], [half, y, z], [half, to, z], [-half, to, z], tread);
    // The ends of a flight show where the next one stands lower.
    out.wall([half, y], [half, to], -3, z, RISER).wall([-half, to], [-half, y], -3, z, RISER);
    y = to;
  };
  const spots: [number, number][] = [];
  for (let i = 0; i < count; i++) {
    const rest = i % 9 === 0 && Math.floor(i / 9) < landings;
    strip(y + run + (rest ? wide : 0), TREAD);
    if (rest) spots.push([y - run - wide / 2, z]);
    const low = i === count - 1 ? -3 : z - rise;
    out.wall([half, y], [-half, y], low, z, stripes ? BANDS[i % 2]! : RISER);
    z -= rise;
  }
  const level = (at: number) => Math.max(0.6, (height * (depth / 2 - at)) / depth);
  for (let k = 0; k < platforms; k++) {
    const [x, at] = [((k + 0.5) / platforms - 0.5) * width * 0.94, depth * (0.12 + 0.1 * random())];
    const r = 2.6 + random() * 1.6;
    const top = level(at) + 0.9;
    out.round(x, at, -3, top, r * 1.06, r, blocks(CHUNAR), 8).disc(x, at, top, r, TREAD, 8);
    if (umbrellas) umbrella(out, x, at, top);
  }
  for (let k = 0; k < umbrellas; k++) umbrella(out, (random() - 0.5) * width * 0.92, depth * (0.1 + 0.3 * random()), undefined, level);
  for (let k = 0; k < shrines; k++) {
    const [at, low] = spots[Math.min(spots.length - 1, 1 + (k % 2))]!;
    const x = ((k + 0.5) / shrines - 0.5) * width * 0.86 + (random() - 0.5) * 3;
    tower(out, x, at, low - 0.4, 1.4 + random() * 0.5, low + 5 + random() * 3, plain(k % 3 === 1 ? COLOURS.red : COLOURS.stone), 0, true);
  }
}

/** A priest's umbrella of straw on a bamboo pole. */
function umbrella(out: Solids, x: number, y: number, low?: number, level?: (y: number) => number): void {
  const z = low ?? level!(y) - 0.4;
  out.box(x, y, 0.14, 0.14, z, z + 2.7, BAMBOO, null);
  out.round(x, y, z + 2.1, z + 2.8, 1.7, 0.05, STRAW, 9);
}

/**
 * A palace on the river: a blank wall of stone up to `base`, as high as the floods come, with floors of windows and
 * balconies over it. `towers` is the width of the round bastions at its front, `between` how many stand between those of
 * the corners. `chhatris` puts kiosks on them and on the roof, `columns` a portico before the upper floors, and
 * `instruments` the masonry sundials of Jai Singh's observatory on the roof.
 */
export function mahal(out: Solids, { width, depth, height, base, towers = 0, between = 0, colour = 'chunar', chhatris, columns, instruments }: Of<'mahal'>, look: Look): void {
  const stone = blocks(FACES[colour]);
  const ruin = look === 'ruin';
  const top = ruin ? base + (height - base) * 0.45 : height;
  const storey = Math.max(3.4, (height - base) / Math.max(1, Math.round((height - base) / 4.4)));
  out.box(0, 0, width, depth, -8, base, stone, null);
  out.box(0, 0, width + 0.8, depth + 0.8, base - 0.5, base, stone);
  const inside = towers ? towers * 0.5 : 0;
  out.box(0, -inside / 2, width - 0.6, depth - 0.6 - inside, base, top, patterned(stone, MATERIAL.recessed, 3.4, storey), S.paving);
  if (!ruin) {
    out.box(0, -inside / 2, width + 0.8, depth + 0.6 - inside, top - 0.4, top, stone, S.paving);
    // Balconies on brackets, open on all sides.
    const front = (depth - inside) / 2 - inside / 2;
    const bays = Math.max(1, Math.round(width / 16));
    for (let k = 0; k < bays; k++) {
      const x = ((k + 0.5) / bays - 0.5) * width * 0.86;
      const low = base + storey * 0.9;
      out.box(x, front + 0.9, 4.2, 2, low - 0.5, low, stone);
      out.box(x, front + 0.8, 3.8, 1.7, low, low + storey * 0.72, patterned(stone, MATERIAL.openArcade, 1.25, storey * 0.66), null);
      out.box(x, front + 0.9, 4.6, 2.4, low + storey * 0.72, low + storey * 0.8, stone);
    }
    if (columns) {
      for (let k = 0; k <= 7; k++) out.round((k / 7 - 0.5) * width * 0.6, front + 2.2, base, top - 1.2, 0.55, 0.48, plain(FACES[colour]), 10);
      out.box(0, front + 1.6, width * 0.66, 3.6, top - 1.2, top + 0.4, stone);
    }
  }
  if (towers) {
    const r = towers / 2;
    const all = between + 2;
    for (let k = 0; k < all; k++) {
      const x = (k / (all - 1) - 0.5) * (width - towers * 0.7);
      const corner = k === 0 || k === all - 1;
      const high = ruin ? base * 0.9 : corner ? base + storey * 1.6 : base;
      out.round(x, depth / 2 - r * 0.4, -8, high, r * 1.05, r * 0.94, patterned(stone, MATERIAL.blocks, 0, 0), 12).disc(x, depth / 2 - r * 0.4, high, r * 0.94, S.paving, 12);
      out.round(x, depth / 2 - r * 0.4, high - 0.7, high, r * 0.94, r * 1.08, stone, 12);
      if (chhatris && !ruin) chhatri(out, x, depth / 2 - r * 0.4, high, Math.min(4.4, towers * 0.62), stone);
    }
  }
  if (chhatris && !ruin) for (const [x, y] of rectangle(0, -inside / 2, width - 5, depth - 6 - inside)) if (!towers || y < 0) chhatri(out, x, y, top, 3.2, stone);
  if (instruments && !ruin) {
    // The great gnomon, a wedge with a stair, between its two arcs, and a round one beside it.
    const [x, y, long, tall] = [width * 0.08, -depth * 0.12, Math.min(11, depth * 0.4), 6.6];
    const skin = plain([222, 206, 176]);
    for (const [side, turned] of [[1.1, 1], [-1.1, -1]] as const) {
      const [a, b, c] = [[x + side, y - long / 2, top], [x + side, y + long / 2, top], [x + side, y + long / 2, top + tall]] as [number, number, number][];
      if (turned > 0) out.triangle(a!, b!, c!, skin);
      else out.triangle(b!, a!, c!, skin);
    }
    out.quad([x - 1.1, y - long / 2, top], [x + 1.1, y - long / 2, top], [x + 1.1, y + long / 2, top + tall], [x - 1.1, y + long / 2, top + tall], skin);
    out.wall([x + 1.1, y + long / 2], [x - 1.1, y + long / 2], top, top + tall, skin);
    for (const side of [-1, 1]) out.box(x + side * 3, y, 2.6, 2, top, top + 1.8, skin);
    out.round(-width * 0.26, y, top, top + 2.2, 2.7, 2.7, skin, 16).disc(-width * 0.26, y, top + 1.4, 2.4, S.paving, 16);
  }
}

/** The plan of a spire, whose faces step out towards their middles, from its corner on the right anticlockwise. */
const STEPPED: readonly Flat[] = [
  [1, -0.42], [1, 0.42], [0.86, 0.42], [0.86, 0.86], [0.42, 0.86], [0.42, 1], [-0.42, 1], [-0.42, 0.86], [-0.86, 0.86], [-0.86, 0.42],
  [-1, 0.42], [-1, -0.42], [-0.86, -0.42], [-0.86, -0.86], [-0.42, -0.86], [-0.42, -1], [0.42, -1], [0.42, -0.86], [0.86, -0.86], [0.86, -0.42],
];
const SQUARE: readonly Flat[] = [[0.92, -0.92], [0.92, 0.92], [-0.92, 0.92], [-0.92, -0.92]];

/** A spire `half` wide to each side that curves in to a ribbed disc and a gilded pot, leaning by `lean` metres to the right for each metre up. */
function tower(out: Solids, x: number, y: number, low: number, half: number, high: number, skin: Surface, lean: number, small = false): void {
  const plan = small ? SQUARE : STEPPED;
  const curve: readonly Flat[] = [[0, 1], [0.32, 0.96], [0.56, 0.84], [0.74, 0.65], [0.86, 0.44], [0.92, 0.26]];
  const tall = high - low;
  const at = ([px, py]: Flat, share: number, z: number): [number, number, number] => [x + px * half * share + z * lean, y + py * half * share, z];
  curve.slice(1).forEach(([z1, r1], i) => {
    const [z0, r0] = curve[i]!;
    plan.forEach((from, k) => {
      const to = plan[(k + 1) % plan.length]!;
      out.quad(at(from, r0, low + tall * z0), at(to, r0, low + tall * z0), at(to, r1, low + tall * z1), at(from, r1, low + tall * z1), skin);
    });
  });
  const cap = low + tall * 0.92;
  const tip = x + cap * lean;
  out.round(tip, y, cap - tall * 0.01, cap + tall * 0.025, half * 0.4, half * 0.34, skin, 12).disc(tip, y, cap + tall * 0.025, half * 0.34, skin, 12);
  out.round(tip, y, cap + tall * 0.025, high, half * 0.14, 0.03, S.gold, 8);
}

/**
 * A temple of the north Indian kind: the sanctum under a tall spire with lesser spires against its sides, and an open
 * hall under a low dome before it. A `gold` one has gilded spires over stone. `corners` adds a spire over each corner
 * of a great temple's square. `lean` is by how many degrees it leans to its right. As a ruin it is broken off low.
 */
export function nagara(out: Solids, { width, depth, height, colour = 'stone', hall, corners, lean = 0 }: Of<'nagara'>, look: Look): void {
  const stone = blocks(COLOURS[colour]);
  const skin = colour === 'gold' ? S.gold : plain(COLOURS[colour]);
  const tilt = Math.tan((lean * Math.PI) / 180);
  const plinth = Math.min(1.6, height * 0.08);
  const small = height < 11;
  out.box(0, 0, width, depth, -3, plinth, stone, S.paving);
  const wide = corners ? Math.min(width, depth) * 0.42 : Math.min(width * 0.86, hall !== false ? depth * 0.52 : depth * 0.86);
  const back = corners || hall === false ? 0 : -depth / 2 + wide / 2 + depth * 0.03;
  const body = plinth + (height - plinth) * 0.3;
  const half = wide / 2;
  if (look === 'ruin') {
    const random = dice(Math.round(width * 11 + depth));
    out.box(0, back, wide, wide, plinth, plinth + (body - plinth) * 0.7, stone, S.paving);
    for (let k = 0; k < 7; k++) out.box((random() - 0.5) * width * 0.8, (random() - 0.5) * depth * 0.8, 1 + random() * 2, 1 + random() * 2, 0, plinth + 0.5 + random() * 1.6, stone);
    return;
  }
  // The sanctum's walls, leaning with the spire.
  const foot = rectangle(0, back, wide, wide);
  foot.forEach((from, i) => {
    const to = foot[(i + 1) % 4]!;
    out.quad([from[0] + plinth * tilt, from[1], plinth], [to[0] + plinth * tilt, to[1], plinth], [to[0] + body * tilt, to[1], body], [from[0] + body * tilt, from[1], body],
      patterned(stone, small ? MATERIAL.blocks : MATERIAL.recessed, wide / 3, body - plinth), [[0, 0], [wide, 0], [wide, body - plinth], [0, body - plinth]]);
  });
  out.lid(foot.map(([x, y]): Flat => [x + body * tilt, y]), body, skin);
  const side = (dx: number, dy: number, share: number, tall: number) => tower(out, dx, back + dy, body * 0.98, half * share, body + (height - body) * tall, skin, tilt, true);
  tower(out, 0, back, body, half * 0.82, height, skin, tilt, small);
  for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) side(dx * half * 0.66, dy * half * 0.66, 0.34, 0.62);
  if (!small) for (const [dx, dy] of [[1, 1], [-1, 1], [-1, -1], [1, -1]] as const) side(dx * half * 0.74, dy * half * 0.74, 0.24, 0.4);
  if (corners) {
    // The four halls of the great square between its corner shrines, each open under arches.
    const [w, d] = [width * 0.94, depth * 0.94];
    const low = body * 0.82;
    out.box(0, 0, w * 0.4, d, plinth, low, patterned(stone, MATERIAL.arcade, w / 9, low * 0.8), S.paving);
    out.box(0, 0, w, d * 0.4, plinth, low, patterned(stone, MATERIAL.arcade, w / 9, low * 0.8), S.paving);
    for (const [x, y] of rectangle(0, 0, w * 0.74, d * 0.74)) {
      out.box(x, y, w * 0.24, d * 0.24, plinth, low, patterned(stone, MATERIAL.arcade, w / 12, low * 0.8), S.paving);
      tower(out, x, y, low, w * 0.1, low + (height - low) * 0.55, skin, 0);
    }
    return;
  }
  if (hall === false) return;
  const long = depth - wide - depth * 0.06;
  const middle = depth / 2 - long / 2 - depth * 0.02;
  const roof = plinth + (body - plinth) * 0.8;
  const w = Math.min(width * 0.9, long * 1.5);
  out.box(roof * tilt * 0.5, middle, w, long, plinth, roof, patterned(stone, MATERIAL.arcade, Math.max(1.4, w / 4), (roof - plinth) * 0.85), S.paving);
  out.box(roof * tilt * 0.5, middle, w + 0.8, long + 0.8, roof - 0.3, roof, stone);
  const r = Math.min(w, long) * 0.4;
  out.dome(roof * tilt * 0.5, middle, roof, r, r * 0.75, skin, { sides: 14, rings: 4 });
  out.round(roof * tilt * 0.5, middle, roof + r * 0.72, roof + r * 1.1, r * 0.1, 0.03, S.gold, 6);
}

/**
 * The Dhamek stupa of Sarnath: a solid drum faced with stone up to `ring`, with eight flat projections that each hold a
 * niche and a band of carving, and a narrower drum of brick on it up to `height`. As a ruin its facing is torn off at the top.
 */
export function dhamek(out: Solids, { diameter, height, ring }: Of<'dhamek'>, look: Look): void {
  const r = diameter / 2;
  const stone = blocks([196, 172, 140]);
  const brick = blocks(look === 'ruin' ? [150, 104, 78] : [172, 122, 92]);
  out.round(0, 0, -3, ring, r, r * 0.97, stone, 48).disc(0, 0, ring, r * 0.97, brick, 48);
  out.round(0, 0, ring * 0.34, ring * 0.62, r * 1.012, r * 1.008, { material: MATERIAL.carved, colour: [178, 150, 116], a: 1.6 }, 48);
  for (let k = 0; k < 8; k++) {
    const a = ((k + 0.5) / 8) * 2 * Math.PI;
    const [ux, uy] = [Math.cos(a), Math.sin(a)];
    const put = (away: number, along: number): Flat => [ux * away - uy * along, uy * away + ux * along];
    const high = ring * (look === 'ruin' ? 0.9 + 0.1 * (k % 2) : 1);
    const face = (half: number, from: number, to: number, low: number, top: number, skin: Surface) => out.prism([put(from, -half), put(to, -half), put(to, half), put(from, half)], low, top, skin, stone);
    face(3.3, r * 0.9, r + 0.7, -3, high, stone);
    face(0.9, r, r + 0.76, ring * 0.66, ring * 0.86, plain([92, 74, 58]));
  }
  const waist = r * 0.79;
  out.round(0, 0, ring, ring + (height - ring) * 0.86, waist, waist * 0.95, brick, 40);
  out.round(0, 0, ring + (height - ring) * 0.86, height * 0.985, waist * 0.95, waist * 0.7, brick, 40).round(0, 0, height * 0.985, height, waist * 0.7, waist * 0.1, brick, 40);
}

/**
 * The stupa of Chaukhandi: `tiers` square terraces of brick up to `height`, which as a ruin are a mound with the brick
 * showing at its top, and on it, where there is a `tower`, one of eight sides with an arch in each.
 */
export function chaukhandi(out: Solids, { side, height, tiers, tower: crown }: Of<'chaukhandi'>, look: Look): void {
  const brick = blocks(BRICK);
  if (look === 'ruin') {
    const levels: readonly (readonly [share: number, z: number, skin: Surface])[] = [[1.1, -2, S.grass], [0.78, height * 0.42, plain([146, 116, 82])], [0.5, height * 0.8, brick], [0.42, height, brick]];
    levels.slice(1).forEach(([share, z, skin], i) => {
      const [wide, low] = levels[i]!;
      const [a, b] = [circle(0, 0, (side * wide) / 2, 20), circle(0, 0, (side * share) / 2, 20)];
      a.forEach((from, k) => out.quad([...from, low], [...a[(k + 1) % 20]!, low], [...b[(k + 1) % 20]!, z], [...b[k]!, z], skin));
    });
    out.disc(0, 0, height, side * 0.21, brick, 20);
  } else {
    for (let t = 0; t < tiers; t++) {
      const wide = side * (1 - (0.62 * t) / tiers);
      out.box(0, 0, wide, wide, t ? (height * t) / tiers : -2, (height * (t + 1)) / tiers, patterned(brick, MATERIAL.arcade, wide / 11, (height / tiers) * 0.8), S.paving);
    }
  }
  if (!crown) return;
  const [wide, tall] = crown;
  out.round(0, 0, height - 0.5, height + tall, wide / 2, wide / 2, patterned(brick, MATERIAL.arcade, wide * 0.4, tall * 0.62), 8).disc(0, 0, height + tall, wide / 2, S.paving, 8);
  out.dome(0, 0, height + tall, wide * 0.4, wide * 0.3, brick, { sides: 16, rings: 4 });
}

/** A pillar of polished sandstone that narrows upwards. With `lions` it bears four of them back to back on a bell and a drum, under a great wheel. As a ruin it is a stump. */
export function lat(out: Solids, { height, diameter, lions }: Of<'lat'>, look: Look): void {
  const stone = plain([206, 178, 142]);
  const r = diameter / 2;
  if (look === 'ruin') {
    out.round(0, 0, -1, Math.min(2, height * 0.15), r, r * 0.97, stone, 16).disc(0, 0, Math.min(2, height * 0.15), r * 0.97, stone, 16);
    // Pieces of the shaft beside it.
    for (const [x, y] of [[2.4, 0.5], [2.6, 2.2], [-2.2, 1.6]] as const) out.box(x, y, diameter, diameter * 2.6, -0.2, diameter * 0.8, stone);
    return;
  }
  const top = lions ? height - 4.6 : height;
  out.round(0, 0, -1, top, r, r * 0.8, stone, 16).disc(0, 0, top, r * 0.8, stone, 16);
  if (!lions) return;
  out.round(0, 0, top, top + 0.75, r * 0.8, r * 1.25, stone, 16).round(0, 0, top + 0.75, top + 1.1, r * 1.3, r * 1.3, stone, 16).disc(0, 0, top + 1.1, r * 1.3, stone, 16);
  for (const [ux, uy] of [[1, 1], [-1, 1], [-1, -1], [1, -1]] as const) {
    out.box(ux * r * 0.55, uy * r * 0.55, r * 0.9, r * 0.9, top + 1.1, top + 1.8, stone);
    out.round(ux * r * 0.7, uy * r * 0.7, top + 1.6, top + 2.2, r * 0.5, r * 0.42, stone, 8).disc(ux * r * 0.7, uy * r * 0.7, top + 2.2, r * 0.42, stone, 8);
  }
  // The wheel, seen from the front.
  const rim = circle(0, 0, 1.2, 24).map(([x, z]): Flat => [x, z + top + 3.4]);
  rim.forEach(([x, z], i) => {
    const [x1, z1] = rim[(i + 1) % rim.length]!;
    for (const [y, turned] of [[0.14, 1], [-0.14, -1]] as const) {
      const [a, b, c] = [[0, y, top + 3.4], [x, y, z], [x1, y, z1]] as [number, number, number][];
      if (turned < 0) out.triangle(a!, b!, c!, stone);
      else out.triangle(a!, c!, b!, stone);
    }
    out.quad([x, -0.14, z], [x1, -0.14, z1], [x1, 0.14, z1], [x, 0.14, z], stone);
  });
}

/**
 * A bridge of `spans` steel trusses in a row on piers of stone, `length` metres along its front. Trains run between the trusses, `deck`
 * metres above the water, and the road lies on top of them at `height`.
 */
export function trussed(out: Solids, { length, spans, width, deck, height }: Of<'trussed'>): void {
  const span = length / spans;
  const panels = 8;
  const beam = (x: number, a: Flat, b: Flat, thick: number) => {
    const h = thick / 2;
    for (const [dx, dz] of [[h, 0], [0, h]] as const) {
      out.quad([x - dx, a[0], a[1] - dz], [x + dx, a[0], a[1] + dz], [x + dx, b[0], b[1] + dz], [x - dx, b[0], b[1] - dz], STEEL);
    }
  };
  for (let i = 0; i <= spans; i++) out.box(0, i * span - length / 2, width + 4, 5, -8, deck - 1, S.travertine);
  out.box(0, 0, width, length, deck - 1, deck, STEEL);
  out.box(0, 0, width + 2, length, height - 0.8, height, STEEL, { ...S.paving, colour: [116, 116, 118] });
  for (const x of [-width / 2, width / 2]) {
    out.box(x, 0, 0.9, length, height - 1.8, height - 0.8, STEEL);
    for (let k = 0; k < spans * panels; k++) {
      const [a, b] = [(k * span) / panels - length / 2, ((k + 1) * span) / panels - length / 2];
      beam(x, [a, deck], [a + 0.01, height - 1], 0.7);
      // The diagonals fall towards the middle of each span.
      const falling = k % panels < panels / 2;
      beam(x, [a, falling ? height - 1 : deck], [b, falling ? deck : height - 1], 0.6);
    }
  }
}
