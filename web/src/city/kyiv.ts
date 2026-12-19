// Kyiv's own landmarks: the Motherland Monument and the People's Friendship Arch.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** Polished stainless steel, which looks pale grey from afar. */
const STEEL: Surface = { material: MATERIAL.plain, colour: [196, 200, 204] };
const GRANITE: Surface = { material: MATERIAL.blocks, colour: [150, 146, 140] };

/**
 * The Motherland Monument: the museum `base` metres high under the statue, `width` by `depth`, and the figure of steel up to
 * `height`, with the sword held up in her right hand and the shield in her left.
 */
export function motherland(out: Solids, { width, depth, height, base }: Of<'motherland'>): void {
  out.box(0, 0, width, depth, -4, base * 0.45, patterned(GRANITE, MATERIAL.windows, 6, 5), S.paving);
  // The pedestal narrows in steps to the hem of the figure.
  out.round(0, 0, base * 0.45, base * 0.8, width * 0.3, width * 0.22, GRANITE, 16);
  out.round(0, 0, base * 0.8, base, width * 0.18, width * 0.14, GRANITE, 16);
  const figure = height - base;
  const low = base;
  // A long dress that widens to its hem, the body, the shoulders and the head.
  out.round(0, 0, low, low + figure * 0.5, figure * 0.13, figure * 0.075, STEEL, 16);
  out.round(0, 0, low + figure * 0.5, low + figure * 0.72, figure * 0.075, figure * 0.06, STEEL, 12);
  out.box(0, 0, figure * 0.22, figure * 0.07, low + figure * 0.68, low + figure * 0.74, STEEL);
  out.round(0, 0, low + figure * 0.74, low + figure * 0.77, figure * 0.02, figure * 0.02, STEEL, 8);
  out.dome(0, 0, low + figure * 0.77, figure * 0.035, figure * 0.08, STEEL, { sides: 10, rings: 3 });
  // The right arm up, and the sword over it.
  const right = figure * 0.11;
  out.box(right, 0, figure * 0.03, figure * 0.03, low + figure * 0.72, low + figure * 0.95, STEEL);
  out.box(right, 0, figure * 0.012, figure * 0.04, low + figure * 0.95, height, STEEL);
  // The left arm out and up, holding the shield with the arms of the Soviet Union, now of Ukraine.
  out.box(-figure * 0.13, 0, figure * 0.1, figure * 0.03, low + figure * 0.7, low + figure * 0.73, STEEL);
  out.round(-figure * 0.19, figure * 0.02, low + figure * 0.6, low + figure * 0.82, figure * 0.065, figure * 0.065, STEEL, 12);
}

/** An arch of steel bands, `width` across and `height` high, `depth` deep, such as the People's Friendship Arch. */
export function rainbow(out: Solids, { width, depth, height }: Of<'rainbow'>): void {
  const band = Math.max(1.2, width * 0.06);
  const steps = 32;
  const at = (angle: number, r: number, h: number): [number, number] => [Math.cos(angle) * r, Math.sin(angle) * h];
  for (let i = 0; i < steps; i++) {
    const [a, b] = [(Math.PI * i) / steps, (Math.PI * (i + 1)) / steps];
    const outer = (angle: number) => at(angle, width / 2, height);
    const inner = (angle: number) => at(angle, width / 2 - band, height - band);
    const [oa, ob, ia, ib] = [outer(a), outer(b), inner(a), inner(b)];
    for (const y of [-depth / 2, depth / 2]) out.quad([oa[0], y, oa[1]], [ob[0], y, ob[1]], [ib[0], y, ib[1]], [ia[0], y, ia[1]], STEEL);
    out.quad([oa[0], -depth / 2, oa[1]], [ob[0], -depth / 2, ob[1]], [ob[0], depth / 2, ob[1]], [oa[0], depth / 2, oa[1]], STEEL);
    out.quad([ia[0], depth / 2, ia[1]], [ib[0], depth / 2, ib[1]], [ib[0], -depth / 2, ib[1]], [ia[0], -depth / 2, ia[1]], STEEL);
  }
  out.box(0, 0, width * 0.5, depth * 2, -2, 0.4, GRANITE);
}
