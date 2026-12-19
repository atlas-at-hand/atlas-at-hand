// Solids for Timbuktu: the mosques and tombs of banco (mud brick) on the bend of the Niger, with their buttresses,
// pinnacles and the wooden stakes (toron) that stand out of their towers. landmarks.ts calls them. Sizes are those of the
// recipe in content/timbuktu/landmarks.yaml, and `height` is the top of the walls above the ground.

import { type Colour, MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (colour: Colour, material: Surface['material'] = MATERIAL.plain): Surface => ({ material, colour });
/** Mud plaster gone grey-brown in the sun, the paler plaster of tombs renewed each year, and limewash. */
const BANCO: Record<'grey' | 'pale' | 'white', Surface> = {
  grey: tone([172, 150, 118]),
  pale: tone([196, 176, 140]),
  white: tone([226, 220, 204]),
};
/** The flat roofs of earth on palm beams, the sand of the courts, and the dark wood of the stakes and doors. */
const ROOF = tone([158, 138, 108]);
const SAND = { ...S.sand, colour: [210, 186, 140] as Colour };
const WOOD = tone([88, 66, 46]);
const SHADE = tone([70, 56, 42]);

/** Walls that lean in a little as they rise, from a rectangle at the ground to one smaller by `lean` on each side at the top. */
function leaning(out: Solids, x: number, y: number, width: number, depth: number, low: number, high: number, lean: number, surface: Surface): Flat[] {
  const ring = rectangle(x, y, width, depth);
  const top = rectangle(x, y, width - 2 * lean, depth - 2 * lean);
  ring.forEach((from, i) => {
    const j = (i + 1) % ring.length;
    out.quad([...from, low], [...ring[j]!, low], [...top[j]!, high], [...top[i]!, high], surface);
  });
  return top;
}

/** Buttresses along each side of a rectangle every `step` metres, rising above the parapet as rounded pinnacles. */
function buttresses(out: Solids, x: number, y: number, width: number, depth: number, high: number, step: number, wall: Surface, corners = true): void {
  const pinnacle = Math.min(1.6, 0.6 + high * 0.06);
  const side = Math.min(1.2, 0.45 + high * 0.04);
  const sides: [Flat, Flat][] = [[[x - width / 2, y - depth / 2], [x + width / 2, y - depth / 2]], [[x + width / 2, y - depth / 2], [x + width / 2, y + depth / 2]],
    [[x + width / 2, y + depth / 2], [x - width / 2, y + depth / 2]], [[x - width / 2, y + depth / 2], [x - width / 2, y - depth / 2]]];
  for (const [[ax, ay], [bx, by]] of sides) {
    const length = Math.hypot(bx - ax, by - ay);
    const count = Math.max(1, Math.round(length / step));
    for (let k = corners ? 0 : 1; k < count; k++) {
      const t = k / count;
      const [px, py] = [ax + (bx - ax) * t, ay + (by - ay) * t];
      out.box(px, py, side, side, -1, high + pinnacle * 0.7, wall, null);
      out.round(px, py, high + pinnacle * 0.7, high + pinnacle, side * 0.5, side * 0.12, wall, 6);
    }
  }
}

/** Rows of wooden stakes standing out of a wall from `low` to `high`, this many metres apart along it and up it. */
function stakes(out: Solids, [ax, ay]: Flat, [bx, by]: Flat, low: number, high: number, inset: number, gap = 1.1): void {
  const length = Math.hypot(bx - ax, by - ay);
  if (length < 1.5) return;
  const [ux, uy] = [(bx - ax) / length, (by - ay) / length];
  // Outward is to the right of the way round, as the rings run anticlockwise.
  const [nx, ny] = [uy, -ux];
  const random = dice(length * 13 + low);
  for (let z = low + gap; z < high - 0.6; z += gap) {
    const shrink = inset * ((z - low) / Math.max(1, high - low));
    for (let s = gap * 0.7; s < length - gap * 0.4; s += gap) {
      if (random() < 0.15) continue;
      const [px, py] = [ax + ux * s + nx * (0.35 - shrink), ay + uy * s + ny * (0.35 - shrink)];
      out.box(px, py, Math.abs(ux) * 0.14 + Math.abs(nx) * 0.75, Math.abs(uy) * 0.14 + Math.abs(ny) * 0.75, z, z + 0.14, WOOD, WOOD);
    }
  }
}

/**
 * A tower of banco that narrows to its top, as the minarets of Timbuktu do, with a crown of pinnacles and rows of
 * stakes on its sides. `side` is its width at the ground.
 */
export function minaret(out: Solids, x: number, y: number, side: number, height: number, wall: Surface, withStakes = true): void {
  const top = height * 0.9;
  const narrow = side * 0.42;
  const ring = rectangle(x, y, side, side);
  const lean = (side - narrow) / 2;
  const upper = leaning(out, x, y, side, side, -1, top, lean, wall);
  out.lid(upper, top, ROOF);
  // A small top storey with its pinnacles at the corners and the middle.
  out.box(x, y, narrow * 0.55, narrow * 0.55, top, height, wall);
  for (const [cx, cy] of upper) out.round(cx * 0.92 + x * 0.08, cy * 0.92 + y * 0.08, top, top + (height - top) * 0.8, narrow * 0.12, narrow * 0.04, wall, 6);
  if (!withStakes) return;
  ring.forEach((from, i) => stakes(out, from, ring[(i + 1) % 4]!, 0.5, top, lean, Math.max(1, Math.min(1.5, height / 12))));
}

/** Walls standing in pieces, worn down by the rain, as a ruin of banco. */
function worn(out: Solids, width: number, depth: number, height: number, wall: Surface): void {
  const ring = rectangle(0, 0, width, depth);
  const random = dice(width * 11 + depth * 3);
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    const pieces = Math.max(2, Math.round(Math.hypot(to[0] - from[0], to[1] - from[1]) / 3));
    for (let k = 0; k < pieces; k++) {
      if (random() < 0.35) continue;
      const at = (t: number): Flat => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
      const [a, b, high] = [at(k / pieces), at((k + 1) / pieces), height * (0.2 + random() * 0.45)];
      out.wall(a, b, -1, high, wall).wall(b, a, -1, high, wall);
    }
  });
}

/**
 * A mosque or a tomb of banco. Its walls lean in a little and have buttresses that rise above the parapet as pinnacles.
 * A mosque has its prayer hall under a flat roof of earth at the back, towards Mecca, an open `court` in front of it
 * with lower galleries on its sides, and `towers` that narrow to their tops with stakes standing out of them. A `tomb`
 * is a small closed room, with a low mound of earth on its roof.
 */
export function sahel(out: Solids, shape: Of<'sahel'>, look: Look): void {
  const { width, depth, height, court, towers = [], step = 3.2, colour = 'grey', tomb = false } = shape;
  const wall = BANCO[colour];
  if (look === 'ruin') {
    worn(out, width, depth, height, wall);
    for (const t of towers) out.box(t.at[0], t.at[1], t.side * 0.8, t.side * 0.8, -1, t.height * 0.3, wall);
    return;
  }
  const lean = Math.min(0.6, height * 0.04);
  const top = leaning(out, 0, 0, width, depth, -2, height, lean, wall);
  buttresses(out, 0, 0, width + 0.5, depth + 0.5, height, step, wall);
  if (tomb) {
    out.lid(top, height, ROOF);
    // A low dome of earth over the grave, and a door of dark wood.
    out.dome(0, 0, height, Math.min(width, depth) * 0.32, Math.min(width, depth) * 0.18, wall, { sides: 10, rings: 3 });
    out.box(0, depth / 2 + 0.02, Math.min(1.1, width * 0.3), 0.05, 0, Math.min(2, height * 0.6), WOOD, null);
    return;
  }
  if (!court) {
    out.lid(top, height, ROOF);
  } else {
    // The court lies in front of the hall, with galleries on its sides and in front of it under a lower roof.
    const [cw, cd] = court;
    const side = Math.max(2, (width - cw) / 2);
    const front = Math.max(2, Math.min(side, depth - cd - 6));
    const cy = depth / 2 - front - cd / 2;
    const hall = cy - cd / 2 + depth / 2;
    const gallery = height * 0.8;
    const inner = rectangle(0, cy, cw, cd);
    inner.forEach((from, k) => out.wall(inner[(k + 1) % 4]!, from, 0, gallery, wall));
    out.lid(inner, 0.15, SAND);
    // Each roof is drawn as a slab a little below the parapet, and the hall's runs to the walls at the back.
    const roofs: [number, number, number, number, number][] = [
      [0, -depth / 2 + hall / 2, width - lean * 2, hall - lean, height - 0.4],
      [-(cw / 2 + side / 2), cy, side, cd, gallery],
      [cw / 2 + side / 2, cy, side, cd, gallery],
      [0, depth / 2 - front / 2, width - lean * 2, front, gallery],
    ];
    for (const [x, y, w, d, z] of roofs) if (w > 0.5 && d > 0.5) out.lid(rectangle(x, y, w, d), z, ROOF);
    // The arches of the hall that look into the court, as a dark band.
    out.wall([cw / 2, cy - cd / 2 - 0.05], [-cw / 2, cy - cd / 2 - 0.05], 0.2, Math.min(gallery, 3.2), SHADE);
  }
  // Doors of wood in the middle of the front and the sides.
  out.box(0, depth / 2 + 0.05, Math.min(2.2, width * 0.12), 0.1, 0, Math.min(3, height * 0.6), WOOD, null);
  for (const t of towers) minaret(out, t.at[0], t.at[1], t.side, t.height, wall);
  // Stakes along the top of the walls, as on the mosques of Timbuktu.
  const ring = rectangle(0, 0, width, depth);
  ring.forEach((from, i) => stakes(out, from, ring[(i + 1) % 4]!, height * 0.55, height, lean, 2.4));
}
