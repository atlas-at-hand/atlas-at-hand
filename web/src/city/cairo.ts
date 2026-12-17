// Solids for the buildings of Cairo: pyramids with their smooth casing, temples behind pylons, and mosques, schools and
// tombs around a court, with the carved domes and the minarets of each age. landmarks.ts calls them. Sizes are those of
// the recipe in content/cairo/landmarks.yaml.

import { needle, syrian } from './damascus';
import { minaret as slim } from './domes';
import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape, Spire } from './model';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const CASING: Surface = { material: MATERIAL.plain, colour: [240, 233, 214] };
const CORE: Surface = { material: MATERIAL.blocks, colour: [201, 176, 133] };
const GRANITE: Surface = { material: MATERIAL.blocks, colour: [158, 108, 92] };
/** Limestone from the hills beside the city, the mud brick of the valley, and the dusty plaster over brick. */
const STONE: Surface = { material: MATERIAL.blocks, colour: [212, 190, 150] };
const MUD: Surface = { material: MATERIAL.plain, colour: [158, 128, 92] };
const DUSTY: Surface = { material: MATERIAL.plain, colour: [206, 182, 140] };
const ROOF: Surface = { material: MATERIAL.terrace, colour: [194, 174, 138] };
const tinted = (base: Surface, colour: Colour): Surface => ({ ...base, colour });

/** Four sloping sides from a square to a smaller one above it. */
function slope(out: Solids, x: number, y: number, [w0, d0]: Flat, low: number, [w1, d1]: Flat, high: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(x, y, w0, d0), rectangle(x, y, w1, d1)];
  const rise = Math.hypot(high - low, (w0 - w1) / 2);
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    const [to, up, beside] = [foot[j]!, head[j]!, head[i]!];
    const [long, short] = [Math.hypot(to[0] - from[0], to[1] - from[1]), Math.hypot(up[0] - beside[0], up[1] - beside[1])];
    out.quad([...from, low], [...to, low], [...up, high], [...beside, high], side, [[0, 0], [long, 0], [(long + short) / 2, rise], [(long - short) / 2, rise]]);
  });
  if (top && w1 > 0.2) out.lid(head, high, top);
}

/** A pyramid of a king: smooth and white at first, then a hill of steps once its casing was taken for the city. */
export function cased(out: Solids, { side, height, casing = 'whole', built, granite = 0 }: Of<'cased'>): void {
  const part = (from: number, to: number, stone: Surface, out_ = 0) =>
    slope(out, 0, 0, [side * (1 - from) + out_, side * (1 - from) + out_], height * from - (from === 0 ? 2 : 0), [side * (1 - to) + out_, side * (1 - to) + out_], height * to, stone);
  if (built) {
    // Half way up, with the ramp that its stones were dragged along. Nobody knows what the real ramps looked like.
    part(0, built, CORE);
    const [edge, top] = [(side * (1 - built)) / 2, height * built];
    // To the south, where the quarries are: the front looks east.
    const [near, far, w] = [edge - 6, side / 2 + top * 3.4, 14];
    const ramp = tinted(MUD, [186, 158, 116]);
    out.quad([far, w, 0], [far, -w, 0], [near, -w, top], [near, w, top], ramp);
    for (const s of [-1, 1]) {
      const [a, b, c] = [[far, -s * w, 0], [near, -s * w, 0], [near, -s * w, top]] as const;
      if (s > 0) out.triangle(a, b, c, ramp);
      else out.triangle(a, c, b, ramp);
    }
    return;
  }
  if (casing === 'whole') {
    if (granite) part(0, granite, GRANITE);
    part(granite, 0.985, CASING);
    part(0.985, 1, S.gold);
    return;
  }
  // The top few metres are gone with the casing.
  const peak = casing === 'cap' ? 0.985 : 0.955;
  if (granite) part(0, granite * 0.6, GRANITE, 1);
  part(0, casing === 'cap' ? 0.76 : peak, CORE);
  if (casing === 'cap') part(0.75, peak, tinted(CASING, [222, 208, 178]), 4);
}

/** Rows of flat tombs with sloping sides, as beside the pyramids. Some are lower or gone where they are ruins. */
export function mastabas(out: Solids, { width, depth, rows, columns, height }: Of<'mastabas'>, look: Look): void {
  const random = dice(Math.round(width * 7 + depth));
  const stone = look === 'ruin' ? tinted(CORE, [196, 170, 126]) : tinted(CORE, [222, 204, 168]);
  const [w, d] = [width / columns, depth / rows];
  for (let i = 0; i < columns; i++) {
    for (let j = 0; j < rows; j++) {
      const [rest, gone] = [random(), random()];
      if (look === 'ruin' && gone < 0.18) continue;
      const high = look === 'ruin' ? height * (0.25 + rest * 0.6) : height * (0.85 + rest * 0.3);
      const [x, y] = [-width / 2 + w * (i + 0.5), -depth / 2 + d * (j + 0.5)];
      slope(out, x, y, [w * 0.62, d * 0.72], -2, [w * 0.56, d * 0.67], high, stone);
    }
  }
}

/** The Great Sphinx, which looks out of the front. `sand` is how deep it lay buried, in metres. */
export function sphinx(out: Solids, { length, height, sand = 0 }: Of<'sphinx'>, look: Look): void {
  const [l, h] = [length / 73, height / 20];
  const rock: Surface = { material: MATERIAL.blocks, colour: look === 'whole' ? [196, 158, 112] : [205, 178, 134] };
  const face = tinted({ ...rock, material: MATERIAL.plain }, look === 'whole' ? [194, 132, 96] : [206, 180, 138]);
  const cloth = tinted({ ...rock, material: MATERIAL.plain }, look === 'whole' ? [206, 172, 92] : [198, 170, 126]);
  const z = (metres: number) => metres * h - sand;
  // The hind legs, the back, the chest and the two long paws.
  slope(out, 0, -24 * l, [19 * l, 22 * l], z(-1), [13 * l, 18 * l], z(9.5), rock);
  slope(out, 0, -6 * l, [13 * l, 42 * l], z(-1), [9 * l, 40 * l], z(11.5), rock);
  slope(out, 0, 12.5 * l, [13 * l, 9 * l], z(-1), [9 * l, 6 * l], z(13), rock);
  for (const side of [-1, 1]) slope(out, side * 4.6 * l, 26 * l, [3.8 * l, 21 * l], z(-1), [3 * l, 20 * l], z(3.6), rock);
  // The head in its royal cloth, which falls on both sides of the face.
  slope(out, 0, 12.6 * l, [10.2 * l, 5.6 * l], z(11), [6 * l, 4.6 * l], z(19.6), cloth);
  slope(out, 0, 14.6 * l, [5 * l, 4.2 * l], z(12), [4.6 * l, 3.2 * l], z(19), face);
  out.box(0, 12.6 * l, 5.4 * l, 4.2 * l, z(19.4), z(20), cloth);
  if (look === 'whole') out.box(0, 16.8 * l, 1 * l, 1 * l, z(8), z(12.6), face);
}

/** A temple of the Nile valley: a gate between two sloping towers, open courts, a hall of columns and the god's rooms at the back. */
export function pylon(out: Solids, { width, depth, height, courts, masts }: Of<'pylon'>, look: Look): void {
  const stone = tinted(STONE, [218, 194, 148]);
  const wall = height * 0.42;
  if (look === 'ruin') {
    const random = dice(width * 3 + depth);
    for (let i = 0; i < 16; i++) {
      const [x, y] = i % 2 ? [(random() < 0.5 ? -0.5 : 0.5) * width * 0.92, (random() - 0.5) * depth] : [(random() - 0.5) * width, (random() < 0.5 ? -0.5 : 0.5) * depth * 0.96];
      out.box(x, y, i % 2 ? 3 : 8 + random() * 10, i % 2 ? 8 + random() * 12 : 3, -2, 1 + random() * wall * 0.5, CORE);
    }
    return;
  }
  const front = depth / 2 - 5;
  for (const side of [-1, 1]) {
    slope(out, side * width * 0.31, front, [width * 0.4, 10], -3, [width * 0.36, 7], height, stone);
    if (masts) out.box(side * width * 0.2, front + 5.6, 0.8, 0.8, 0, height * 1.25, S.wood);
  }
  out.box(0, front, width * 0.24, 7, height * 0.52, height * 0.7, stone);
  const [back, hall] = [-depth / 2, depth * 0.42];
  // The rooms step down towards the god's own, as the floor rises.
  out.box(0, back + hall * 0.28, width * 0.8, hall * 0.56, -3, wall, stone, ROOF);
  out.box(0, back + hall * 0.78, width * 0.94, hall * 0.44, -3, height * 0.6, stone, ROOF);
  const deep = (front - 5 - (back + hall)) / Math.max(1, courts);
  for (let i = 0; i < courts; i++) {
    const [y0, y1] = [back + hall + i * deep, back + hall + (i + 1) * deep];
    for (const side of [-1, 1]) {
      out.box(side * (width / 2 - 1), (y0 + y1) / 2, 2, deep, -3, wall, stone);
      const x = side * (width / 2 - 5);
      out.box(x, (y0 + y1) / 2, 6.5, deep * 0.94, wall * 0.84, wall, stone, ROOF);
      for (let y = y0 + 2.5; y < y1 - 1; y += 4.6) out.round(x - side * 2.4, y, 0, wall * 0.84, 0.95, 0.8, stone, 8);
    }
    if (i > 0) for (const side of [-1, 1]) slope(out, side * width * 0.28, y0, [width * 0.4, 6], -2, [width * 0.37, 4], height * 0.8, stone);
  }
}

const CARVED: Surface = { material: MATERIAL.carved, colour: [214, 194, 156], a: 2.2, b: 2.4 };

/** A dome of stone on a drum with windows, higher than it is wide, as the masons of Cairo liked them. */
export function tomb(out: Solids, x: number, y: number, low: number, { diameter, top, style = 'plain' }: Omit<NonNullable<Of<'cairene'>['domes']>[number], 'at'>): void {
  const r = diameter / 2;
  const surface = {
    plain: DUSTY, carved: CARVED, ribbed: { ...CARVED, material: MATERIAL.colonnade, a: 1.2, b: 60 } as Surface, green: tinted(DUSTY, [104, 138, 108]), lead: S.lead,
    // Glazed tiles in Iraq, and a gilded dome over a shrine.
    tiled: { ...CARVED, colour: [74, 156, 166], a: 1.4, b: 1.6 } as Surface, gold: tinted(S.gold, [214, 172, 72]),
  }[style];
  const rise = Math.min(diameter * 0.72, (top - low) * 0.75);
  const springs = top - rise;
  const drum = Math.max(low, springs - diameter * 0.32);
  const sides = diameter > 9 ? 24 : 16;
  // The square of the room below turns into the circle through steps at its corners.
  if (drum > low + 0.3) out.box(x, y, diameter * 1.08, diameter * 1.08, low - 0.5, low + (drum - low) * 0.6, STONE).round(x, y, low + (drum - low) * 0.6, drum, r * 1.22, r * 1.03, STONE, 8);
  out.round(x, y, drum, springs, r, r, patterned(STONE, MATERIAL.windows, (Math.PI * diameter) / 12, Math.max(1.5, (springs - drum) * 1.2)), sides);
  // A pointed curve: a little wider than its foot at first, and steep at the top.
  const curve: [number, number][] = [[0, 1], [0.12, 1.03], [0.3, 1], [0.48, 0.89], [0.65, 0.72], [0.8, 0.5], [0.92, 0.26], [1, 0.02]];
  curve.slice(1).forEach(([z1, r1], i) => {
    const [z0, r0] = curve[i]!;
    out.round(x, y, springs + rise * z0, springs + rise * z1, r * r0, r * r1, surface, sides);
  });
  out.round(x, y, top - 0.2, top + Math.max(0.9, diameter * 0.12), 0.16, 0.06, S.bronze, 5);
}

/** A minaret in the manner of its age. */
export function minaretOf(out: Solids, { at: [x, y], height, style = 'mamluk', low = 0 }: Spire, stone: Surface = STONE): void {
  if (style === 'ottoman') return slim(out, x, y, height, height > 45 ? 2 : 1, tinted(S.plaster, [214, 196, 158]));
  if (style === 'iraqi' || style === 'golden') return iraqi(out, x, y, height, low, style === 'golden');
  if (style === 'syrian') return syrian(out, x, y, height, low, stone);
  if (style === 'needle') return needle(out, x, y, height, low, stone);
  const r = Math.min(3.4, Math.max(1.3, height / 17));
  const gallery = (z: number, inner: number, sides = 12) => {
    out.round(x, y, z - r * 0.9, z, inner, inner * 1.65, stone, sides).disc(x, y, z, inner * 1.65, stone, sides);
    out.round(x, y, z, z + 1, inner * 1.6, inner * 1.6, patterned(stone, MATERIAL.arcade, 0.8, 1.1), sides);
  };
  const bulb = (z: number, to: number, wide: number, sides = 12) => {
    const tall = to - z;
    for (const [z0, r0, z1, r1] of [[0, 0.45, 0.25, 0.95], [0.25, 0.95, 0.5, 0.95], [0.5, 0.95, 0.75, 0.5], [0.75, 0.5, 1, 0.1]] as const) out.round(x, y, z + tall * z0, z + tall * z1, wide * r0, wide * r1, stone, sides);
    out.round(x, y, to - 0.2, to + height * 0.04, 0.14, 0.05, S.bronze, 5);
  };
  if (style === 'spiral') {
    // Square, then round, with a stair that winds around the outside.
    const [a, b] = [height * 0.52, height * 0.78];
    out.box(x, y, r * 4.2, r * 4.2, low - 3, a, stone);
    out.round(x, y, a, b, r * 1.5, r * 1.4, stone, 20);
    for (let i = 0; i < 14; i++) {
      const [p, q] = [i, i + 1].map((k) => (k / 14) * 330) as [number, number];
      out.round(x, y, a, a + ((b - a) * (i + 1)) / 15, r * 1.95, r * 1.95, stone, 2, [p, q]);
      out.round(x, y, a + ((b - a) * (i + 1)) / 15, a + ((b - a) * (i + 1)) / 15, r * 1.95, r * 1.4, stone, 2, [p, q]);
    }
    out.round(x, y, b, height * 0.9, r * 0.8, r * 0.8, patterned(stone, MATERIAL.arcade, r * 0.75, height * 0.1), 8);
    return bulb(height * 0.9, height, r * 0.85);
  }
  const pepper = style === 'fatimid';
  const [square, middle, upper] = pepper ? [height * 0.58, height * 0.78, height * 0.8] : [height * 0.4, height * 0.66, height * 0.84];
  out.box(x, y, r * 2.1, r * 2.1, low - 3, square, patterned(stone, MATERIAL.blocks, 0, 0));
  gallery(square, r * (pepper ? 1.05 : 0.98), pepper ? 4 : 12);
  if (pepper) {
    out.round(x, y, square, middle, r * 0.85, r * 0.8, patterned(stone, MATERIAL.arcade, r * 0.66, height * 0.2), 8);
    return bulb(middle, height, r * 0.95, 10);
  }
  out.round(x, y, square, middle, r * 0.86, r * 0.84, patterned(stone, MATERIAL.arcade, r * 0.68, (middle - square) * 0.9), 8);
  gallery(middle, r * 0.8);
  if (style === 'double') {
    // Two heads on a square shaft, the mark of the last Mamluk sultans.
    out.box(x, y, r * 1.7, r * 1.7, middle, upper, stone);
    for (const side of [-1, 1]) {
      out.box(x + side * r * 0.5, y, r * 0.75, r * 0.75, upper, height * 0.92, patterned(stone, MATERIAL.arcade, r * 0.75, height * 0.07));
      out.round(x + side * r * 0.5, y, height * 0.92, height * 0.97, r * 0.3, r * 0.42, stone, 8).round(x + side * r * 0.5, y, height * 0.97, height, r * 0.42, 0.1, stone, 8);
    }
    return;
  }
  out.round(x, y, middle, upper, r * 0.66, r * 0.62, tinted(CARVED, [206, 184, 144]), 12);
  gallery(upper, r * 0.6);
  for (let i = 0; i < 8; i++) {
    const turn = (i / 8) * 2 * Math.PI;
    out.round(x + Math.cos(turn) * r * 0.5, y + Math.sin(turn) * r * 0.5, upper, height * 0.91, 0.17, 0.17, S.marble, 4);
  }
  bulb(height * 0.91, height, r * 0.62);
}

/** A minaret of Iraq: a round shaft of yellow brick with bands of tiles, a balcony on niches, and a small dome on a thinner top. */
function iraqi(out: Solids, x: number, y: number, height: number, low: number, golden: boolean): void {
  const r = Math.min(2.8, Math.max(1.2, height / 16));
  const brick: Surface = { material: MATERIAL.plain, colour: [206, 176, 126] };
  const tiles: Surface = golden ? tinted(S.gold, [214, 172, 72]) : { ...CARVED, colour: [80, 150, 160], a: 1.2, b: 1.4 };
  const balcony = height * 0.74;
  out.round(x, y, low - 3, low + height * 0.12, r * 1.35, r * 1.25, brick, 8);
  out.round(x, y, low + height * 0.12, balcony - r * 1.1, r * 1.12, r * 0.98, golden ? tiles : brick, 16);
  out.round(x, y, balcony - r * 1.1, balcony, r * 0.98, r * 1.6, tiles, 16).disc(x, y, balcony, r * 1.6, brick, 16);
  out.round(x, y, balcony, balcony + 1.1, r * 1.6, r * 1.6, patterned(brick, MATERIAL.arcade, 0.8, 1.1), 16);
  const neck = height * 0.88;
  out.round(x, y, balcony, neck, r * 0.8, r * 0.76, tiles, 16);
  // A small onion over the top, and a finial of bronze.
  const onion = height * 0.965;
  for (const [z0, r0, z1, r1] of [[0, 0.8, 0.3, 0.95], [0.3, 0.95, 0.6, 0.7], [0.6, 0.7, 0.9, 0.2], [0.9, 0.2, 1, 0.05]] as const) {
    out.round(x, y, neck + (onion - neck) * z0, neck + (onion - neck) * z1, r * r0, r * r1, tiles, 12);
  }
  out.round(x, y, onion - 0.2, height, 0.12, 0.05, S.bronze, 5);
}

/** Small steps and gaps along the top of a wall. */
function crest(out: Solids, ring: readonly Flat[], z: number, stone: Surface, step = 2.4): void {
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % ring.length]!;
    const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const [dx, dy] = [(to[0] - from[0]) / length, (to[1] - from[1]) / length];
    const gap = Math.max(step, length / 60);
    for (let at = gap / 2; at < length; at += gap) {
      const [a, b] = [[from[0] + dx * (at - gap * 0.3), from[1] + dy * (at - gap * 0.3)], [from[0] + dx * (at + gap * 0.3), from[1] + dy * (at + gap * 0.3)]] as [Flat, Flat];
      out.wall(a, b, z, z + 1.3, stone).wall(b, a, z, z + 1.3, stone);
    }
  });
}

/** A mosque, a school or a tomb around a court, with Mecca at the back: arcades on all sides, or one great arch on each. */
export function cairene(out: Solids, shape: Of<'cairene'>, look: Look): void {
  const { width, depth, height, court, plan = 'arcades', stripes, portal, domes = [], minarets = [], colour } = shape;
  const stone = colour === 'brick' ? tinted(DUSTY, [186, 150, 112]) : colour === 'plaster' ? DUSTY : colour === 'white' ? tinted(DUSTY, [232, 224, 206]) : STONE;
  const ring = rectangle(0, 0, width, depth);
  if (look === 'ruin') {
    const random = dice(width * 11 + depth);
    ring.forEach((from, i) => {
      const to = ring[(i + 1) % 4]!;
      for (let k = 0; k < 8; k++) {
        if (random() < 0.3) continue;
        const spot = (t: number): Flat => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
        const [a, b, high] = [spot(k / 8), spot((k + 1) / 8), height * (0.25 + random() * 0.6)];
        out.wall(a, b, -2, high, stone).wall(b, a, -2, high, stone);
      }
    });
    for (const one of minarets) minaretOf(out, one, stone);
    return;
  }
  const face = stripes ? { ...stone, material: MATERIAL.striped, a: 4, b: Math.max(4, height / 2) } as Surface
    : patterned(stone, colour === undefined || colour === 'stone' ? MATERIAL.recessed : MATERIAL.windows, 5, Math.max(4.5, height * 0.8));
  let along = 0;
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    out.wall(from, to, -4, height, face, along);
    along += Math.hypot(to[0] - from[0], to[1] - from[1]);
  });
  if (court) {
    const [w, d] = court;
    // The hall towards Mecca is the deepest.
    const y = depth * 0.5 - (depth - d) * (plan === 'arcades' ? 0.36 : 0.46) - d / 2;
    const [left, right, low, high] = [-w / 2, w / 2, y - d / 2, y + d / 2];
    out.lid([[-width / 2, -depth / 2], [width / 2, -depth / 2], [width / 2, low], [-width / 2, low]], height, ROOF);
    out.lid([[-width / 2, high], [width / 2, high], [width / 2, depth / 2], [-width / 2, depth / 2]], height, ROOF);
    out.lid([[-width / 2, low], [left, low], [left, high], [-width / 2, high]], height, ROOF);
    out.lid([[right, low], [width / 2, low], [width / 2, high], [right, high]], height, ROOF);
    const inner = rectangle(0, y, w, d);
    inner.forEach((from, k) => {
      const to = inner[(k + 1) % 4]!;
      const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
      // Looking into the court, the sides run the other way.
      if (plan === 'iwans') out.wall(to, from, 0, height, patterned(stone, MATERIAL.arcade, long, height));
      else {
        const arches = Math.max(3, Math.round(long / 5.2));
        out.wall(to, from, 0, height, patterned(stone, MATERIAL.arcade, long / arches, Math.min(height, 9.5)));
      }
    });
    out.lid(inner, 0.4, tinted(S.paving, [214, 204, 182]));
    if (shape.fountain) {
      const r = Math.min(w, d) * 0.16;
      out.round(0, y, 0, r * 1.5, r, r, patterned(stone, MATERIAL.arcade, r * 0.78, r * 1.4), 8);
      tomb(out, 0, y, r * 1.5, { diameter: r * 1.8, top: r * 3.4 });
    }
  } else out.lid(ring, height, ROOF);
  crest(out, ring, height, stone);
  if (portal) {
    const wide = Math.min(width * 0.3, portal * 0.45);
    out.box(0, depth / 2 - 0.5, wide, 4, -3, portal, patterned(stripes ? face : stone, MATERIAL.arcade, wide, portal * 0.94), stone);
  }
  for (const { at: [x, y], ...dome } of domes) {
    // A dome that stands out of the walls needs a room under it.
    if (Math.abs(x) > width / 2 || Math.abs(y) > depth / 2) out.box(x, y, dome.diameter * 1.25, dome.diameter * 1.25, -3, height, face, ROOF);
    tomb(out, x, y, height, dome);
  }
  for (const one of minarets) minaretOf(out, one, stone);
}

/** A gate of the Fatimid walls: an arch between two towers, round or square. */
export function bab(out: Solids, { width, height, round, minarets = [], dome }: Of<'bab'>): void {
  const tower = width * 0.36;
  const stone = tinted(STONE, [206, 184, 146]);
  const deep = tower * 1.5;
  for (const side of [-1, 1]) {
    const x = side * (width / 2 - tower / 2);
    if (round) {
      out.box(x, -tower * 0.25, tower, deep, -4, height, stone);
      out.round(x, deep / 2 - tower * 0.25, -4, height, tower / 2, tower / 2, stone, 18).disc(x, deep / 2 - tower * 0.25, height, tower / 2, ROOF, 18);
    } else out.box(x, 0, tower, deep, -4, height, stone, ROOF);
  }
  const gate = width - 2 * tower;
  const back = deep / 2 - tower * 0.25;
  out.wall([gate / 2, back * 0.6], [-gate / 2, back * 0.6], -2, height, patterned(stone, MATERIAL.arcade, gate, height * 0.72));
  out.wall([-gate / 2, -back], [gate / 2, -back], -2, height, patterned(stone, MATERIAL.arcade, gate, height * 0.72));
  out.lid([[-gate / 2, -back], [gate / 2, -back], [gate / 2, back * 0.6], [-gate / 2, back * 0.6]], height, ROOF);
  crest(out, rectangle(0, -tower * 0.1, width, deep * 0.9), height, stone, 1.8);
  for (const one of minarets) minaretOf(out, { ...one, low: height }, stone);
  // A hall for audiences over the gate, under a dome.
  if (dome) {
    out.box(0, -tower * 0.1, dome.diameter * 1.1, dome.diameter * 1.1, height, height + dome.diameter * 0.35, stone, ROOF);
    tomb(out, 0, -tower * 0.1, height + dome.diameter * 0.35, dome);
  }
}

/** A tower behind a net of concrete that opens at the top like a lotus flower. */
export function lotus(out: Solids, { diameter, height }: Of<'lotus'>): void {
  const r = diameter / 2;
  const concrete: Surface = { material: MATERIAL.plain, colour: [214, 198, 172] };
  const net = { ...concrete, material: MATERIAL.lattice, a: 3.4, b: 5 } as Surface;
  const head = height * 0.8;
  out.round(0, 0, -2, 6, r * 1.6, r * 1.5, concrete, 24).disc(0, 0, 6, r * 1.5, concrete);
  out.round(0, 0, 6, head, r * 0.55, r * 0.5, tinted(concrete, [176, 160, 136]), 16);
  out.round(0, 0, 6, head * 0.92, r, r * 0.8, net, 24).round(0, 0, head * 0.92, head, r * 0.8, r * 1.25, net, 24);
  out.round(0, 0, head, head + 7, r * 1.1, r * 1.1, patterned(concrete, MATERIAL.glass, 2, 3.5), 24).disc(0, 0, head + 7, r * 1.1, concrete);
  out.round(0, 0, head + 7, height * 0.9, r * 0.35, r * 0.25, concrete, 10).round(0, 0, height * 0.9, height, 0.8, 0.2, S.slate, 6);
}

/** A house of concrete in the shape of a Hindu temple: terraces with a tall curved tower at one corner. */
export function hindu(out: Solids, { width, depth, height, top }: Of<'hindu'>): void {
  const stone: Surface = { material: MATERIAL.recessed, colour: [196, 150, 112], a: 4, b: height / 2 };
  const plain = tinted(DUSTY, [204, 160, 122]);
  slope(out, 0, 0, [width * 1.5, depth * 1.6], -3, [width * 1.4, depth * 1.5], 3, plain);
  out.box(0, 0, width, depth, 3, height * 0.72, stone, plain).box(-width * 0.08, 0, width * 0.72, depth * 0.8, height * 0.72, height, stone, plain);
  const curve: [number, number][] = [[0, 1], [0.35, 0.96], [0.6, 0.84], [0.8, 0.62], [0.92, 0.36], [1, 0.12]];
  const tower = (x: number, y: number, wide: number, low: number, high: number) => curve.slice(1).forEach(([z1, r1], i) => {
    const [z0, r0] = curve[i]!;
    slope(out, x, y, [wide * r0, wide * r0], low + (high - low) * z0, [wide * r1, wide * r1], low + (high - low) * z1, { ...stone, b: 2.4, a: 2 }, plain);
  });
  tower(width * 0.3, -depth * 0.12, width * 0.36, height * 0.6, top);
  for (const [x, y] of [[-0.42, 0.42], [0.42, 0.42], [-0.42, -0.42]] as const) tower(width * x, depth * y, width * 0.15, height * 0.7, height * 1.12);
}
