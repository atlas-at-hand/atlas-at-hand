// Miami's own landmark: the Art Deco hotel of Miami Beach. landmarks.ts calls it. Sizes are those of the recipe in
// content/miami/landmarks.yaml.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** Walls of white and pastel stucco, and the colours of their bands and fins. */
const WALLS = { white: [240, 236, 226], cream: [238, 224, 190], pink: [232, 190, 180], green: [190, 218, 200], blue: [184, 208, 220], yellow: [240, 216, 150] } as const;
const TRIMS = { white: [250, 248, 242], pink: [214, 128, 122], green: [96, 158, 140], blue: [96, 142, 176], yellow: [222, 168, 78], dark: [92, 90, 92] } as const;

/**
 * An Art Deco hotel with its front to the street: `width` by `depth` with its roof at `height`, `storeys` high, its front corners
 * rounded by `round` metres. A thin shade, an eyebrow, runs over each row of windows round the corners. In the middle of the front stand
 * three upright bands, which end in steps in a fin or tower up to `top`. `porch` metres of terrace lie before it.
 */
export function deco(out: Solids, { width, depth, height, storeys, top = height, round = 2.5, porch = 3, colour = 'white', trim = 'white' }: Of<'deco'>): void {
  const wall: Surface = { material: MATERIAL.windows, colour: [...WALLS[colour]], a: 3, b: height / storeys };
  const plain: Surface = { material: MATERIAL.plain, colour: [...WALLS[colour]] };
  const band: Surface = { material: MATERIAL.plain, colour: [...TRIMS[trim]] };
  const [w, d, r] = [width / 2, depth / 2, Math.min(round, width / 4, depth / 4)];
  const ring = (more: number): [number, number][] => {
    const points: [number, number][] = [[-w - more, -d], [w + more, -d]];
    for (const [cx, from] of [[w - r, 0], [-w + r, 90]] as const) {
      for (let i = 0; i <= 5; i++) {
        const t = ((from + i * 18) * Math.PI) / 180;
        points.push([cx + (r + more) * Math.cos(t), d - r + (r + more) * Math.sin(t)]);
      }
    }
    return points;
  };
  out.prism(ring(0), -3, height, wall, S.concrete).prism(ring(0.15), height, height + 1, plain, S.concrete);
  const storey = height / storeys;
  for (let i = 1; i <= storeys; i++) out.prism(ring(0.75), i * storey - 0.55, i * storey - 0.3, band);
  if (porch) out.box(0, d + porch / 2, width * 0.92, porch, -2, 0.7, plain, S.paving);
  // The bands in the middle of the front, the middle one highest.
  const fin = Math.min(2.2, width / 9);
  const rise = Math.max(0, top - height);
  for (const [x, share] of [[-fin * 1.35, 0.55], [fin * 1.35, 0.55], [0, 1]] as const) {
    out.box(x, d + 0.3, fin, 1.6, storey, height + Math.max(1.2, rise * share), band);
  }
  if (rise > 3) out.box(0, d - fin * 1.2, fin * 3.4, fin * 2.4, height, height + rise * 0.5, plain, S.concrete);
}
