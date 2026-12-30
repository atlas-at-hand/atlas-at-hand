// Novgorod's own landmarks: the monument to the Millennium of Russia, a bell wall and churches of logs.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const GRANITE: Surface = { ...S.travertine, colour: [150, 128, 118] };
const BRONZE: Surface = { ...S.bronze, colour: [84, 88, 74] };
const LIME: Surface = { ...S.marble, colour: [236, 232, 222] };
const IRON: Surface = { ...S.lead, colour: [92, 98, 98] };
/** Logs grey with age, and shingles of aspen, which weather to the silver of the domes. */
const LOGS: Surface = { material: MATERIAL.timber, colour: [122, 106, 88] };
const SHINGLES: Surface = { material: MATERIAL.timber, colour: [134, 130, 122] };

/** The monument of 1862: a flaring foot of granite with a band of figures, six groups around it, the orb of state, and the angel by the cross. */
export function millennium(out: Solids, { diameter, height }: Of<'millennium'>): void {
  const r = diameter / 2;
  const at = (share: number) => share * height;
  out.round(0, 0, -1, at(0.04), r * 1.5, r * 1.5, GRANITE, 24).disc(0, 0, at(0.04), r * 1.5, GRANITE, 24);
  out.round(0, 0, at(0.04), at(0.1), r * 1.05, r * 0.98, GRANITE, 24);
  // The high relief of 129 people around the foot.
  out.round(0, 0, at(0.1), at(0.2), r * 0.94, r * 0.94, patterned(BRONZE, MATERIAL.colonnade, 0.8, at(0.1)), 24);
  out.round(0, 0, at(0.2), at(0.38), r * 0.9, r * 0.98, GRANITE, 24).disc(0, 0, at(0.38), r * 0.98, GRANITE, 24);
  for (let i = 0; i < 6; i++) {
    const a = (i * Math.PI) / 3;
    const [x, y] = [Math.sin(a) * r * 0.72, Math.cos(a) * r * 0.72];
    out.round(x, y, at(0.38), at(0.52), r * 0.17, r * 0.11, BRONZE, 7).round(x, y, at(0.52), at(0.59), r * 0.09, r * 0.05, BRONZE, 7);
    // The figures that kneel or sit beside the one that stands.
    const [sx, sy] = [Math.sin(a + 0.38) * r * 0.76, Math.cos(a + 0.38) * r * 0.76];
    out.round(sx, sy, at(0.38), at(0.47), r * 0.14, r * 0.07, BRONZE, 6);
  }
  // The orb, four metres through, with its cross and the two figures beside it.
  const ball = height * 0.128;
  const middle = at(0.38) + ball * 1.15;
  for (let i = 0; i < 8; i++) {
    const [a, b] = [-Math.PI / 2 + (i * Math.PI) / 8, -Math.PI / 2 + ((i + 1) * Math.PI) / 8];
    out.round(0, 0, middle + Math.sin(a) * ball, middle + Math.sin(b) * ball, Math.max(0.05, Math.cos(a) * ball), Math.max(0.05, Math.cos(b) * ball), BRONZE, 20);
  }
  out.round(0, 0, middle - ball * 0.12, middle + ball * 0.12, ball * 1.04, ball * 1.04, BRONZE, 20);
  const foot = middle + ball;
  out.box(0, 0, 0.3, 0.3, foot, height, BRONZE, BRONZE).box(0, 0, 1.7, 0.28, height - 1.1, height - 0.8, BRONZE, BRONZE);
  out.round(0.7, 0, foot - 0.3, foot + 1.7, 0.42, 0.18, BRONZE, 7).round(-0.6, 0, foot - 0.4, foot + 0.9, 0.42, 0.18, BRONZE, 7);
}

/** A bell wall: piers side by side with arches for the bells between them, each bay under its own gable, and a small dome in the middle. */
export function zvonnitsa(out: Solids, { width, depth, height, arches }: Of<'zvonnitsa'>): void {
  const foot = height * 0.36;
  const eaves = height * 0.66;
  out.box(0, 0, width, depth, -3, foot, patterned(LIME, MATERIAL.blocks, 0, 0), LIME);
  const bay = width / arches;
  const pier = bay * 0.34;
  for (let i = 0; i <= arches; i++) {
    const x = -width / 2 + Math.min(Math.max(i * bay, pier / 2), width - pier / 2);
    out.box(x, 0, pier, depth, foot, eaves, LIME, LIME);
  }
  out.box(0, 0, width, depth, eaves - bay * 0.12, eaves, LIME, LIME);
  for (let i = 0; i < arches; i++) {
    const x = -width / 2 + (i + 0.5) * bay;
    out.gable(x, 0, bay, depth, eaves, bay * 0.42, IRON, LIME);
    // A bell in every opening.
    out.round(x, 0, foot + (eaves - foot) * 0.36, foot + (eaves - foot) * 0.72, bay * 0.24, bay * 0.1, BRONZE, 10);
  }
  const top = eaves + bay * 0.42;
  const r = Math.min(depth * 0.36, bay * 0.3);
  out.round(0, 0, top - bay * 0.25, height * 0.86, r, r, LIME, 10).round(0, 0, height * 0.86, height * 0.9, r * 1.1, r * 1.25, IRON, 12).round(0, 0, height * 0.9, height * 0.97, r * 1.25, 0.1, IRON, 12);
  out.box(0, 0, 0.16, 0.16, height * 0.96, height, S.gold, S.gold);
}

/** A dome of shingles on a drum of wood, with its cross, up to `top`. */
function poppy(out: Solids, x: number, y: number, low: number, top: number, r: number): void {
  const drum = low + (top - low) * 0.36;
  out.round(x, y, low - 0.6, drum, r * 0.72, r * 0.72, LOGS, 10);
  const high = (top - drum) * 0.66;
  const profile: [number, number][] = [[0, 0.74], [0.16, 1.08], [0.36, 1.14], [0.58, 0.8], [0.8, 0.32], [1, 0.05]];
  for (let i = 0; i + 1 < profile.length; i++) {
    const [[a, ra], [b, rb]] = [profile[i]!, profile[i + 1]!];
    out.round(x, y, drum + a * high, drum + b * high, r * ra, r * rb, SHINGLES, 12);
  }
  out.box(x, y, 0.16, 0.16, drum + high * 0.96, top, S.wood, S.wood).box(x, y, r * 0.8, 0.14, drum + high + (top - drum - high) * 0.5, drum + high + (top - drum - high) * 0.62, S.wood, S.wood);
}

/**
 * A church of logs: a tall square with an altar behind it and a low hall in front, under a steep gable, or under a tent of
 * eight sides where it is `tented`, with `domes` of shingles: 1, or 13 in rings as the chronicle tells of the first St Sophia.
 */
export function logchurch(out: Solids, { width, depth, height, top, domes = 1, tented }: Of<'logchurch'>): void {
  const body = Math.min(width, depth * 0.55);
  const wall = height;
  // The hall stands at the front, the altar at the back.
  const hall = (depth - body) * 0.62;
  const altar = depth - body - hall;
  const y = (altar - hall) / 2;
  out.box(0, y, body, body, -2, wall, LOGS, null);
  if (hall > 1.5) {
    out.box(0, y + body / 2 + hall / 2, body * 0.84, hall, -2, wall * 0.5, LOGS, null).gable(0, y + body / 2 + hall / 2, body * 0.84, hall, wall * 0.5, wall * 0.36, SHINGLES, LOGS, 0.4);
  }
  if (altar > 1.5) out.box(0, y - body / 2 - altar / 2, body * 0.62, altar, -2, wall * 0.55, LOGS, null).gable(0, y - body / 2 - altar / 2, body * 0.62, altar, wall * 0.55, wall * 0.36, SHINGLES, LOGS, 0.4);
  if (tented) {
    const r = body * 0.54;
    const ring = wall + (top - wall) * 0.18;
    out.hip(0, y, body, body, wall, body * 0.1, SHINGLES, 0.5);
    out.round(0, y, wall, ring, r * 0.92, r * 0.92, LOGS, 8).round(0, y, ring, ring + 0.5, r * 0.92, r * 1.08, LOGS, 8);
    out.round(0, y, ring + 0.5, top - (top - wall) * 0.2, r * 1.06, r * 0.08, SHINGLES, 8);
    poppy(out, 0, y, top - (top - wall) * 0.25, top, Math.max(0.6, body * 0.09));
    return;
  }
  if (domes > 1) {
    // Three tiers of logs, each narrower, with domes on the corners of every one.
    const lift = (top - wall) * 0.24;
    out.hip(0, y, body, body, wall, body * 0.12, SHINGLES, 0.5);
    out.box(0, y, body * 0.66, body * 0.66, wall, wall + lift, LOGS, null).hip(0, y, body * 0.66, body * 0.66, wall + lift, body * 0.08, SHINGLES, 0.4);
    out.box(0, y, body * 0.36, body * 0.36, wall + lift, wall + lift * 2, LOGS, null).hip(0, y, body * 0.36, body * 0.36, wall + lift * 2, body * 0.06, SHINGLES, 0.3);
    const rings: [number, number, number][] = [[body * 0.41, wall, 0], [body * 0.24, wall + lift, Math.PI / 4], [body * 0.46, wall * 0.98, Math.PI / 4]];
    for (const [far, low, turn] of rings) {
      for (let i = 0; i < 4; i++) {
        const a = turn + Math.PI / 4 + (i * Math.PI) / 2;
        poppy(out, Math.cos(a) * far * Math.SQRT2 * 0.72, y + Math.sin(a) * far * Math.SQRT2 * 0.72, low, low + (top - wall) * 0.42, body * 0.075);
      }
    }
    poppy(out, 0, y, wall + lift * 2, top, body * 0.12);
    return;
  }
  // A steep gable along the church, with one dome on its ridge.
  const rise = Math.min((top - wall) * 0.5, body * 0.85);
  out.gable(0, y, body, body, wall, rise, SHINGLES, LOGS, 0.5);
  poppy(out, 0, y, wall + rise * 0.9, top, body * 0.12);
}
