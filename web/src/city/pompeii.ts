// Solids for Pompeii and the towns under Vesuvius: houses and public buildings around their courts. landmarks.ts calls them.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Court = readonly [x: number, y: number, width: number, depth: number];

/** Rubble of lava and tuff with some plaster left on it, as the walls stand since they were dug out. */
const RUBBLE: Surface = { material: MATERIAL.blocks, colour: [158, 138, 116] };
const FLOOR: Surface = { ...S.paving, colour: [186, 174, 154] };
const WALLS: Record<'plaster' | 'red' | 'tuff', Surface> = {
  plaster: { ...S.plaster, colour: [226, 212, 184] }, red: { ...S.plaster, colour: [168, 82, 62] }, tuff: { ...S.tuff, colour: [190, 172, 138] },
};
/** How steeply the roofs rise from every eave, and how far in from it at most, in metres. */
const [PITCH, REACH] = [0.32, 5];

/**
 * Rooms under tiled roofs around open courts: `atria` with a pool under the opening of the roof, `gardens` between columns, and
 * paved `yards` between columns. The roofs rise from the walls and from every court. As a ruin its walls stand without roofs,
 * with the columns of the courts. As a `floor` only the courts are drawn, where the map has the walls themselves.
 */
export function domus(out: Solids, shape: Of<'domus'>, look: Look, seed: number): void {
  const { width, depth, height, atria = [], gardens = [], yards = [], colour = 'plaster', upper } = shape;
  const courts = [...atria, ...gardens, ...yards] as Court[];
  const xs = cuts(-width / 2, width / 2, courts.map(([x, , w]) => [x - w / 2, x + w / 2]));
  const ys = cuts(-depth / 2, depth / 2, courts.map(([, y, , d]) => [y - d / 2, y + d / 2]));
  const open = (x: number, y: number) => courts.some(([a, b, w, d]) => Math.abs(x - a) < w / 2 && Math.abs(y - b) < d / 2);
  const ruin = look === 'ruin' || look === 'floor';
  const wall = ruin ? RUBBLE : WALLS[colour];

  for (const [x, y, w, d] of [...gardens, ...yards]) {
    const planted = (gardens as readonly Court[]).some((g) => g[0] === x && g[1] === y);
    out.lid(rectangle(x, y, w, d), 0.25, planted ? S.grass : FLOOR);
  }
  for (const [x, y, w, d] of atria) {
    out.lid(rectangle(x, y, w, d), 0.2, FLOOR).lid(rectangle(x, y, w * 0.55, d * 0.55), 0.3, ruin ? S.dark : S.water);
  }
  if (look === 'floor') return columns(out, shape, dice(seed));
  if (ruin) return roofless(out, shape, xs, ys, open, seed);

  const outer = rectangle(0, 0, width, depth);
  const face = patterned(wall, MATERIAL.windows, 5, Math.max(4, height * 0.7));
  outer.forEach((from, i) => out.wall(from, outer[(i + 1) % 4]!, -3, height, face));
  for (const [x, y, w, d] of courts) {
    // Seen from inside the court: a row of columns before the shade of the porch, or the plain wall of an atrium.
    const ring = rectangle(x, y, w, d);
    const inside = (atria as readonly Court[]).some((a) => a[0] === x && a[1] === y) ? { ...S.dark, colour: [120, 88, 70] as const } : patterned(WALLS.plaster, MATERIAL.colonnade, 2.8, height * 0.86);
    ring.forEach((from, i) => out.wall(ring[(i + 1) % 4]!, from, 0, height, inside));
  }
  const top = (x: number, y: number) => {
    let away = Math.min(x + width / 2, width / 2 - x, y + depth / 2, depth / 2 - y);
    for (const [a, b, w, d] of courts) away = Math.min(away, Math.max(Math.abs(x - a) - w / 2, Math.abs(y - b) - d / 2, 0));
    return height + Math.min(away, REACH) * PITCH;
  };
  for (let i = 0; i + 1 < xs.length; i++) {
    for (let j = 0; j + 1 < ys.length; j++) {
      const [x0, x1, y0, y1] = [xs[i]!, xs[i + 1]!, ys[j]!, ys[j + 1]!];
      if (open((x0 + x1) / 2, (y0 + y1) / 2)) continue;
      const [a, b, c, d] = ([[x0, y0], [x1, y0], [x1, y1], [x0, y1]] as const).map(([x, y]) => [x, y, top(x, y)] as const) as [Corner, Corner, Corner, Corner];
      // Cut along the diagonal that follows the fold of the roof.
      if (Math.abs(a[2] - c[2]) > Math.abs(b[2] - d[2])) out.triangle(a, b, c, S.tiles).triangle(a, c, d, S.tiles);
      else out.triangle(a, b, d, S.tiles).triangle(b, c, d, S.tiles);
    }
  }
  if (upper) {
    const [x, y, w, d, rise] = upper;
    out.box(x, y, w, d, height, height + rise, patterned(wall, MATERIAL.windows, 3.5, 3.2), null).hip(x, y, w, d, height + rise, Math.min(w, d) * 0.16, S.tiles);
  }
}

type Corner = readonly [x: number, y: number, z: number];

/** Where the roof can fold along one axis: at every wall, and half way between two of them, or REACH from each where they are far apart. */
function cuts(from: number, to: number, spans: (readonly [number, number])[]): number[] {
  const walls = [...new Set([from, to, ...spans.flat()].filter((v) => v >= from && v <= to))].sort((a, b) => a - b);
  const out = new Set<number>(walls);
  for (let i = 0; i + 1 < walls.length; i++) {
    const [a, b] = [walls[i]!, walls[i + 1]!];
    if (b - a > 2 * REACH) out.add(a + REACH).add(b - REACH);
    else out.add((a + b) / 2);
  }
  return [...out].sort((a, b) => a - b);
}

function roofless(out: Solids, shape: Of<'domus'>, xs: number[], ys: number[], open: (x: number, y: number) => boolean, seed: number): void {
  const { width, depth, height } = shape;
  const high = Math.min(height, 6) * 0.72;
  const random = dice(seed);
  ragged(out, rectangle(0, 0, width, depth), 0, high, RUBBLE, 0.6, seed);
  // The walls between the rooms: across the wings every few metres, and along them.
  for (let i = 0; i + 1 < xs.length; i++) {
    for (let j = 0; j + 1 < ys.length; j++) {
      const [x0, x1, y0, y1] = [xs[i]!, xs[i + 1]!, ys[j]!, ys[j + 1]!];
      if (open((x0 + x1) / 2, (y0 + y1) / 2)) continue;
      const [w, d] = [x1 - x0, y1 - y0];
      const rooms = Math.max(1, Math.round(Math.max(w, d) / 6.5));
      for (let k = 0; k < rooms; k++) {
        const stands = high * (0.45 + random() * 0.55);
        if (random() < 0.12) continue;
        if (w >= d) out.box(x0 + (w * k) / rooms, (y0 + y1) / 2, 0.55, d, -1, stands, RUBBLE);
        else out.box((x0 + x1) / 2, y0 + (d * k) / rooms, w, 0.55, -1, stands, RUBBLE);
      }
    }
  }
  columns(out, shape, random);
}

/** What is left of the columns round the gardens and yards of a ruin. */
function columns(out: Solids, { height, gardens = [], yards = [] }: Of<'domus'>, random: () => number): void {
  for (const [x, y, w, d] of [...gardens, ...yards] as Court[]) {
    const [across, along] = [Math.max(2, Math.round(w / 3.2)), Math.max(2, Math.round(d / 3.2))];
    const stood = (px: number, py: number) => {
      const part = random();
      if (part > 0.12) out.column(px, py, 0.25, Math.min(height, 6) * (part > 0.4 ? 0.7 : 0.3), WALLS.plaster, 0.26);
    };
    for (let i = 0; i <= across; i++) for (const side of [-1, 1]) stood(x - w / 2 + (w * i) / across, y + (side * d) / 2);
    for (let i = 1; i < along; i++) for (const side of [-1, 1]) stood(x + (side * w) / 2, y - d / 2 + (d * i) / along);
  }
}
