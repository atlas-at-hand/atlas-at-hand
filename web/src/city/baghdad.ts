// Solids for the buildings of Baghdad: tombs under tall cones of brick niches, and the monuments of the 1980s. landmarks.ts
// calls them, and the mosques and shrines come from cairo.ts. Sizes are those of the recipe in content/baghdad/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import type { Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The yellow brick of Iraq, the turquoise tiles of its domes, and bronze. */
const BRICK: Surface = { material: MATERIAL.plain, colour: [204, 172, 120] };
const TURQUOISE: Surface = { material: MATERIAL.carved, colour: [72, 160, 168], a: 1.6, b: 2 };
const STEEL: Surface = { material: MATERIAL.plain, colour: [196, 200, 204] };
const CONCRETE = S.concrete;

/** A tomb of brick under a cone of niches in tiers, like a sugarloaf, on an octagon with arches. */
export function muqarnas(out: Solids, { diameter, height, drum }: Of<'muqarnas'>): void {
  const r = diameter / 2;
  out.round(0, 0, -2, drum, r, r, patterned(BRICK, MATERIAL.arcade, (Math.PI * diameter) / 16, Math.min(drum, 7)), 8);
  const tiers = Math.max(7, Math.round((height - drum) / 2.2));
  const niches = patterned(BRICK, MATERIAL.carved, 1.3, (height - drum) / tiers);
  let [z, wide] = [drum, r * 0.96];
  for (let i = 0; i < tiers; i++) {
    const share = (i + 1) / tiers;
    const next = r * 0.94 * (1 - share) ** 0.85 + 0.25;
    const top = drum + (height - drum) * (1 - (1 - share) ** 1.05) * 0.985;
    // Each tier stands upright a little, and steps in to the next.
    const rise = (top - z) * 0.7;
    out.round(0, 0, z, z + rise, wide, wide * 0.985, niches, 16).round(0, 0, z + rise, top, wide * 0.985, next, BRICK, 16);
    [z, wide] = [top, next];
  }
  out.round(0, 0, z, height, wide, 0.05, BRICK, 8);
}

/** Two halves of a dome of turquoise tiles, split and set apart, on a round terrace. */
export function shaheed(out: Solids, { diameter, height, width, gap }: Of<'shaheed'>): void {
  const terrace = { ...S.paving, colour: [214, 208, 196] } as const;
  out.round(0, 0, -2, 3, diameter / 2, diameter / 2, patterned(S.concrete, MATERIAL.arcade, 9, 3), 40).disc(0, 0, 3, diameter / 2, terrace, 40);
  const r = width / 2;
  // The outline of an onion: wider than its foot, then drawn to a point.
  const curve: [number, number][] = [[0, 0.82], [0.12, 0.97], [0.26, 1], [0.42, 0.94], [0.58, 0.78], [0.72, 0.56], [0.84, 0.34], [0.94, 0.14], [1, 0.02]];
  const rise = height - 3;
  const inside: Surface = { material: MATERIAL.plain, colour: [92, 124, 132] };
  for (const side of [-1, 1]) {
    // The halves are shifted along each other as well as apart.
    const [x, y] = [(side * gap) / 2, side * r * 0.22];
    const range = (side > 0 ? [-90, 90] : [90, 270]) as [number, number];
    curve.slice(1).forEach(([z1, r1], i) => {
      const [z0, r0] = curve[i]!;
      const [a, b] = [3 + rise * z0, 3 + rise * z1];
      out.round(x, y, a, b, r * r0, r * r1, TURQUOISE, 12, range);
      // The cut face, darker.
      out.quad([x, y + side * r * r0, a], [x, y - side * r * r0, a], [x, y - side * r * r1, b], [x, y + side * r * r1, b], inside);
    });
  }
  // The flame between the halves.
  out.round(0, 0, 3, 3 + rise * 0.3, 0.6, 0.4, S.bronze, 6);
}

/** Two forearms of bronze come out of the ground, and the swords in their fists cross high over the road. */
export function swords(out: Solids, { width, height }: Of<'swords'>): void {
  const fist = height * 0.4;
  const bronze = { ...S.bronze, colour: [124, 102, 70] } as const;
  for (const side of [-1, 1]) {
    const x = (side * width) / 2;
    out.box(x, 0, 12, 12, -2, 3, patterned(S.concrete, MATERIAL.blocks, 0, 0));
    // The arm leans in a little, and the fist holds the hilt.
    out.round(x, 0, 3, fist - 2, 3.2, 2.2, bronze, 10);
    out.box(x - side * 0.6, 0, 4.6, 4, fist - 2.5, fist + 1.5, bronze);
    // A blade from the fist to past the crossing, curved like a scimitar near its tip.
    const steps = 8;
    const reach = width / 2 + width * 0.12;
    for (let i = 0; i < steps; i++) {
      const [t0, t1] = [i / steps, (i + 1) / steps];
      const along = (t: number) => x - side * reach * t;
      const up = (t: number) => fist + 1.5 + (height + 4 - fist) * (t * 1.08 - 0.08 * t * t * t);
      const [a, b] = [along(t0), along(t1)];
      const [za, zb] = [up(t0), up(t1)];
      const thick = 1.4 * (1 - t0 * 0.6);
      out.quad([a, -0.25, za - thick], [b, -0.25, zb - thick * 0.8], [b, -0.25, zb + thick * 0.8], [a, -0.25, za + thick], STEEL);
      out.quad([b, 0.25, zb - thick * 0.8], [a, 0.25, za - thick], [a, 0.25, za + thick], [b, 0.25, zb + thick * 0.8], STEEL);
      out.quad([a, 0.25, za + thick], [a, -0.25, za + thick], [b, -0.25, zb + thick * 0.8], [b, 0.25, zb + thick * 0.8], STEEL);
    }
    // The guard across the hilt.
    out.box(x - side * 2.5, 0, 1.2, 6, fist + 1.2, fist + 2.4, bronze);
  }
}

/** A great round shield fallen on its edge over a stepped hill, in memory of the dead of a war. */
export function shield(out: Solids, { width, depth, height }: Of<'shield'>): void {
  const terrace = { ...S.paving, colour: [206, 200, 190] } as const;
  out.box(0, 0, width, depth, -2, 2.5, patterned(S.concrete, MATERIAL.arcade, 8, 2.5), terrace);
  const r = Math.min(width, depth) * 0.22;
  for (let i = 0; i < 5; i++) out.round(0, 0, 2.5 + i * 1.6, 2.5 + (i + 1) * 1.6, r * (1 - i * 0.17), r * (1 - i * 0.17), CONCRETE, 24).disc(0, 0, 2.5 + (i + 1) * 1.6, r * (1 - i * 0.17), CONCRETE, 24);
  // The shield leans back over the hill: a flat drum turned up on its edge.
  const [disc, tilt] = [height * 0.48, (62 * Math.PI) / 180];
  const sides = 28;
  const [cy, cz] = [-disc * Math.cos(tilt) * 0.2, disc * Math.sin(tilt) + 4];
  const point = (angle: number, face: number): [number, number, number] => {
    const [u, v] = [Math.cos(angle) * disc, Math.sin(angle) * disc];
    return [u, cy + v * Math.cos(tilt) + face * Math.sin(tilt), cz + v * Math.sin(tilt) - face * Math.cos(tilt)];
  };
  const face: Surface = { material: MATERIAL.plain, colour: [176, 170, 160] };
  for (let i = 0; i < sides; i++) {
    const [a, b] = [(i / sides) * 2 * Math.PI, ((i + 1) / sides) * 2 * Math.PI];
    out.triangle(point(0, 1.5), point(a, 1.5), point(b, 1.5), face);
    out.triangle(point(0, -1.5), point(b, -1.5), point(a, -1.5), face);
    out.quad(point(a, -1.5), point(b, -1.5), point(b, 1.5), point(a, 1.5), CONCRETE);
  }
}

/** A tower of concrete with a round house of several floors near the top, and a mast over it. */
export function pod(out: Solids, { diameter, height, at, floors = 4 }: Of<'pod'>): void {
  const r = diameter / 2;
  const glass = patterned({ ...S.glass, colour: [120, 150, 166] }, MATERIAL.glass, 2, 3.4);
  out.round(0, 0, -2, 8, r * 3, r * 2.6, patterned(CONCRETE, MATERIAL.flats, 4, 4), 24).disc(0, 0, 8, r * 2.6, CONCRETE, 24);
  const low = height * at;
  out.round(0, 0, 8, low, r, r * 0.86, CONCRETE, 20);
  const wide = r * 2.8;
  out.round(0, 0, low - 6, low, r * 0.9, wide, CONCRETE, 24);
  out.round(0, 0, low, low + floors * 3.6, wide, wide, glass, 24);
  out.round(0, 0, low + floors * 3.6, low + floors * 3.6 + 3, wide, r * 1.1, CONCRETE, 24).disc(0, 0, low + floors * 3.6 + 3, r * 1.1, CONCRETE, 24);
  out.round(0, 0, low + floors * 3.6 + 3, height * 0.93, r * 0.5, r * 0.4, CONCRETE, 12).round(0, 0, height * 0.93, height, 0.7, 0.2, STEEL, 6);
}
