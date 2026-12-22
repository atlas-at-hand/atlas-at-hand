// Solids for things of Troy that no other city has: the long halls with an open porch (megaron), the paved ramp of the second
// citadel, Schliemann's trench and the wooden horse. landmarks.ts calls them. Sizes are those of the recipe in
// content/troy/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const STONE: Surface = { material: MATERIAL.blocks, colour: [172, 162, 142] };
const CLAY: Surface = { material: MATERIAL.plain, colour: [204, 178, 138] };
const ROOF: Surface = { material: MATERIAL.plain, colour: [172, 148, 112] };
const BURNED: Surface = { material: MATERIAL.plain, colour: [112, 70, 52] };
const EARTH: Surface = { material: MATERIAL.sand, colour: [190, 170, 134] };
const TURF: Surface = { material: MATERIAL.grass, colour: [128, 130, 84] };
const PINE: Surface = { material: MATERIAL.blocks, colour: [134, 98, 66] };

/**
 * A megaron `width` across its front and `depth` deep up to `height`: one long room of mud brick on a footing of stone under a
 * flat roof, whose side walls run on to an open `porch`. `ruin` is what a fire left, `grass` the mound over it, and `floor` the
 * footings that the excavators cleared.
 */
export function megaron(out: Solids, { width, depth, height, porch }: Of<'megaron'>, look: Look, seed = 0): void {
  const front = depth / 2;
  const inner = front - porch;
  const wall = Math.max(0.8, Math.min(1.4, width * 0.1));
  if (look === 'grass') {
    out.prism(rectangle(0, 0, width + 2, depth + 2), -1.5, 1, TURF);
    return;
  }
  if (look === 'ruin') {
    ragged(out, rectangle(0, 0, width, depth), 0, height * 0.5, BURNED, wall, seed + 3);
    out.lid(rectangle(0, 0, width - 1, depth - 1), 0.4, BURNED);
    return;
  }
  const side = (width - wall) / 2;
  if (look === 'floor') {
    out.lid(rectangle(0, 0, width, depth), 0.08, EARTH);
    for (const x of [-side, side]) out.box(x, 0, wall, depth, -1, 0.9, STONE);
    for (const y of [-front + wall / 2, inner - wall / 2]) out.box(0, y, width, wall, -1, 0.8, STONE);
    return;
  }
  out.box(0, 0, width + 0.5, depth + 0.5, -1.5, 0.9, STONE);
  out.box(0, (inner - front) / 2, width, inner + front, 0.9, height, CLAY, ROOF);
  for (const x of [-side, side]) out.box(x, (inner + front) / 2, wall, porch, 0.9, height, CLAY, ROOF);
  // The roof runs on over the porch, on posts where it is wide, and the door stands dark in its back wall.
  out.box(0, (inner + front) / 2, width, porch, height - 0.7, height, PINE, ROOF);
  if (width > 9) for (const x of [-width / 6, width / 6]) out.box(x, front - 0.6, 0.6, 0.6, 0.9, height - 0.7, PINE);
  out.box(0, inner + 0.05, Math.min(3, width * 0.3), 0.1, 0.9, Math.min(height * 0.6, 4), S.dark);
}

/** A ramp paved with slabs, `width` wide and `depth` long, between low kerbs. It rises to `height` at its back. */
export function ramp(out: Solids, { width, depth, height }: Of<'ramp'>): void {
  const [w, d] = [width / 2, depth / 2];
  const slab = (x0: number, x1: number, up: number, surface: Surface) => {
    out.quad([x0, d, up], [x1, d, up], [x1, -d, height + up], [x0, -d, height + up], surface);
    out.quad([x0, d, -1], [x1, d, -1], [x1, d, up], [x0, d, up], surface);
    out.quad([x1, -d, -1], [x0, -d, -1], [x0, -d, height + up], [x1, -d, height + up], surface);
    out.quad([x1, d, -1], [x1, -d, -1], [x1, -d, height + up], [x1, d, up], surface);
    out.quad([x0, -d, -1], [x0, d, -1], [x0, d, up], [x0, -d, height + up], surface);
  };
  slab(-w, w, 0.15, { ...S.paving, colour: [192, 180, 154] });
  slab(-w - 0.7, -w, 0.6, STONE);
  slab(w, w + 0.7, 0.6, STONE);
}

/** An excavator's trench `width` wide that runs `depth` along its front's direction: bare earth between two heaps `height` high, with old walls across it. The heaps are under grass, or `bare` in the desert. */
export function trench(out: Solids, { width, depth, height, bare }: Of<'trench'>): void {
  const [w, d] = [width / 2, depth / 2];
  const heap = width * 0.24;
  out.lid(rectangle(0, 0, width - 1, depth), 0.12, EARTH);
  for (const side of [-1, 1]) {
    const x = (off: number) => side * (w - off);
    const strip = (a: number, za: number, b: number, zb: number, surface: Surface) => {
      const [y0, y1] = side > 0 ? [-d, d] : [d, -d];
      out.quad([x(a), y0, za], [x(a), y1, za], [x(b), y1, zb], [x(b), y0, zb], surface);
    };
    strip(0, -1, heap * 0.6, height, bare ? EARTH : TURF);
    strip(heap * 0.6, height, heap, 0, EARTH);
    for (const y of [d, -d]) {
      const face = [[x(0), y, -1], [x(heap * 0.6), y, height], [x(heap), y, 0]] as const;
      if (y * side > 0) out.triangle(face[0], face[1], face[2], EARTH);
      else out.triangle(face[0], face[2], face[1], EARTH);
    }
  }
  // The walls of the first Troy, which Schliemann left across the floor.
  for (const [y, long] of [[-0.18, 0.8], [-0.06, 0.6], [0.05, 0.75], [0.17, 0.55]] as const) out.box(0, y * depth, (width - 2 * heap) * long, 0.9, -0.5, 1, STONE);
}

/** The wooden horse of the visitors: a cabin for a body on four legs, a neck with a mane and a head, up to `height`. It looks to its front. */
export function horse(out: Solids, { width, depth, height }: Of<'horse'>): void {
  const [belly, back] = [height * 0.32, height * 0.6];
  const long = depth * 0.62;
  out.box(0, 0, width * 1.15, depth * 0.9, -0.5, 0.5, PINE);
  for (const x of [-0.36, 0.36]) for (const y of [-0.42, 0.42]) out.box(x * width, y * long, width * 0.2, width * 0.24, 0.5, belly, PINE);
  out.box(0, 0, width, long, belly, back, PINE);
  // The hut on its back, under a roof of boards, and windows along the body.
  out.box(0, -long * 0.12, width * 0.7, long * 0.42, back, height * 0.74, PINE);
  out.gable(0, -long * 0.12, width * 0.7, long * 0.42, height * 0.74, height * 0.07, S.wood, PINE);
  for (const side of [-1, 1]) for (const y of [-0.28, 0, 0.28]) out.box(side * width * 0.5, y * long, 0.12, long * 0.13, belly + (back - belly) * 0.4, belly + (back - belly) * 0.8, S.dark);
  const steps = 5;
  for (let i = 0; i < steps; i++) {
    const t = i / (steps - 1);
    out.box(0, long * 0.44 + t * depth * 0.13, width * (0.5 - 0.12 * t), depth * 0.17, back - 1 + t * height * 0.24, back + 0.6 + t * height * 0.28, PINE);
  }
  out.box(0, long * 0.44 + depth * 0.22, width * 0.34, depth * 0.26, height * 0.84, height * 0.94, PINE);
  for (const x of [-0.11, 0.11]) out.box(x * width, long * 0.44 + depth * 0.13, width * 0.08, 0.3, height * 0.94, height, PINE);
  out.box(0, -long / 2 - 0.2, width * 0.16, 0.4, belly * 0.6, back, S.wood);
}
