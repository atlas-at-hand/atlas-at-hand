// Solids for two landmarks of Alexandria that no other city has: the lighthouse on Pharos and the tilted roof of the
// Bibliotheca Alexandrina. landmarks.ts calls them. Sizes are those of the recipe in content/alexandria/landmarks.yaml.
// The front of each looks to +y.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The corners of a ring of `sides` around the middle, the first at `from` degrees anticlockwise from x, as Solids.round has them. */
const corners = (r: number, sides: number, from: number) => circle(0, 0, r, sides).map(([x, y]) => {
  const [c, s] = [Math.cos((from * Math.PI) / 180), Math.sin((from * Math.PI) / 180)];
  return [x * c - y * s, x * s + y * c] as const;
});

/** The white limestone of the lighthouse, and the grey granite of the library's wall. */
const LIMESTONE: Surface = { material: MATERIAL.blocks, colour: [232, 226, 210] };
const GRANITE: Surface = { material: MATERIAL.blocks, colour: [150, 146, 140] };
const ALUMINIUM: Surface = { material: MATERIAL.glass, colour: [176, 186, 192], a: 6, b: 6 };

/**
 * The lighthouse as ancient writers and coins show it: a square tower that narrows a little, up to about 55 percent of
 * its height, an octagon up to about 82, and a round lantern with a statue on top. A ruin is the stump of the square
 * tower, as the earthquake of 1303 left it.
 */
export function pharos(out: Solids, { width, depth, height }: Of<'pharos'>, look: Look): void {
  const side = Math.min(width, depth);
  const r = side / Math.SQRT2;
  const [first, second, third] = [height * 0.55, height * 0.82, height * 0.93];
  const square = patterned(LIMESTONE, MATERIAL.windows, 4.5, 6);
  if (look === 'ruin') {
    out.round(0, 0, -2, height * 0.22, r, r * 0.97, LIMESTONE, 4, [45, 405]);
    ragged(out, circle(0, 0, side * 0.42, 4), height * 0.22, height * 0.3, LIMESTONE, 3, side);
    return;
  }
  // A walled terrace around its foot.
  out.box(0, 0, width * 1.9, depth * 1.9, -2, 4, LIMESTONE, S.paving);
  out.round(0, 0, 4, first, r, r * 0.86, square, 4, [45, 405]);
  out.lid(corners(r * 0.86, 4, 45), first, LIMESTONE);
  // Small figures of Tritons stood on the corners of the square tower.
  for (const [x, y] of corners(r * 0.8, 4, 45)) out.round(x, y, first, first + 4, 0.9, 0.6, S.bronze, 6);
  const octagon = side * 0.36;
  out.round(0, 0, first, second, octagon, octagon * 0.92, patterned(LIMESTONE, MATERIAL.windows, 4, 6), 8, [22.5, 382.5]);
  out.lid(corners(octagon * 0.92, 8, 22.5), second, LIMESTONE);
  const lantern = side * 0.2;
  out.round(0, 0, second, third, lantern, lantern * 0.9, patterned(LIMESTONE, MATERIAL.openArcade, 3, third - second), 16);
  out.dome(0, 0, third, lantern * 0.9, lantern * 0.5, LIMESTONE, { sides: 16, rings: 3 });
  // The statue on top, thought to be of Zeus Soter or of Poseidon.
  const foot = third + lantern * 0.45;
  out.round(0, 0, foot, height - 1.5, 0.9, 0.7, S.bronze, 8);
  out.round(0, 0, height - 1.5, height, 0.55, 0.45, S.bronze, 8);
}

/**
 * The reading room of the Bibliotheca Alexandrina: a round wall of granite carved with letters, under a roof of glass and
 * aluminium that tilts towards the sea, from `low` at its front to `height` at its back.
 */
export function tilted(out: Solids, { width, depth, height, low }: Of<'tilted'>): void {
  const sides = 48;
  const ring = circle(0, 0, width / 2, sides).map(([x, y]) => [x, (y * depth) / width] as const);
  const at = (y: number) => low + ((height - low) * (depth / 2 - y)) / depth;
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % sides]!;
    // The wall stands out of a pool on the side of the sea, so it begins under the ground.
    out.quad([a[0], a[1], -4], [b[0], b[1], -4], [b[0], b[1], at(b[1])], [a[0], a[1], at(a[1])], patterned(GRANITE, MATERIAL.blocks, 2.5, 1.6));
  });
  // The roof as a fan of triangles from its middle, in the plane through the top of the wall.
  const middle = [0, 0, at(0)] as const;
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % sides]!;
    out.triangle(middle, [a[0], a[1], at(a[1])], [b[0], b[1], at(b[1])], ALUMINIUM);
  });
}
