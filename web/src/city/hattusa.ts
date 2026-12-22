// Solids for the buildings of Hattusa (hittite): rooms of mud brick on footings of stone under flat roofs of earth,
// around a paved court, in long rows of storerooms, or two towers of a gate. landmarks.ts calls them. Sizes are those of
// the recipe in content/hattusa/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number]): Surface => ({ material, colour });
/** Grey limestone of the footings, the mud brick plastered with clay, the earth of the roofs and the stone of the courts. */
const STONE = tone(MATERIAL.blocks, [166, 160, 148]);
const BRICK = tone(MATERIAL.plain, [196, 168, 128]);
const ROOF = tone(MATERIAL.plain, [168, 144, 110]);
const PAVING = tone(MATERIAL.terrace, [184, 174, 154]);
/** Mud brick that the fire turned red and black, mud brick that only fell, and the earth of the rooms the excavators cleared. */
const BURNED = tone(MATERIAL.plain, [112, 70, 52]);
const HEAPS = tone(MATERIAL.plain, [170, 140, 106]);
const CLEARED = tone(MATERIAL.sand, [176, 158, 128]);
const GRASS = tone(MATERIAL.grass, [124, 128, 82]);

/**
 * A building of Hattusa `width` across its front and `depth` deep, up to `height`: rooms around a `court`, in `rows` across
 * its depth as storerooms, or a `gate` of two towers with the way between them. A `cella` stands higher at the back, and the
 * stone footing is `socle` high. `ruin` is what the fire left, `grass` the mound it became, and `floor` the footings that
 * the excavators cleared and restored.
 */
export function hittite(out: Solids, shape: Of<'hittite'>, look: Look, seed = 0): void {
  const { width, depth, height, court, gate, cella, socle = 1.2 } = shape;
  if (look === 'grass') {
    out.prism(rectangle(0, 0, width + 4, depth + 4), -1.5, 0.6, GRASS);
    out.prism(rectangle(0, 0, width, depth), 0.6, 1.4, GRASS);
    return;
  }
  if (gate) return gateway(out, shape, look);
  if (look === 'ruin') {
    const heaps = shape.fallen ? HEAPS : BURNED;
    ragged(out, rectangle(0, 0, width, depth), 0, height * 0.55, heaps, 1.6, seed + 11);
    if (court) ragged(out, rectangle(0, 0, court[0], court[1]), 0, height * 0.45, heaps, 1.4, seed + 23);
    out.lid(rectangle(0, 0, width - 1, depth - 1), 0.5, heaps);
    return;
  }
  if (look === 'floor') return footings(out, shape, seed);
  // Footings a little wider than the walls on them.
  out.box(0, 0, width + 0.6, depth + 0.6, -1.5, socle, STONE, null);
  if (court) {
    const [cw, cd] = court;
    const backDepth = (depth - cd) / 2;
    for (const [x, y, w, d] of [
      [0, depth / 2 - backDepth / 2, width, backDepth], [0, -depth / 2 + backDepth / 2, width, backDepth],
      [-(cw / 2 + (width - cw) / 4), 0, (width - cw) / 2, cd], [cw / 2 + (width - cw) / 4, 0, (width - cw) / 2, cd],
    ] as const) out.box(x, y, w, d, socle, height, BRICK, ROOF);
    out.box(0, 0, cw, cd, -1.5, 0.3, PAVING);
    // A gate building stands out of the front, a little higher than the wings.
    out.box(0, depth / 2 + 1, Math.min(18, cw * 0.6), backDepth + 2, socle, height + 1.5, BRICK, ROOF);
  } else {
    out.box(0, 0, width, depth, socle, height, BRICK, ROOF);
  }
  if (cella) {
    const [cw, cd, ch] = cella;
    out.box(0, -depth / 2 + cd / 2, cw, cd, socle, ch, BRICK, ROOF);
  }
}

/** The footings that the excavators cleared: low walls of stone along the outside, the court and between the rooms. */
function footings(out: Solids, { width, depth, court, rows, cella }: Of<'hittite'>, seed: number): void {
  const random = dice(seed + 5);
  const low = 0.7 + random() * 0.5;
  const run = (a: Flat, b: Flat, thick = 1.4) => {
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 0.5) return;
    const [nx, ny] = [((b[1] - a[1]) / length) * (thick / 2), (-(b[0] - a[0]) / length) * (thick / 2)];
    out.prism([[a[0] - nx, a[1] - ny], [b[0] - nx, b[1] - ny], [b[0] + nx, b[1] + ny], [a[0] + nx, a[1] + ny]], -1, low * (0.8 + random() * 0.4), STONE);
  };
  const ring = (w: number, d: number, thick = 1.4) => {
    const r = rectangle(0, 0, w, d);
    r.forEach((p, i) => run(p, r[(i + 1) % 4]!, thick));
  };
  out.lid(rectangle(0, 0, width, depth), 0.08, CLEARED);
  ring(width, depth, 1.8);
  if (court) {
    const [cw, cd] = court;
    ring(cw, cd);
    out.lid(rectangle(0, 0, cw, cd), 0.12, PAVING);
    // Rooms of about six metres between the outside and the court.
    const step = 6.5;
    for (let x = -width / 2 + step; x < width / 2 - 1; x += step) {
      if (Math.abs(x) < cw / 2 - 0.5) {
        run([x, cd / 2], [x, depth / 2]);
        run([x, -cd / 2], [x, -depth / 2]);
      }
    }
    for (let y = -depth / 2 + step; y < depth / 2 - 1; y += step) {
      if (Math.abs(y) < cd / 2 - 0.5) {
        run([cw / 2, y], [width / 2, y]);
        run([-cw / 2, y], [-width / 2, y]);
      }
    }
  } else if (rows) {
    for (let i = 1; i < rows; i++) {
      const y = -depth / 2 + (i * depth) / rows;
      run([-width / 2, y], [width / 2, y], 1);
    }
    run([0, -depth / 2], [0, depth / 2], 1);
  } else {
    // Rooms in a grid.
    const across = Math.max(1, Math.round(width / 7));
    const along = Math.max(1, Math.round(depth / 7));
    for (let i = 1; i < across; i++) run([-width / 2 + (i * width) / across, -depth / 2], [-width / 2 + (i * width) / across, depth / 2], 1.1);
    for (let i = 1; i < along; i++) if (random() < 0.8) run([-width / 2, -depth / 2 + (i * depth) / along], [width / 2, -depth / 2 + (i * depth) / along], 1.1);
  }
  if (cella) {
    const [cw, cd] = cella;
    const r = rectangle(0, -depth / 2 + cd / 2, cw, cd);
    r.forEach((p, i) => run(p, r[(i + 1) % 4]!));
  }
}

/** A gate of the city: two towers of stone below and mud brick above, with the way between them under an arch. */
function gateway(out: Solids, { width, depth, height, socle = 3 }: Of<'hittite'>, look: Look): void {
  const tower = width * 0.36;
  const x = width / 2 - tower / 2;
  if (look === 'ruin') {
    for (const side of [-1, 1]) ragged(out, rectangle(side * x, 0, tower, depth), 0, height * 0.45, BURNED, 2, Math.round(width * 7 + side));
    return;
  }
  if (look === 'floor') {
    // The stone of the gate's jambs and towers, as high as it stands or was set up again.
    for (const side of [-1, 1]) out.box(side * x, 0, tower, depth, -1.5, socle, STONE);
    out.lid(rectangle(0, 0, width - 2 * tower, depth), 0.1, PAVING);
    return;
  }
  for (const side of [-1, 1]) {
    out.box(side * x, 0, tower, depth, -1.5, socle, STONE, null);
    out.box(side * x, 0, tower, depth, socle, height, BRICK, ROOF);
  }
  // The wall over the way, on its arch.
  out.box(0, 0, width - 2 * tower, depth * 0.6, height * 0.62, height - 1.2, BRICK, ROOF);
  out.lid(rectangle(0, 0, width - 2 * tower, depth), 0.1, PAVING);
}
