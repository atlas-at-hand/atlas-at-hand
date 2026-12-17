// Solids for three landmarks of Lisbon that no other city has: the Tower of Belém on its bastion in the river, the
// Monument to the Discoveries shaped as the prow of a ship, and Cristo Rei on its tall portal. landmarks.ts calls them.
// Sizes are those of the recipe in content/lisbon/landmarks.yaml. The front of each looks to +y.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** The pale limestone of Lisbon, lioz, and the concrete of the 20th century. */
const LIOZ: Surface = { material: MATERIAL.blocks, colour: [226, 218, 200] };
const WHITE: Surface = { material: MATERIAL.plain, colour: [236, 232, 222] };
const CONCRETE: Surface = { material: MATERIAL.plain, colour: [214, 210, 200] };

/** Battlements shaped as shields around a ring, each a small block on its edge. */
function crenels(out: Solids, ring: readonly Flat[], z: number, stone: Surface, step = 2.2): void {
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % ring.length]!;
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const count = Math.max(1, Math.floor(long / step));
    for (let k = 0; k < count; k++) {
      const t = (k + 0.5) / count;
      out.box(from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t, 0.9, 0.9, z, z + 1.3, stone);
    }
  });
}

/** A watch turret hung on a corner, under a ribbed dome. */
function turret(out: Solids, x: number, y: number, low: number, high: number, stone: Surface): void {
  out.round(x, y, low, high, 1.2, 1.2, stone, 8).dome(x, y, high, 1.35, 1.5, stone, { sides: 8, rings: 3 });
}

/** The Tower of Belém: a bastion that stands out into the river at the front, and the tower at its back. */
export function belem(out: Solids, { width, depth, height, bastion: [wide, deep, high] }: Of<'belem'>): void {
  const stone = patterned(LIOZ, MATERIAL.windows, 4.5, 5.5);
  // The bastion's front has two cut corners, so that it ends as six sides.
  const y0 = -depth / 2;
  const cut = Math.min(wide, deep) * 0.28;
  const ring: Flat[] = [[-wide / 2, y0], [wide / 2, y0], [wide / 2, y0 + deep - cut], [wide / 2 - cut, y0 + deep], [-wide / 2 + cut, y0 + deep], [-wide / 2, y0 + deep - cut]];
  out.prism(ring, -6, high, LIOZ, S.paving);
  crenels(out, ring, high, LIOZ);
  for (const corner of ring.slice(2)) turret(out, corner[0] * 0.96, y0 + (corner[1] - y0) * 0.98, high - 3, high + 2.2, LIOZ);
  // The tower stands on the back of the bastion, with a loggia on its front and a lower terrace on top.
  const y = y0 + width / 2;
  out.box(0, y, width, width, -6, height - 4, stone, LIOZ);
  out.box(0, y + width / 2 + 0.6, width * 0.7, 1.4, high + 6, high + 10, patterned(LIOZ, MATERIAL.openArcade, width * 0.14, 3.5), LIOZ);
  out.box(0, y, width * 0.8, width * 0.8, height - 4, height - 0.8, stone, S.paving);
  crenels(out, rectangle(0, y, width, width), height - 4, LIOZ, 2);
  crenels(out, rectangle(0, y, width * 0.8, width * 0.8), height - 0.8, LIOZ, 2);
  for (const [x, ty] of rectangle(0, y, width - 0.6, width - 0.6)) turret(out, x, ty, height - 8, height - 2.5, LIOZ);
}

/** The Monument to the Discoveries: a tall slab with a sword on its land side, and the prow of a caravel towards the river with figures on two ramps. */
export function padrao(out: Solids, { width, depth, height }: Of<'padrao'>): void {
  const back = -depth / 2;
  const slab = Math.max(4, depth * 0.12);
  out.box(0, back + slab / 2, width * 0.42, slab, -2, height, WHITE);
  // The sword in relief on the side that looks to the land, as a cross.
  out.box(0, back - 0.4, 2.2, 0.8, height * 0.12, height * 0.86, CONCRETE).box(0, back - 0.4, width * 0.22, 0.8, height * 0.62, height * 0.67, CONCRETE);
  // The hull: the widest at the slab, narrowing to the prow, with the ramps of figures sloping down from the slab to it.
  const half = width * 0.5;
  const hull: Flat[] = [[-half * 0.45, back + slab], [half * 0.45, back + slab], [half * 0.32, back + depth * 0.62], [0, depth / 2], [-half * 0.32, back + depth * 0.62]];
  out.prism(hull, -2, height * 0.12, WHITE);
  const top = height * 0.58;
  for (const side of [-1, 1]) {
    const [a, b, c] = [[side * half * 0.45, back + slab], [side * half * 0.32, back + depth * 0.62], [0, depth / 2]] as const;
    out.quad([a[0], a[1], top], [b[0], b[1], height * 0.2], [b[0], b[1], height * 0.12], [a[0], a[1], height * 0.12], WHITE);
    out.quad([b[0], b[1], height * 0.2], [c[0], c[1], height * 0.16], [c[0], c[1], height * 0.12], [b[0], b[1], height * 0.12], WHITE);
    // The figures as a rough row along each ramp.
    for (let i = 0; i < 8; i++) {
      const t = (i + 0.5) / 8;
      const [x, y] = [a[0] + (b[0] - a[0]) * t * 0.92, a[1] + (b[1] - a[1]) * t * 0.92];
      const z = top + (height * 0.2 - top) * t;
      out.box(x * 0.82, y, 2.2, 2.2, z - 1, z + 4.5, WHITE);
    }
  }
  out.box(0, back + slab + 2, width * 0.3, 4, height * 0.12, top, WHITE, WHITE);
  out.box(0, depth / 2 - 3, 2.4, 2.4, height * 0.16, height * 0.16 + 6, WHITE);
}

/** Cristo Rei: a portal of four pillars up to its platform at `foot`, and the figure with its arms held out on top. */
export function cristo(out: Solids, { height, foot }: Of<'cristo'>): void {
  const stone = CONCRETE;
  const [wide, deep] = [foot * 0.32, foot * 0.2];
  // The pillars lean in a little, as the portal narrows to the platform.
  for (const [x, y] of rectangle(0, 0, wide - 5, deep - 4)) out.round(x, y, -3, foot - 6, 3.4, 2.6, stone, 4, [45, 405]);
  out.box(0, 0, wide * 0.8, deep, foot * 0.55, foot * 0.62, stone);
  out.box(0, 0, wide * 0.72, deep * 0.9, foot - 6, foot, patterned(stone, MATERIAL.windows, 4, 3), stone);
  out.box(0, 0, wide * 0.5, deep * 0.6, foot, foot + 4, stone);
  const figure = height - foot - 4;
  const low = foot + 4;
  // A robe that widens towards its hem, a chest, the arms across, and the head.
  out.round(0, 0, low, low + figure * 0.6, figure * 0.13, figure * 0.1, WHITE, 12);
  out.round(0, 0, low + figure * 0.6, low + figure * 0.82, figure * 0.1, figure * 0.08, WHITE, 12);
  out.box(0, 0, figure * 1.0, figure * 0.08, low + figure * 0.72, low + figure * 0.8, WHITE);
  out.round(0, 0, low + figure * 0.82, low + figure * 0.86, figure * 0.035, figure * 0.035, WHITE, 8);
  out.dome(0, 0, low + figure * 0.86, figure * 0.055, figure * 0.14, WHITE, { sides: 10, rings: 3 });
}
