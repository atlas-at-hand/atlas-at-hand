// Solids for Paris: Gothic churches with their buttresses, towers and spires, and a tower of iron on four legs.
// landmarks.ts calls them. Sizes are those of the recipe in content/paris/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import type { Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const STONE: Surface = { ...S.travertine, colour: [214, 203, 178] };
const ROOF = S.slate;
/** Red brick under roofs and spires of green copper, for a cathedral whose recipe says `brick`, as Uppsala's. */
const BRICK: Surface = { ...S.brick, colour: [158, 78, 56] };
const COPPER: Surface = { ...S.slate, colour: [108, 150, 128] };
/** Windows of stained glass between the buttresses, dark from outside. */
const windows = (a: number, b: number, masonry = STONE) => patterned(masonry, MATERIAL.arcade, a, b);

/** A pointed roof on a tower or over a crossing, with eight sides. */
export const needle = (out: Solids, x: number, y: number, low: number, high: number, r: number, surface: Surface) => out.round(x, y, low, high, r, 0.08, surface, 8);

/** A round window in a wall that faces the front (1) or the back (-1), or one of the sides. */
export function rose(out: Solids, [x, y]: readonly [number, number], z: number, r: number, facing: 'front' | 'left' | 'right'): void {
  const spot = (angle: number, radius: number): [number, number, number] => {
    const [along, up] = [radius * Math.cos(angle), radius * Math.sin(angle)];
    return facing === 'front' ? [x - along, y, z + up] : facing === 'right' ? [x, y + along, z + up] : [x, y - along, z + up];
  };
  const sides = 24;
  for (let i = 0; i < sides; i++) {
    const [a, b] = [(i / sides) * 2 * Math.PI, ((i + 1) / sides) * 2 * Math.PI];
    out.quad(spot(a, r * 0.84), spot(a, r), spot(b, r), spot(b, r * 0.84), S.marble);
    // Spokes of stone in the glass.
    const glass = i % 2 ? S.dark : { ...S.dark, colour: [92, 84, 96] as const };
    out.triangle(spot(0, 0), spot(a, r * 0.84), spot(b, r * 0.84), glass);
  }
}

export function gothicTower(out: Solids, x: number, y: number, side: number, height: number, nave: number, masonry = STONE, cap = masonry, helm = false): void {
  // Much higher than the church, it carries a spire, or else a low helm where it has one.
  const top = helm ? height - side * 1.1 : height > nave * 1.75 ? height * 0.62 : height;
  const split = Math.min(nave * 0.9, top * 0.66);
  out.box(x, y, side, side, -3, split, windows(side / 2, split * 0.48, masonry), masonry);
  out.box(x, y, side * 0.94, side * 0.94, split, top, windows(side * 0.47, (top - split) * 0.98, masonry), masonry);
  for (const z of [split * 0.48, split, top]) out.box(x, y, side * 1.05, side * 1.05, z - 0.8, z + 0.5, masonry);
  for (const dx of [-1, 1]) for (const dy of [-1, 1]) {
    const [px, py] = [x + dx * side * 0.45, y + dy * side * 0.45];
    out.box(px, py, side * 0.17, side * 0.17, -3, top + 1, masonry);
    needle(out, px, py, top + 1, top + side * 0.36, side * 0.08, masonry);
  }
  if (helm) {
    // A bell-shaped cap, an open lantern on it and a short point.
    out.dome(x, y, top + 0.5, side * 0.5, side * 0.45, cap, { sides: 8, rings: 4 });
    out.round(x, y, top + side * 0.45, top + side * 0.75, side * 0.16, side * 0.16, patterned(cap, MATERIAL.arcade, 1, side * 0.3), 8);
    needle(out, x, y, top + side * 0.75, height, side * 0.18, cap);
  } else if (top < height) needle(out, x, y, top, height, side * 0.42, cap);
}

/** Its front looks out of the two towers, and its round end lies at the back. */
export function cathedral(out: Solids, { width, depth, height, transept, towers: [left, right], spire, crossing, burned, brick, helm }: Of<'cathedral'>): void {
  const [masonry, roof] = brick ? [BRICK, COPPER] : [STONE, ROOF];
  const slim = width < 20;
  const nave = slim ? width * 0.72 : width * 0.36;
  const eaves = height * 0.76;
  const aisle = slim ? 0 : height * 0.3;
  const back = -depth / 2 + width / 2;
  const front = depth / 2;
  const bay = Math.max(4, nave * 0.42);
  const high = windows(bay, eaves - aisle, masonry);
  const long = front - back;
  const middle = (front + back) / 2;
  // The nave and the choir, ending in half a circle.
  out.box(0, middle, nave, long, aisle - 3, eaves, high, null);
  out.round(0, back, aisle - 3, eaves, nave / 2, nave / 2, high, 10, [180, 360]);
  if (burned) {
    out.box(0, middle, nave, long, eaves - 1, eaves, S.dark);
  } else {
    out.gable(0, middle, nave, long, eaves, height - eaves, roof, masonry, 0.3);
    out.round(0, back, eaves, height, nave / 2 + 0.3, 0.1, roof, 10, [180, 360]);
  }
  if (!slim) {
    const low = windows(bay, aisle * 0.96, masonry);
    out.box(0, middle, width * 0.94, long, -3, aisle, low, null).round(0, back, -3, aisle, width * 0.47, width * 0.47, low, 14, [180, 360]);
    // Low roofs lean against the nave.
    for (const side of [-1, 1]) {
      const [edge, wall] = [side * width * 0.47, (side * nave) / 2];
      const [a, b] = side > 0 ? [back, front] : [front, back];
      out.quad([edge, a, aisle], [edge, b, aisle], [wall, b, aisle * 1.22], [wall, a, aisle * 1.22], roof);
    }
    out.round(0, back, aisle, aisle * 1.22, width * 0.47, nave / 2, roof, 14, [180, 360]);
  }
  buttresses(out, { masonry, width, nave, aisle, eaves, back, front: front - (left || right ? width * 0.36 : 2), bay: bay * 1.25, slim });

  const cross = back + long * 0.34;
  if (transept) {
    const wide = nave * 0.95;
    out.box(0, cross, transept, wide, -3, eaves, high, null);
    if (!burned) out.gableAcross(0, cross, transept, wide, eaves, height - eaves, roof, masonry, 0.3);
    rose(out, [transept / 2 + 0.35, cross], eaves * 0.68, wide * 0.4, 'right');
    rose(out, [-transept / 2 - 0.35, cross], eaves * 0.68, wide * 0.4, 'left');
  }
  if (crossing && !burned) {
    const side = nave * 0.94;
    out.box(0, cross, side, side, eaves, crossing, windows(side / 2, (crossing - eaves) * 0.48, masonry), masonry);
    for (const dx of [-1, 1]) for (const dy of [-1, 1]) needle(out, (dx * side) / 2, cross + (dy * side) / 2, crossing - 1, crossing + side * 0.5, side * 0.1, masonry);
    if (spire) needle(out, 0, cross, crossing, spire, side * 0.46, roof);
  } else if (spire && !burned) {
    const [r, foot] = [Math.max(1.2, nave * 0.17), height - 2];
    const stage = foot + (spire - foot) * 0.3;
    out.round(0, cross, foot, stage, r, r * 0.86, patterned(roof, MATERIAL.arcade, r * 0.75, stage - foot), 8);
    needle(out, 0, cross, stage, spire, r * 1.05, roof);
  }

  // The front: two towers with the wall of the nave between them, or that wall alone.
  const side = width * 0.31;
  const two = left > 0 && right > 0;
  const doors = height * 0.24;
  const wall = two ? { across: width, deep: side, top: eaves * 1.02 } : { across: slim ? width : nave * 1.12, deep: 2.5, top: eaves };
  out.box(0, front - wall.deep / 2 + 0.4, wall.across, wall.deep, -3, wall.top, patterned(masonry, MATERIAL.plain, 0, 0), masonry);
  if (!two) out.gable(0, front - wall.deep / 2 + 0.4, wall.across, wall.deep, wall.top, height - eaves + 1, roof, masonry, 0.2);
  for (const x of slim ? [0] : [-1, 0, 1]) {
    // The doors, each under a pointed arch.
    const [wide, at] = [wall.across * (slim ? 0.4 : 0.22), x * wall.across * 0.315];
    const y = front + 0.75;
    out.quad([at + wide / 2, y, -1], [at - wide / 2, y, -1], [at - wide / 2, y, doors * 0.55], [at + wide / 2, y, doors * 0.55], S.dark);
    out.triangle([at + wide / 2, y, doors * 0.55], [at - wide / 2, y, doors * 0.55], [at, y, doors], S.dark);
  }
  rose(out, [0, front + 0.8], eaves * 0.64, Math.min(nave * 0.36, eaves * 0.2), 'front');
  for (const [x, tall] of [[-1, left], [1, right]] as const) if (tall) gothicTower(out, x * (width / 2 - side / 2), front - side / 2 + 0.2, side, tall, height, masonry, brick ? roof : masonry, helm);
}

/** Piers outside the walls, with arches that fly over the aisles to hold the vault. */
function buttresses(out: Solids, { masonry, width, nave, aisle, eaves, back, front, bay, slim }: { masonry: Surface; width: number; nave: number; aisle: number; eaves: number; back: number; front: number; bay: number; slim: boolean }): void {
  const outer = slim ? nave / 2 + 1.2 : width * 0.5;
  const tops = slim ? eaves * 0.98 : aisle + (eaves - aisle) * 0.45;
  const pier = (x: number, y: number, ux: number, uy: number) => {
    const [deep, thick] = [slim ? 2.2 : width * 0.07, 1.1];
    const at = (out_: number, aside: number): [number, number] => [x + ux * out_ - uy * aside, y + uy * out_ + ux * aside];
    out.prism([at(-deep / 2, -thick / 2), at(deep / 2, -thick / 2), at(deep / 2, thick / 2), at(-deep / 2, thick / 2)], -3, tops, masonry);
    const [px, py] = at(0, 0);
    needle(out, px, py, tops, tops + Math.max(2.4, (eaves - aisle) * 0.2), 0.85, masonry);
    if (slim) return;
    // The flying arch, as a thin sloping beam that shows from both sides.
    const reach = Math.hypot(x, Math.min(0, y - back)) - nave / 2;
    const [foot, head] = [tops * 0.94, aisle + (eaves - aisle) * 0.82];
    for (const aside of [-0.35, 0.35]) {
      const [a, b] = [at(0, aside), at(-reach, aside)];
      const ring = [[...a, foot - 1.6], [...b, head - 1.6], [...b, head], [...a, foot]] as const;
      if (aside > 0) out.quad(ring[0], ring[1], ring[2], ring[3], masonry);
      else out.quad(ring[3], ring[2], ring[1], ring[0], masonry);
    }
    const [a, b, c, d] = [at(0, -0.35), at(0, 0.35), at(-reach, 0.35), at(-reach, -0.35)];
    out.quad([...a, foot], [...b, foot], [...c, head], [...d, head], masonry);
  };
  const count = Math.max(2, Math.round((front - back) / bay));
  for (let i = 0; i <= count; i++) for (const side of [-1, 1]) pier(side * outer, back + ((front - back) * i) / count, side, 0);
  for (let i = 1; i < 8; i++) {
    const angle = Math.PI + (i / 8) * Math.PI;
    pier(outer * Math.cos(angle), back + outer * Math.sin(angle), Math.cos(angle), Math.sin(angle));
  }
}

/** Half of the Eiffel Tower's width at some heights, and the width of one of its legs, as shares of its side and its height. */
const PROFILE: readonly (readonly [height: number, half: number, leg: number])[] = [
  [0, 0.5, 0.2], [0.06, 0.435, 0.18], [0.12, 0.365, 0.155], [0.174, 0.283, 0.13], [0.25, 0.215, 0.105], [0.35, 0.152, 0.085],
];
/** The colours that warn aircraft. */
const ORANGE: Surface = { ...S.iron, colour: [214, 92, 46] };
const WHITE_STEEL: Surface = { ...S.iron, colour: [226, 222, 214] };

/** Above the second floor the four legs are one. */
const SHAFT: readonly (readonly [height: number, half: number])[] = [[0.35, 0.152], [0.43, 0.112], [0.53, 0.083], [0.65, 0.06], [0.75, 0.047], [0.837, 0.04]];

export function lattice(out: Solids, { side, height, colour }: Of<'lattice'>): void {
  const iron = (a: number, band = 0) => patterned(colour && band % 2 ? WHITE_STEEL : colour ? ORANGE : S.iron, MATERIAL.lattice, a, a);
  const solid: Surface = { ...S.iron, material: MATERIAL.plain };
  /** A slanting box between two squares. */
  const between = (low: number, high: number, a: readonly (readonly [number, number])[], b: typeof a, surface: Surface) => {
    let along = 0;
    a.forEach((from, i) => {
      const j = (i + 1) % a.length;
      const [to, up, beside] = [a[j]!, b[j]!, b[i]!];
      const wide = Math.hypot(to[0] - from[0], to[1] - from[1]);
      const narrow = Math.hypot(up[0] - beside[0], up[1] - beside[1]);
      const spare = (wide - narrow) / 2;
      out.quad([...from, low], [...to, low], [...up, high], [...beside, high], surface, [[along, low], [along + wide, low], [along + wide - spare, high], [along + spare, high]]);
      along += wide;
    });
  };
  const leg = (sx: number, sy: number, half: number, wide: number) => {
    const [a, b] = [side * half, side * (half - wide)];
    const ring = [[b, b], [a, b], [a, a], [b, a]].map(([x, y]) => [x! * sx, y! * sy] as const);
    return sx * sy > 0 ? ring : ring.reverse();
  };
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
    out.box(sx * side * 0.4, sy * side * 0.4, side * 0.22, side * 0.22, -3, 2, STONE);
    PROFILE.slice(1).forEach(([high, half, wide], i) => {
      const [low, from, thick] = PROFILE[i]!;
      between(low * height, high * height, leg(sx, sy, from, thick), leg(sx, sy, half, wide), iron(5, i));
    });
  }
  const square = (half: number) => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => [x! * half * side, y! * half * side] as const);
  SHAFT.slice(1).forEach(([high, half], i) => between(SHAFT[i]![0] * height, high * height, square(SHAFT[i]![1]), square(half), iron(4 - i * 0.5, i + 1)));
  // Three floors, the cabin at the top and the mast.
  for (const [at, half, thick] of [[0.174, 0.3, 6], [0.35, 0.17, 4.5], [0.837, 0.07, 5]] as const) out.box(0, 0, half * 2 * side, half * 2 * side, at * height - thick * 0.4, at * height + thick * 0.6, solid);
  out.round(0, 0, height * 0.85, height * 0.905, side * 0.045, side * 0.02, solid, 8).round(0, 0, height * 0.9, height, 1.2, 0.2, solid, 6);
  // The arches between the legs, which only decorate it.
  const [r, spring, steps] = [side * 0.29, height * 0.028, 14];
  for (const turn of [0, 1, 2, 3]) {
    const place = (x: number, z: number): [number, number, number] => {
      // They lean inward with the legs.
      const y = side * (0.47 - (z / height) * 1.1);
      return turn === 0 ? [-x, y, z] : turn === 1 ? [x, -y, z] : turn === 2 ? [y, x, z] : [-y, -x, z];
    };
    for (let i = 0; i < steps; i++) {
      const [a, b] = [(i / steps) * Math.PI, ((i + 1) / steps) * Math.PI];
      const spot = (angle: number, radius: number) => place(radius * Math.cos(angle), spring + radius * Math.sin(angle));
      out.quad(spot(a, r * 0.9), spot(a, r), spot(b, r), spot(b, r * 0.9), solid);
    }
  }
}
