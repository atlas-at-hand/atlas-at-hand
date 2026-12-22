// Solids for the buildings of Shiraz that Isfahan's do not cover: shrines under a dome shaped like a pear, wider than the drum it
// stands on (gonbad), the open pavilion over the tomb of Hafez (hafezieh), the stone house for the Quran in the court of the Old
// Friday Mosque (khoda), mansions of the 19th century with a porch of two columns under a tiled crest of three arches (emarat), the
// Quran Gate with a room above its arch (taq), and the tomb of Saadi between two porches (saadieh). landmarks.ts calls them. As ruins
// they are drawn by ruins.ts. Sizes are those of the recipe in content/shiraz/landmarks.yaml.

import { slender } from './isfahan';
import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const BRICK = plain([204, 174, 128]);
const STONE = plain([214, 204, 184]);
const PLASTER = plain([232, 222, 202]);
const CREAM = plain([236, 230, 214]);
const TILES = plain([66, 112, 150]);
const WOOD = plain([120, 88, 60]);
const COPPER = plain([112, 142, 128]);
const ROOF: Surface = { material: MATERIAL.terrace, colour: [200, 182, 148] };
/** Glazed tiles of a dome: flowers on pale blue as on the shrines, or plain turquoise, or bare brick. */
const SHELLS: Record<'floral' | 'turquoise' | 'brick', Surface> = {
  floral: { material: MATERIAL.carved, colour: [126, 168, 178], a: 1.7, b: 2.1 },
  turquoise: { material: MATERIAL.carved, colour: [70, 150, 164], a: 1.5, b: 1.8 },
  brick: BRICK,
};
/** The outline of the dome of Shiraz: height and radius as shares, from the neck over the belly to the point. */
const PEAR: Flat[] = [[0, 0.8], [0.07, 0.88], [0.17, 0.96], [0.3, 1], [0.43, 0.97], [0.56, 0.86], [0.68, 0.68], [0.79, 0.47], [0.89, 0.25], [0.96, 0.1], [1, 0.02]];

/** A dome like a pear on a slimmer drum. `diameter` is that of its belly. */
export function pear(out: Solids, x: number, y: number, low: number, diameter: number, top: number, glaze: keyof typeof SHELLS = 'floral'): void {
  const r = diameter / 2;
  const rise = Math.min(diameter * 1.02, (top - low) * 0.76);
  const springs = top - rise;
  const band = Math.max(low, springs - Math.min(2, (springs - low) * 0.4));
  out.round(x, y, low - 1, band, r * 0.84, r * 0.8, glaze === 'brick' ? BRICK : TILES, 24);
  out.round(x, y, band, springs, r * 0.8, r * 0.8, CREAM, 24);
  PEAR.slice(1).forEach(([z, wide], i) => {
    const [z0, wide0] = PEAR[i]!;
    out.round(x, y, springs + rise * z0, springs + rise * z, r * wide0, r * wide, SHELLS[glaze], 24);
  });
  out.round(x, y, top - 0.2, top + Math.max(1, diameter * 0.09), 0.2, 0.05, S.gold, 6);
}

/** A shrine: a hall of brick under a dome like a pear, behind a porch of columns, with short minarets on its front if it has them. */
export function gonbad(out: Solids, { width, depth, height, dome, porch, minarets = [] }: Of<'gonbad'>): void {
  const [ahead, columns] = porch ?? [0, 0];
  const front = depth / 2 - ahead;
  const y = (front - depth / 2) / 2;
  out.box(0, y, width, depth - ahead, -3, height, patterned(BRICK, MATERIAL.arcade, 4.6, Math.min(height * 0.9, 7)), ROOF);
  if (columns > 0) {
    out.box(0, front + ahead / 2, width, ahead, -3, 0.8, S.marble);
    for (let i = 0; i < columns; i++) out.column(-width / 2 + (width * (i + 0.5)) / columns, front + ahead - 0.9, 0.8, height - 2.2, WOOD, 0.36);
    // The porch's flat roof and the tiled band over it.
    out.box(0, front + ahead / 2, width + 0.6, ahead + 0.6, height - 1.4, height + 0.6, TILES, ROOF);
  }
  const [dx, dy] = dome.at ?? [0, y];
  pear(out, dx, dy, height, dome.diameter, dome.top, dome.glaze);
  for (const { at: [mx, my], height: tall } of minarets) slender(out, mx, my, height - 1, tall, 'blue');
}

/** The tomb of Hafez: steps in a ring, tall stone columns and a roof of copper like the hat of a dervish. With four columns the roof is a tiled dome. */
export function hafezieh(out: Solids, { diameter, column, height, columns = 8 }: Of<'hafezieh'>): void {
  const r = diameter / 2;
  const steps = columns >= 8 ? 5 : 3;
  for (let i = 0; i < steps; i++) out.round(0, 0, i ? 0.2 * i : -2, 0.2 * (i + 1), r * (1 - i * 0.06), r * (1 - i * 0.06), STONE, 32).disc(0, 0, 0.2 * (i + 1), r * (1 - i * 0.06), STONE, 32);
  const floor = 0.2 * steps;
  const ring = r * (1 - steps * 0.06) - 0.5;
  for (const [x, y] of circle(0, 0, ring, columns)) out.column(x, y, floor, column, STONE, Math.max(0.24, column / 26));
  out.box(0, 0, 0.9, 2.1, floor, floor + 0.7, S.marble);
  const low = floor + column;
  out.round(0, 0, low, low + 0.9, ring + 0.5, ring + 0.5, STONE, 32).disc(0, 0, low, ring + 0.5, TILES, 32);
  const rise = height - low - 0.9;
  // The hat: a flat brim, a steep crown of folds and a knob.
  const hat: Flat[] = columns >= 8 ? [[0, 1.12], [0.12, 0.98], [0.3, 0.86], [0.55, 0.7], [0.78, 0.46], [0.93, 0.2], [1, 0.03]] : [[0, 1], [0.3, 0.98], [0.55, 0.84], [0.78, 0.56], [0.93, 0.24], [1, 0.03]];
  const shell = columns >= 8 ? { ...COPPER, material: MATERIAL.bands } : SHELLS.turquoise;
  hat.slice(1).forEach(([z, wide], i) => {
    const [z0, wide0] = hat[i]!;
    out.round(0, 0, low + 0.9 + rise * z0, low + 0.9 + rise * z, (ring + 0.5) * wide0, (ring + 0.5) * wide, shell, columns >= 8 ? 16 : 24);
  });
}

/** The house for the Quran: a small room behind porches of stone columns on all sides, between four stout round towers. */
export function khoda(out: Solids, { width, depth, height, tower }: Of<'khoda'>): void {
  const r = tower / 2;
  out.box(0, 0, width, depth, -2, 1, STONE);
  out.box(0, 0, width - 5, depth - 5, 1, height - 0.6, patterned(STONE, MATERIAL.blocks, 1, 1), null);
  const [x, y] = [width / 2 - r, depth / 2 - r];
  for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) out.round(sx * x, sy * y, -2, height, r, r * 0.96, patterned(STONE, MATERIAL.blocks, 1, 0.7), 16).disc(sx * x, sy * y, height, r * 0.96, STONE, 16);
  for (const side of [-1, 1]) {
    for (let i = 0; i < 3; i++) {
      const t = (i - 1) * 0.26;
      out.column(width * t, side * (depth / 2 - 0.7), 1, height - 2.4, STONE, 0.3);
      out.column(side * (width / 2 - 0.7), depth * t, 1, height - 2.4, STONE, 0.3);
    }
  }
  // The band of writing on tiles that runs around the top.
  out.box(0, 0, width - 0.4, depth - 0.4, height - 1.4, height - 0.3, TILES, ROOF);
}

/**
 * A mansion of the 19th century: rows of tall windows, and in the middle a deep porch on `columns` tall columns under a crest of three arches
 * covered with painted tiles, where `crest` is its height. Small round-topped crests stand at both ends if it is wide.
 */
export function emarat(out: Solids, { width, depth, height, porch: [open, ahead, columns], crest = 0, colour = 'brick' }: Of<'emarat'>): void {
  const wall = colour === 'plaster' ? PLASTER : BRICK;
  const face = patterned(wall, MATERIAL.windows, 3.2, Math.max(3.4, height / 2));
  const front = depth / 2;
  out.box(0, -ahead / 2, width, depth - ahead, -2, height, face, ROOF);
  for (const side of [-1, 1]) out.box((side * (open + width)) / 4, front - ahead / 2, (width - open) / 2, ahead, -2, height, face, ROOF);
  out.box(0, front - ahead / 2, open, ahead, -2, 1.2, STONE);
  for (let i = 0; i < columns; i++) out.column(-open / 2 + (open * (i + 1)) / (columns + 1), front - 0.8, 1.2, height - 2.4, STONE, Math.min(0.5, height / 22));
  out.box(0, front - ahead / 2, open, ahead, height - 1.2, height, WOOD, ROOF);
  if (crest <= 0) return;
  arched(out, 0, front - 0.3, open * 0.72, height, crest);
  for (const side of [-1, 1]) {
    arched(out, side * open * 0.52, front - 0.3, open * 0.34, height, crest * 0.55);
    if (width > open * 2.2) arched(out, side * (width / 2 - open * 0.3), front - 0.3, open * 0.5, height, crest * 0.6);
  }
}

/** A half round of painted tiles that stands on the edge of a roof, seen from both sides. */
function arched(out: Solids, x: number, y: number, wide: number, low: number, high: number): void {
  const ring = Array.from({ length: 11 }, (_, i) => [x - Math.cos((Math.PI * i) / 10) * (wide / 2), low + Math.sin((Math.PI * i) / 10) * high] as const);
  for (let i = 0; i + 1 < ring.length; i++) {
    const [[x0, z0], [x1, z1]] = [ring[i]!, ring[i + 1]!];
    const tiles = { ...TILES, material: MATERIAL.carved, a: 1, b: 1 };
    out.quad([x1, y, low], [x0, y, low], [x0, y, z0], [x1, y, z1], tiles);
    out.quad([x0, y - 0.6, low], [x1, y - 0.6, low], [x1, y - 0.6, z1], [x0, y - 0.6, z0], BRICK);
    out.quad([x0, y, z0], [x0, y - 0.6, z0], [x1, y - 0.6, z1], [x1, y, z1], CREAM);
  }
}

/** The gate at the gorge: a tall pointed arch over the road between two piers with a small door in each, and a room for the Quran above it. */
export function taq(out: Solids, { width, depth, height, arch: [open, tall], room = 0 }: Of<'taq'>): void {
  const pier = (width - open) / 2;
  const low = height - room;
  for (const side of [-1, 1]) {
    out.box((side * (open + pier)) / 2, 0, pier, depth, -3, low, patterned(BRICK, MATERIAL.recessed, pier * 0.8, low * 0.45), ROOF);
  }
  // The arch as steps that close to a point.
  const at = (t: number) => tall * (0.62 + 0.38 * Math.sin((Math.PI / 2) * t ** 0.8));
  const parts = 6;
  for (const side of [-1, 1]) {
    for (let i = 0; i < parts; i++) {
      const [x0, x1] = [open / 2 - (open / 2) * (i / parts), open / 2 - (open / 2) * ((i + 1) / parts)];
      out.box((side * (x0 + x1)) / 2, 0, x0 - x1, depth, at((i + 0.5) / parts), low, BRICK, ROOF);
    }
  }
  if (room <= 0) return;
  out.box(0, 0, width * 0.94, depth * 0.86, low, height, patterned(BRICK, MATERIAL.arcade, width / 9, room * 0.86), ROOF);
  out.box(0, 0, width * 0.94 + 0.3, depth * 0.86 + 0.3, height - 0.5, height - 0.1, TILES, null);
}

/** The tomb of Saadi: a cube of pale stone with a turquoise dome on eight sides inside, where two porches of square stone pillars meet, one along the front and one to the left. */
export function saadieh(out: Solids, { width, depth, height, span, porch }: Of<'saadieh'>): void {
  const side = span + 5;
  const [x, y] = [width / 2 - side / 2, depth / 2 - side / 2 - 2];
  const low = porch * 1.05;
  out.box(x, y, side, side, -2, height * 0.62, STONE, ROOF);
  out.prism(circle(x, y, span / 2 + 0.5, 8), height * 0.62, height * 0.68, CREAM);
  out.dome(x, y, height * 0.68, span / 2, height * 0.32, SHELLS.turquoise);
  // The tall front porch before the cube, and the lower gallery that runs off from it.
  out.box(x, y + side / 2 + 1.4, side, 3, height * 0.55, height * 0.62, STONE, ROOF);
  for (let i = 0; i < 4; i++) out.box(x - side / 2 + 1 + ((side - 2) * i) / 3, y + side / 2 + 2, 0.8, 0.8, -1, height * 0.55, plain([126, 84, 72]));
  const long = width - side;
  const middle = -width / 2 + long / 2;
  out.box(middle, y, long, 6, low - 0.9, low, STONE, ROOF);
  out.lid(rectangle(middle, y, long, 6.4), 0.4, S.paving);
  const count = Math.max(2, Math.round(long / 4.2));
  for (let i = 0; i < count; i++) out.box(-width / 2 + (long * (i + 0.5)) / count, y + 2.6, 0.7, 0.7, -1, low - 0.9, plain([126, 84, 72]));
  out.wall([-width / 2 + long, y - 3], [-width / 2, y - 3], -1, low, STONE).wall([-width / 2, y - 3], [-width / 2 + long, y - 3], -1, low, STONE);
}
