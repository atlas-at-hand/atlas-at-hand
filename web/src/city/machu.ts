// Solids for the buildings of Machu Picchu: houses of white granite with steep gables under thatch, open halls
// (wayrana), the curved wall of the Torreón, gateways and fountains. landmarks.ts calls them. Sizes are those of the
// recipe in content/machu_picchu/landmarks.yaml. A ruin keeps its walls and gables to their full height, as most at
// Machu Picchu do, and loses its roof.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import type { Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** Granite of the ridge, light grey: field stone set in clay, and blocks cut to fit for the temples and the palace. */
const ROUGH: Surface = { material: MATERIAL.blocks, colour: [166, 160, 148] };
const FINE: Surface = { material: MATERIAL.blocks, colour: [186, 180, 166] };
const THATCH: Surface = { material: MATERIAL.thatch, colour: [158, 134, 88] };
const DARK: Surface = { material: MATERIAL.plain, colour: [52, 48, 44] };
const WATER: Surface = { material: MATERIAL.plain, colour: [92, 112, 118] };
const LOGS: Surface = { material: MATERIAL.plain, colour: [112, 88, 62] };
/** Metres of rise for each metre in from the eaves: Inca thatch was steep. */
const STEEP = 1.2;
const THICK = 0.75;

/** A wall from one corner to another, `THICK` deep on its inner side (the left, going from `a` to `b`). */
function side(out: Solids, a: Flat, b: Flat, low: number, high: number, stone: Surface): void {
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (length < 0.2) return;
  const [nx, ny] = [(-(b[1] - a[1]) / length) * THICK, ((b[0] - a[0]) / length) * THICK];
  out.prism([a, b, [b[0] + nx, b[1] + ny], [a[0] + nx, a[1] + ny]], low, high, stone);
}

/** A gable of stone across the house at `x`, from the eaves at `high` up to its ridge, both faces and its sloping tops. */
function gableWall(out: Solids, x: number, d: number, high: number, rise: number, stone: Surface): void {
  const [a, b] = [x - THICK / 2, x + THICK / 2];
  out.triangle([b, -d, high], [b, d, high], [b, 0, high + rise], stone);
  out.triangle([a, d, high], [a, -d, high], [a, 0, high + rise], stone);
  out.quad([a, -d, high], [b, -d, high], [b, 0, high + rise], [a, 0, high + rise], stone);
  out.quad([b, d, high], [a, d, high], [a, 0, high + rise], [b, 0, high + rise], stone);
}

/** Dark trapezoids, wider at the foot, in a wall at `y` facing the way `facing` says, `count` of them along `width`. */
function openings(out: Solids, width: number, y: number, facing: 1 | -1, count: number, low: number, high: number, wide: number): void {
  for (let i = 0; i < count; i++) {
    const x = -width / 2 + ((i + 0.5) * width) / count;
    const top = wide * 0.8;
    const [p, q] = [y + facing * 0.03, y + facing * 0.03];
    if (facing === 1) out.quad([x - wide / 2, p, low], [x + wide / 2, p, low], [x + top / 2, q, high], [x - top / 2, q, high], DARK);
    else out.quad([x + wide / 2, p, low], [x - wide / 2, p, low], [x - top / 2, q, high], [x + top / 2, q, high], DARK);
  }
}

/**
 * A building of Machu Picchu, `width` along its front, which faces +y. Rooms side by side under one ridge, with gables on
 * the short ends and between the rooms; `open` leaves its front without a wall (a wayrana), `curve` closes its back with
 * a half round (the Torreón), `windows` opens the back wall, `yard` is a walled court without a roof, `gate` a gateway
 * in a thick wall (or with `open` a gap in it with logs across), and `fountain` a stone basin with the channel's spout
 * in a back wall.
 */
export function wasi(out: Solids, shape: Of<'wasi'>, look: Look): void {
  const { width, depth, height, rooms = 1, open, curve, windows = 0, yard, gate, fountain, fine, plinth = 0 } = shape;
  const stone = fine ? FINE : ROUGH;
  const [w, d] = [width / 2, depth / 2];
  const low = plinth;
  if (plinth > 0) out.box(0, 0, width + 1.2, depth + 1.2, -1.5, plinth, ROUGH);
  if (fountain) {
    out.box(0, -d + 0.4, width, 0.8, low - 1.5, low + height, stone);
    out.box(0, 0.3, width, depth - 0.8, low - 1.5, low + 0.35, stone, WATER);
    out.box(0, -d + 0.9, 0.25, 0.4, low + height * 0.6, low + height * 0.65, stone);
    return;
  }
  if (gate) {
    // Two piers of fitted stone and a lintel, with the trapezoid passage between them. An open gate is a gap in a wall
    // that holds up a path, with two logs across it.
    const passage = open ? width * 0.4 : Math.min(2.2, width * 0.3);
    for (const s of [-1, 1]) out.box(s * (passage / 2 + (w - passage / 2) / 2), 0, w - passage / 2, depth, low - 1.5, low + height, stone);
    if (!open) out.box(0, 0, passage + 0.4, depth, low + height * 0.78, low + height, stone);
    else for (const s of [-1, 1]) out.box(0, s * depth * 0.2, passage + 1, 0.3, low + height - 0.3, low + height, LOGS);
    return;
  }
  const ring: Flat[] = [[-w, -d], [w, -d], [w, d], [-w, d]];
  if (yard) {
    ring.forEach((a, i) => side(out, a, ring[(i + 1) % 4]!, low - 1.5, low + height, stone));
    openings(out, width, d, 1, 1, low, low + Math.min(height, 2.2) * 0.9, 1.3);
    return;
  }
  // The back, the two ends and the front, each wall inside the outline.
  if (curve) {
    out.round(0, -d, low - 1.5, low + height, w, w, stone, 22, [180, 360]);
    out.round(0, -d, low - 1.5, low + height, w - THICK, w - THICK, stone, 22, [360, 180]);
    out.round(0, -d, low + height, low + height, w, w - THICK, stone, 22, [180, 360]);
  } else {
    side(out, [-w, -d], [w, -d], low - 1.5, low + height, stone);
  }
  side(out, [w, -d], [w, d], low - 1.5, low + height, stone);
  side(out, [-w, d], [-w, -d], low - 1.5, low + height, stone);
  if (!open) side(out, [w, d], [-w, d], low - 1.5, low + height, stone);
  const doors = open ? 0 : Math.max(1, Math.round(width / 7));
  openings(out, width, d, 1, doors, low, low + Math.min(height * 0.8, 2.1), 1.1);
  if (windows) openings(out, width, -d, -1, windows, low + height * 0.35, low + height * 0.75, 1.1);
  if (curve) {
    // The temple on the rock is a single room under a cone of thatch.
    if (look === 'whole') out.round(0, -d * 0.4, low + height, low + height + w * STEEP, w + 0.5, 0.2, THATCH, 18);
    return;
  }
  // Gables on the ends and between the rooms; a ruin keeps them, a whole house has thatch over them.
  const rise = Math.min(d * STEEP, 6);
  for (let i = 0; i <= rooms; i++) {
    const x = -w + THICK / 2 + ((width - THICK) * i) / rooms;
    if (i > 0 && i < rooms) out.box(x, 0, THICK, depth - 0.2, low - 1.5, low + height, stone);
    gableWall(out, x, d, low + height, rise * (1 - THICK / (2 * d)), stone);
  }
  if (look === 'whole') out.gableAcross(0, 0, width, depth, low + height, rise, THATCH, stone, 0.5);
}
