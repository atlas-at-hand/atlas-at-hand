// Solids for two things of Huế that no other city has: the steel bridge of Trường Tiền, whose six spans each hang from a pair of
// arches, and the nine bronze urns of the Nguyễn dynasty. landmarks.ts calls them. Sizes are those of the recipe in
// content/hue/landmarks.yaml.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const PAINTED: Surface = { material: MATERIAL.plain, colour: [186, 194, 200] };
const BRONZE: Surface = { material: MATERIAL.plain, colour: [92, 98, 84] };

/**
 * A bridge of `spans` arches of steel in a row that carry its road between them. Its front looks along it. The road is `width` wide and
 * `deck` above the water, the arches rise to `height`, and heights count from the water. In a span of `down` the steel lies in the river.
 */
export function bowstring(out: Solids, { length, spans, width, deck, height, down = [] }: Of<'bowstring'>): void {
  const road: Surface = { ...S.paving, colour: [116, 116, 118] };
  const span = length / spans;
  const panels = 10;
  const rise = height - deck;
  const beam = (x: number, a: readonly [number, number], b: readonly [number, number], thick: number) => {
    const h = thick / 2;
    for (const [dx, dz] of [[h, 0], [0, h]] as const) {
      out.quad([x - dx, a[0], a[1] - dz], [x + dx, a[0], a[1] + dz], [x + dx, b[0], b[1] + dz], [x - dx, b[0], b[1] - dz], PAINTED);
    }
  };
  for (let i = 0; i <= spans; i++) out.box(0, i * span - length / 2, width + 3, 3.2, -8, deck - 1, S.travertine);
  for (let i = 0; i < spans; i++) {
    const start = i * span - length / 2;
    // A fallen span lies tilted between its piers, with one end on the river's bed.
    const fallen = down.includes(i + 1);
    const sunk = (y: number) => (fallen ? -(deck + 1) * Math.min(1, (y - start) / (span * 0.7)) : 0);
    const steps = fallen ? panels : 1;
    for (let k = 0; k < steps; k++) {
      const y = start + ((k + 0.5) * span) / steps;
      out.box(0, y, width, span / steps, deck - 1 + sunk(y), deck + sunk(y), PAINTED, road);
    }
    for (const x of [-width / 2 - 0.4, width / 2 + 0.4]) {
      for (let k = 0; k < panels; k++) {
        const [a, b] = [k / panels, (k + 1) / panels];
        const [ya, yb] = [start + a * span, start + b * span];
        const top = (t: number, y: number) => deck + rise * 4 * t * (1 - t) + sunk(y);
        beam(x, [ya, top(a, ya)], [yb, top(b, yb)], 0.9);
        beam(x, [ya, top(a, ya) - Math.min(1.6, rise * 1.6 * a * (1 - a) + 0.1)], [yb, top(b, yb) - Math.min(1.6, rise * 1.6 * b * (1 - b) + 0.1)], 0.5);
        if (k) beam(x, [ya, deck + sunk(ya)], [ya + 0.01, top(a, ya)], 0.4);
      }
    }
  }
}

/** `count` bronze urns on three legs in a row, `spacing` metres apart, the middle one a little ahead of the others. */
export function urns(out: Solids, { count, spacing, height }: Of<'urns'>): void {
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * spacing;
    const y = i === (count - 1) / 2 ? 3 : 0;
    const r = height * 0.31;
    out.box(x, y, r * 2.6, r * 2.6, -1, 0.25, S.travertine);
    for (const [dx, dy] of [[0, 0.7], [-0.6, -0.35], [0.6, -0.35]] as const) out.box(x + dx * r, y + dy * r, r * 0.3, r * 0.3, 0.25, height * 0.38, BRONZE);
    out.round(x, y, height * 0.34, height * 0.5, r * 0.72, r, BRONZE, 14);
    out.round(x, y, height * 0.5, height * 0.78, r, r * 0.92, BRONZE, 14).disc(x, y, height * 0.76, r * 0.92, BRONZE, 14);
    // The two handles on its rim.
    for (const side of [-1, 1]) out.box(x + side * r * 0.85, y, r * 0.2, r * 0.6, height * 0.76, height, BRONZE);
  }
}
