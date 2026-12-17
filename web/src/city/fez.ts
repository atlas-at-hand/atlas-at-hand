// Solids for the buildings of Fez: mosques, schools and shrines under rows of green tiled roofs with a square minaret,
// palaces around a garden court, and the dye pits of the tanneries. landmarks.ts calls them. Sizes are those of the
// recipe in content/fez/landmarks.yaml.

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** Whitewashed lime plaster, the ochre of rammed earth, dressed stone, and the glazed green tiles of the roofs. */
const WALLS: Record<'white' | 'ochre' | 'stone', Surface> = {
  white: { material: MATERIAL.plain, colour: [228, 220, 202] },
  ochre: { material: MATERIAL.plain, colour: [204, 170, 124] },
  stone: { material: MATERIAL.blocks, colour: [196, 180, 150] },
};
const GREEN: Surface = { material: MATERIAL.tiles, colour: [52, 112, 84] };
const TERRACE: Surface = { material: MATERIAL.terrace, colour: [206, 194, 170] };
/** The zellij of the courts, mostly white with bands of colour, and the marble of their fountains. */
const ZELLIJ: Surface = { material: MATERIAL.terrace, colour: [214, 208, 194] };
const GARDEN: Surface = { ...S.grass, colour: [92, 116, 64] };

/** A low roof of green tiles over a rectangle: its ridge along x where `across`, else along y. */
function tiled(out: Solids, x: number, y: number, width: number, depth: number, low: number, across: boolean, ends: Surface): void {
  const rise = (across ? depth : width) * 0.36;
  if (across) out.gableAcross(x, y, width, depth, low, rise, GREEN, ends, 0.5);
  else out.gable(x, y, width, depth, low, rise, GREEN, ends, 0.5);
}

/**
 * A square minaret of the Maghreb: a shaft about five times as high as it is wide, with panels of interlaced arches
 * in its upper part and a band of green tiles, crenellations, and a small lantern under a dome and a finial.
 */
export function maghrebi(out: Solids, x: number, y: number, height: number, wall: Surface, side?: number): void {
  const s = side ?? Math.min(9, Math.max(2.6, height / 5.5));
  const top = height * 0.8;
  const panels = top * 0.55;
  out.box(x, y, s, s, -3, panels, wall, null);
  out.box(x, y, s, s, panels, top - s * 0.12, patterned(wall, MATERIAL.arcade, s / 2.2, (top - panels) * 0.6), null);
  out.box(x, y, s * 1.02, s * 1.02, top - s * 0.12, top, { ...GREEN, material: MATERIAL.plain }, TERRACE);
  // Merlons at the corners and in the middle of each side.
  const m = s * 0.16;
  for (const [mx, my] of [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, -1], [1, 0], [0, 1], [-1, 0]] as const) {
    out.box(x + mx * (s / 2 - m / 2), y + my * (s / 2 - m / 2), m, m, top, top + m * 1.3, wall);
  }
  const lantern = s * 0.38;
  const lid = top + (height - top) * 0.62;
  out.box(x, y, lantern, lantern, top, lid, patterned(wall, MATERIAL.arcade, lantern / 1.3, (lid - top) * 0.7), wall);
  out.dome(x, y, lid, lantern * 0.52, Math.max(0.4, (height - lid) * 0.55), GREEN, { sides: 8, rings: 2 });
  out.round(x, y, lid + (height - lid) * 0.5, height + s * 0.15, 0.1, 0.05, S.bronze, 4);
}

/** Walls standing in pieces, as a ruin. */
function broken(out: Solids, width: number, depth: number, height: number, wall: Surface): void {
  const ring = rectangle(0, 0, width, depth);
  const random = dice(width * 7 + depth);
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    for (let k = 0; k < 6; k++) {
      if (random() < 0.3) continue;
      const at = (t: number): Flat => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
      const [a, b, high] = [at(k / 6), at((k + 1) / 6), height * (0.3 + random() * 0.6)];
      out.wall(a, b, -2, high, wall).wall(b, a, -2, high, wall);
    }
  });
}

/**
 * A mosque, school or shrine of Fez. At the back, towards Mecca, a prayer hall of aisles that run along the back wall,
 * each under its own gabled roof of green tiles, cut by a higher nave in the middle. In front a court with galleries
 * on its sides, in a school of two storeys with the students' rooms above. The front is the side away from Mecca.
 */
export function jamaa(out: Solids, shape: Of<'jamaa'>, look: Look): void {
  const { width, depth, height, court, nave = 0, colour = 'white', roofs = 'green', minaret, pyramid, gallery } = shape;
  const wall = WALLS[colour];
  if (look === 'ruin') {
    broken(out, width, depth, height, wall);
    if (minaret) maghrebi(out, minaret.at[0], minaret.at[1], minaret.height * 0.8, wall, minaret.side);
    return;
  }
  const ring = rectangle(0, 0, width, depth);
  ring.forEach((from, i) => out.wall(from, ring[(i + 1) % 4]!, -3, height, wall));
  const green = roofs === 'green';
  // The court lies towards the front, with galleries on its sides and in front of it.
  let hallFront = depth / 2;
  if (court) {
    const [cw, cd] = court;
    const side = Math.max(2, (width - cw) / 2);
    const front = Math.min(side, Math.max(2, depth - cd - 4));
    const cy = depth / 2 - front - cd / 2;
    hallFront = cy - cd / 2;
    const high = gallery ?? height * 0.8;
    const face = patterned(wall, MATERIAL.arcade, 3.6, Math.min(high, 6));
    // The walls of the galleries that look into the court.
    const inner = rectangle(0, cy, cw, cd);
    inner.forEach((from, k) => out.wall(inner[(k + 1) % 4]!, from, 0, high, face));
    out.lid(inner, 0.3, ZELLIJ);
    out.round(0, cy, 0, 0.9, Math.min(cw, cd) * 0.08 + 0.6, Math.min(cw, cd) * 0.08 + 0.6, { ...S.marble }, 10).disc(0, cy, 0.9, Math.min(cw, cd) * 0.08 + 0.4, S.water, 10);
    for (const sign of [-1, 1]) {
      const gx = sign * (cw / 2 + side / 2);
      if (green) tiled(out, gx, cy, side, cd, high, false, wall);
      else out.lid(rectangle(gx, cy, side, cd), high, TERRACE);
    }
    const fy = depth / 2 - front / 2;
    if (green) tiled(out, 0, fy, width, front, high, true, wall);
    else out.lid(rectangle(0, fy, width, front), high, TERRACE);
  }
  // The prayer hall: aisles along the back wall under their own roofs.
  const hall = hallFront + depth / 2;
  if (hall > 1) {
    const y0 = -depth / 2;
    if (green) {
      const aisles = Math.max(1, shape.aisles ?? Math.round(hall / 6.5));
      const a = hall / aisles;
      const parts: [number, number][] = nave > 0 ? [[-width / 2, -nave / 2], [nave / 2, width / 2]] : [[-width / 2, width / 2]];
      for (let i = 0; i < aisles; i++) {
        for (const [l, r] of parts) out.gableAcross((l + r) / 2, y0 + a * (i + 0.5), r - l, a, height, a * 0.36, GREEN, wall, 0.3);
      }
      if (nave > 0) {
        out.box(0, y0 + hall / 2, nave, hall, height - 1, height + 1.6, patterned(wall, MATERIAL.arcade, nave / 2, 2), null);
        out.gable(0, y0 + hall / 2, nave, hall, height + 1.6, nave * 0.36, GREEN, wall, 0.4);
      }
    } else out.lid(rectangle(0, y0 + hall / 2, width, hall), height, TERRACE);
  }
  if (pyramid) {
    const [px, py] = pyramid.at;
    out.box(px, py, pyramid.side, pyramid.side, -2, height + 1.5, wall, null);
    out.hip(px, py, pyramid.side, pyramid.side, height + 1.5, Math.max(1, pyramid.top - height - 1.5), GREEN, 0.4);
  }
  if (minaret) maghrebi(out, minaret.at[0], minaret.at[1], minaret.height, colour === 'ochre' ? WALLS.ochre : WALLS.stone, minaret.side);
}

/**
 * A palace or a great house around a garden court, the riad: wings of one or two storeys on all sides, under flat
 * terraces or roofs of green tiles, and a garden in four beds with paths and a fountain in the middle. The trees of
 * the garden come from the geography.
 */
export function riad(out: Solids, { width, depth, height, court, colour = 'white', roofs = 'flat', pool }: Of<'riad'>, look: Look): void {
  const wall = WALLS[colour];
  if (look === 'ruin') return broken(out, width, depth, height, wall);
  const [cw, cd] = court;
  const ring = rectangle(0, 0, width, depth);
  ring.forEach((from, i) => out.wall(from, ring[(i + 1) % 4]!, -3, height, patterned(wall, MATERIAL.windows, 6, 4.2)));
  const inner = rectangle(0, 0, cw, cd);
  inner.forEach((from, k) => out.wall(inner[(k + 1) % 4]!, from, 0, height, patterned(wall, MATERIAL.arcade, 3.4, Math.min(height, 5.5))));
  const [sx, sy] = [(width - cw) / 2, (depth - cd) / 2];
  const wings: [number, number, number, number, boolean][] = [
    [0, depth / 2 - sy / 2, width, sy, true], [0, -depth / 2 + sy / 2, width, sy, true],
    [-width / 2 + sx / 2, 0, sx, cd, false], [width / 2 - sx / 2, 0, sx, cd, false],
  ];
  for (const [x, y, w, d, across] of wings) {
    if (roofs === 'green') tiled(out, x, y, w, d, height, across, wall);
    else out.lid(rectangle(x, y, w, d), height, TERRACE);
  }
  // The garden: four beds sunk a little below the paths, which cross at a fountain.
  out.lid(inner, 0.15, GARDEN);
  const path = Math.max(1.4, Math.min(cw, cd) * 0.08);
  out.lid(rectangle(0, 0, cw, path), 0.25, ZELLIJ).lid(rectangle(0, 0, path, cd), 0.25, ZELLIJ);
  if (pool) out.lid(rectangle(0, 0, cw * 0.5, cd * 0.12), 0.3, S.water);
  out.round(0, 0, 0, 0.8, path * 1.4, path * 1.4, S.marble, 12).disc(0, 0, 0.8, path * 1.2, S.water, 12);
}

/** The dye: white lime, the red of poppies, the yellow of saffron, the brown of henna and of the bark of trees, and blue. */
const DYES: readonly Colour[] = [[226, 222, 208], [226, 222, 208], [168, 72, 52], [206, 164, 64], [128, 86, 58], [152, 112, 74], [74, 96, 128], [176, 150, 112]];

/**
 * The tannery's yard of dye pits, a honeycomb of round vats of stone set in a terrace, each with its own colour: the
 * white lime pits where the hides are cleaned, and the dye pits after them.
 */
export function tannery(out: Solids, { width, depth, rows, columns }: Of<'tannery'>): void {
  out.box(0, 0, width, depth, -3, 0.4, WALLS.ochre, { material: MATERIAL.plain, colour: [176, 152, 118] });
  const [dx, dy] = [width / columns, depth / rows];
  const r = Math.min(dx, dy) * 0.42;
  const random = dice(width * 13 + depth * 3);
  for (let i = 0; i < rows; i++) {
    for (let j = 0; j < columns; j++) {
      const x = -width / 2 + dx * (j + 0.5 + (i % 2) * 0.25);
      if (x > width / 2 - r) continue;
      const y = -depth / 2 + dy * (i + 0.5);
      // The lime pits lie at one end, the dyes after them.
      const dye = j < columns * 0.3 ? DYES[random() < 0.8 ? 0 : 7]! : DYES[2 + Math.floor(random() * (DYES.length - 2))]!;
      out.round(x, y, 0.4, 0.75, r, r, { material: MATERIAL.plain, colour: [196, 176, 144] }, 8);
      out.disc(x, y, 0.62, r * 0.8, { material: MATERIAL.plain, colour: dye }, 8);
    }
  }
}
