// New Orleans's own landmark: the cantilever bridges of steel over the Mississippi.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** Grey painted steel. */
const STEEL: Surface = { material: MATERIAL.plain, colour: [150, 156, 160] };

/**
 * A cantilever bridge of steel trusses. Its front looks along it. The trusses reach `length` from end to end, over a main span of
 * `span` between the two river piers, where they rise to `height`. The road is `width` wide and `deck` above the water, and heights
 * count from the water. A `pair` draws a second bridge beside the first, that many metres from it.
 */
export function cantilever(out: Solids, { length, span, width, deck, height, pair }: Of<'cantilever'>): void {
  for (const shift of pair ? [-pair / 2, pair / 2] : [0]) truss(out, shift, length, span, width, deck, height);
}

function truss(out: Solids, shift: number, length: number, span: number, width: number, deck: number, height: number): void {
  const road = { ...S.paving, colour: [112, 112, 114] } as Surface;
  out.box(shift, 0, width, length, deck - 2.5, deck, STEEL, road);
  const half = length / 2;
  const pier = span / 2;
  // The top chord: low at the ends, high over the river piers, and lower again in the middle of the main span.
  const top = (y: number): number => {
    const d = Math.abs(y);
    if (d >= pier) return deck + 6 + (height - deck - 6) * Math.max(0, 1 - (d - pier) / (half - pier)) ** 1.3;
    return deck + (height - deck) * (0.32 + 0.68 * (d / pier) ** 2);
  };
  const member = (x: number, a: readonly [number, number], b: readonly [number, number], thick: number) => {
    const h = thick / 2;
    for (const [dx, dz] of [[h, 0], [0, h]] as const) {
      out.quad([x - dx, a[0], a[1] - dz], [x + dx, a[0], a[1] + dz], [x + dx, b[0], b[1] + dz], [x - dx, b[0], b[1] - dz], STEEL);
    }
  };
  const panels = Math.max(8, Math.round(length / 24));
  for (const x of [shift - width / 2 - 1, shift + width / 2 + 1]) {
    for (let i = 0; i < panels; i++) {
      const [a, b] = [i, i + 1].map((k) => (k / panels - 0.5) * length) as [number, number];
      member(x, [a, top(a)], [b, top(b)], 1.6);
      member(x, [a, deck], [b, deck], 1.4);
      member(x, [a, deck], [a, top(a)], 0.9);
      // Diagonals lean toward the nearest pier.
      const toward = Math.abs(a) < Math.abs(b) ? [b, a] : [a, b];
      member(x, [toward[0]!, deck], [toward[1]!, top(toward[1]!)], 0.7);
    }
  }
  // Bracing across between the two trusses, at the top.
  for (let i = 0; i <= panels; i += 2) {
    const y = (i / panels - 0.5) * length;
    out.box(shift, y, width + 2, 1, top(y) - 1, top(y), STEEL);
  }
  // The piers in the river and at the ends of the trusses.
  for (const y of [-pier, pier]) out.box(shift, y, width + 6, 14, -10, deck - 2.5, S.concrete);
  for (const y of [-half, half]) out.box(shift, y, width, 6, -10, deck - 2.5, S.concrete);
}
