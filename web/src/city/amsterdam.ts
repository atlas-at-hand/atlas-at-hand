// Solids for Amsterdam: windmills. landmarks.ts calls them. Sizes are those of the recipe in content/amsterdam/landmarks.yaml.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import type { Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const THATCH: Surface = { material: MATERIAL.thatch, colour: [122, 108, 82] };
const BRICK: Surface = { ...S.brick, colour: [128, 72, 56] };
const TIMBER: Surface = { ...S.wood, colour: [70, 66, 60] };
const SAIL: Surface = { ...S.wood, colour: [214, 206, 188] };
const STOCK: Surface = { ...S.wood, colour: [58, 52, 46] };

/**
 * A Dutch windmill: an eight-sided body that narrows upwards, thatched or of brick, from a foot of brick `base` high, a
 * cap that turns into the wind, and four sails on its front, `sails` metres from tip to tip.
 */
export function windmill(out: Solids, { diameter, height, base = 0, sails = diameter * 2.6, brick = false }: Of<'windmill'>): void {
  const r = diameter / 2;
  if (base > 0) out.round(0, 0, -1, base, r * 1.04, r, BRICK, 8);
  out.round(0, 0, base, height - r * 0.5, base > 0 ? r * 0.96 : r, r * 0.6, brick ? BRICK : THATCH, 8);
  // The cap, longer from front to back, with a ridge across the wind.
  out.gable(0, 0, r * 1.25, r * 1.6, height - r * 0.5, r * 0.55, TIMBER, TIMBER, 0.2);
  // The sails turn on a shaft that leaves the cap at its front, a little up into the wind.
  const hub: [number, number, number] = [0, r * 0.95, height - r * 0.2];
  const arm = sails / 2;
  const wide = Math.max(1.2, arm * 0.2);
  for (let i = 0; i < 4; i++) {
    const a = (Math.PI / 2) * i + Math.PI / 4;
    const [c, s] = [Math.cos(a), Math.sin(a)];
    // The stock from the hub to the tip, and the lattice of the sail along its trailing side.
    const point = (along: number, aside: number): [number, number, number] => [hub[0] + c * along - s * aside, hub[1], hub[2] + s * along + c * aside];
    out.quad(point(0, -0.25), point(arm, -0.25), point(arm, 0.25), point(0, 0.25), STOCK);
    out.quad(point(arm * 0.2, 0.25), point(arm, 0.25), point(arm, wide), point(arm * 0.2, wide), SAIL);
    out.quad(point(arm * 0.2, wide), point(arm, wide), point(arm, 0.25), point(arm * 0.2, 0.25), SAIL);
  }
}
