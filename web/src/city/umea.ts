// Umeå's own landmarks: a Sami kåta, a long house of the Bronze Age, timber sheds and a timber bell tower.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** Birch bark and turf over the poles of a kåta, grey brown with moss. */
const TURF: Surface = { material: MATERIAL.grass, colour: [98, 100, 74] };
/** Weathered timber, and a roof of thatch or bark. */
const TIMBER: Surface = { material: MATERIAL.timber, colour: [118, 96, 72] };
const THATCH: Surface = { material: MATERIAL.thatch, colour: [96, 84, 62] };
/** Boards painted falu red, or left to weather grey, under roofs of boards and shingles. */
const RED_BOARDS: Surface = { material: MATERIAL.timber, colour: [128, 52, 40] };
const GREY_BOARDS: Surface = { material: MATERIAL.timber, colour: [112, 104, 94] };
const BOARD_ROOF: Surface = { material: MATERIAL.timber, colour: [84, 76, 68] };

/** A kåta, the Sami hut: a low cone of turf and bark over curved poles, `width` across, with the smoke hole at its top. */
export function kata(out: Solids, { width, depth, height }: Of<'kata'>): void {
  const r = Math.min(width, depth) / 2;
  out.round(0, 0, -1, height * 0.35, r, r * 0.86, TURF, 12);
  out.round(0, 0, height * 0.35, height, r * 0.86, r * 0.12, TURF, 12);
  out.round(0, 0, height - 0.2, height + 0.4, r * 0.12, r * 0.08, S.wood, 6);
}

/** A long house of timber posts and wattle, its roof of thatch running down low over the walls. */
export function longhouse(out: Solids, { width, depth, height }: Of<'longhouse'>): void {
  const eaves = height * 0.36;
  out.box(0, 0, width, depth, -2, eaves, TIMBER, null);
  if (width > depth) out.gableAcross(0, 0, width, depth, eaves, height - eaves, THATCH, TIMBER, 0.8);
  else out.gable(0, 0, width, depth, eaves, height - eaves, THATCH, TIMBER, 0.8);
}

/** `count` timber sheds side by side across `width`, each `depth` long with its ridge along it: the stores of a shipyard, a
 * tar yard or a sawmill, painted red or weathered grey. */
export function barn(out: Solids, { width, depth, height, count, paint }: Of<'barn'>): void {
  const walls = paint === 'grey' ? GREY_BOARDS : RED_BOARDS;
  const n = count ?? 1;
  const one = width / n;
  const wide = one * 0.86;
  const eaves = Math.min(height * 0.6, wide * 0.55);
  for (let i = 0; i < n; i++) {
    const x = -width / 2 + one * (i + 0.5);
    out.box(x, 0, wide, depth, -2, eaves, walls, null);
    out.gable(x, 0, wide, depth, eaves, height - eaves, BOARD_ROOF, walls, 0.5);
  }
}

/** A bell tower of timber: a tapering frame clad in boards under a pyramid roof with a short spire. */
export function klockstapel(out: Solids, { width, depth, height }: Of<'klockstapel'>): void {
  const side = Math.min(width, depth);
  const body = height * 0.55;
  out.round(0, 0, -2, body, side * 0.72, side * 0.5, RED_BOARDS, 4, [45, 405]);
  out.box(0, 0, side * 0.62, side * 0.62, body, body + height * 0.15, RED_BOARDS, null);
  out.round(0, 0, body + height * 0.15, height * 0.92, side * 0.5, 0.2, BOARD_ROOF, 4, [45, 405]);
  out.round(0, 0, height * 0.92, height, 0.2, 0.05, S.wood, 4);
}
