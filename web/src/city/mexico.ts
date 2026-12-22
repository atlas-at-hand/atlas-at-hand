// Solids for the buildings of Mexico City: the stepped temples of Tenochtitlan with their stairs and shrines, a court
// for the ball game, and the churches of New Spain with their bell towers and domes. landmarks.ts calls them. Sizes are
// those of the recipe in content/mexico_city/landmarks.yaml.

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tinted = (base: Surface, colour: Colour): Surface => ({ ...base, colour });
/** Stucco painted white, red ochre, and the grey basalt and red tezontle that show where the stucco is gone. */
const STUCCO: Surface = { material: MATERIAL.plain, colour: [232, 224, 206] };
const OCHRE_RED: Surface = { material: MATERIAL.plain, colour: [168, 84, 62] };
const BASALT: Surface = { material: MATERIAL.blocks, colour: [128, 118, 106] };
/** A ruin under the forest. */
const GROWN: Surface = { material: MATERIAL.foliage, colour: [74, 88, 50] };
const STEPS: Surface = { material: MATERIAL.seats, colour: [214, 204, 186], a: 0, b: 0 };
const THATCH: Surface = { material: MATERIAL.thatch, colour: [168, 140, 92] };
/** The huacas of the coast of Peru (content/lima): adobe and mud plaster, and the bare, worn adobe of their ruins. */
const ADOBE: Surface = { material: MATERIAL.blocks, colour: [198, 172, 134] };
const WORN_ADOBE: Surface = { material: MATERIAL.plain, colour: [170, 148, 116] };
/** The floors of their terraces, paler than the faces, so that each step shows from above. */
const ADOBE_FLOOR: Surface = { material: MATERIAL.plain, colour: [218, 198, 160] };
const WORN_FLOOR: Surface = { material: MATERIAL.plain, colour: [192, 172, 140] };
/** The red volcanic stone of the colonial city, its grey chiluca, plaster and ochre. */
export const TEZONTLE: Surface = { material: MATERIAL.blocks, colour: [134, 72, 58] };
const CHILUCA: Surface = { material: MATERIAL.blocks, colour: [196, 188, 172] };
const FACES: Record<'tezontle' | 'stone' | 'plaster' | 'ochre' | 'andesite' | 'cantera', Surface> = {
  tezontle: TEZONTLE, stone: CHILUCA, plaster: tinted(S.plaster, [226, 212, 186]), ochre: { material: MATERIAL.plain, colour: [214, 168, 104] },
  andesite: { material: MATERIAL.blocks, colour: [138, 124, 110] },
  // The green stone of Oaxaca.
  cantera: { material: MATERIAL.blocks, colour: [172, 178, 148] },
};
/** The churches of Cusco are of andesite all over, their domes too, and their lanterns whitewashed. */
const ANDES_DOME: Surface = { material: MATERIAL.blocks, colour: [150, 136, 120] };
/** Domes covered in glazed tiles, yellow, blue and white. */
const GLAZED: Surface = { material: MATERIAL.tiles, colour: [196, 170, 104] };

/** Four sloping sides from a rectangle to a smaller one above it, and a lid. */
export function frustum(out: Solids, x: number, y: number, [w0, d0]: Flat, low: number, [w1, d1]: Flat, high: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(x, y, w0, d0), rectangle(x, y, w1, d1)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    const [to, up, beside] = [foot[j]!, head[j]!, head[i]!];
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const rise = Math.hypot(high - low, Math.max(w0 - w1, d0 - d1) / 2);
    out.quad([...from, low], [...to, low], [...up, high], [...beside, high], side, [[0, 0], [long, 0], [long, rise], [0, rise]]);
  });
  if (top) out.lid(head, high, top);
}

/** A flight of steps from the ground in front up to a height, between two balustrades. */
export function stair(out: Solids, x: number, wide: number, from: number, to: number, high: number, stone: Surface, steps: Surface): void {
  const [l, r] = [x - wide / 2, x + wide / 2];
  out.quad([l, from, 0], [r, from, 0], [r, to, high], [l, to, high], steps, [[0, 0], [wide, 0], [wide, Math.hypot(from - to, high)], [0, Math.hypot(from - to, high)]]);
  for (const [edge, side] of [[l, -1], [r, 1]] as const) {
    const out_ = edge + side * 0.9;
    // A balustrade a little higher than the steps, as wide as a person.
    out.quad([edge, from, 0], [edge, to, high], [edge, to, high + 0.9], [edge, from, 0.9], stone);
    out.quad([out_, to, high], [out_, from, 0], [out_, from, 0.9], [out_, to, high + 0.9], stone);
    out.quad([edge, from, 0.9], [edge, to, high + 0.9], [out_, to, high + 0.9], [out_, from, 0.9], stone);
  }
}

/** A shrine on top of a temple: walls, a doorway that looks dark from afar, and a tall roof. */
function shrine(out: Solids, x: number, y: number, wide: number, deep: number, low: number, high: number, walls: Surface, roof: Surface): void {
  const body = high * 0.55;
  out.box(x, y, wide, deep, low, low + body, walls, null);
  out.box(x, y + deep / 2 + 0.05, wide * 0.32, 0.2, low, low + body * 0.7, S.dark, null);
  frustum(out, x, y, [wide * 1.04, deep * 1.04], low + body, [wide * 0.78, deep * 0.78], low + high, roof);
}

/** The top of a temple's platform as shares of its foot, and the length of its stair for each metre of height. landmarks.py has the same. */
const [TOP, RUN] = [[0.4, 0.46] as const, 0.8];

/** A temple on a platform of stepped tiers, with its stair on the front. Two stairs and two shrines on the great temples. */
export function teocalli(out: Solids, { width, depth, height, tiers = 4, twin, shrine: tall = height * 0.25, round, colour = 'white' }: Of<'teocalli'>, look: Look): void {
  const ruin = look === 'ruin';
  const adobe = colour === 'adobe';
  const face = adobe ? (ruin ? WORN_ADOBE : ADOBE) : ruin || colour === 'stone' ? BASALT : colour === 'red' ? OCHRE_RED : STUCCO;
  const steps = ruin ? tinted(STEPS, [150, 140, 126]) : adobe ? tinted(STEPS, [204, 182, 146]) : STEPS;
  // What is left of a temple that was taken apart is its lowest few metres. A mound of adobe wears down but keeps most of its height.
  const high = ruin ? (adobe ? height * 0.85 : Math.min(height, 2.5 + height * 0.08)) : height;
  const count = ruin && !adobe ? Math.max(1, Math.min(2, tiers)) : tiers;
  const [topW, topD] = [width * TOP[0], depth * TOP[1]];
  const back = -depth * 0.04;
  for (let i = 0; i < count; i++) {
    const [a, b] = [i / tiers, (i + 1) / tiers];
    const [wa, da] = [width + (topW - width) * a, depth + (topD - depth) * a];
    const [wb, db] = [width + (topW - width) * b, depth + (topD - depth) * b];
    const [low, up] = [(high * i) / count - (i === 0 ? 2 : 0), (high * (i + 1)) / count];
    // Each tier leans in, and the next one stands back from its edge.
    const lean = Math.min(2.2, (up - low) * 0.18);
    if (round) {
      out.round(0, back * b, low, up, wa / 2, wa / 2 - lean, face, 32);
      out.disc(0, back * b, up, wa / 2 - lean, face, 32);
    } else {
      const [w, d] = [Math.max(wb, wa - 2 * lean), Math.max(db, da - 2 * lean)];
      frustum(out, 0, back * b, [wa, da], low, [w, d], up, face, adobe ? (ruin ? WORN_FLOOR : ADOBE_FLOOR) : face);
      // A huaca in use has low mud walls along the edge of each terrace, and walls that part its top into courts.
      if (adobe && !ruin) courts(out, back * b, w, d, up, i === count - 1, face);
    }
  }
  const front = depth / 2;
  const reach = ruin ? front : topD / 2 + back;
  const run = Math.max(high * RUN, 4);
  const lanes = twin ? [-width * 0.2, width * 0.2] : [0];
  // The huacas were climbed by narrow ramps, the temples of Mexico by broad stairs.
  const wide = twin ? width * 0.3 : adobe ? Math.min(8, width * 0.1) : Math.min(width * 0.4, Math.max(4, width * 0.3));
  // The stair stands out of the front, and the wall beside it closes the side under the slope.
  // Rain and diggers have worn the ramps of a ruined huaca away.
  for (const x of ruin && adobe ? [] : lanes) {
    const start = Math.max(front, reach + run);
    stair(out, x, wide, start, reach, high, face, steps);
    for (const side of [-1, 1]) {
      const edge = x + (side * wide) / 2 + side * 0.9;
      if (side < 0) out.triangle([edge, start, 0], [edge, reach, 0], [edge, reach, high], face);
      else out.triangle([edge, reach, 0], [edge, start, 0], [edge, reach, high], face);
    }
  }
  if (ruin || tall <= 0) return;
  const y = back - topD * 0.1;
  if (round) {
    // The wind god's temple: a round room under a cone of thatch.
    const r = topW * 0.32;
    out.round(0, y, high, high + tall * 0.5, r, r, STUCCO, 20).disc(0, y, high + tall * 0.5, r, STUCCO, 20);
    out.round(0, y, high + tall * 0.5, high + tall * 1.3, r * 1.12, 0.3, THATCH, 20);
    return;
  }
  if (twin) {
    // Tlaloc's shrine in blue and white on the right as one leaves by the front, Huitzilopochtli's in red on the left.
    shrine(out, topW * 0.24, y, topW * 0.36, topD * 0.5, high, tall, STUCCO, { material: MATERIAL.bands, colour: [104, 136, 160] });
    shrine(out, -topW * 0.24, y, topW * 0.36, topD * 0.5, high, tall, STUCCO, tinted(OCHRE_RED, [176, 70, 56]));
    return;
  }
  shrine(out, 0, y, topW * 0.5, topD * 0.5, high, tall, STUCCO, colour === 'red' ? STUCCO : OCHRE_RED);
}

/** Low walls along the edge of a terrace, and on the top one walls across it that part it into courts about as long as it is deep. */
function courts(out: Solids, y: number, w: number, d: number, z: number, top: boolean, walls: Surface): void {
  const [x0, x1, y0, y1, thick, high] = [-w / 2, w / 2, y - d / 2, y + d / 2, 0.7, 1.4];
  out.box(0, y0 + thick / 2, w, thick, z, z + high, walls).box(0, y1 - thick / 2, w, thick, z, z + high, walls);
  out.box(x0 + thick / 2, y, thick, d, z, z + high, walls).box(x1 - thick / 2, y, thick, d, z, z + high, walls);
  if (!top) return;
  const parts = Math.max(1, Math.round(w / Math.max(d, 10)));
  for (let k = 1; k < parts; k++) out.box(x0 + (w * k) / parts, y, thick, d, z, z + high * 1.6, walls);
  // A wall along the middle of a long top, with gaps where it meets the cross walls.
  if (d > 25) out.box(0, y, w * 0.6, thick, z, z + high * 1.6, walls);
}

/** A court for the ball game: a long alley between two sloping banks, closed at its ends, in the shape of an I. */
export function ballcourt(out: Solids, { length, width, height }: Of<'ballcourt'>, look: Look): void {
  if (look === 'grass') {
    // Two long mounds under the forest.
    for (const side of [-1, 1]) frustum(out, side * width * 0.32, 0, [width * 0.36, length * 0.62], -1, [width * 0.16, length * 0.5], height * 0.8, GROWN);
    return;
  }
  const stone = look === 'ruin' ? BASALT : STUCCO;
  const alley = width * 0.28;
  const bank = (width - alley) / 2;
  const long = length * 0.62;
  for (const side of [-1, 1]) {
    const x = side * (alley / 2 + bank / 2);
    // The inner face slopes down to the alley, and a bench runs along its foot.
    const [inner, outer] = [side * (alley / 2), side * (width / 2)];
    const ring: Flat[] = side > 0 ? [[inner, -long / 2], [outer, -long / 2], [outer, long / 2], [inner, long / 2]] : [[outer, -long / 2], [inner, -long / 2], [inner, long / 2], [outer, long / 2]];
    out.prism(ring, -2, height * 0.35, stone, null);
    const slopeTop = side * (alley / 2 + bank * 0.45);
    out.quad([inner, -long / 2, height * 0.35], [inner, long / 2, height * 0.35], [slopeTop, long / 2, height], [slopeTop, -long / 2, height], stone);
    if (side > 0) out.quad([outer, long / 2, height], [slopeTop, long / 2, height], [slopeTop, -long / 2, height], [outer, -long / 2, height], stone);
    else out.quad([slopeTop, long / 2, height], [outer, long / 2, height], [outer, -long / 2, height], [slopeTop, -long / 2, height], stone);
    out.wall([outer, -long / 2], [outer, long / 2], height * 0.35, height, stone);
    for (const end of [-1, 1]) out.wall(end > 0 ? [x - bank / 2, end * long / 2] : [x + bank / 2, end * long / 2], end > 0 ? [x + bank / 2, end * long / 2] : [x - bank / 2, end * long / 2], height * 0.35, height, stone);
  }
  // The ends of the I are wider than the alley, with low walls around them.
  for (const end of [-1, 1]) {
    const y = end * (long / 2 + (length - long) / 4);
    const ring = rectangle(0, y, width, (length - long) / 2);
    ring.forEach((from, i) => out.wall(from, ring[(i + 1) % 4]!, -1, height * 0.3, stone));
    out.lid(ring, 0.15, S.paving);
  }
  out.lid(rectangle(0, 0, alley, long), 0.15, S.paving);
}

/** A church of New Spain: a vaulted nave under a flat roof, a dome over the crossing, and bell towers on its front. */
export function baroque(out: Solids, { width, depth, height, towers, single, tower, dome, transept, colour = 'tezontle', atrium }: Of<'baroque'>, look: Look): void {
  const face = FACES[colour];
  const andes = colour === 'andesite';
  const [trim, glazed] = andes ? [face, ANDES_DOME] : [CHILUCA, GLAZED];
  const wall = patterned(face, MATERIAL.windows, 7, height * 0.5);
  const roof = tinted(S.paving, [206, 196, 178]);
  const nave = width;
  out.box(0, 0, nave, depth, -3, height, wall, roof);
  // Low vaults show over the roof in a row.
  for (let i = 0; i < 4; i++) out.round(0, depth * (0.32 - i * 0.18), height, height + nave * 0.12, nave * 0.3, nave * 0.24, roof, 10);
  if (transept) out.box(0, -depth * 0.22, transept, Math.min(width, depth * 0.25), -3, height, wall, roof);
  // The front rises above the roof, carved round its door.
  const front = patterned(colour === 'tezontle' ? CHILUCA : face, MATERIAL.colonnade, width / 7, height * 0.45);
  out.box(0, depth / 2 - 0.6, width * 0.5, 1.6, -3, height * 1.16, front, trim);
  if (look === 'early') return;
  if (dome) {
    const r = dome.diameter / 2;
    const y = transept ? -depth * 0.22 : -depth * 0.25;
    const drum = Math.max(height + 1, dome.top - r * 1.25);
    out.round(0, y, height - 1, drum, r * 1.02, r * 1.02, patterned(face, MATERIAL.windows, r * 0.6, drum - height), 16);
    out.dome(0, y, drum, r, Math.max(r * 0.95, 1), glazed, { sides: 16, open: r * 0.18 });
    out.round(0, y, drum + r * 0.9, dome.top - 1.2, r * 0.2, r * 0.18, andes ? S.plaster : CHILUCA, 8).round(0, y, dome.top - 1.2, dome.top, r * 0.22, 0.1, glazed, 8);
  }
  if (towers) {
    const side = tower ?? Math.max(5, width * 0.22);
    for (const s of single ? [-1] : [-1, 1]) {
      const [x, y] = [s * (width / 2 - side / 2), depth / 2 - side / 2];
      const body = Math.max(height + 1, towers * 0.62);
      const belfry = towers * 0.86;
      out.box(x, y, side, side, -3, body, patterned(face, MATERIAL.windows, side / 2, 5), trim);
      out.box(x, y, side * 0.82, side * 0.82, body, belfry, patterned(trim, MATERIAL.openArcade, side * 0.4, belfry - body), trim);
      // A cupola shaped like a bell, and a cross.
      out.dome(x, y, belfry, side * 0.38, (towers - belfry) * 0.75, glazed, { sides: 8, rings: 3 });
      out.round(x, y, belfry + (towers - belfry) * 0.7, towers, 0.25, 0.15, S.iron, 4);
    }
  }
  if (atrium) {
    const y = depth / 2 + atrium / 2;
    const ring = rectangle(0, y, width * 1.7, atrium);
    // Walls around the court in front, with a gap for its gate.
    ring.forEach((from, i) => {
      const to = ring[(i + 1) % 4]!;
      if (i === 2) {
        const mid: Flat = [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2];
        const gap = 3 / Math.hypot(to[0] - from[0], to[1] - from[1]);
        out.wall(from, [mid[0] + (from[0] - mid[0]) * gap * 2, mid[1]], -1, 2.8, face);
        out.wall([mid[0] + (to[0] - mid[0]) * gap * 2, mid[1]], to, -1, 2.8, face);
      } else out.wall(from, to, -1, 2.8, face);
    });
    out.lid(ring, 0.2, S.paving);
  }
}
