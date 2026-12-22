// Solids for Genoa: the Lanterna, the cathedral and the churches in stripes of white and dark stone, the gate of 1155, and
// what the port and the valley of the Polcevera got in the 20th and 21st centuries. landmarks.ts calls them. Sizes are those of the
// recipes in content/genoa/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, type Point, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [x: number, y: number];

/** White marble, and the black stone of Promontorio between it. */
const WHITE: Surface = { ...S.marble, colour: [226, 220, 206] };
const BLACK: Surface = { ...S.marble, colour: [82, 84, 84] };
/** The grey-brown limestone of the walls and towers. */
const GREY: Surface = { ...S.travertine, colour: [172, 162, 144] };
/** The pale stone of the Lanterna. */
const PALE: Surface = { ...S.travertine, colour: [206, 194, 172] };
const SLATE = S.slate;
const DARK = S.dark;
const STEEL: Surface = { ...S.lead, colour: [226, 228, 228] };
const BETON: Surface = { ...S.concrete, material: MATERIAL.plain, colour: [178, 174, 164] };
const ROAD: Surface = { ...S.paving, colour: [112, 112, 114] };

/** Walls around a ring in courses of white and black marble. */
function striped(out: Solids, ring: readonly Flat[], low: number, high: number, course: number, top: Surface | null = null): void {
  const count = Math.max(1, Math.round((high - low) / course));
  for (let i = 0; i < count; i++) out.prism(ring, low + ((high - low) * i) / count, low + ((high - low) * (i + 1)) / count, i % 2 ? BLACK : WHITE, i === count - 1 ? top : null);
}

/** Square merlons around the edge of a flat top. */
function merlons(out: Solids, x: number, y: number, width: number, depth: number, z: number, stone: Surface, size: number): void {
  const ring = rectangle(x, y, width - size * 0.6, depth - size * 0.6);
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    const count = Math.max(2, Math.round(Math.hypot(to[0] - from[0], to[1] - from[1]) / (size * 2.1)));
    const across = i % 2 === 1;
    for (let k = 0; k < count; k++) {
      out.box(from[0] + ((to[0] - from[0]) * k) / count, from[1] + ((to[1] - from[1]) * k) / count, across ? size * 0.6 : size, across ? size : size * 0.6, z, z + size * 1.4, stone);
    }
  });
}

/** A disc that stands upright and looks to the front. */
function eye(out: Solids, x: number, y: number, z: number, r: number, skin: Surface): void {
  const ring = circle(0, 0, r, 16).map(([u, v]) => [x - u, y, z + v] as const);
  for (let k = 1; k + 1 < ring.length; k++) out.triangle(ring[0]!, ring[k]!, ring[k + 1]!, skin);
}

/** A round arch that is dark inside, on a face at `y`. */
function doorway(out: Solids, x: number, y: number, wide: number, high: number, skin: Surface = DARK): void {
  out.box(x, y, wide, 0.3, 0, high - wide / 2, skin);
  eye(out, x, y + 0.16, high - wide / 2, wide / 2, skin);
}

/** A straight bar between two points, seen from every side. */
function bar(out: Solids, a: Point, b: Point, thick: number, skin: Surface): void {
  const [dx, dy, dz] = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const long = Math.hypot(dx, dy, dz) || 1;
  const flat = Math.hypot(dx, dy);
  // One side runs level, and the other square to it and to the bar.
  const [ux, uy] = flat > 0.01 ? [-dy / flat, dx / flat] : [1, 0];
  const [vx, vy, vz] = [(-uy * dz) / long, (ux * dz) / long, (uy * dx - ux * dy) / long];
  const h = thick / 2;
  const ring = ([x, y, z]: Point) => ([[1, 1], [-1, 1], [-1, -1], [1, -1]] as const).map(([p, q]) => [x + (ux * p + vx * q) * h, y + (uy * p + vy * q) * h, z + vz * q * h] as const);
  const [foot, head] = [ring(a), ring(b)];
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4;
    out.quad(foot[i]!, foot[j]!, head[j]!, head[i]!, skin).quad(foot[j]!, foot[i]!, head[i]!, head[j]!, skin);
  }
}

/**
 * The Lanterna: two square shafts, the lower `side` wide up to `lower`, each under a terrace that stands out, and the lamp's house
 * with its dome up to `height`. With `merlons` it is the medieval tower, crowned with battlements and an open fire.
 */
export function lanterna(out: Solids, { side, lower, height, merlons: crowned = false }: Of<'lanterna'>): void {
  const upper = crowned ? height * 0.94 : height * 0.86;
  const shaft = patterned(PALE, MATERIAL.windows, side, lower * 0.3);
  out.box(0, 0, side * 1.18, side * 1.18, -4, lower * 0.06, PALE);
  const terrace = (wide: number, z: number) => {
    for (let i = 0; i < 3; i++) out.box(0, 0, wide * (1.08 + i * 0.1), wide * (1.08 + i * 0.1), z - 2.4 + i * 0.8, z - 1.6 + i * 0.8, PALE, S.paving);
    if (crowned) return merlons(out, 0, 0, wide * 1.28, wide * 1.28, z, PALE, 1.1);
    for (const [x, y, w, d] of [[0, 1, 1, 0], [0, -1, 1, 0], [1, 0, 0, 1], [-1, 0, 0, 1]] as const) {
      const reach = wide * 0.62;
      out.box(x * reach, y * reach, w ? wide * 1.28 : 0.4, d ? wide * 1.28 : 0.4, z, z + 1.1, PALE);
    }
  };
  out.box(0, 0, side, side, -4, lower, shaft, S.paving);
  terrace(side, lower);
  const small = side * 0.78;
  out.box(0, 0, small, small, lower, upper, shaft, S.paving);
  terrace(small, upper);
  // The arms of the city, a red cross on white, on the lower shaft.
  if (!crowned) for (const s of [1, -1]) {
    const y = s * (side / 2 + 0.05);
    out.box(0, y, side * 0.34, 0.2, lower * 0.72, lower * 0.86, WHITE).box(0, y, side * 0.07, 0.3, lower * 0.72, lower * 0.86, { ...S.tiles, material: MATERIAL.plain, colour: [178, 48, 40] });
    out.box(0, y, side * 0.34, 0.3, lower * 0.78, lower * 0.8, { ...S.tiles, material: MATERIAL.plain, colour: [178, 48, 40] });
  }
  if (crowned) return void out.round(0, 0, upper, height, small * 0.22, small * 0.12, DARK, 8);
  const house = height - upper;
  out.round(0, 0, upper, upper + house * 0.3, small * 0.34, small * 0.34, PALE, 12);
  out.round(0, 0, upper + house * 0.3, upper + house * 0.72, small * 0.3, small * 0.3, patterned(S.glass, MATERIAL.glass, 1, 1.4), 12);
  out.dome(0, 0, upper + house * 0.72, small * 0.33, house * 0.2, S.lead, { sides: 12, rings: 4 }).box(0, 0, 0.25, 0.25, upper + house * 0.9, height, S.lead);
}

/**
 * San Lorenzo, its front ahead: a front in stripes with three deep doors and a round window, a nave between aisles, the bell tower
 * on the front's right up to `tower`, a low loggia on its left, and over the crossing the eight-sided `dome` of 1557. Without `front` it
 * is the plain church of the 12th century.
 */
export function sanlorenzo(out: Solids, { width, depth, height, tower, dome, front = true }: Of<'sanlorenzo'>): void {
  const [nave, low] = [width * 0.42, height * 0.58];
  const wall = patterned(GREY, MATERIAL.windows, 8, low * 0.6);
  out.box(0, -1, width, depth - 2, -4, low, wall, null);
  for (const side of [-1, 1]) {
    const [inner, outer] = [(side * nave) / 2, (side * width) / 2];
    const [a, b] = side === 1 ? [-depth / 2, depth / 2 - 2] : [depth / 2 - 2, -depth / 2];
    out.quad([outer, a, low], [outer, b, low], [inner, b, height * 0.74], [inner, a, height * 0.74], SLATE);
    out.quad([inner, -depth / 2, low], [outer, -depth / 2, low], [outer, -depth / 2, low], [inner, -depth / 2, height * 0.74], GREY).quad([outer, -depth / 2, low], [inner, -depth / 2, low], [inner, -depth / 2, height * 0.74], [outer, -depth / 2, low], GREY);
  }
  out.box(0, -1, nave, depth - 2, low, height * 0.88, patterned(GREY, MATERIAL.windows, 7, height * 0.3), null);
  out.gable(0, -1, nave, depth - 2, height * 0.88, height * 0.1, SLATE, GREY, 0.4);
  // The apse at the back.
  out.round(0, -depth / 2, -4, height * 0.72, nave * 0.4, nave * 0.4, GREY, 12, [180, 360]).round(0, -depth / 2, height * 0.72, height * 0.84, nave * 0.42, 0.1, SLATE, 12, [180, 360]);
  if (dome) {
    const middle = -depth * 0.26;
    const r = dome.diameter / 2 / Math.cos(Math.PI / 8);
    const drum = dome.top * 0.72;
    out.prism(circle(0, middle, r, 8), height * 0.8, drum, patterned(GREY, MATERIAL.recessed, r * 0.7, drum - height * 0.86), GREY);
    out.dome(0, middle, drum, r * 0.96, dome.top * 0.17, S.lead, { sides: 8, rings: 5, open: r * 0.16 });
    out.round(0, middle, drum + dome.top * 0.15, dome.top * 0.95, r * 0.15, r * 0.15, patterned(WHITE, MATERIAL.arcade, 1, 2), 8).round(0, middle, dome.top * 0.95, dome.top, r * 0.17, 0.1, S.lead, 8);
  }
  const y = depth / 2 - 1;
  if (!front) {
    out.box(0, y, width, 2, -4, low, GREY, null).box(0, y, nave * 1.06, 2, low, height * 0.98, GREY);
    for (const x of [-0.32, 0, 0.32]) doorway(out, x * width, y + 1.05, width * 0.1, height * 0.24);
    return;
  }
  striped(out, rectangle(0, y, width, 2.4), -4, height * 0.72, 1.3, WHITE);
  striped(out, rectangle(0, y, nave * 1.1, 2.4), height * 0.72, height * 1.02, 1.3, WHITE);
  out.gable(0, y, nave * 1.1, 2.4, height * 1.02, height * 0.1, WHITE, WHITE, 0.1);
  // Three doors in frames of many columns, pointed, and the round window.
  for (const [x, wide] of [[-0.33, 0.17], [0, 0.22], [0.33, 0.17]] as const) {
    const [w, high] = [wide * width, wide * width * 1.55];
    for (let k = 0; k < 4; k++) {
      const [cut, at] = [w * (1 - k * 0.14), y + 1.5 + k * 0.08];
      const skin = k === 3 ? DARK : k % 2 ? BLACK : WHITE;
      out.box(x * width, at, cut, 0.6, 0, high * (0.62 - k * 0.02), skin).gable(x * width, at, cut, 0.6, high * (0.62 - k * 0.02), high * (0.38 - k * 0.05), skin, skin, 0);
    }
  }
  eye(out, 0, y + 1.3, height * 0.84, nave * 0.3, WHITE);
  eye(out, 0, y + 1.35, height * 0.84, nave * 0.24, DARK);
  // The loggia on the left, and the tower on the right.
  const side = width * 0.27;
  striped(out, rectangle(-width / 2 + side / 2, y - side / 2 + 1, side, side), height * 0.5, height * 0.86, 1.3, null);
  out.box(-width / 2 + side / 2, y - side / 2 + 1, side, side, height * 0.86, height * 1.02, patterned(WHITE, MATERIAL.openArcade, side / 3, height * 0.15), SLATE);
  if (!tower) return;
  const [x, v] = [width / 2 - side / 2, y - side / 2 + 1];
  striped(out, rectangle(x, v, side, side), height * 0.5, tower * 0.84, 1.3, S.paving);
  for (const z of [0.56, 0.7]) out.box(x, v, side * 0.44, side + 0.3, tower * z, tower * (z + 0.09), DARK, null).box(x, v, side + 0.3, side * 0.44, tower * z, tower * (z + 0.09), DARK, null);
  out.box(x, v, side * 1.06, side * 1.06, tower * 0.84, tower * 0.86, WHITE);
  out.prism(circle(x, v, side * 0.4, 8), tower * 0.86, tower * 0.94, patterned(WHITE, MATERIAL.arcade, side * 0.3, tower * 0.07), WHITE).dome(x, v, tower * 0.94, side * 0.38, tower * 0.05, S.lead, { sides: 10, rings: 3 }).box(x, v, 0.2, 0.2, tower * 0.98, tower, S.lead);
}

/**
 * A church of Genoa: a high nave between lower aisles, or one wide room where it is `open`, under slate, its front with a gable, a
 * round window and a door, in `stripes` or in grey stone. `tower` stands at metres right and ahead of its middle, square or with
 * eight sides, with its openings below `height` and a spire up to `top`.
 */
export function ligure(out: Solids, { width, depth, height, stripes = false, open = false, apse = true, tower }: Of<'ligure'>, look: Look = 'whole'): void {
  if (look === 'ruin') return ragged(out, rectangle(0, 0, width, depth), 0, height * 0.45, GREY, 1.6, width * 3 + depth);
  const nave = open ? width : width * 0.46;
  const low = height * 0.56;
  const wall = patterned(GREY, MATERIAL.windows, 7, height * 0.5);
  if (!open) {
    out.box(0, 0, width, depth, -4, low, wall, null);
    for (const side of [-1, 1]) {
      const [inner, outer] = [(side * nave) / 2, (side * width) / 2];
      const [a, b] = side === 1 ? [-depth / 2, depth / 2] : [depth / 2, -depth / 2];
      out.quad([outer, a, low], [outer, b, low], [inner, b, height * 0.7], [inner, a, height * 0.7], SLATE);
    }
  }
  const eaves = height * 0.86;
  out.box(0, 0, nave, depth, open ? -4 : low, eaves, wall, null).gable(0, 0, nave, depth, eaves, height * 0.13, SLATE, GREY, 0.4);
  if (apse) {
    const r = nave * (open ? 0.3 : 0.44);
    out.round(0, -depth / 2, -4, height * 0.6, r, r, GREY, 12, [180, 360]).round(0, -depth / 2, height * 0.6, height * 0.72, r * 1.05, 0.1, SLATE, 12, [180, 360]);
  }
  const y = depth / 2 + 0.4;
  const face = (ring: readonly Flat[], from: number, to: number, top: Surface | null) => (stripes ? striped(out, ring, from, to, height / 16, top) : out.prism(ring, from, to, GREY, top));
  if (!open) face(rectangle(0, y, width * 1.01, 1.2), -4, height * 0.62, stripes ? WHITE : GREY);
  face(rectangle(0, y, nave * 1.04, 1.2), open ? -4 : height * 0.62, eaves, null);
  out.gable(0, y, nave * 1.04, 1.2, eaves, height * 0.15, stripes ? WHITE : GREY, stripes ? WHITE : GREY, 0.05);
  const door = Math.min(width * 0.2, 4.5);
  doorway(out, 0, y + 0.7, door * 1.4, door * 2.3, WHITE);
  doorway(out, 0, y + 0.8, door, door * 1.95);
  if (!open) for (const x of [-0.36, 0.36]) doorway(out, x * width, y + 0.7, door * 0.7, door * 1.4);
  eye(out, 0, y + 0.65, height * 0.7, nave * 0.17, WHITE);
  eye(out, 0, y + 0.7, height * 0.7, nave * 0.135, DARK);
  if (!tower) return;
  const { x, y: v, side, height: high, top, sides = 4 } = tower;
  const ring = (wide: number) => (sides === 8 ? circle(x, v, wide / 2 / Math.cos(Math.PI / 8), 8) : rectangle(x, v, wide, wide));
  const from = sides === 8 ? height * 0.6 : -4;
  if (stripes) striped(out, ring(side), from, high * 0.68, height / 16, null);
  else out.prism(ring(side), from, high * 0.68, patterned(GREY, MATERIAL.blocks, 0, 0), null);
  // Two storeys of open arches between bands.
  for (const [a, b] of [[0.68, 0.84], [0.84, 1]] as const) {
    out.prism(ring(side), high * a, high * b, patterned(stripes ? WHITE : GREY, MATERIAL.arcade, side / 3, high * 0.14), null);
    out.prism(ring(side * 1.05), high * b - 0.4, high * b, WHITE, SLATE);
  }
  if (top <= high) return;
  out.round(x, v, high, top, side * 0.5, 0.1, stripes ? WHITE : SLATE, 8);
  if (sides === 4) for (const [u, w] of rectangle(x, v, side * 0.84, side * 0.84)) out.round(u, w, high, high + (top - high) * 0.34, side * 0.09, 0.05, WHITE, 6);
}

/** A gate of the walls of 1155: a pointed way `way` wide between two towers with round fronts, `tower` across, under battlements at `height`. */
export function soprana(out: Solids, { width, depth, height, tower, way }: Of<'soprana'>, look: Look = 'whole'): void {
  if (look === 'ruin') return ragged(out, rectangle(0, 0, width, depth), 0, height * 0.4, GREY, 2, width * 3 + depth);
  const stone = patterned(GREY, MATERIAL.blocks, 0, 0);
  const curtain = width - tower * 2;
  const wall = height * 0.66;
  const pier = (curtain - way) / 2;
  for (const s of [-1, 1]) {
    if (pier > 0) out.box((s * (way + pier)) / 2, 0, pier, depth * 0.5, -3, wall, stone, null);
    // Each tower is round towards the country and square behind.
    const x = (s * (width - tower)) / 2;
    const front = depth / 2 - tower / 2;
    out.box(x, (front - depth / 2) / 2, tower, front + depth / 2, -3, height, stone, S.paving);
    out.round(x, front, -3, height, tower / 2, tower / 2, stone, 14, [0, 180]).disc(x, front, height, tower / 2, S.paving, 14);
    out.round(x, front, height - 2.2, height - 1.8, tower * 0.54, tower * 0.54, WHITE, 14, [0, 180]);
    merlons(out, x, (front - depth / 2) / 2, tower, front + depth / 2, height, GREY, 1.1);
    for (let k = 1; k < 7; k++) {
      const a = (k * Math.PI) / 7;
      out.box(x + Math.cos(a) * tower * 0.45, front + Math.sin(a) * tower * 0.45, 1, 1, height, height + 1.5, GREY);
    }
  }
  // The pointed arch, drawn as slabs from its curve up to the walk.
  const [steps, spring, crown] = [12, wall * 0.42, wall * 0.78];
  const curve = (t: number) => spring + (crown - spring) * Math.sqrt(Math.max(0, 1 - Math.abs(2 * t - 1) ** 1.7));
  for (let i = 0; i < steps; i++) {
    const [t, u] = [i / steps, (i + 1) / steps];
    const [a, b, za, zb] = [-way / 2 + way * t, -way / 2 + way * u, curve(t), curve(u)];
    for (const s of [1, -1]) {
      const y = (s * depth) / 4;
      const [p, q, zp, zq] = s === 1 ? [b, a, zb, za] : [a, b, za, zb];
      out.quad([p, y, zp], [q, y, zq], [q, y, wall], [p, y, wall], stone, [[p, zp], [q, zq], [q, wall], [p, wall]]);
    }
    out.quad([a, depth / 4, za], [b, depth / 4, zb], [b, -depth / 4, zb], [a, -depth / 4, za], GREY);
  }
  out.lid(rectangle(0, 0, curtain, depth * 0.5), wall, S.paving);
  merlons(out, 0, 0, curtain, depth * 0.5, wall, GREY, 1.1);
}

/** The Bigo: white arms of steel that spread from one foot in the water, held by stays, and the round lift that hangs from the tallest up to `height`. */
export function bigo(out: Solids, { height, reach }: Of<'bigo'>): void {
  out.round(0, 0, -4, 3, reach * 0.13, reach * 0.13, S.concrete, 16).disc(0, 0, 3, reach * 0.13, S.concrete, 16);
  const arms = [[8, 1, 1], [-34, 0.9, 0.84], [48, 0.92, 0.8], [-72, 0.8, 0.62], [84, 0.82, 0.6], [150, 0.55, 0.74], [-150, 0.55, 0.7]] as const;
  for (const [turn, far, high] of arms) {
    const a = (turn * Math.PI) / 180;
    const tip = [Math.sin(a) * reach * far, Math.cos(a) * reach * far, height * high] as const;
    bar(out, [Math.sin(a) * 2, Math.cos(a) * 2, 2.5], [tip[0] / 2, tip[1] / 2, (tip[2] + 2.5) / 2], 1.6, STEEL);
    bar(out, [tip[0] / 2, tip[1] / 2, (tip[2] + 2.5) / 2], tip, 1, STEEL);
    // A stay from the tip down to the quay.
    bar(out, tip, [tip[0] * 1.15, tip[1] * 1.15, 2], 0.25, STEEL);
  }
  const [x, y] = [Math.sin(0.14) * reach, Math.cos(0.14) * reach];
  out.round(x, y, height * 0.52, height * 0.6, 3.6, 3.6, patterned(S.glass, MATERIAL.glass, 1.5, 3), 16).disc(x, y, height * 0.6, 3.8, STEEL, 16);
  bar(out, [x, y, height * 0.6], [x, y, height], 0.3, STEEL);
}

/** The Biosphere: a ball of glass and steel over the water, with green inside. */
export function bolla(out: Solids, { diameter }: Of<'bolla'>): void {
  const r = diameter / 2;
  const glass = patterned({ ...S.glass, colour: [150, 178, 172] }, MATERIAL.glass, 1.6, 1.6);
  const middle = r * 0.86;
  out.round(0, 0, -3, 1.2, r * 0.62, r * 0.62, S.concrete, 20).disc(0, 0, 1.2, r * 0.62, S.concrete, 20);
  for (let i = 0; i < 12; i++) {
    const [a, b] = [-0.36 + (i * 0.86) / 12, -0.36 + ((i + 1) * 0.86) / 12];
    out.round(0, 0, middle + r * Math.sin(a * Math.PI), middle + r * Math.sin(b * Math.PI), r * Math.cos(a * Math.PI), Math.max(0.01, r * Math.cos(b * Math.PI)), glass, 24);
  }
  out.round(0, 0, middle - 0.15, middle + 0.15, r * 1.01, r * 1.01, STEEL, 24);
}

/** The Matitone: a square foot, a tower of eight sides, and a point like a pencil's, in bands of brick red and grey. */
export function matitone(out: Solids, { diameter, height }: Of<'matitone'>): void {
  const eight = circle(0, 0, diameter / 2 / Math.cos(Math.PI / 8), 8);
  const red: Surface = { ...S.brick, colour: [172, 104, 82] };
  out.box(0, 0, diameter * 1.5, diameter * 1.5, -3, height * 0.13, patterned(BETON, MATERIAL.windows, 4, 4), S.paving);
  const [low, high] = [height * 0.13, height * 0.76];
  for (let i = 0; i < 6; i++) out.prism(eight, low + ((high - low) * i) / 6, low + ((high - low) * (i + 1)) / 6, patterned(i % 2 ? BETON : red, MATERIAL.windows, 3, 3.6), null);
  out.prism(circle(0, 0, diameter / 2 / Math.cos(Math.PI / 8) + 0.6, 8), high - 0.8, high, BETON);
  out.round(0, 0, high, height * 0.97, diameter * 0.53, 1.2, patterned(S.glass, MATERIAL.glass, 2, 3), 8, [22.5, 382.5]).round(0, 0, height * 0.97, height, 0.5, 0.1, S.lead, 6);
}

/**
 * The viaduct of Riccardo Morandi, its front along it: a road `deck` metres up on V-shaped piers, and `towers` at metres along it that rise
 * to `height`, each two frames shaped like an A, from whose tops four stays cased in concrete hold the road. `gap` is the part that is gone from the ruin.
 */
export function morandi(out: Solids, { length, width, deck, height, towers, gap }: Of<'morandi'>, look: Look = 'whole'): void {
  const gone = (from: number, to: number) => look === 'ruin' && gap !== undefined && to > gap[0] && from < gap[1];
  const parts = 60;
  for (let i = 0; i < parts; i++) {
    const [a, b] = [(i / parts - 0.5) * length, ((i + 1) / parts - 0.5) * length];
    if (gone(a, b)) continue;
    out.box(0, (a + b) / 2, width, b - a, deck - 3.6, deck, BETON, ROAD);
    for (const s of [-1, 1]) out.box((s * (width - 0.4)) / 2, (a + b) / 2, 0.4, b - a, deck, deck + 1, BETON);
  }
  for (const at of towers) {
    if (gone(at - 1, at + 1)) {
      // Heaps of concrete and the stumps of the piers.
      for (const [x, y, w, d, h] of [[-3, -30, 16, 26, 4], [5, 8, 18, 22, 6], [-4, 36, 14, 24, 3.4]] as const) out.box(x, at + y, w, d, -2, h, BETON);
      continue;
    }
    for (const s of [-1, 1]) {
      const x = s * (width / 2 + 1.6);
      // The frame of the stays, which goes past the road.
      for (const e of [-1, 1]) {
        bar(out, [x, at + e * 22, -4], [x, at, height], 3, BETON);
        bar(out, [x, at, height - 1], [x, at + e * 86, deck - 1.5], 1.5, BETON);
        // The leaning struts that hold the road from below.
        bar(out, [x * 0.6, at + e * 10, -4], [x * 0.6, at + e * 42, deck - 3.4], 3.4, BETON);
      }
      bar(out, [x, at - 12, deck * 0.4], [x, at + 12, deck * 0.4], 2, BETON);
    }
    out.box(0, at, width + 5, 3, height - 3, height, BETON);
    for (const e of [-1, 1]) out.box(0, at + e * 86, width + 5, 2.4, deck - 4.4, deck - 2.4, BETON);
  }
  // The smaller piers, each a V, where no tower stands.
  const reach = 105;
  for (let y = -length / 2 + 26; y < length / 2 - 12; y += 62) {
    if (towers.some((at) => Math.abs(at - y) < reach) || gone(y - 1, y + 1)) continue;
    for (const s of [-1, 1]) for (const e of [-1, 1]) bar(out, [s * width * 0.3, y + e * 3, -6], [s * width * 0.3, y + e * 13, deck - 3.4], 2.2, BETON);
  }
}

/** The bridge that took its place: a pale hull like a ship's, `deck` metres up, on slender oval piers so many metres apart (`pitch`), wider over the river. Masts carry its lamps. */
export function scafo(out: Solids, { length, width, deck, pitch }: Of<'scafo'>): void {
  const white: Surface = { ...S.lead, colour: [214, 218, 220] };
  const hull = [[-width / 2, deck], [-width / 2, deck - 1.6], [-width * 0.18, deck - 4.6], [width * 0.18, deck - 4.6], [width / 2, deck - 1.6], [width / 2, deck]] as const;
  const [a, b] = [-length / 2, length / 2];
  hull.forEach(([x, z], i) => {
    const next = hull[i + 1];
    if (next) out.quad([x, b, z], [next[0], b, next[1]], [next[0], a, next[1]], [x, a, z], white).quad([x, a, z], [next[0], a, next[1]], [next[0], b, next[1]], [x, b, z], white);
  });
  out.lid(rectangle(0, 0, width, length), deck, ROAD);
  for (const s of [-1, 1]) out.box((s * width) / 2, 0, 0.2, length, deck, deck + 2.4, patterned(S.glass, MATERIAL.glass, 3, 2.4));
  const piers = Math.round(length / pitch);
  for (let i = 1; i < piers; i++) {
    const y = (i / piers - 0.5) * length;
    const ring = circle(0, 0, 1, 14).map(([u, v]) => [u * width * 0.17, y + v * 2.2] as const);
    out.prism(ring, -8, deck - 4.5, { ...BETON, colour: [204, 202, 196] });
    out.box(0, y, 0.5, 0.5, deck, deck + 26, white);
  }
}

/** A road or a railway on posts, `height` metres up along its path. */
export function flyover(out: Solids, { path, width, height, pitch = 20 }: Of<'flyover'>): void {
  const offset = (i: number): Flat => {
    // Across the path at a corner, so that the strips on both sides of it meet.
    const [p, q] = [path[Math.max(0, i - 1)]!, path[Math.min(path.length - 1, i + 1)]!];
    const long = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
    return [((q[1] - p[1]) / long) * (width / 2), (-(q[0] - p[0]) / long) * (width / 2)];
  };
  for (let i = 0; i + 1 < path.length; i++) {
    const [[ax, ay], [bx, by]] = [path[i]!, path[i + 1]!];
    const [[au, av], [bu, bv]] = [offset(i), offset(i + 1)];
    out.prism([[ax + au, ay + av], [bx + bu, by + bv], [bx - bu, by - bv], [ax - au, ay - av]], height - 1.2, height, BETON, ROAD);
    const under = [[ax - au, ay - av, height - 1.2], [bx - bu, by - bv, height - 1.2], [bx + bu, by + bv, height - 1.2], [ax + au, ay + av, height - 1.2]] as const;
    out.quad(...under, BETON);
    const long = Math.hypot(bx - ax, by - ay);
    const posts = Math.max(1, Math.round(long / pitch));
    for (let k = 0; k < posts; k++) {
      const t = (k + 0.5) / posts;
      const [x, y] = [ax + (bx - ax) * t, ay + (by - ay) * t];
      const [u, v] = [au + (bu - au) * t, av + (bv - av) * t];
      for (const s of [-0.5, 0.5]) out.round(x + u * s, y + v * s, -3, height - 1.2, 0.6, 0.6, BETON, 8);
    }
  }
}

/** Cranes for containers in a row along a quay, `spacing` metres apart, their arms out over the water at their front. */
export function gantries(out: Solids, { count, spacing, height }: Of<'gantries'>): void {
  const paint: Surface = { ...S.lead, colour: [66, 104, 150] };
  const [wide, deep, beam] = [height * 0.32, height * 0.42, height * 0.56];
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * spacing;
    for (const [u, v] of rectangle(x, -deep / 2, wide, deep)) out.box(u, v, 1.4, 1.4, -1, beam, paint);
    for (const v of [-deep, 0]) out.box(x, v, wide, 1.2, beam * 0.3, beam * 0.3 + 1.4, paint);
    for (const u of [-1, 1]) out.box(x + u * 2, deep * 0.35, 1, deep * 3.1, beam, beam + 2, paint);
    out.box(x, -deep * 0.6, 7, 9, beam + 2, beam + 6, STEEL);
    // The frame on top and its stays.
    for (const u of [-1, 1]) {
      bar(out, [x + u * 3, 0, beam], [x, 0, height], 1, paint);
      bar(out, [x, 0, height], [x + u * 2, deep * 1.7, beam + 2], 0.5, paint);
      bar(out, [x, 0, height], [x + u * 2, -deep * 0.9, beam + 2], 0.5, paint);
    }
  }
}

/** The ground of 1989 by Vittorio Gregotti: red stands with straight sides around the grass, and a square tower with its stairs at each corner. */
export function ferraris(out: Solids, { width, depth, height, tower }: Of<'ferraris'>): void {
  const red: Surface = { ...S.brick, colour: [168, 92, 76] };
  const face = patterned(red, MATERIAL.windows, 6, 5);
  const [field, long] = [width * 0.56, depth * 0.74];
  out.lid(rectangle(0, 0, field, long), 0.4, S.grass);
  const [wide, deep] = [(width - field) / 2, (depth - long) / 2];
  const seats = patterned({ ...S.concrete, colour: [150, 160, 176] }, MATERIAL.seats, 1, 1);
  const stand = (x: number, y: number, w: number, d: number, toward: Flat) => {
    out.box(x, y, w, d, -3, 2, red, null);
    const ring = rectangle(x, y, w, d);
    const z = ([u, v]: Flat) => ((u - x) * toward[0] + (v - y) * toward[1] > 0 ? 2 : height * 0.84);
    out.quad(...(ring.map((p) => [...p, z(p)] as const) as unknown as [Point, Point, Point, Point]), seats);
  };
  for (const s of [-1, 1]) {
    stand((s * (field + wide)) / 2, 0, wide, depth, [-s, 0]);
    stand(0, (s * (long + deep)) / 2, field, deep, [0, -s]);
    out.box((s * (width - 1.5)) / 2, 0, 1.5, depth, 0, height, face).box(0, (s * (depth - 1.5)) / 2, width, 1.5, 0, height, face);
    // Flat roofs on beams over the seats.
    out.box((s * (width - wide * 0.9)) / 2, 0, wide * 0.9, depth, height, height + 1, STEEL);
    out.box(0, (s * (depth - deep * 0.8)) / 2, field, deep * 0.8, height, height + 1, STEEL);
  }
  for (const [x, y] of rectangle(0, 0, width - 6, depth - 6)) out.box(x, y, 13, 13, -3, tower, face, S.paving);
}
