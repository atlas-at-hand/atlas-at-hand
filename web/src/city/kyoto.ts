// Solids for the buildings of Kyoto: halls of temples, shrines and the palace under deep roofs of tiles, cypress bark or
// copper, wooden pagodas, gates of shrines, the mansions of the Heian court around their gardens, corridors around a
// court, castle keeps on their stone bases, and the tower by the station. landmarks.ts calls them. Sizes are those of
// the recipe in content/kyoto/landmarks.yaml, and `height` is always the top above the ground.

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

export type Cover = 'tiles' | 'bark' | 'copper' | 'thatch' | 'gold' | 'green' | 'shingle';
export type Walls = 'red' | 'wood' | 'white' | 'gold' | 'black';

const tone = (material: number, colour: Colour): Surface => ({ material: material as Surface['material'], colour });
/** Grey fired tiles, cypress bark, copper gone green, reed thatch, gold leaf, tiles glazed green, and boards of wood. */
const COVERS: Record<Cover, Surface> = {
  tiles: tone(MATERIAL.tiles, [88, 92, 98]),
  bark: tone(MATERIAL.thatch, [98, 74, 58]),
  copper: tone(MATERIAL.tiles, [104, 146, 128]),
  thatch: tone(MATERIAL.thatch, [146, 124, 86]),
  gold: tone(MATERIAL.plain, [214, 172, 72]),
  green: tone(MATERIAL.tiles, [70, 122, 98]),
  shingle: tone(MATERIAL.tiles, [116, 96, 78]),
};
/** Lacquer of vermilion with white plaster between, bare wood gone dark, white plaster, gold leaf and black lacquer. */
const WALLS: Record<Walls, Colour> = { red: [184, 66, 44], wood: [104, 80, 60], white: [232, 228, 216], gold: [214, 172, 72], black: [52, 48, 46] };
const PLINTH = tone(MATERIAL.blocks, [176, 170, 158]);
const GRAVEL = tone(MATERIAL.terrace, [222, 218, 206]);
// The floors of courts: white gravel in Japan, and brick or beaten earth in Vietnam.
const FLOORS = { gravel: GRAVEL, brick: tone(MATERIAL.terrace, [150, 114, 92]), earth: tone(MATERIAL.terrace, [164, 146, 116]) };
const BEAMS = tone(MATERIAL.plain, [70, 54, 44]);
const STONE = tone(MATERIAL.blocks, [150, 146, 136]);
const WATER = { ...S.water, colour: [72, 112, 116] as Colour };
const GOLD = S.gold;

/** Columns with the wall between them: posts of the colour of the walls before white plaster or dark boards. */
function body(walls: Walls, bay: number, high: number): Surface {
  if (walls === 'white') return patterned(tone(MATERIAL.plain, WALLS.white), MATERIAL.timber, bay, high);
  if (walls === 'gold' || walls === 'black') return tone(MATERIAL.plain, WALLS[walls]);
  return { material: MATERIAL.colonnade, colour: WALLS[walls], a: bay, b: high };
}

/**
 * A Japanese roof over a box `width` by `depth`: long eaves that hang far out and lift a little at the corners, and above
 * them a hip (yosemune), a hip with a gable on top (irimoya), a pyramid (hogyo) or a plain gable (kirizuma).
 */
export function wafu(out: Solids, x: number, y: number, width: number, depth: number, low: number, rise: number, form: 'irimoya' | 'hip' | 'pyramid' | 'gable', cover: Surface, over = Math.min(4.5, Math.min(width, depth) * 0.22)): void {
  const ends = tone(MATERIAL.plain, [Math.round(cover.colour[0] * 0.8), Math.round(cover.colour[1] * 0.8), Math.round(cover.colour[2] * 0.8)] as Colour);
  if (form === 'gable') {
    // Along the longer side, with eaves on all four sides.
    if (width >= depth) out.gableAcross(x, y, width, depth, low, rise, cover, BEAMS, over);
    else out.gable(x, y, width, depth, low, rise, cover, BEAMS, over);
    return;
  }
  // The eaves: a shallow skirt from the edge, lifted at the corners, to a ring a little inside the walls.
  const [w, d] = [width / 2 + over, depth / 2 + over];
  const lift = over * 0.3;
  const edge: [number, number, number][] = [[-w, -d, lift], [0, -d, 0], [w, -d, lift], [w, 0, 0], [w, d, lift], [0, d, 0], [-w, d, lift], [-w, 0, 0]];
  const pull = Math.min(width, depth) * 0.12;
  const [kw, kd] = [width / 2 - pull, depth / 2 - pull];
  const ring: Flat[] = [[-kw, -kd], [0, -kd], [kw, -kd], [kw, 0], [kw, kd], [0, kd], [-kw, kd], [-kw, 0]];
  const bend = low + rise * 0.28;
  const drop = low - over * 0.42;
  edge.forEach(([ex, ey, up], i) => {
    const j = (i + 1) % edge.length;
    const [fx, fy, fu] = edge[j]!;
    out.quad([x + ex, y + ey, drop + up], [x + fx, y + fy, drop + fu], [x + ring[j]![0], y + ring[j]![1], bend], [x + ring[i]![0], y + ring[i]![1], bend], cover);
  });
  // The underside of the eaves is dark, so the roof reads as hanging out.
  out.lid(rectangle(x, y, 2 * w, 2 * d).reverse() as Flat[], drop - 0.05, BEAMS);
  const top = low + rise;
  if (form === 'hip' || form === 'pyramid') {
    out.hip(x, y, 2 * kw, 2 * kd, bend, top - bend, cover, 0);
    const length = form === 'pyramid' ? 0 : Math.abs(2 * (kw - kd));
    if (length > 0.5) out.box(x, y, kw > kd ? length + 0.8 : 1, kw > kd ? 1 : length + 0.8, top - 0.2, top + 0.8, ends);
    else out.round(x, y, top - 0.3, top + 1.6, 0.7, 0.2, GOLD, 8);
    return;
  }
  // Irimoya: a hip up to a third of the way, then a gable with its upright ends.
  const middle = bend + (top - bend) * 0.42;
  const along = kw >= kd;
  const [gw, gd] = along ? [kw * 0.82, kd * 0.62] : [kw * 0.62, kd * 0.82];
  const lower = rectangle(x, y, 2 * kw, 2 * kd);
  const upper = rectangle(x, y, 2 * gw, 2 * gd);
  lower.forEach((from, i) => {
    const j = (i + 1) % 4;
    out.quad([...from, bend], [...lower[j]!, bend], [...upper[j]!, middle], [...upper[i]!, middle], cover);
  });
  if (along) out.gableAcross(x, y, 2 * gw, 2 * gd, middle, top - middle, cover, ends, 0.4);
  else out.gable(x, y, 2 * gw, 2 * gd, middle, top - middle, cover, ends, 0.4);
  out.box(x, y, along ? 2 * gw + 1 : 1, along ? 1 : 2 * gd + 1, top - 0.2, top + 0.8, ends);
}

/**
 * A hall of a temple, a shrine or the palace: a stone floor, the body of posts and walls, and one great roof, or a skirt
 * roof (mokoshi) around it below the great one. `storeys` stacks smaller floors under their own eaves, as the gold and
 * silver pavilions and the great gates have them, and a gate is open on the ground. `stage` is a deck on tall posts
 * before its front, as at Kiyomizu.
 */
export function kondo(out: Solids, shape: Of<'kondo'>, look: Look): void {
  const { width, depth, height, roof = 'irimoya', cover = 'tiles', walls = 'red', base = 1, skirt, storeys = 1, gate, stage, colours } = shape;
  out.box(0, 0, width + 2, depth + 2, -2, base, PLINTH);
  if (look === 'ruin') {
    // The foundation stones of the posts on a bare platform.
    for (let i = -2; i <= 2; i++) for (let j = -1; j <= 1; j++) out.box((i * width) / 5.5, (j * depth) / 3.5, 1.2, 1.2, base, base + 0.4, STONE);
    return;
  }
  const roofs = COVERS[cover];
  const total = height - base;
  const rise = total * (roof === 'pyramid' ? 0.42 : roof === 'gable' ? 0.32 : 0.4) / Math.max(1, storeys * 0.7);
  const level = (total - rise) / storeys;
  let [w, d] = [width, depth];
  for (let i = 0; i < storeys; i++) {
    const low = base + i * level;
    const high = low + level;
    // Each floor of a pavilion may have its own walls: gold above, plain wood below.
    const own = colours?.[i] ?? walls;
    const last = i === storeys - 1;
    const wall = body(own, Math.max(2.2, w / Math.max(3, Math.round(w / 4))), level);
    if (gate && i === 0) {
      // A gate: posts on the ground, the way through open between them.
      const posts = Math.max(3, Math.round(w / 5)) + 1;
      for (let k = 0; k < posts; k++) for (const side of [-1, 1]) out.box(-w / 2 + (k * w) / (posts - 1), (side * d) / 2.6, 0.7, 0.7, base, high, tone(MATERIAL.plain, WALLS[own]));
      out.box(0, 0, w, d * 0.84, high - level * 0.22, high, BEAMS);
    } else if (skirt && i === 0) {
      const eave = low + level * 0.5;
      out.box(0, 0, w, d, low, eave, wall, null);
      wafu(out, 0, 0, w, d, eave, level * 0.18, 'hip', roofs, Math.min(3, Math.min(w, d) * 0.14));
      out.box(0, 0, w * 0.8, d * 0.8, eave, high, wall, null);
      [w, d] = [w * 0.8, d * 0.8];
    } else {
      out.box(0, 0, w, d, low, high, wall, null);
    }
    if (!last) {
      // The eaves of this floor and a balcony under the next.
      wafu(out, 0, 0, w, d, high - level * 0.12, level * 0.22, 'hip', roofs, Math.min(2.6, Math.min(w, d) * 0.16));
      [w, d] = [w * 0.86, d * 0.86];
    } else {
      out.box(0, 0, w + 0.3, d + 0.3, high - 0.8, high, BEAMS, null);
      wafu(out, 0, 0, w, d, high, rise, roof, roofs);
    }
  }
  if (cover === 'gold') {
    // A phoenix of gilt bronze on the ridge.
    out.round(0, 0, height, height + 1.6, 0.5, 0.2, GOLD, 6);
  }
  if (stage) {
    // Posts in a grid down to the slope below, and the deck on them.
    const [wide, deep, drop] = stage;
    const y0 = depth / 2 + 1 + deep / 2;
    out.box(0, y0, wide, deep, base - 0.4, base, tone(MATERIAL.plain, [150, 120, 92]));
    for (let i = 0; i < 6; i++) for (let j = 0; j < 4; j++) out.box(-wide / 2 + 0.5 + (i * (wide - 1)) / 5, y0 - deep / 2 + 0.5 + (j * (deep - 1)) / 3, 0.8, 0.8, base - drop, base - 0.4, BEAMS);
  }
}

/** A pagoda of wood, square, with a roof over each storey that shrinks towards the top, and the spire of rings (sorin). */
export function tou(out: Solids, { side, height, storeys, walls = 'wood', cover = 'tiles' }: Of<'tou'>, look: Look): void {
  const roofs = COVERS[cover];
  out.box(0, 0, side + 3, side + 3, -2, 1.2, PLINTH);
  const spire = height * 0.24;
  const step = (height - spire - 1.2) / storeys;
  const shown = look === 'ruin' ? 0 : storeys;
  for (let i = 0; i < shown; i++) {
    const share = 1 - 0.36 * (i / Math.max(1, storeys - 1));
    const s = side * share;
    const low = 1.2 + i * step;
    out.box(0, 0, s, s, low, low + step * 0.62, body(walls, s / 3, step * 0.62), null);
    // Brackets under the eaves, then the eaves that spread far beyond the storey.
    out.box(0, 0, s + 1.2, s + 1.2, low + step * 0.55, low + step * 0.66, BEAMS, null);
    wafu(out, 0, 0, s, s, low + step * 0.66, step * (i === storeys - 1 ? 0.5 : 0.3), 'pyramid', roofs, s * 0.42);
  }
  if (look === 'ruin') return;
  const top = 1.2 + storeys * step;
  out.round(0, 0, top - step * 0.1, height, 0.45, 0.25, S.bronze, 8);
  for (let k = 0; k < 9; k++) {
    const z = top + spire * 0.12 + (k * spire * 0.62) / 9;
    out.round(0, 0, z, z + 0.3, 1.1, 1.1, S.bronze, 10);
  }
}

/** The gate of a shrine: two posts, a beam between them and the upper beam with its ends turned up. */
export function otorii(out: Solids, { width, height, colour = 'red' }: Of<'otorii'>): void {
  const paint = colour === 'stone' ? STONE : colour === 'wood' ? tone(MATERIAL.plain, WALLS.wood) : tone(MATERIAL.plain, WALLS.red);
  const r = Math.max(0.35, height / 22);
  for (const side of [-1, 1]) out.round((side * width) / 2, 0, -1, height * 0.9, r * 1.1, r, paint, 10).box((side * width) / 2, 0, r * 2.6, r * 2.6, -1, 0.8, BEAMS);
  out.box(0, 0, width + r * 4, r * 1.2, height * 0.72, height * 0.72 + r * 1.6, paint);
  const span = width / 2 + r * 5;
  // The upper beam, black on top, rising to its ends.
  out.quad([-span, -r, height], [span, -r, height], [span * 0.3, -r, height * 0.95], [-span * 0.3, -r, height * 0.95], BEAMS);
  out.box(0, 0, width + r * 6, r * 1.6, height * 0.88, height * 0.95, paint);
  out.box(0, 0, span * 0.6, r * 1.8, height * 0.95, height * 1.0, BEAMS);
  for (const side of [-1, 1]) out.box((side * span * 0.8), 0, span * 0.4, r * 1.8, height * 0.96, height, BEAMS);
}

/** The keep of a castle: a base of stones that leans back, and storeys of white plaster, each under its own roof. */
export function tenshukaku(out: Solids, { width, depth, height, base, storeys, walls = 'white', cover = 'tiles' }: Of<'tenshukaku'>, look: Look): void {
  // The stone base, battered in.
  const [foot, head] = [rectangle(0, 0, width + base * 0.5, depth + base * 0.5), rectangle(0, 0, width, depth)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    out.quad([...from, -2], [...foot[j]!, -2], [...head[j]!, base], [...head[i]!, base], STONE);
  });
  out.lid(head, base, STONE);
  if (look === 'ruin') return;
  const roofs = COVERS[cover];
  const step = (height - base) / (storeys + 0.6);
  let [w, d] = [width, depth];
  for (let i = 0; i < storeys; i++) {
    const low = base + i * step;
    out.box(0, 0, w, d, low, low + step * 0.75, patterned(tone(MATERIAL.plain, WALLS[walls]), MATERIAL.windows, 3, step * 0.75), null);
    const last = i === storeys - 1;
    wafu(out, 0, 0, w, d, low + step * 0.75, last ? step * 0.85 : step * 0.3, last ? 'irimoya' : 'hip', roofs, Math.min(2.4, Math.min(w, d) * 0.18));
    [w, d] = [w * 0.8, d * 0.8];
  }
}

/**
 * A mansion of the Heian court (shinden-zukuri) on its block: the main hall facing south over a garden with a pond, halls
 * to the east, west and north joined by roofed corridors, two corridors running south to pavilions by the pond, and an
 * earthen wall around it all.
 */
export function shinden(out: Solids, { width, depth, height, cover = 'bark', pond = true }: Of<'shinden'>, look: Look): void {
  const roofs = COVERS[cover];
  const wall = tone(MATERIAL.plain, [212, 196, 162]);
  // The earthen wall with its cap of tiles, open in the east for the gate.
  for (const [x, y, w, d] of [[0, -depth / 2, width, 1.4], [-width / 2, 0, 1.4, depth], [0, depth / 2, width, 1.4]] as const) {
    out.box(x, y, w, d, -1, 2.6, wall).box(x, y, w + 0.6, d + 0.6, 2.6, 3, COVERS.tiles);
  }
  for (const y of [-depth * 0.3, depth * 0.3]) out.box(width / 2, y, 1.4, depth * 0.36, -1, 2.6, wall).box(width / 2, y, 2, depth * 0.36 + 0.6, 2.6, 3, COVERS.tiles);
  if (look === 'ruin') return;
  const hall = (x: number, y: number, w: number, d: number, high: number) => {
    out.box(x, y, w, d, -1, 1.2, BEAMS);
    out.box(x, y, w, d, 1.2, high * 0.55, patterned(tone(MATERIAL.plain, WALLS.wood), MATERIAL.colonnade, 2.8, high * 0.5), null);
    wafu(out, x, y, w, d, high * 0.55, high * 0.45, 'irimoya', roofs, 1.6);
  };
  // The main hall faces south, which is the front of the block.
  const main: Flat = [0, depth * 0.08];
  hall(main[0], main[1], width * 0.26, depth * 0.17, height);
  hall(0, depth * 0.32, width * 0.22, depth * 0.12, height * 0.85);
  hall(-width * 0.3, depth * 0.1, width * 0.12, depth * 0.2, height * 0.85);
  hall(width * 0.3, depth * 0.1, width * 0.12, depth * 0.2, height * 0.85);
  // The corridors between the halls, and those to the pond.
  const corridor = (x: number, y: number, w: number, d: number) => {
    out.box(x, y, w, d, -1, 3, patterned(tone(MATERIAL.plain, WALLS.wood), MATERIAL.colonnade, 2.5, 2.6), null);
    wafu(out, x, y, w, d, 3, 1.2, 'gable', roofs, 0.6);
  };
  corridor(-width * 0.19, depth * 0.1, width * 0.1, 3);
  corridor(width * 0.19, depth * 0.1, width * 0.1, 3);
  corridor(0, depth * 0.22, 3, depth * 0.06);
  for (const side of [-1, 1]) {
    corridor(side * width * 0.3, -depth * 0.1, 3, depth * 0.2);
    hall(side * width * 0.3, -depth * 0.25, width * 0.08, depth * 0.07, height * 0.6);
  }
  // The court of white sand before the hall, and the pond with its island beyond it.
  out.box(0, -depth * 0.06, width * 0.5, depth * 0.1, -1, 0.15, GRAVEL);
  if (pond) {
    out.box(0, -depth * 0.3, width * 0.46, depth * 0.24, -1, 0.1, WATER);
    out.box(-width * 0.04, -depth * 0.3, width * 0.1, depth * 0.06, -1, 0.5, S.grass);
  }
}

/** Roofed corridors (kairo) around a court of white gravel, with a gate in the middle of the front and the back. */
export function kairo(out: Solids, { width, depth, height, walls = 'red', cover = 'tiles', floor = 'gravel' }: Of<'kairo'>, look: Look): void {
  const roofs = COVERS[cover];
  const wide = Math.max(4, Math.min(width, depth) * 0.06);
  out.box(0, 0, width - 2 * wide, depth - 2 * wide, -1, 0.15, FLOORS[floor]);
  const sides: [number, number, number, number][] = [
    [0, -depth / 2 + wide / 2, width, wide], [0, depth / 2 - wide / 2, width, wide],
    [-width / 2 + wide / 2, 0, wide, depth - 2 * wide], [width / 2 - wide / 2, 0, wide, depth - 2 * wide],
  ];
  for (const [x, y, w, d] of sides) {
    out.box(x, y, w, d, -1, 0.6, PLINTH);
    if (look === 'ruin') continue;
    out.box(x, y, w, d, 0.6, height * 0.6, body(walls, 3, height * 0.55), null);
    wafu(out, x, y, w, d, height * 0.6, height * 0.4, 'gable', roofs, 1.2);
  }
}

/** A white tower like a candle on a block of offices, with a round room for visitors near its top. */
export function candle(out: Solids, { width, depth, height, base }: Of<'candle'>): void {
  const white: Surface = tone(MATERIAL.plain, [236, 234, 228]);
  out.box(0, 0, width, depth, -2, base, patterned(tone(MATERIAL.plain, [214, 210, 200]), MATERIAL.flats, 3.6, 3.4), S.concrete);
  const tower = height - base;
  const r = Math.min(width, depth) * 0.14;
  out.round(0, 0, base, base + tower * 0.62, r, r * 0.62, white, 20);
  out.round(0, 0, base + tower * 0.62, base + tower * 0.7, r * 1.25, r * 1.25, patterned(white, MATERIAL.glass, 2, 2.4), 20);
  out.disc(0, 0, base + tower * 0.7, r * 1.25, white, 20);
  out.round(0, 0, base + tower * 0.7, height, r * 0.45, 0.2, white, 16);
}
