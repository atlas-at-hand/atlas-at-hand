// Solids for London: parish churches with steeples, St Paul's, sheds of glass and iron, round theatres of wood, a bridge
// that opens, a great wheel, and today's towers. landmarks.ts calls them. Sizes are those of the recipe in
// content/london/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, oval, type Point, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Ring = readonly (readonly [number, number])[];

/** Stone from Portland, which most of the city's great buildings are made of. */
const PORTLAND: Surface = { ...S.travertine, colour: [221, 215, 200] };
/** The lime-washed walls of the village churches of Denmark. */
const WHITEWASH: Surface = { ...S.plaster, colour: [242, 239, 232] };
const YELLOW_BRICK: Surface = { ...S.brick, colour: [176, 142, 104] };
const IRON: Surface = { ...S.lead, colour: [122, 140, 148] };
const WHITE: Surface = { ...S.marble, colour: [238, 238, 234] };
const PANES = patterned({ ...S.glass, colour: [134, 162, 174] }, MATERIAL.glass, 2.4, 2.4);
const GLASS = patterned(S.glass, MATERIAL.glass, 3, 3.6);

/** A straight bar of four sides between two points anywhere. */
export function bar(out: Solids, a: Point, b: Point, thick: number, surface: Surface): void {
  const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const long = Math.hypot(d[0]!, d[1]!, d[2]!);
  const [x, y, z] = d.map((n) => n / long) as [number, number, number];
  const flat = Math.hypot(x, y);
  // Two directions across it, the first of them level.
  const u = flat > 0.01 ? [-y / flat, x / flat, 0] : [1, 0, 0];
  const v = [y * u[2]! - z * u[1]!, z * u[0]! - x * u[2]!, x * u[1]! - y * u[0]!];
  const corner = (p: Point, i: number): Point => {
    const [s, t] = [[1, 1], [-1, 1], [-1, -1], [1, -1]][i % 4]!;
    return [0, 1, 2].map((k) => p[k]! + ((u[k]! * s! + v[k]! * t!) * thick) / 2) as unknown as Point;
  };
  for (let i = 0; i < 4; i++) out.quad(corner(a, i), corner(a, i + 1), corner(b, i + 1), corner(b, i), surface);
}

/** Walls between rings of the same number of corners, one above the other, with a lid on the last. */
export function loft(out: Solids, rings: readonly (readonly [z: number, ring: Ring])[], sides: Surface, top: Surface = sides): void {
  rings.slice(1).forEach(([high, above], k) => {
    const [low, below] = rings[k]!;
    let along = 0;
    below.forEach((from, i) => {
      const j = (i + 1) % below.length;
      const [to, up, beside] = [below[j]!, above[j]!, above[i]!];
      const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
      out.quad([...from, low], [...to, low], [...up, high], [...beside, high], sides, [[along, low], [along + long, low], [along + long, high], [along, high]]);
      along += long;
    });
  });
  const [z, ring] = rings.at(-1)!;
  out.lid(ring, z, top);
}

/** A roof like half a barrel, with its ends closed. `across` is its width, and it runs along y, or along x. */
function barrel(out: Solids, x: number, y: number, across: number, long: number, low: number, rise: number, roof: Surface, ends: Surface, alongX = false): void {
  const steps = 14;
  const spot = (i: number, end: number): Point => {
    const angle = (i / steps) * Math.PI;
    const [side, z] = [(across / 2) * Math.cos(angle), low + rise * Math.sin(angle)];
    return alongX ? [x + (end * long) / 2, y + side, z] : [x - side, y + (end * long) / 2, z];
  };
  const arc = (Math.PI * (across / 2 + rise)) / 2 / steps;
  for (let i = 0; i < steps; i++) {
    out.quad(spot(i, 1), spot(i + 1, 1), spot(i + 1, -1), spot(i, -1), roof, [[0, i * arc], [0, (i + 1) * arc], [long, (i + 1) * arc], [long, i * arc]]);
    for (const end of [-1, 1]) {
      const middle: Point = alongX ? [x + (end * long) / 2, y, low] : [x, y + (end * long) / 2, low];
      const [a, b] = end > 0 ? [spot(i + 1, end), spot(i, end)] : [spot(i, end), spot(i + 1, end)];
      const flat = (p: Point) => [alongX ? p[1] : p[0], p[2]] as const;
      out.triangle(middle, a, b, ends, [flat(middle), flat(a), flat(b)]);
    }
  }
}

const needle = (out: Solids, x: number, y: number, low: number, high: number, r: number, surface: Surface, sides = 8) => out.round(x, y, low, high, r, 0.08, surface, sides);

/** Small blocks along the edge of a flat roof. */
export function battlements(out: Solids, x: number, y: number, width: number, depth: number, z: number, surface: Surface, size = 1): void {
  const ring = rectangle(x, y, width - size, depth - size);
  ring.forEach(([ax, ay], i) => {
    const [bx, by] = ring[(i + 1) % 4]!;
    const count = Math.max(2, Math.round(Math.hypot(bx - ax, by - ay) / (size * 2.4)));
    for (let k = 0; k < count; k++) out.box(ax + ((bx - ax) * k) / count, ay + ((by - ay) * k) / count, size, size, z, z + size * 1.1, surface);
  });
}

/** The top of a church tower above its square part. */
function tip(out: Solids, x: number, y: number, side: number, low: number, top: number, kind: Of<'steeple'>['tip'], stone: Surface): void {
  if (kind === 'none') {
    battlements(out, x, y, side, side, low, stone, Math.max(0.7, side * 0.1));
    for (const [px, py] of rectangle(x, y, side * 0.86, side * 0.86)) needle(out, px, py, low, low + side * 0.45, side * 0.08, stone, 6);
  } else if (kind === 'spire') {
    const foot = low + (top - low) * 0.12;
    out.round(x, y, low, foot, side * 0.46, side * 0.42, stone, 8);
    needle(out, x, y, foot, top, side * 0.42, S.slate);
  } else if (kind === 'saddle') {
    // A saddle roof between two stepped gables, as on the towers of Danish village churches.
    const rise = top - low;
    out.gable(x, y, side, side, low, rise, S.tiles, stone, 0.2);
    for (const end of [-1, 1]) for (let i = 0; i < 4; i++) out.box(x, y + (end * side) / 2, side * (1 - i * 0.24), 0.7, low, low + (rise * (i + 1)) / 4 + 0.4, stone);
  } else if (kind === 'lantern') {
    const [drum, high] = [low + (top - low) * 0.5, top - low];
    out.round(x, y, low, drum, side * 0.36, side * 0.34, patterned(stone, MATERIAL.arcade, side * 0.27, high * 0.48), 8);
    out.round(x, y, drum, drum + 0.5, side * 0.4, side * 0.4, stone, 8).dome(x, y, drum + 0.5, side * 0.36, high * 0.24, S.lead, { sides: 12, rings: 4 });
    needle(out, x, y, drum + high * 0.22, top, side * 0.1, S.lead);
  } else {
    // Tiers that shrink towards the top, as Wren and Gibbs drew them.
    let z = low;
    const tiers = 4;
    for (let i = 0; i < tiers; i++) {
      const [r, high] = [side * (0.42 - i * 0.075), (top - low) * (0.22 - i * 0.02)];
      out.round(x, y, z, z + high, r, r * 0.96, patterned(stone, MATERIAL.arcade, r * 0.76, high * 0.92), 8);
      out.round(x, y, z + high - 0.4, z + high, r * 1.1, r * 1.1, stone, 8).disc(x, y, z + high, r * 1.1, stone, 8);
      z += high;
    }
    needle(out, x, y, z, top, side * 0.14, stone);
  }
}

/** A row of columns under a gable, as wide as `width`, whose back is at `y`. */
function portico(out: Solids, y: number, width: number, deep: number, high: number, stone: Surface): void {
  out.box(0, y + deep / 2, width, deep, -2, 0.9, stone);
  for (let i = 0; i < 6; i++) out.column(width * (i / 5 - 0.5) * 0.92, y + deep - 0.9, 0.9, high - 0.9, stone, high / 20);
  out.box(0, y + deep / 2, width, deep, high, high * 1.16, stone).gable(0, y + deep / 2, width, deep, high * 1.16, width * 0.17, S.slate, stone, 0.2);
}

/** A parish church with its tower at the front. */
export function steeple(out: Solids, { width, depth, height, side, top, tip: kind, brick, portico: columns, dome, open, whitewash }: Of<'steeple'>): void {
  const stone = whitewash ? WHITEWASH : PORTLAND;
  const wall = patterned(brick ? S.brick : stone, MATERIAL.windows, 5, height * 0.62);
  const porch = columns ? depth * 0.14 : 0;
  const tower = depth / 2 - porch - side / 2;
  // A wide tower stands before the nave. One behind a row of columns rises out of it.
  const long = columns ? depth - porch : depth - side * 0.8;
  const middle = -depth / 2 + long / 2;
  if (open) {
    // Only the walls were left by the bombs.
    out.lid(rectangle(0, middle, width - 1, long - 1), 0.25, S.grass);
    for (const x of [-1, 1]) out.box((x * (width - 0.9)) / 2, middle, 0.9, long, -3, height, wall, stone);
    for (const y of [-1, 1]) out.box(0, middle + (y * (long - 0.9)) / 2, width, 0.9, -3, height, wall, stone);
  } else {
    const eaves = height * 0.72;
    out.box(0, middle, width, long, -3, eaves, wall, null).gable(0, middle, width, long, eaves, height - eaves, whitewash ? S.tiles : S.slate, brick ? S.brick : stone, 0.4);
    if (dome) out.round(0, middle, eaves, height + 2, dome / 2 + 0.6, dome / 2, stone, 20).dome(0, middle, height + 2, dome / 2, dome * 0.36, S.lead, { sides: 20 });
  }
  if (columns) portico(out, depth / 2 - porch, width * 0.8, porch, height * 0.62, stone);
  const square = { none: 1, spire: 0.6, lantern: 0.68, stages: 0.5, saddle: 0.8 }[kind] * top;
  out.box(0, tower, side, side, -3, square, patterned(brick ? S.brick : stone, MATERIAL.windows, side / 2, Math.max(5, square / 4)), stone);
  for (const z of [square * 0.55, square]) out.box(0, tower, side * 1.07, side * 1.07, z - 0.5, z, stone);
  tip(out, 0, tower, side, square, top, kind, stone);
}

/** Saint Paul's: a cross with two towers, two rows of columns at its front, and the dome on its ring of columns. */
export function stpauls(out: Solids, { width, depth, height, transept, dome, top }: Of<'stpauls'>): void {
  const wall = patterned(PORTLAND, MATERIAL.windows, 7, height * 0.5);
  const back = -depth / 2 + width * 0.3;
  const front = depth / 2 - 6;
  out.box(0, (back + front) / 2, width, front - back, -3, height, wall, S.lead);
  out.round(0, back, -3, height * 0.95, width * 0.3, width * 0.3, wall, 16, [180, 360]).round(0, back, height * 0.95, height, width * 0.31, 0.3, S.lead, 16, [180, 360]);
  const cross = -depth * 0.04;
  out.box(0, cross, transept, width * 0.95, -3, height, wall, S.lead);
  // Low roofs behind the parapet, and round porches on both arms.
  out.gable(0, (back + front) / 2, width * 0.4, front - back, height, 3, S.lead, PORTLAND, 0);
  for (const x of [-1, 1]) out.round((x * transept) / 2, cross, -2, height * 0.42, 6.5, 6.5, patterned(PORTLAND, MATERIAL.colonnade, 3.2, height * 0.4), 16).round((x * transept) / 2, cross, height * 0.42, height * 0.5, 6.8, 0.5, S.lead, 16);
  // The western front: two storeys of columns and a gable.
  out.box(0, depth / 2 - 5, width * 1.5, 11, -3, height, wall, S.lead);
  for (const [low, high, across] of [[1.5, height * 0.47, 0.82], [height * 0.55, height * 0.93, 0.56]] as const) {
    const count = across > 0.7 ? 6 : 4;
    for (let i = 0; i < count; i++) for (const twin of [-0.9, 0.9]) out.column(width * across * (i / (count - 1) - 0.5) + twin, depth / 2 + 4, low, high - low, WHITE, 0.75);
    out.box(0, depth / 2 + 2, width * across * 1.12, 6, high, high + 2.2, PORTLAND);
  }
  out.box(0, depth / 2 + 2, width * 0.95, 7, -3, 1.5, PORTLAND).gable(0, depth / 2 + 1.5, width * 0.66, 7, height * 0.93 + 2.2, 6, S.lead, PORTLAND, 0);
  if (!dome) return;
  for (const x of [-1, 1]) {
    const at = x * width * 0.6;
    out.box(at, depth / 2 - 6, 12, 12, height, height + 9, patterned(PORTLAND, MATERIAL.windows, 5, 8), PORTLAND);
    out.round(at, depth / 2 - 6, height + 9, height + 20, 5, 4.6, patterned(PORTLAND, MATERIAL.colonnade, 2.4, 10), 12).round(at, depth / 2 - 6, height + 20, height + 21, 5.4, 5.4, PORTLAND, 12).disc(at, depth / 2 - 6, height + 21, 5.4, PORTLAND, 12);
    out.dome(at, depth / 2 - 6, height + 21, 3.6, 5, S.lead, { sides: 12, rings: 4 });
    needle(out, at, depth / 2 - 6, height + 25, height + 32, 0.9, S.gold);
  }
  // The drum, the ring of 32 columns around it, the dome of lead, and the lantern with its cross.
  const r = dome / 2;
  const rest = top - height;
  const at = (share: number) => height + rest * share;
  out.round(0, cross, height - 1, at(0.06), r * 1.04, r * 1.04, PORTLAND, 40).disc(0, cross, at(0.06), r * 1.04, PORTLAND, 40);
  out.round(0, cross, at(0.06), at(0.25), r * 0.78, r * 0.78, patterned(PORTLAND, MATERIAL.windows, 4, 12), 32);
  for (let i = 0; i < 32; i++) out.column(r * 0.95 * Math.cos((i / 16) * Math.PI), cross + r * 0.95 * Math.sin((i / 16) * Math.PI), at(0.06), rest * 0.17, WHITE, 0.7);
  out.round(0, cross, at(0.23), at(0.26), r, r, PORTLAND, 40);
  out.round(0, cross, at(0.26), at(0.26), r, r * 0.8, PORTLAND, 40).round(0, cross, at(0.26), at(0.36), r * 0.8, r * 0.8, patterned(PORTLAND, MATERIAL.windows, 4, 7), 32);
  out.dome(0, cross, at(0.36), r * 0.79, rest * 0.31, S.lead, { sides: 40, rings: 8, open: 3 });
  out.round(0, cross, at(0.655), at(0.68), 4, 4, PORTLAND, 16).disc(0, cross, at(0.68), 4, PORTLAND, 16);
  out.round(0, cross, at(0.68), at(0.84), 2.7, 2.4, patterned(WHITE, MATERIAL.arcade, 1.7, 8), 8).dome(0, cross, at(0.84), 2.6, 3.4, S.lead, { sides: 10, rings: 3 });
  out.dome(0, cross, at(0.89), 1, 1.6, S.gold, { sides: 8, rings: 3 });
  out.box(0, cross, 0.5, 0.5, at(0.9), top, S.gold).box(0, cross, 2.6, 0.5, top - 3, top - 2.4, S.gold);
}

/** The great tower of a castle: thick walls of pale stone with a turret on each corner. */
export function keep(out: Solids, { width, depth, height, turret }: Of<'keep'>): void {
  const stone = { ...S.travertine, colour: [212, 200, 174] as const };
  out.box(0, 0, width, depth, -4, height, patterned(stone, MATERIAL.windows, 5.5, height / 4), S.lead);
  for (const side of [-1, 1]) {
    for (let i = 0; i < 5; i++) {
      out.box((i / 4 - 0.5) * width * 0.94, (side * depth) / 2, 1.5, 0.9, -4, height, stone);
      out.box((side * width) / 2, (i / 4 - 0.5) * depth * 0.94, 0.9, 1.5, -4, height, stone);
    }
  }
  battlements(out, 0, 0, width, depth, height, stone, 1.1);
  if (!turret) return;
  for (const [x, y] of rectangle(0, 0, width - turret * 0.6, depth - turret * 0.6)) {
    out.box(x, y, turret, turret, -4, height + 6, patterned(stone, MATERIAL.windows, 3, 5), stone);
    out.dome(x, y, height + 6, turret * 0.48, turret * 0.55, S.lead, { sides: 12, rings: 4 });
    needle(out, x, y, height + 5.5 + turret * 0.5, height + 10.5 + turret * 0.3, 0.3, S.gold, 5);
  }
}

/** A great hall of the Middle Ages: high windows between buttresses under a steep roof. */
export function longhall(out: Solids, { width, depth, height }: Of<'longhall'>): void {
  const across = width > depth;
  const [wide, long] = across ? [depth, width] : [width, depth];
  const eaves = height * 0.48;
  const wall = patterned(PORTLAND, MATERIAL.arcade, 5.5, eaves * 1.6);
  out.box(0, 0, width, depth, -3, eaves, wall, null);
  if (across) out.gableAcross(0, 0, width, depth, eaves, height - eaves, S.slate, PORTLAND, 0.4);
  else out.gable(0, 0, width, depth, eaves, height - eaves, S.slate, PORTLAND, 0.4);
  const count = Math.round(long / 7);
  for (let i = 0; i <= count; i++) for (const side of [-1, 1]) {
    const [a, b] = [(side * (wide + 1.4)) / 2, (i / count - 0.5) * (long - 1.5)];
    out.box(across ? b : a, across ? a : b, 1.4, 1.4, -3, eaves * 0.9, PORTLAND);
  }
  // Two low towers beside the door of the front.
  if (!across) for (const x of [-1, 1]) {
    out.box((x * width) / 2, depth / 2, 5, 5, -3, eaves * 1.35, patterned(PORTLAND, MATERIAL.windows, 2.5, 6), PORTLAND);
    battlements(out, (x * width) / 2, depth / 2, 5, 5, eaves * 1.35, PORTLAND, 0.8);
  } else {
    out.box(0, depth / 2 + 2, 8, 6, -3, eaves * 1.2, patterned(PORTLAND, MATERIAL.arcade, 4, eaves * 0.6), PORTLAND);
  }
}

/** The clock tower of Parliament, with a face on each side. */
export function clock(out: Solids, { side, height }: Of<'clock'>): void {
  const stone = { ...S.travertine, colour: [206, 182, 138] as const };
  const iron: Surface = { ...S.slate, colour: [104, 108, 112] };
  const [shaft, face, bells] = [height * 0.52, height * 0.65, height * 0.71];
  out.box(0, 0, side, side, -3, shaft, patterned(stone, MATERIAL.windows, 2, 8), stone);
  for (const [x, y] of rectangle(0, 0, side, side)) out.round(x, y, -3, bells, 1, 1, stone, 8);
  for (let i = 1; i < 5; i++) out.box(0, 0, side + 0.5, side + 0.5, (shaft * i) / 5, (shaft * i) / 5 + 0.6, stone);
  out.box(0, 0, side + 1.4, side + 1.4, shaft, face, stone);
  out.box(0, 0, side + 0.4, side + 0.4, face, bells, patterned(stone, MATERIAL.arcade, 1.8, bells - face), stone);
  // White glass, a ring of gold, and hands at ten past ten.
  const [z, r, out_] = [(shaft + face) / 2, Math.min(3.5, (face - shaft) * 0.42), side / 2 + 0.75];
  for (let k = 0; k < 4; k++) {
    const turned = (x: number, up: number, far = out_): Point => [[-x, far, z + up], [far, x, z + up], [x, -far, z + up], [-far, -x, z + up]][k] as unknown as Point;
    const spot = (i: number, radius: number, far = out_) => turned(radius * Math.cos((i / 12) * Math.PI), radius * Math.sin((i / 12) * Math.PI), far);
    for (let i = 0; i < 24; i++) {
      out.triangle(spot(0, 0), spot(i, r), spot(i + 1, r), WHITE);
      out.quad(spot(i, r), spot(i, r * 1.12), spot(i + 1, r * 1.12), spot(i + 1, r), S.gold);
    }
    for (const [hour, long] of [[2, 0.9], [10, 0.6]] as const) {
      const angle = Math.PI / 2 + (hour / 6) * Math.PI;
      const [dx, dy] = [Math.cos(angle), Math.sin(angle)];
      const hand = (along: number, aside: number) => turned(dx * along * r * long - dy * aside, dy * along * r * long + dx * aside, out_ + 0.08);
      out.quad(hand(0, -0.22), hand(1, -0.1), hand(1, 0.1), hand(0, 0.22), S.dark);
    }
  }
  const square = (half: number) => rectangle(0, 0, half * 2, half * 2);
  loft(out, [[bells, square(side * 0.53)], [height * 0.8, square(side * 0.27)]], iron);
  out.box(0, 0, side * 0.5, side * 0.5, height * 0.8, height * 0.86, patterned(S.gold, MATERIAL.arcade, 1.4, height * 0.06), iron);
  loft(out, [[height * 0.86, square(side * 0.29)], [height * 0.97, square(0.3)]], iron);
  needle(out, 0, 0, height * 0.96, height, 0.35, S.gold, 6);
}

/** A square Gothic tower with a turret on each corner, or a slim canopy over a statue. */
export function pinnacled(out: Solids, { side, height, slim }: Of<'pinnacled'>): void {
  const stone = { ...S.travertine, colour: [208, 188, 150] as const };
  if (slim) {
    const roof = height * 0.5;
    out.box(0, 0, side * 2, side * 2, -2, 2, S.granite).box(0, 0, side * 1.1, side * 1.1, 2, height * 0.16, WHITE);
    for (const [x, y] of rectangle(0, 0, side * 0.9, side * 0.9)) {
      out.round(x, y, height * 0.16, roof, side * 0.08, side * 0.08, S.granite, 8);
      needle(out, x, y, roof, roof + side * 0.8, side * 0.08, S.gold);
    }
    out.box(0, 0, side * 0.26, side * 0.3, height * 0.16, height * 0.34, S.gold);
    out.box(0, 0, side, side, roof - 3, roof, S.gold).gable(0, 0, side, side, roof, side * 0.5, S.slate, S.gold, 0).gableAcross(0, 0, side, side, roof, side * 0.5, S.slate, S.gold, 0);
    out.round(0, 0, roof, roof + side * 0.8, side * 0.2, side * 0.18, stone, 8);
    return void needle(out, 0, 0, roof + side * 0.8, height, side * 0.18, S.lead);
  }
  const top = height * 0.86;
  out.box(0, 0, side, side, -3, top, patterned(stone, MATERIAL.arcade, side / 3.2, top / 5), S.lead);
  for (let i = 1; i <= 5; i++) out.box(0, 0, side + 0.6, side + 0.6, (top * i) / 5 - 0.7, (top * i) / 5, stone);
  battlements(out, 0, 0, side, side, top, stone, 1);
  for (const [x, y] of rectangle(0, 0, side, side)) {
    out.round(x, y, -3, top + side * 0.22, side * 0.13, side * 0.12, stone, 8);
    needle(out, x, y, top + side * 0.22, height, side * 0.13, S.lead);
  }
  needle(out, 0, 0, top, height * 1.2, 0.4, S.dark, 6);
}

/** A round theatre of timber: three galleries under a roof, an open yard, and the stage with a roof of its own. */
export function playhouse(out: Solids, { diameter, height, thatch }: Of<'playhouse'>): void {
  const sides = 20;
  const r = diameter / 2;
  const inner = r * 0.62;
  const wall = patterned({ ...S.plaster, colour: [222, 208, 178] }, MATERIAL.timber, 2.6, height / 3);
  const cover: Surface = thatch ? { material: MATERIAL.thatch, colour: [150, 128, 86] } : S.tiles;
  out.disc(0, 0, 0.3, inner, { ...S.sand, colour: [176, 156, 122] }, sides);
  out.round(0, 0, -2, height, r, r, wall, sides);
  const open = patterned({ ...S.wood, colour: [134, 102, 72] }, MATERIAL.arcade, 3, height / 3);
  const ring = circle(0, 0, inner, sides);
  ring.forEach((from, i) => out.wall(ring[(i + 1) % sides]!, from, 0, height, open));
  const ridge = (r + inner) / 2;
  out.round(0, 0, height, height + r * 0.22, r * 1.04, ridge, cover, sides).round(0, 0, height + r * 0.22, height, ridge, inner * 0.94, cover, sides);
  // The stage comes out of the house behind it.
  out.box(0, -inner * 0.5, inner * 1.2, inner, 0, 1.6, S.wood);
  for (const x of [-1, 1]) out.column(x * inner * 0.45, -inner * 0.12, 1.6, height * 0.75, S.wood, 0.4);
  out.box(0, -inner * 0.85, inner * 1.1, inner * 0.5, 0, height * 1.12, wall, null).gable(0, -inner * 0.6, inner * 1.15, inner * 1.05, height * 1.1, r * 0.3, cover, wall, 0.3);
}

/** A palace of iron and glass: long halls that step up to a round roof, crossed by a higher one in the middle. */
export function crystal(out: Solids, { width, depth, height }: Of<'crystal'>): void {
  const iron = patterned({ ...S.glass, colour: [128, 160, 174] }, MATERIAL.glass, 7.3, 5);
  const large = height > 45;
  const tiers = [[1, 0.2], [0.72, 0.38], [0.44, 0.53]] as const;
  let low = -10;
  const frames = Math.round(width / 14.6);
  for (const [share, top] of tiers) {
    out.box(0, 0, width, depth * share, low, height * top, iron);
    // The white iron frames, and the edge of each storey.
    out.box(0, 0, width + 0.8, depth * share + 0.8, height * top - 1.1, height * top, WHITE, null);
    for (let i = 0; i <= frames; i++) out.box(width * (i / frames - 0.5), 0, 0.8, depth * share + 1, low, height * top + 0.3, WHITE);
    low = height * top - 0.5;
  }
  const nave = depth * 0.2;
  if (large) barrel(out, 0, 0, nave * 1.3, width, height * 0.53, nave * 0.62, iron, iron, true);
  const arms = large ? [[0, 1, 1.75], [-0.42, 0.74, 1.1], [0.42, 0.74, 1.1]] as const : [[0, 1, 1]] as const;
  for (const [at, share, wide] of arms) {
    const across = nave * 1.05 * wide;
    const rise = Math.min(across * 0.5, height * 0.36);
    const eaves = height * share - rise;
    out.box(at * width, 0, across, depth * 1.06, -10, eaves, iron, null);
    barrel(out, at * width, 0, across, depth * 1.06, eaves, rise, iron, iron);
  }
}

/** The roof over the tracks of a station, as round halls side by side, with a building before them if it has a face. */
export function shed(out: Solids, { width, depth, height, spans, face }: Of<'shed'>): void {
  const front = { brick: YELLOW_BRICK, stone: PORTLAND, none: YELLOW_BRICK }[face ?? 'none'];
  const deep = face ? Math.min(16, depth * 0.1) : 0;
  const long = depth - deep;
  const one = width / spans;
  const rise = Math.min(one * 0.42, height * 0.62);
  const eaves = height - rise;
  for (const x of [-1, 1]) out.box((x * (width - 1.4)) / 2, -deep / 2, 1.4, long, -4, eaves + 1, patterned(front, MATERIAL.arcade, 7, eaves * 0.8), front);
  const roof = patterned({ ...S.glass, colour: [112, 128, 136] }, MATERIAL.glass, 8, 5);
  const ribs = Math.max(1, Math.round(long / 18));
  for (let i = 0; i < spans; i++) {
    const x = -width / 2 + one * (i + 0.5);
    barrel(out, x, -deep / 2, one, long, eaves, rise, roof, PANES);
    for (let k = 0; k <= ribs; k++) barrel(out, x, -deep / 2 + (k / ribs - 0.5) * long, one, 0.9, eaves, rise + 0.35, S.lead, S.lead);
  }
  for (const end of [-1, 1]) out.box(0, -deep / 2 + (end * (long - 1)) / 2, width, 1, eaves * 0.55, eaves, front);
  out.lid(rectangle(0, -deep / 2, width - 1, long - 1), 0.4, { ...S.paving, colour: [146, 142, 134] });
  if (!face) return;
  const tall = height * (face === 'stone' ? 0.95 : 0.82);
  out.box(0, depth / 2 - deep / 2, width, deep, -4, tall, patterned(front, MATERIAL.windows, 5, 5.5), S.slate);
  out.box(0, depth / 2 - deep / 2, width * 0.22, deep * 1.15, -4, tall * 1.2, patterned(front, MATERIAL.arcade, width * 0.08, tall * 0.9), S.slate);
}

/** A power station of brick: a high hall between lower ones, and its chimneys. A single chimney is square. */
export function power(out: Solids, { width, depth, height, top, chimneys }: Of<'power'>): void {
  const brick = { ...S.brick, colour: [158, 112, 86] as const };
  const ribs = patterned(brick, MATERIAL.windows, 9, height * 0.9);
  const one = chimneys.length === 1;
  if (one) {
    out.box(0, 0, width, depth, -3, height * 0.8, ribs, S.concrete).box(0, 0, width * 0.97, depth * 0.55, height * 0.8, height, patterned(S.glass, MATERIAL.glass, 4, 4), S.concrete);
  } else {
    const half = chimneys.length < 4;
    out.box(0, 0, width * (half ? 0.6 : 0.5), depth * 0.94, -3, height, ribs, S.concrete);
    out.box(0, 0, width, depth * 0.8, -3, height * 0.55, ribs, S.concrete);
  }
  for (const [x, y] of chimneys) {
    if (one) {
      out.box(x, y, 10, 10, -3, top, brick, S.dark);
      continue;
    }
    const side = 17;
    const foot = height * 1.06;
    out.box(x, y, side, side, -3, foot, ribs, brick);
    for (let i = 0; i < 3; i++) out.box(x, y, side * (0.92 - i * 0.1), side * (0.92 - i * 0.1), foot + i * 1.6, foot + (i + 1) * 1.6, brick);
    out.round(x, y, foot + 4, top, 4.6, 3.6, { ...WHITE, colour: [232, 226, 212] }, 20).disc(x, y, top - 0.2, 3.6, S.dark, 20);
  }
}

/** A great flat dome: a tent that hangs from masts, or one of metal on legs. */
export function tent(out: Solids, { diameter, height, masts, cone }: Of<'tent'>): void {
  const r = diameter / 2;
  if (cone) {
    // A little hollow, so that it is steeper towards the top, with a rib on every other side.
    const [rings, ribs] = [8, 22];
    const at = (share: number) => Math.max(1.2, r * (1 - share) ** 1.2);
    for (let k = 0; k < rings; k++) out.round(0, 0, k ? (height * k) / rings : -2, (height * (k + 1)) / rings, at(k / rings), at((k + 1) / rings), { ...S.concrete, colour: [170, 170, 166] }, ribs * 2);
    for (let i = 0; i < ribs; i++) {
      const angle = (i / ribs) * 2 * Math.PI;
      const spot = (share: number): Point => [(at(share) + 0.4) * Math.cos(angle), (at(share) + 0.4) * Math.sin(angle), height * share];
      for (let k = 0; k < rings; k++) bar(out, spot(k / rings), spot((k + 1) / rings), 1.4, S.concrete);
    }
    return;
  }
  if (!masts) {
    const metal = { ...S.lead, colour: [196, 200, 202] as const };
    const rim = height * 0.46;
    out.round(0, 0, -1, rim, r * 0.82, r * 0.86, PANES, 40).round(0, 0, rim, rim + 1.5, r, r, metal, 48);
    out.dome(0, 0, rim + 1.5, r, height - rim - 1.5, metal, { sides: 48, rings: 7 });
    for (let i = 0; i < 24; i++) {
      const spot = (angle: number, far: number, z: number): Point => [far * Math.cos(angle), far * Math.sin(angle), z];
      for (const lean of [-0.5, 0.5]) bar(out, spot(((i + lean) / 12) * Math.PI, r * 1.02, -1), spot((i / 12) * Math.PI, r * 0.99, rim), 0.6, WHITE);
    }
    return;
  }
  const cloth = { ...S.marble, colour: [236, 236, 232] as const };
  out.round(0, 0, -2, height * 0.16, r, r * 0.985, PANES, 72);
  // A flat arc, with low ridges where the cloth hangs from its cables.
  const rings = 9;
  for (let k = 0; k < rings; k++) {
    const [a, b] = [k / rings, (k + 1) / rings];
    const z = (share: number) => height * (0.16 + 0.84 * (1 - (1 - share) ** 2));
    out.round(0, 0, z(a), z(b), r * 0.985 * (1 - a), Math.max(0.1, r * 0.985 * (1 - b)), k % 2 ? cloth : { ...cloth, colour: [228, 229, 226] }, 72);
  }
  const yellow: Surface = { ...S.gold, colour: [226, 178, 52] };
  for (let i = 0; i < masts; i++) {
    const angle = ((i + 0.5) / masts) * 2 * Math.PI;
    const spot = (far: number, z: number): Point => [far * Math.cos(angle), far * Math.sin(angle), z];
    const [foot, head] = [spot(r * 0.55, height * 0.7), spot(r * 0.68, height * 1.92)];
    for (const aside of [-2, 2]) bar(out, [foot[0] - Math.sin(angle) * aside, foot[1] + Math.cos(angle) * aside, foot[2]], head, 1.4, yellow);
    bar(out, foot, head, 1.4, yellow);
    for (const [far, z] of [[r * 1.06, 0], [r * 0.2, height * 0.97]] as const) bar(out, head, spot(far, z), 0.4, WHITE);
  }
}

/** A spindle that stands on cables. */
export function skylon(out: Solids, { height }: Of<'skylon'>): void {
  const metal = { ...S.lead, colour: [196, 202, 206] as const };
  const [foot, middle] = [height * 0.14, height * 0.42];
  out.round(0, 0, foot, middle, 0.2, 2.1, metal, 10).round(0, 0, middle, height, 2.1, 0.1, metal, 10);
  for (let i = 0; i < 3; i++) {
    const angle = (i / 3) * 2 * Math.PI;
    const far: Point = [16 * Math.cos(angle), 16 * Math.sin(angle), height * 0.22];
    bar(out, [far[0] * 1.15, far[1] * 1.15, -1], far, 0.6, metal);
    bar(out, far, [0, 0, foot], 0.25, metal);
    bar(out, far, [0, 0, middle], 0.25, metal);
  }
}

/** A round tower for radio: glass floors, then rings of aerials on a thin shaft, and wider floors at the top. */
export function mast(out: Solids, { diameter, height }: Of<'mast'>): void {
  const r = diameter / 2;
  const at = (share: number) => height * share;
  const band = patterned({ ...S.glass, colour: [134, 160, 172] }, MATERIAL.glass, 2, 3.6);
  out.box(0, 0, diameter * 2.4, diameter * 1.6, -3, at(0.1), patterned(S.concrete, MATERIAL.flats, 4, 3.6), S.concrete);
  out.round(0, 0, at(0.1), at(0.58), r, r, band, 24).disc(0, 0, at(0.58), r, S.concrete, 24).round(0, 0, at(0.58), at(0.78), r * 0.42, r * 0.42, S.concrete, 16);
  for (const z of [0.61, 0.65, 0.69, 0.73]) out.round(0, 0, at(z), at(z) + 1, r * 0.95, r * 0.95, S.concrete, 24).disc(0, 0, at(z) + 1, r * 0.95, S.concrete, 24);
  out.round(0, 0, at(0.76), at(0.78), r * 0.5, r * 1.1, S.concrete, 24).round(0, 0, at(0.78), at(0.88), r * 1.1, r * 1.1, band, 24).disc(0, 0, at(0.88), r * 1.1, S.concrete, 24);
  out.round(0, 0, at(0.88), at(0.93), r * 0.5, r * 0.5, S.concrete, 12).disc(0, 0, at(0.93), r * 0.5, S.concrete, 12).round(0, 0, at(0.92), height, 0.8, 0.3, IRON, 8);
}

/** A ship that stays in its place: a warship, or one with masts for sails. */
export function ship(out: Solids, { width, depth, height, masts = 2, war }: Of<'ship'>): void {
  const hull: Surface = war ? { ...S.lead, colour: [128, 142, 150] } : { ...S.dark, colour: [46, 44, 44] };
  const deck = war ? 7 : height * 0.16;
  const ring = (share: number): Ring => {
    const half: [number, number][] = [[0.06, -0.5], [0.4, -0.42], [0.5, -0.15], [0.5, 0.12], [0.32, 0.36], [0.02, 0.5]].map(([x, y]) => [x! * width * share, y! * depth * (0.94 + 0.06 * share)]);
    return [...half, ...half.map(([x, y]): [number, number] => [-x, y]).reverse()];
  };
  loft(out, [[-5, ring(0.7)], [deck, ring(1)]], hull, war ? { ...S.wood, colour: [138, 134, 126] } : S.wood);
  if (!war) {
    for (let i = 0; i < masts; i++) {
      const y = depth * (0.28 - i * 0.28);
      const high = height * (i === masts - 1 ? 0.84 : i === 1 ? 1 : 0.94);
      out.round(0, y, deck, high, 0.45, 0.15, S.wood, 6);
      for (const [z, wide] of [[0.34, 2.2], [0.52, 1.8], [0.68, 1.4], [0.82, 1]] as const) out.box(0, y, width * wide, 0.35, high * z, high * z + 0.35, S.wood);
      for (const x of [-1, 1]) bar(out, [(x * width) / 2, y - 2, deck], [0, y, high * 0.7], 0.16, S.dark);
    }
    return void bar(out, [0, depth * 0.48, deck], [0, depth * 0.66, deck + 5], 0.6, S.wood);
  }
  const grey = patterned({ ...S.lead, colour: [150, 162, 168] }, MATERIAL.windows, 4, 3);
  out.box(0, depth * 0.12, width * 0.6, depth * 0.14, deck, height * 0.55, grey, hull).box(0, -depth * 0.08, width * 0.55, depth * 0.3, deck, height * 0.36, grey, hull);
  for (const y of [0.03, -0.12]) out.round(0, depth * y, height * 0.3, height * 0.68, 3, 2.7, hull, 12).disc(0, depth * y, height * 0.68, 2.7, S.dark, 12);
  for (const y of [0.1, -0.05]) bar(out, [0, depth * y, height * 0.5], [0, depth * y, height], 0.5, hull);
  for (const [y, high, ahead] of [[0.3, 0, 1], [0.235, 3, 1], [-0.28, 3, -1], [-0.345, 0, -1]] as const) {
    out.round(0, depth * y, deck, deck + 2.5 + high, 4, 4, hull, 12).box(0, depth * y, 7, 8, deck + high, deck + 3.4 + high, hull);
    for (const x of [-2, 0, 2]) bar(out, [x, depth * y, deck + 2.4 + high], [x, depth * y + ahead * 11, deck + 3 + high], 0.4, hull);
  }
}

/** Piers across a river with gates between them. Its front looks along them. */
export function barrier(out: Solids, { length, height, piers }: Of<'barrier'>): void {
  const steel = { ...S.lead, colour: [190, 196, 198] as const };
  const step = length / (piers + 1);
  for (let i = 1; i <= piers; i++) {
    const y = -length / 2 + i * step;
    const [wide, long] = i === 1 || i === piers ? [8, 44] : [11, 60];
    const ring: Ring = [[-long / 2, y], [-long * 0.32, y - wide / 2], [long * 0.32, y - wide / 2], [long / 2, y], [long * 0.32, y + wide / 2], [-long * 0.32, y + wide / 2]];
    out.prism(ring, -8, height * 0.28, S.concrete);
    // The shells of steel over the machines, highest towards one end.
    for (const [x, deep, high] of [[-long * 0.12, long * 0.36, 1], [long * 0.2, long * 0.2, 0.7]] as const) {
      const steps = 8;
      for (let k = 0; k < steps; k++) {
        const spot = (n: number, side: number): Point => {
          const angle = (n / steps) * Math.PI;
          return [x - (deep / 2) * Math.cos(angle), y + (side * wide) / 2.2, height * 0.28 + height * 0.72 * high * Math.sin(angle) ** 0.7];
        };
        out.quad(spot(k, -1), spot(k + 1, -1), spot(k + 1, 1), spot(k, 1), steel);
        for (const side of [-1, 1]) {
          const middle: Point = [x, y + (side * wide) / 2.2, height * 0.28];
          if (side < 0) out.triangle(middle, spot(k + 1, side), spot(k, side), steel);
          else out.triangle(middle, spot(k, side), spot(k + 1, side), steel);
        }
      }
    }
    if (i < piers) out.box(0, y + step / 2, 3, step - wide, -8, 0.8, S.concrete);
  }
}

/** A Hindu temple of carved stone: terraces, a hall of pillars, and towers that curve to a point. */
export function mandir(out: Solids, { width, depth, height }: Of<'mandir'>): void {
  const stone = { ...S.marble, colour: [238, 228, 206] as const };
  out.box(0, 0, width, depth, -3, height * 0.14, stone).box(0, 0, width * 0.9, depth * 0.92, height * 0.14, height * 0.4, patterned(stone, MATERIAL.colonnade, 2.4, height * 0.24), stone);
  const curved = (x: number, y: number, wide: number, low: number, high: number) => {
    const ring = (share: number) => rectangle(x, y, wide * share, wide * share);
    loft(out, [[low, ring(1)], [low + (high - low) * 0.35, ring(0.88)], [low + (high - low) * 0.65, ring(0.62)], [low + (high - low) * 0.86, ring(0.3)]], patterned(stone, MATERIAL.blocks, 0, 0));
    needle(out, x, y, low + (high - low) * 0.85, high, wide * 0.12, S.gold);
  };
  for (const [x, y, wide, high] of [[0, -0.28, 0.2, 1], [-0.24, -0.28, 0.15, 0.86], [0.24, -0.28, 0.15, 0.86], [-0.38, -0.28, 0.11, 0.74], [0.38, -0.28, 0.11, 0.74]] as const) curved(x * width, y * depth, wide * width, height * 0.4, height * high);
  for (const [x, y, r] of [[0, 0.1, 0.17], [-0.3, 0.12, 0.1], [0.3, 0.12, 0.1]] as const) {
    out.dome(x * width, y * depth, height * 0.4, r * width, r * width * 0.6, stone, { sides: 20 });
    needle(out, x * width, y * depth, height * 0.4 + r * width * 0.55, height * 0.4 + r * width * 0.6 + 2, 0.4, S.gold);
  }
}

/** A great wheel that looks out of its front, held from behind by two legs. */
export function wheel(out: Solids, { diameter, height }: Of<'wheel'>): void {
  const r = diameter / 2;
  const hub = height - r;
  const steel: Surface = { ...S.lead, colour: [232, 236, 238] };
  const spot = (angle: number, radius: number, y = 0): Point => [radius * Math.cos(angle), y, hub + radius * Math.sin(angle)];
  const sides = 64;
  for (let i = 0; i < sides; i++) {
    const [a, b] = [(i / sides) * 2 * Math.PI, ((i + 1) / sides) * 2 * Math.PI];
    for (const [radius, y] of [[r, 2], [r, -2], [r * 0.945, 0]] as const) bar(out, spot(a, radius, y), spot(b, radius, y), 0.8, steel);
    if (i % 2) continue;
    bar(out, spot(a, r * 0.945), spot(a, r, 2), 0.4, steel);
    bar(out, spot(a, r * 0.945), spot(a, r, -2), 0.4, steel);
    // Spokes of cable, and a capsule of glass outside the rim.
    if (i % 4 === 0) bar(out, spot(a, 2, i % 8 ? 3 : -3), spot(a, r * 0.945), 0.22, steel);
    const [x, , z] = spot(a, r + 2.6);
    out.round(x, 3.6, z - 1.8, z + 1.8, 2.6, 2.6, PANES, 10).disc(x, 3.6, z + 1.8, 2.6, steel, 10);
  }
  bar(out, spot(0, 0, 5), spot(0, 0, -9), 3.4, steel);
  for (const x of [-1, 1]) bar(out, [x * 24, -24, -4], [x * 1.5, -8, hub], 3, steel);
  for (const x of [-1, 1]) bar(out, [x * 6, -58, 0], [x * 1.2, -8, hub], 0.5, steel);
  out.box(0, 3, r * 0.9, 9, -3, 4, S.concrete);
}

/** A bridge whose road opens between two towers. Its front looks along it, and heights count from the water. */
export function bascule(out: Solids, { length, gap, side, width, deck, height }: Of<'bascule'>): void {
  const stone = { ...S.travertine, colour: [206, 196, 172] as const };
  const blue: Surface = { ...S.lead, colour: [112, 158, 182] };
  const road = { ...S.paving, colour: [112, 112, 114] as const };
  out.box(0, 0, width * 0.85, length, deck - 1.6, deck, blue, road);
  for (const end of [-1, 1]) {
    const y = end * (gap / 2 + side / 2);
    out.prism([[-width * 1.1, y], [-width * 0.7, y - side * 0.6], [width * 0.7, y - side * 0.6], [width * 1.1, y], [width * 0.7, y + side * 0.6], [-width * 0.7, y + side * 0.6]], -8, deck - 2, stone);
    const top = height * 0.66;
    // The road runs through the tower, so its foot is two piers.
    for (const x of [-1, 1]) out.box(x * width * 0.42, y, width * 0.24, side * 0.8, deck - 2, deck + 9, stone);
    out.box(0, y, width * 1.08, side * 0.8, deck + 9, top, patterned(stone, MATERIAL.windows, 3.2, 8), stone);
    for (const z of [deck + 9, (deck + 9 + top) / 2, top]) out.box(0, y, width * 1.14, side * 0.86, z - 0.7, z, stone);
    for (const [px, py] of rectangle(0, y, width * 1.08, side * 0.8)) {
      out.round(px, py, deck - 2, top + height * 0.08, 1.9, 1.8, stone, 8);
      needle(out, px, py, top + height * 0.08, top + height * 0.2, 1.9, S.slate);
    }
    loft(out, [[top, rectangle(0, y, width * 0.95, side * 0.66)], [height * 0.93, rectangle(0, y, width * 0.4, side * 0.14)]], S.slate);
    needle(out, 0, y, height * 0.92, height, 0.6, S.gold, 6);
    // A smaller gate on the bank, and the chains that hold the road between the two.
    const bank = end * (length / 2 - 4);
    for (const x of [-1, 1]) {
      out.box(x * width * 0.5, bank, 5, 8, -8, deck + 12, patterned(stone, MATERIAL.windows, 2.5, 5), stone);
      needle(out, x * width * 0.5, bank, deck + 12, deck + 17, 2.6, S.slate, 4);
      const near = end * (gap / 2 + side);
      const steps = 10;
      const low = deck + 2.2;
      const chain = (i: number): Point => {
        const t = i / steps;
        // It falls steeply from the tower and rises a little to the bank.
        const z = t < 0.72 ? low + (top * 0.82 - low) * (1 - t / 0.72) ** 2 : low + 8 * ((t - 0.72) / 0.28) ** 2;
        return [x * width * 0.46, near + (bank - near) * t, z];
      };
      for (let i = 0; i < steps; i++) {
        bar(out, chain(i), chain(i + 1), 1.3, blue);
        if (i) bar(out, [chain(i)[0], chain(i)[1], deck], chain(i), 0.3, blue);
      }
      bar(out, [x * width * 0.43, end * (gap / 2), deck + 1], [x * width * 0.43, 0, deck + 1], 0.5, blue);
    }
  }
  // Two walkways high over the water.
  for (const x of [-1, 1]) out.box(x * width * 0.3, 0, 4, gap + 2, height * 0.56, height * 0.6, patterned(blue, MATERIAL.windows, 2.4, 3), blue);
}

/** Towers of steel and glass, each form after a well-known one. */
export function skyscraper(out: Solids, { width, depth, height, form }: Of<'skyscraper'>): void {
  const box = (share: number, y = 0, deep = share) => rectangle(0, y, width * share, depth * deep);
  switch (form) {
    case 'bullet': {
      const ring = (share: number) => oval(depth * share, width * share, 32);
      const steps = 14;
      const wide = (t: number) => (t < 0.36 ? 0.87 + 0.13 * Math.sin((t / 0.36) * (Math.PI / 2)) : Math.cos(((t - 0.36) / 0.64) ** 1.7 * (Math.PI / 2)) ** 0.8);
      return loft(out, Array.from({ length: steps + 1 }, (_, i) => [i === 0 ? -3 : (height * i) / steps, ring(Math.max(0.02, wide(i / steps)))] as const), patterned({ ...S.glass, colour: [104, 132, 142] }, MATERIAL.glass, 4, 4));
    }
    case 'spike': {
      loft(out, [[-3, box(1)], [height * 0.92, box(0.1)]], GLASS);
      // Two panes go on above the last floor and do not meet.
      for (const [x, y] of [[-0.035, 0.03], [0.035, -0.03]] as const) loft(out, [[height * 0.9, rectangle(x * width, y * depth, width * 0.06, depth * 0.07)], [height * (x < 0 ? 1 : 0.975), rectangle(x * width * 0.3, y * depth * 0.4, 0.7, 0.7)]], GLASS);
      return;
    }
    case 'wedge':
      loft(out, [[-3, box(1)], [height, box(1, -depth * 0.42, 0.16)]], GLASS, S.concrete);
      return void out.box(0, -depth / 2 - 4, width * 0.5, 8, -3, height * 0.96, patterned(S.concrete, MATERIAL.flats, 4, 4), S.concrete);
    case 'blade':
      return loft(out, [[-3, box(1)], [height * 0.6, box(0.94, -depth * 0.04, 0.86)], [height, box(0.55, -depth * 0.4, 0.05)]], GLASS);
    case 'flared': {
      const steps = 8;
      const rings = Array.from({ length: steps + 1 }, (_, i) => {
        const t = i / steps;
        return [i === 0 ? -3 : height * 0.93 * t, box(0.82 + 0.18 * t * t + 0.02, 0, 0.8 + 0.2 * t * t)] as const;
      });
      loft(out, rings, GLASS);
      return barrel(out, 0, 0, depth, width, height * 0.93, height * 0.07, S.concrete, GLASS, true);
    }
    case 'peaked':
      out.box(0, 0, width, depth, -3, height * 0.83, patterned({ ...S.glass, colour: [154, 166, 172] }, MATERIAL.glass, 3, 3.8), S.lead);
      return loft(out, [[height * 0.83, box(0.96)], [height, box(0.02)]], { ...S.lead, colour: [168, 178, 184] });
    case 'stepped': {
      const cream = patterned({ ...S.travertine, colour: [220, 206, 170] }, MATERIAL.windows, 4, 4);
      const green = patterned({ ...S.glass, colour: [96, 134, 122] }, MATERIAL.glass, 3, 3.6);
      for (const [share, deep, from, to, skin] of [[1, 1, -3, 0.42, cream], [0.72, 0.8, 0.42, 0.66, green], [0.5, 0.66, 0.66, 0.86, cream], [0.3, 0.5, 0.86, 1, green]] as const) out.box(0, -depth * (1 - deep) * 0.4, width * share, depth * deep, from < 0 ? -3 : height * from, height * to, skin, S.concrete);
      for (const x of [-1, 1]) out.box(x * width * 0.28, depth * 0.1, width * 0.1, depth * 0.3, 0, height * 0.94, cream, S.concrete);
      return;
    }
    case 'vault':
      out.box(0, 0, width, depth, -3, height * 0.62, patterned(PORTLAND, MATERIAL.windows, 4, 4), null);
      barrel(out, 0, 0, width, depth, height * 0.62, height * 0.38, S.lead, GLASS);
      for (const x of [-1, 1]) for (const y of [-1, 1]) out.box((x * width) / 2, (y * depth) / 2, 7, 7, -3, height * 0.9, PORTLAND);
      return;
    case 'twisted': {
      const brick = patterned({ ...S.brick, colour: [150, 108, 84] }, MATERIAL.windows, 6, 7);
      const corner = ([x, y]: readonly [number, number], share: number, turn: number): [number, number] => [(x * Math.cos(turn) - y * Math.sin(turn)) * share, (x * Math.sin(turn) + y * Math.cos(turn)) * share];
      return loft(out, [[-3, box(1)], [height * 0.45, box(1).map((p) => corner(p, 0.84, 0.1))], [height, box(1).map((p) => corner(p, 0.5, 0.22))]], brick, S.concrete);
    }
  }
}

/** A thin arch high over a stadium, which holds its roof with cables. It spans along y at `x`. */
export function over(out: Solids, x: number, span: number, height: number): void {
  const steps = 28;
  const spot = (i: number): Point => {
    const t = (i / steps) * 2 - 1;
    return [x + (1 - t * t) * 12, (t * span) / 2, height * (1 - t * t)];
  };
  for (let i = 0; i < steps; i++) {
    bar(out, spot(i), spot(i + 1), 5, WHITE);
    if (i > 5 && i < steps - 5 && i % 2) bar(out, spot(i), [x + 50, spot(i)[1] * 0.8, 50], 0.5, WHITE);
  }
}
