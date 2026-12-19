// Solids for New York: towers in setbacks with their crowns, and the Statue of Liberty on the walls of Fort Wood.
// landmarks.ts calls them. Sizes are those of the recipe in content/new_york/landmarks.yaml.

import { bar, loft } from './london';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const FACES: Record<NonNullable<Of<'setback'>['face']>, Surface> = {
  limestone: patterned({ ...S.travertine, colour: [214, 207, 190] }, MATERIAL.windows, 3.2, 3.8),
  brick: patterned({ ...S.brick, colour: [164, 116, 88] }, MATERIAL.windows, 3.2, 3.6),
  terracotta: patterned({ ...S.travertine, colour: [222, 210, 184] }, MATERIAL.windows, 2.6, 3.8),
  granite: patterned({ ...S.slate, colour: [146, 140, 136] }, MATERIAL.windows, 3, 3.8),
  // The aluminium of the Twin Towers, with narrow windows between its columns.
  steel: patterned({ ...S.glass, colour: [178, 184, 190] }, MATERIAL.glass, 1, 3.7),
  glass: patterned({ ...S.glass, colour: [116, 146, 162] }, MATERIAL.glass, 3, 4),
};
const ROOF = { ...S.concrete, colour: [150, 148, 144] } as Surface;
const STAINLESS: Surface = { ...S.lead, colour: [206, 210, 214] };
const COPPER: Surface = { ...S.lead, colour: [112, 168, 146] };
const GILT: Surface = { ...S.gold, colour: [204, 172, 92] };

/** A tower of blocks, each narrower than the one below, with its crown. */
export function setback(out: Solids, { width, depth, height, tiers, crown = 'none', top, face = 'limestone' }: Of<'setback'>): void {
  const skin = FACES[face];
  // Without tiers a tapering tower stands on a cube of about a seventh of its height.
  const blocks = tiers?.length ? tiers : [[width, depth, crown === 'taper' ? height * 0.14 : height] as [number, number, number]];
  let low = -3;
  for (const [w, d, high] of blocks) {
    out.box(0, 0, w, d, low, high, skin, ROOF);
    low = high;
  }
  const [w, d, base] = blocks.at(-1)!;
  const tip = top ?? base;
  const rise = tip - base;
  const thin = Math.min(w, d);
  switch (crown) {
    case 'none':
      return;
    case 'mast': {
      // A lantern of stone that narrows, then a mast.
      const lantern = base + rise * 0.45;
      out.round(0, 0, base, lantern, thin * 0.32, thin * 0.2, skin, 8);
      out.round(0, 0, lantern, tip, 1.6, 0.3, STAINLESS, 6);
      return;
    }
    case 'needle':
      out.round(0, 0, base, tip, Math.max(1.2, thin * 0.04), 0.2, STAINLESS, 6);
      return;
    case 'pyramid':
      loft(out, [[base, rectangle(0, 0, w, d)], [tip, rectangle(0, 0, 0.6, 0.6)]], GILT);
      return;
    case 'gothic': {
      // A steep roof of copper with pinnacles at its corners and a lantern on top.
      const roof = base + rise * 0.75;
      loft(out, [[base, rectangle(0, 0, w * 0.9, d * 0.9)], [roof, rectangle(0, 0, w * 0.2, d * 0.2)]], COPPER);
      out.box(0, 0, w * 0.2, d * 0.2, roof, roof + rise * 0.12, skin, COPPER);
      out.round(0, 0, roof + rise * 0.12, tip, w * 0.08, 0.2, COPPER, 8);
      for (const [x, y] of rectangle(0, 0, w * 0.92, d * 0.92)) out.round(x, y, base, base + rise * 0.4, Math.max(0.8, thin * 0.04), 0.2, skin, 4, [45, 405]);
      return;
    }
    case 'arched': {
      // Rings of arches in steel, each smaller, then the needle.
      const rings = 6;
      const ringTop = base + rise * 0.55;
      for (let i = 0; i < rings; i++) {
        const share = 1 - (i / rings) * 0.75;
        const [from, to] = [base + ((ringTop - base) * i) / rings, base + ((ringTop - base) * (i + 1)) / rings];
        out.box(0, 0, w * share, d * share, from, to, patterned(STAINLESS, MATERIAL.arcade, (w * share) / 5, to - from), STAINLESS);
      }
      out.round(0, 0, ringTop, tip, Math.max(1.2, w * 0.1), 0.2, STAINLESS, 8);
      return;
    }
    case 'dome': {
      const drum = base + rise * 0.3;
      out.round(0, 0, base, drum, thin * 0.36, thin * 0.36, skin, 16);
      out.dome(0, 0, drum, thin * 0.38, (tip - drum) * 0.8, GILT, { sides: 16, rings: 5 });
      out.round(0, 0, drum + (tip - drum) * 0.78, tip, thin * 0.05, 0.2, GILT, 6);
      return;
    }
    case 'taper': {
      // The corners of the square fall back as it rises, until a square turned by an eighth stands on the middles of its sides.
      const [hw, hd] = [w / 2, d / 2];
      const square = (s: number) => [[s * hw, 0], [s * hw, s * hd], [0, s * hd], [-s * hw, s * hd], [-s * hw, 0], [-s * hw, -s * hd], [0, -s * hd], [s * hw, -s * hd]] as [number, number][];
      const turned = (s: number) => square(s).map(([x, y], i) => (i % 2 ? [x / 2, y / 2] : [x, y]) as [number, number]);
      loft(out, [[base, square(1)], [height, turned(0.92)]], skin, ROOF);
      if (tip > height) {
        out.box(0, 0, w * 0.3, d * 0.3, height, height + 6, STAINLESS, ROOF);
        out.round(0, 0, height + 6, tip, 2.2, 0.4, STAINLESS, 8);
      }
      return;
    }
  }
}

/** Liberty Enlightening the World, on its pedestal inside the walls of Fort Wood. */
export function liberty(out: Solids, { height, pedestal, star }: Of<'liberty'>): void {
  const granite: Surface = patterned({ ...S.granite, colour: [176, 162, 148] }, MATERIAL.blocks, 0, 0);
  const wall = 7;
  // The eleven points of the fort.
  const points = 11;
  const ring = Array.from({ length: points * 2 }, (_, i) => {
    const angle = (i / (points * 2)) * Math.PI * 2;
    const r = (star / 2) * (i % 2 ? 0.72 : 1);
    return [r * Math.cos(angle), r * Math.sin(angle)] as [number, number];
  });
  out.prism(ring, -4, wall, granite, S.grass);
  // The base of concrete in steps, then the pedestal of granite with its cornice.
  const foot = wall + (pedestal - wall) * 0.4;
  loft(out, [[wall, rectangle(0, 0, 28, 28)], [foot, rectangle(0, 0, 20, 20)]], { ...S.concrete, colour: [196, 190, 178] });
  out.box(0, 0, 19, 19, foot, pedestal - 3, granite, granite);
  out.box(0, 0, 20.5, 20.5, pedestal - 3, pedestal, granite, S.paving);
  const f = height - pedestal;
  const at = (share: number) => pedestal + f * share;
  // The robe, the body, the head under its crown of seven rays.
  out.round(0, 0, pedestal, at(0.5), f * 0.13, f * 0.105, COPPER, 12);
  out.round(0, 0, at(0.5), at(0.7), f * 0.105, f * 0.085, COPPER, 12);
  out.round(0, 0, at(0.7), at(0.74), f * 0.04, f * 0.035, COPPER, 8);
  out.dome(0, 0, at(0.74), f * 0.045, f * 0.08, COPPER, { sides: 10, rings: 3 });
  for (let i = 0; i < 7; i++) {
    const angle = Math.PI * (0.15 + (i / 6) * 0.7);
    bar(out, [Math.cos(angle) * f * 0.03, Math.sin(angle) * f * 0.03, at(0.79)], [Math.cos(angle) * f * 0.11, Math.sin(angle) * f * 0.11, at(0.84)], 0.5, COPPER);
  }
  // The right arm raised with the torch, the left holding the tablet.
  bar(out, [f * 0.07, 0, at(0.66)], [f * 0.09, -f * 0.01, at(0.92)], f * 0.045, COPPER);
  out.round(f * 0.09, -f * 0.01, at(0.92), at(0.96), f * 0.02, f * 0.035, COPPER, 8);
  out.dome(f * 0.09, -f * 0.01, at(0.96), f * 0.03, height - at(0.96), GILT, { sides: 8, rings: 3 });
  out.box(-f * 0.1, f * 0.02, f * 0.05, f * 0.12, at(0.42), at(0.62), COPPER);
}
