// Solids for Milan: its cathedral as it rose over four centuries, the castle of the Sforza, the brick churches of Lombardy
// with their atria and towers, the Galleria, and towers of the 20th and 21st centuries. landmarks.ts calls them. Sizes are
// those of the recipes in content/milan/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Spot = readonly [number, number];

/** The red brick of Lombardy, and its trim of pale stone. */
const COTTO: Surface = { ...S.brick, colour: [174, 104, 76] };
const PALE: Surface = { ...S.travertine, colour: [214, 204, 184] };
/** The marble of Candoglia, white with rose and grey in it. */
const CANDOGLIA: Surface = { ...S.marble, colour: [229, 218, 208] };
const TILES: Surface = { ...S.tiles, colour: [166, 96, 72] };
const PLASTER: Surface = { ...S.plaster, colour: [226, 205, 158] };
/** Bands of white and dark marble, as on the front of Monza. */
const STRIPES: Surface = { ...S.marble, colour: [216, 212, 202], material: MATERIAL.striped, a: 5, b: 2 };
const LEAF: Surface = { ...S.foliage, colour: [84, 112, 58] };
const RED: Surface = { ...S.wood, colour: [176, 52, 44], material: MATERIAL.plain };
const DARK = S.dark;

/** A ring of `sides` corners with a flat side to the front, `across` from side to side. */
function ring(x: number, y: number, across: number, sides = 8): Spot[] {
  const r = across / 2 / Math.cos(Math.PI / sides);
  return Array.from({ length: sides }, (_, i) => [x + r * Math.cos(((i + 0.5) * 2 * Math.PI) / sides), y + r * Math.sin(((i + 0.5) * 2 * Math.PI) / sides)] as const);
}

/** A pyramid over a ring, cut off at a share `open` of its foot. */
function pyramid(out: Solids, x: number, y: number, foot: readonly Spot[], low: number, high: number, surface: Surface, open = 0): void {
  foot.forEach((p, i) => {
    const q = foot[(i + 1) % foot.length]!;
    const [u, v] = [[x + (p[0] - x) * open, y + (p[1] - y) * open], [x + (q[0] - x) * open, y + (q[1] - y) * open]] as const;
    if (open) out.quad([...p, low], [...q, low], [v[0]!, v[1]!, high], [u[0]!, u[1]!, high], surface);
    else out.triangle([...p, low], [...q, low], [x, y, high], surface);
  });
}

/** A pinnacle: a slim shaft and its point. */
function pinnacle(out: Solids, x: number, y: number, low: number, high: number, side: number, surface: Surface): void {
  const waist = low + (high - low) * 0.42;
  out.box(x, y, side, side, low, waist, surface);
  pyramid(out, x, y, rectangle(x, y, side * 1.1, side * 1.1), waist, high, surface);
}

/** Merlons along the edges of a ring, so many metres apart. */
function merlons(out: Solids, corners: readonly Spot[], z: number, step: number, surface: Surface): void {
  // Two corners are one edge.
  corners.slice(0, corners.length === 2 ? 1 : undefined).forEach((p, i) => {
    const q = corners[(i + 1) % corners.length]!;
    const long = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const count = Math.max(1, Math.round(long / step));
    for (let k = 0; k < count; k++) {
      const t = (k + 0.5) / count;
      out.box(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, step * 0.5, step * 0.5, z, z + step * 0.62, surface);
    }
  });
}

/** Houses in one row around a court, `deep` from the street to the court, under roofs of tiles. */
function ranges(out: Solids, x: number, y: number, width: number, depth: number, deep: number, low: number, eaves: number, walls: Surface): void {
  const rise = deep * 0.24;
  for (const s of [-1, 1]) {
    out.box(x + (s * (width - deep)) / 2, y, deep, depth, low, eaves, walls, null).gable(x + (s * (width - deep)) / 2, y, deep, depth, eaves, rise, TILES, walls, 0.4);
    out.box(x, y + (s * (depth - deep)) / 2, width - 2 * deep, deep, low, eaves, walls, null).gableAcross(x, y + (s * (depth - deep)) / 2, width - 2 * deep, deep, eaves, rise, TILES, walls, 0.4);
  }
  out.lid(rectangle(x, y, width - 2 * deep, depth - 2 * deep), 0.4, S.paving);
}

/**
 * The cathedral, its front to the west. `width` is that of its transept and `height` that of its nave's roof. `built` says how
 * far it had come: the choir and the transept, the tower over the crossing with half the nave, the whole nave with a rough
 * front, the great spire up to `top`, or all of it with its front.
 */
export function duomo(out: Solids, { width, depth, height, top, built = 'whole' }: Of<'duomo'>): void {
  const [nave, inner, body] = [width * 0.2, width * 0.41, width * 0.625];
  const cross = -depth * 0.165;
  const front = depth / 2;
  const share = built === 'choir' ? 0.2 : built === 'dome' ? 0.6 : 1;
  const arm = inner / 2;
  const [near, end] = [cross + arm, cross + arm + (front - cross - arm) * share];
  const long = end - near;
  const [low, mid, high] = [height * 0.52, height * 0.72, height * 0.94];
  const bay = (front - near) / 8;
  const glass = (tall: number) => patterned(CANDOGLIA, MATERIAL.arcade, bay / 2, tall);
  const roof: Surface = { ...CANDOGLIA, colour: [206, 198, 188] };
  // The nave between its four aisles, in three steps under flat roofs of marble.
  const steps = (x: number, y: number, along: boolean, length: number, widths: readonly (readonly [number, number, number])[]) => {
    for (const [wide, from, to] of widths) {
      if (along) out.box(x, y, wide, length, from, to, glass(to - from), roof);
      else out.box(x, y, length, wide, from, to, glass(to - from), roof);
    }
  };
  steps(0, near + long / 2, true, long, [[body, -3, low], [inner, low, mid], [nave, mid, high]]);
  // The transept with an aisle on both sides, and the choir with its five-sided end.
  steps(0, cross, false, width * 0.94, [[inner, -3, mid], [nave, mid, high]]);
  const back = -depth / 2;
  const choir = cross - arm - back;
  const apse = (wide: number, reach: number): Spot[] => {
    const y0 = cross;
    const y1 = cross - arm - reach * 0.45;
    const y2 = cross - arm - reach;
    return [[wide / 2, y0], [-wide / 2, y0], [-wide / 2, y1], [-wide * 0.26, y2], [wide * 0.26, y2], [wide / 2, y1]];
  };
  out.prism(apse(inner, choir), -3, mid, glass(mid), roof).prism(apse(nave, choir * 0.72), mid, high, glass(high - mid), roof);

  // Buttresses with pinnacles over every bay, and arches from them to the nave. They came over four centuries, so fewer stand early.
  const early = built === 'choir' || built === 'dome' || built === 'nave';
  const point = early ? 0.6 : 1;
  const count = Math.max(1, Math.round(long / bay));
  for (const side of [-1, 1]) {
    for (let i = 0; i <= count; i++) {
      const y = near + (i / count) * long - (i === count ? 1.4 : 0);
      const [x0, x1, x2] = [side * (body / 2 + 0.8), (side * inner) / 2, (side * nave) / 2];
      out.box(x0, y, 3.4, 1.8, -3, low + 1.5, CANDOGLIA);
      pinnacle(out, x0, y, low + 1.5, low + 1.5 + height * 0.34 * point, 1.3, CANDOGLIA);
      pinnacle(out, x1, y, mid, mid + height * 0.32 * point, 1.2, CANDOGLIA);
      if (!early || i % 2 === 0) pinnacle(out, x2, y, high, high + height * 0.28 * point, 1.1, CANDOGLIA);
      for (const [from, zf, to, zt] of [[x0, low + 3, x1, mid + 1], [x1, mid + 3, x2, high]] as const) {
        const [a, za, b, zb] = side > 0 ? [to, zt, from, zf] : [from, zf, to, zt];
        out.quad([a, y - 0.3, za], [b, y - 0.3, zb], [b, y - 0.3, zb + 1], [a, y - 0.3, za + 1], CANDOGLIA);
        out.quad([b, y + 0.3, zb], [a, y + 0.3, za], [a, y + 0.3, za + 1], [b, y + 0.3, zb + 1], CANDOGLIA);
        out.quad([a, y - 0.3, za + 1], [b, y - 0.3, zb + 1], [b, y + 0.3, zb + 1], [a, y + 0.3, za + 1], CANDOGLIA);
      }
    }
    // The ends of the transept.
    for (const [dy, foot] of [[-inner / 2, mid], [-nave / 2, high], [nave / 2, high], [inner / 2, mid]] as const) {
      out.box(side * width * 0.475, cross + dy, 2.4, 2.4, -3, foot, CANDOGLIA);
      pinnacle(out, side * width * 0.475, cross + dy, foot, foot + height * 0.34 * point, 1.4, CANDOGLIA);
    }
    for (const at of [0.24, 0.36]) for (const dy of [-inner / 2, inner / 2]) pinnacle(out, side * width * at, cross + dy, mid, mid + height * 0.32 * point, 1.2, CANDOGLIA);
  }
  for (const [x, y] of apse(inner, choir)) if (y < cross - 1) {
    out.box(x * 1.03, y - 0.8, 2.4, 2.4, -3, mid + 1, CANDOGLIA);
    pinnacle(out, x * 1.03, y - 0.8, mid + 1, mid + 1 + height * 0.36 * point, 1.4, CANDOGLIA);
  }
  for (const [x, y] of apse(nave, choir * 0.72)) if (y < cross - 1) pinnacle(out, x, y, high, high + height * 0.28 * point, 1.1, CANDOGLIA);

  if (built !== 'choir') {
    // The eight-sided tower over the crossing, with four turrets, then the great spire and the gilded Madonna.
    const drum = height * 1.34;
    const eight = ring(0, cross, nave * 1.06);
    out.prism(eight, high - 1, drum, patterned(CANDOGLIA, MATERIAL.arcade, nave * 0.22, (drum - high) * 0.96), roof);
    for (const [x, y] of eight) pinnacle(out, x, y, drum - 1, drum + height * 0.2 * point, 1.1, CANDOGLIA);
    if (built === 'spire' || built === 'whole') {
      const [foot, head] = [drum + (top - drum) * 0.12, top - 4.2];
      out.prism(ring(0, cross, nave * 0.5), drum, foot, CANDOGLIA);
      const waist = foot + (head - foot) * 0.42;
      out.prism(ring(0, cross, nave * 0.24), foot, waist, patterned(CANDOGLIA, MATERIAL.arcade, 1.6, (waist - foot) / 2));
      for (const [x, y] of ring(0, cross, nave * 0.44)) {
        pinnacle(out, x, y, foot, waist, 0.7, CANDOGLIA);
      }
      pyramid(out, 0, cross, ring(0, cross, nave * 0.24), waist, head, CANDOGLIA, 0.12);
      out.box(0, cross, 1, 1, head, top - 0.8, S.gold).round(0, cross, top - 0.8, top, 0.4, 0.3, S.gold, 6);
    }
  }

  if (share < 1) {
    // Rough walls of brick closed the nave while the rest was not yet begun.
    out.box(0, end + 0.5, body, 1.4, -3, low, COTTO).box(0, end + 0.5, inner, 1.4, low, mid, COTTO).box(0, end + 0.5, nave, 1.4, mid, high, COTTO);
    return;
  }
  // The front: five fields between six buttresses under one slope.
  const face = built === 'whole' ? CANDOGLIA : COTTO;
  const wide = body * 1.06;
  const edge = height * 0.66;
  const peak = built === 'whole' ? height * 1.13 : height * 1.0;
  const y = front;
  const outline: [number, number, number][] = [];
  for (const x of [-0.5, 0, 0.5]) outline.push([x * wide, y, x ? edge : peak]);
  const [l, c, r] = outline as [[number, number, number], [number, number, number], [number, number, number]];
  for (const [a, b] of [[l, c], [c, r]] as const) {
    out.quad([b[0], y + 1.2, -3], [a[0], y + 1.2, -3], [a[0], y + 1.2, a[2]], [b[0], y + 1.2, b[2]], face);
    out.quad([a[0], y - 1.2, -3], [b[0], y - 1.2, -3], [b[0], y - 1.2, b[2]], [a[0], y - 1.2, a[2]], face);
    out.quad([a[0], y + 1.2, a[2]], [a[0], y - 1.2, a[2]], [b[0], y - 1.2, b[2]], [b[0], y + 1.2, b[2]], face);
  }
  for (const s of [-1, 1]) out.wall(s < 0 ? [-wide / 2, y + 1.2] : [wide / 2, y - 1.2], s < 0 ? [-wide / 2, y - 1.2] : [wide / 2, y + 1.2], -3, edge, face);
  for (const at of [-0.4, -0.2, 0, 0.2, 0.4]) {
    // Doors, and windows over them.
    const x = at * wide;
    const door = at ? 4 : 5.6;
    const z = height * (at ? 0.2 : 0.26);
    out.box(x, y + 1.4, door, 0.5, 0, z, DARK);
    if (built === 'whole') out.box(x, y + 1.4, door * 0.8, 0.5, z + 5, z + height * (at ? (Math.abs(at) > 0.3 ? 0.22 : 0.3) : 0.42), DARK);
  }
  if (built !== 'whole') return;
  for (const at of [-0.5, -0.3, -0.1, 0.1, 0.3, 0.5]) {
    const x = at * wide;
    const z = peak + (edge - peak) * Math.abs(at) * 2;
    out.box(x, y + 1.8, 3, 3.2, -3, z - 1, CANDOGLIA);
    pinnacle(out, x, y + 1.8, z - 1, z + height * 0.3, 1.6, CANDOGLIA);
  }
}

/**
 * The castle at the Porta Giovia, its front to the city: a square of walls up to `height` with round towers `round` across on the
 * front corners and square ones behind, a yard, and two courts of the dukes at the back. `tower` is the top of the gate
 * tower. `visconti` has four square towers, and `barracks` has lost the tops of its towers.
 */
export function castello(out: Solids, { width, depth, height, round = 0, high = height * 1.45, tower = 0, barracks }: Of<'castello'>): void {
  const wall = patterned(COTTO, MATERIAL.windows, 9, height * 0.5);
  const bare = { ...COTTO };
  const thick = 5;
  const [hw, hd] = [width / 2, depth / 2];
  // The walls of the yard in front.
  for (const s of [-1, 1]) {
    out.box(s * (hw - thick / 2), hd / 2, thick, hd, -4, height, bare, S.paving);
    merlons(out, [[s * (hw - 0.5), 4], [s * (hw - 0.5), hd - 8]], height, 3.2, bare);
    const [from, to] = s < 0 ? [-hw, -7] : [7, hw];
    out.box((from + to) / 2, hd - thick / 2, to - from, thick, -4, height, bare, S.paving);
    merlons(out, [[from + (s < 0 ? 9 : 0), hd - 0.5], [to - (s < 0 ? 0 : 9), hd - 0.5]], height, 3.2, bare);
  }
  out.lid(rectangle(0, hd / 2, width - 2 * thick, hd - 2 * thick), 0.3, { ...S.grass, colour: [128, 138, 88] });
  // The two courts behind, with ranges of rooms around them.
  const half = width / 2 + 3;
  for (const s of [-1, 1]) {
    ranges(out, (s * (width - half)) / 2, -hd / 2, half, hd, 12, -4, height * (s < 0 ? 1.05 : 0.95), wall);
  }
  // The towers on the corners.
  const front = barracks ? height * 1.02 : high;
  for (const s of [-1, 1]) {
    const [x, y] = [s * (hw - 1), hd - 1];
    if (round) {
      const stone = patterned({ ...PALE, colour: [188, 172, 148] }, MATERIAL.blocks, 0, 0);
      out.round(x, y, -4, front, round / 2 + 0.6, round / 2, stone, 24).disc(x, y, front, round / 2, S.paving);
      if (!barracks) {
        out.round(x, y, front - 1.6, front + 1.4, round / 2 + 1, round / 2 + 1, bare, 24).disc(x, y, front + 1.4, round / 2 + 1, S.paving);
        merlons(out, circle(x, y, round / 2 + 0.6, 12), front + 1.4, 2.8, bare);
      }
    } else squareTower(out, x, y, 16, high, bare);
    squareTower(out, s * (hw - 1), -hd + 1, 16, barracks ? height * 1.15 : high, bare);
  }
  // A tower between the courts and the yard, over the wall that joins them.
  squareTower(out, -4, -1, 9, height * (barracks ? 1.2 : 1.9), bare, false);
  if (tower) {
    // The gate tower: three square storeys that step in, and a small dome.
    const [a, b, c] = [tower * 0.5, tower * 0.72, tower * 0.86];
    out.box(0, hd - 2, 17, 15, -4, a, patterned(COTTO, MATERIAL.windows, 6, 9), S.paving);
    out.box(0, hd - 2, 18.4, 16.4, a - 2, a + 0.4, PALE);
    merlons(out, rectangle(0, hd - 2, 17.6, 15.6), a + 0.4, 2.4, bare);
    out.box(0, hd - 2, 10.5, 10.5, a, b, bare, S.paving);
    out.box(0, hd - 2, 11.6, 11.6, b - 1, b + 0.4, PALE);
    merlons(out, rectangle(0, hd - 2, 11, 11), b + 0.4, 2, bare);
    out.prism(ring(0, hd - 2, 6), b, c, patterned(PALE, MATERIAL.arcade, 2.4, c - b));
    out.dome(0, hd - 2, c, 3.2, (tower - c) * 0.55, S.lead, { sides: 8, rings: 4 }).round(0, hd - 2, c + (tower - c) * 0.5, tower, 0.6, 0.1, S.lead, 6);
    out.box(0, hd + 5.6, 4.4, 0.4, 0, 7, DARK);
  } else {
    out.box(0, hd - thick / 2, 14, thick, 6, height, bare, S.paving);
    for (const s of [-1, 1]) out.box(s * 5, hd - thick / 2, 4, thick, -4, 6, bare);
  }
}

function squareTower(out: Solids, x: number, y: number, side: number, top: number, surface: Surface, roof = true): void {
  out.box(x, y, side, side, -4, top - 3, patterned(surface, MATERIAL.windows, side / 2, 9), S.paving);
  out.box(x, y, side * 1.1, side * 1.1, top - 3.4, top, surface, S.paving);
  merlons(out, rectangle(x, y, side * 1.04, side * 1.04), top, 2.6, surface);
  if (roof) out.hip(x, y, side * 0.86, side * 0.86, top + 0.4, side * 0.2, TILES, 0);
}

/**
 * The Galleria: two streets `street` wide that cross under roofs of iron and glass, between blocks up to `height`, with a
 * dome of glass up to `top` over the crossing and an arch on the front.
 */
export function galleria(out: Solids, { width, depth, height, street, top }: Of<'galleria'>): void {
  const front = patterned({ ...PLASTER, colour: [222, 204, 170] }, MATERIAL.facade, 3.6, height / 5);
  const glass: Surface = { ...S.glass, colour: [172, 190, 196], a: 2, b: 2 };
  const [bw, bd] = [(width - street) / 2, (depth - street) / 2];
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) ranges(out, (sx * (width - bw)) / 2, (sy * (depth - bd)) / 2, bw, bd, Math.min(15, bw * 0.36), -3, height, front);
  out.lid(rectangle(0, 0, street, depth), 0.35, { ...S.paving, colour: [206, 190, 164] }).lid(rectangle(0, 0, width, street), 0.36, { ...S.paving, colour: [206, 190, 164] });
  // Round vaults of glass over both streets.
  const [foot, rise, parts] = [height - 2, street * 0.42, 8];
  const arc = (i: number): [number, number] => [(-Math.cos((i / parts) * Math.PI) * street) / 2, foot + Math.sin((i / parts) * Math.PI) * rise];
  const across = street * 2.45;
  for (let i = 0; i < parts; i++) {
    const [[a, za], [b, zb]] = [arc(i), arc(i + 1)];
    for (const [from, to] of [[-depth / 2, -across * 0.42], [across * 0.42, depth / 2]] as const) out.quad([a, to, za], [a, from, za], [b, from, zb], [b, to, zb], glass);
    for (const [from, to] of [[-width / 2, -across * 0.42], [across * 0.42, width / 2]] as const) out.quad([from, a, za], [to, a, za], [to, b, zb], [from, b, zb], glass);
  }
  out.prism(ring(0, 0, across * 0.98), foot, foot + 3, front, null).dome(0, 0, foot + 3, across / 2, top - foot - 6, glass, { sides: 16, rings: 7 });
  out.round(0, 0, top - 3.6, top, 2.4, 0.4, S.lead, 8);
  // The arch on the square, and a smaller one at the other end.
  for (const [s, z] of [[1, height * 1.16], [-1, height * 1.02]] as const) {
    for (const side of [-1, 1]) out.box(side * street * 0.68, (s * depth) / 2 + s * 0.8, street * 0.42, 5, -3, z, patterned(PALE, MATERIAL.windows, 3, 7), PALE);
    out.box(0, (s * depth) / 2 + s * 0.8, street * 0.96, 5, height * 0.78, z, PALE);
    out.box(0, (s * depth) / 2 + s * 0.8, street * 2, 5.8, z - 1.2, z, PALE);
  }
}

/** The Torre Velasca: a shaft up to a share `neck` of its height, struts, and wider floors over it under a roof with a hipped top. */
export function velasca(out: Solids, { width, depth, height, neck = 0.66 }: Of<'velasca'>): void {
  const skin = { ...S.concrete, colour: [201, 178, 158] as const };
  const [a, b, c] = [width * 0.74, depth * 0.78, height * neck];
  const [head, eaves] = [c + height * 0.055, height * 0.93];
  out.box(0, 0, a, b, -3, c, patterned(skin, MATERIAL.flats, 3, 3.4), null);
  const [low, wide] = [rectangle(0, 0, a, b), rectangle(0, 0, width, depth)];
  low.forEach((p, i) => {
    const [q, u, v] = [low[(i + 1) % 4]!, wide[(i + 1) % 4]!, wide[i]!];
    out.quad([...p, c], [...q, c], [...u, head], [...v, head], { ...skin, colour: [150, 132, 118] });
  });
  out.box(0, 0, width, depth, head, eaves, patterned(skin, MATERIAL.flats, 3, 3.4), skin);
  // Ribs that lean out under the wider floors.
  for (const s of [-1, 1]) {
    for (let i = 0; i < 6; i++) {
      const t = (i / 5 - 0.5) * 0.96;
      out.box(t * a, s * (b / 2 + 0.4), 0.9, 0.9, -3, c, skin).box(t * width, s * (depth / 2 + 0.35), 0.8, 0.8, head, eaves, skin);
    }
    for (let i = 0; i < 4; i++) {
      const t = (i / 3 - 0.5) * 0.96;
      out.box(s * (a / 2 + 0.4), t * b, 0.9, 0.9, -3, c, skin).box(s * (width / 2 + 0.35), t * depth, 0.8, 0.8, head, eaves, skin);
    }
  }
  out.hip(0, 0, width, depth, eaves, height * 0.045, { ...S.lead, colour: [122, 134, 126] }, 0.2).box(0, 0, width * 0.3, depth * 0.3, eaves, height, skin);
}

/** San Siro: stands around a field, `rings` of them, with ramps around the outside, and from 1990 round towers that carry a roof on red girders. */
export function sansiro(out: Solids, { length, width, height, field, rings = 1, roof }: Of<'sansiro'>): void {
  const shape = (l: number, w: number, cut: number): Spot[] => {
    const [x, y] = [w / 2, l / 2];
    return [[x, -y + cut], [x, y - cut], [x - cut, y], [-x + cut, y], [-x, y - cut], [-x, -y + cut], [-x + cut, -y], [x - cut, -y]];
  };
  const [outer, inner] = [shape(length, width, width * 0.14), shape(field[0], field[1], 6)];
  out.lid(inner, 0.6, { ...S.grass, colour: [96, 134, 72] });
  const share = [1, 0.62, 0.5][rings - 1] ?? 0.5;
  const mid = (t: number) => inner.map((p, i) => [p[0] + (outer[i]![0] - p[0]) * t, p[1] + (outer[i]![1] - p[1]) * t] as const);
  const face = patterned(S.concrete, MATERIAL.balconies, 6, 3.2);
  const tiers = Array.from({ length: rings }, (_, i) => ({ from: mid(i / rings), to: mid((i + 1) / rings), low: i ? height * (share * (0.55 + 0.45 * i)) : 1.2, high: rings === 1 ? height : height * (share + ((1 - share) * i) / (rings - 1)) }));
  outer.forEach((p, i) => {
    const j = (i + 1) % outer.length;
    out.wall(p, outer[j]!, -3, height, face);
    for (const { from, to, low, high } of tiers) {
      const seats = patterned({ ...S.concrete, colour: [178, 170, 162] }, MATERIAL.seats, 1, 1);
      out.quad([...from[i]!, low], [...to[i]!, high], [...to[j]!, high], [...from[j]!, low], seats);
      if (low > 2) out.wall(from[j]!, from[i]!, low - 3, low, S.concrete);
    }
  });
  if (!roof) return;
  // Eleven round towers. The four on the corners are higher and carry the girders.
  const [x, y] = [width / 2 + 3, length / 2 - width * 0.1];
  const deck = height + 8;
  const post = (px: number, py: number, top: number, r: number) => out.round(px, py, -3, top, r, r, patterned(S.concrete, MATERIAL.bands, 40, 4), 18).disc(px, py, top, r, S.concrete);
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) post(sx * x, sy * y, roof, 6);
    for (const at of [-0.33, 0, 0.33]) if (sx > 0 || at) post(sx * x, at * length * 0.7, height + 2, 5);
    post(0, sx * (length / 2 + 2), height + 2, 5);
    // The girders along the field, and those across.
    out.box(sx * width * 0.42, 0, 5, length * 1.12, deck + 1, deck + 7, patterned(RED, MATERIAL.lattice, 5, 5));
    out.box(0, sx * length * 0.42, width * 1.1, 5, deck - 1, deck + 5, patterned(RED, MATERIAL.lattice, 5, 5));
  }
  const cover = shape(length * 1.04, width * 1.06, width * 0.14);
  const hole = shape(field[0] * 1.12, field[1] * 1.12, 6);
  const sheet: Surface = { ...S.glass, colour: [206, 210, 208], a: 5, b: 5 };
  cover.forEach((p, i) => {
    const j = (i + 1) % cover.length;
    out.quad([...p, deck], [...cover[j]!, deck], [...hole[j]!, deck], [...hole[i]!, deck], sheet);
    out.quad([...cover[j]!, deck - 0.4], [...p, deck - 0.4], [...hole[i]!, deck - 0.4], [...hole[j]!, deck - 0.4], sheet);
  });
}

/** A tower of flats with trees on its balconies. */
export function bosco(out: Solids, { width, depth, height }: Of<'bosco'>): void {
  const floors = Math.round(height / 3.7);
  const step = height / floors;
  const [w, d] = [width - 5, depth - 5];
  out.box(0, 0, w, d, -3, height, patterned({ ...S.concrete, colour: [112, 108, 104] }, MATERIAL.flats, 3, step), S.paving);
  const white: Surface = { ...S.marble, colour: [232, 230, 224] };
  for (let i = 1; i < floors; i++) {
    const z = i * step;
    // Each balcony is as long as a part of its side, and lies elsewhere on the next floor.
    for (const [side, k] of [[0, i], [1, i * 2 + 1], [2, i + 2], [3, i * 2]] as const) {
      const wide = side % 2 ? d : w;
      const from = ((k % 4) / 4 - 0.5) * wide * 0.55;
      const long = wide * 0.62;
      const [x, y] = side === 0 ? [from, d / 2 + 1.4] : side === 1 ? [w / 2 + 1.4, from] : side === 2 ? [-from, -d / 2 - 1.4] : [-w / 2 - 1.4, -from];
      out.box(x, y, side % 2 ? 2.8 : long, side % 2 ? long : 2.8, z - 0.3, z + 1, white);
      for (const at of [-0.36, 0.02, 0.38]) {
        const [tx, ty] = side % 2 ? [x + Math.sign(x) * 0.4, y + at * long] : [x + at * long, y + Math.sign(y) * 0.4];
        const r = 1.1 + ((i * 7 + side * 5 + Math.round(at * 10)) % 5) * 0.14;
        out.dome(tx, ty, z + 0.8, r, step * 0.72, LEAF, { sides: 5, rings: 2 });
      }
    }
  }
}

/**
 * San Lorenzo: a hall of four round bays `width` across, square towers on its corners, and an eight-sided dome over it: its drum from
 * the roof at `height` to `drum`, and its lantern's `top`. Chapels of eight sides stand around it, and `court` is the yard in
 * front, so deep.
 */
export function lorenzo(out: Solids, { width, depth, height, drum, top, towers, court, bare }: Of<'lorenzo'>): void {
  const wall = patterned(bare ? COTTO : { ...COTTO, colour: [186, 128, 98] }, MATERIAL.arcade, 5, height * 0.48);
  const core = width * 0.6;
  const y0 = depth / 2 - (court ?? 0) - width * 0.44;
  out.box(0, y0, core, core, -3, height, wall, TILES);
  for (const [dx, dy, from] of [[1, 0, 270], [0, 1, 0], [-1, 0, 90], [0, -1, 180]] as const) {
    const [x, y, r] = [dx * core * 0.42, y0 + dy * core * 0.42, core * 0.42];
    out.round(x, y, -3, height * 0.72, r, r, wall, 14, [from, from + 180]).round(x, y, height * 0.72, height * 0.94, r + 0.4, r * 0.3, TILES, 14, [from, from + 180]);
  }
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
    const [x, y, side] = [sx * core * 0.52, y0 + sy * core * 0.52, core * 0.24];
    out.box(x, y, side, side, -3, towers, patterned(COTTO, MATERIAL.windows, side / 2, 8), null).hip(x, y, side, side, towers, side * 0.35, TILES, 0.4);
  }
  // The dome and its drum of eight sides.
  const eight = ring(0, y0, core * 0.86);
  out.prism(eight, height * 0.8, drum, patterned(bare ? COTTO : PLASTER, MATERIAL.windows, core * 0.18, drum - height), null);
  if (bare) pyramid(out, 0, y0, ring(0, y0, core * 0.9), drum, top, TILES);
  else {
    const rise = (top - drum) * 0.62;
    let [r, z] = [1, drum];
    for (let i = 1; i <= 6; i++) {
      const angle = (i / 6) * Math.PI * 0.47;
      const [next, at] = [Math.cos(angle), drum + Math.sin(angle) * rise];
      const [foot, head] = [ring(0, y0, core * 0.88 * r), ring(0, y0, core * 0.88 * next)];
      foot.forEach((p, k) => out.quad([...p, z], [...foot[(k + 1) % 8]!, z], [...head[(k + 1) % 8]!, at], [...head[k]!, at], TILES));
      [r, z] = [next, at];
    }
    out.prism(ring(0, y0, core * 0.12), z, z + (top - z) * 0.6, patterned(PLASTER, MATERIAL.arcade, 1.6, (top - z) * 0.55));
    pyramid(out, 0, y0, ring(0, y0, core * 0.14), z + (top - z) * 0.6, top, S.lead);
  }
  // Sant'Aquilino to the right as one leaves, San Sisto to the left, Sant'Ippolito behind.
  for (const [x, y, across, tall] of [[-width * 0.4, y0, width * 0.2, height * 0.62], [width * 0.4, y0 + width * 0.05, width * 0.13, height * 0.45], [0, y0 - width * 0.42, width * 0.14, height * 0.45]] as const) {
    out.prism(ring(x, y, across), -3, tall, COTTO, null);
    pyramid(out, x, y, ring(x, y, across * 1.05), tall, tall + across * 0.24, TILES);
  }
  if (!court) return;
  for (const s of [-1, 1]) out.box(s * width * 0.3, depth / 2 - court / 2, 7, court, -3, 9, patterned(PLASTER, MATERIAL.windows, 4, 4.5), null).gable(s * width * 0.3, depth / 2 - court / 2, 7, court, 9, 2, TILES, PLASTER, 0.3);
}

/**
 * A church of Lombardy: brick under one broad gable, or with a higher `nave`, a round apse, an `atrium` so deep before it, bell `towers`
 * at metres right and ahead of its middle, an eight-sided `lantern` over the crossing, `along` the nave from its middle, and a
 * `tribune` as Bramante's: a cube with three round bays under a drum of sixteen sides.
 */
export function lombarda(out: Solids, shape: Of<'lombarda'>): void {
  const { width, depth, height, front = 'brick', nave, transept, atrium = 0, towers = [], lantern, tribune, plastered } = shape;
  const wall = patterned(plastered ? PLASTER : COTTO, MATERIAL.windows, 7, height * 0.42);
  const plain: Surface = plastered ? PLASTER : COTTO;
  const face = { brick: COTTO, plaster: PLASTER, stone: PALE, striped: STRIPES, marble: { ...S.marble } }[front];
  const [ahead, behind] = [depth / 2 - atrium, -depth / 2 + (tribune ? tribune.side * 1.12 : width * 0.2)];
  const [long, y] = [ahead - behind, (ahead + behind) / 2];
  const eaves = height * (nave ? 0.52 : 0.66);
  if (nave) {
    const inner = width * 0.42;
    out.box(0, y, width, long, -3, eaves, wall, null).box(0, y, inner, long, eaves - 1, height * 0.86, patterned(plain, MATERIAL.windows, 7, height * 0.3), null);
    out.gable(0, y, inner, long, height * 0.86, height * 0.14, TILES, plain, 0.5);
    for (const s of [-1, 1]) {
      const [edge, top] = [(s * width) / 2, (s * inner) / 2];
      const [a, b] = s > 0 ? [behind, ahead] : [ahead, behind];
      out.quad([edge, a, eaves], [edge, b, eaves], [top, b, height * 0.72], [top, a, height * 0.72], TILES);
      const [first, second] = s > 0 ? [edge, top] : [top, edge];
      out.triangle([first, ahead, eaves], [second, ahead, eaves], [top, ahead, height * 0.72], plain);
    }
  } else {
    out.box(0, y, width, long, -3, eaves, wall, null).gable(0, y, width, long, eaves, height - eaves, TILES, plain, 0.5);
  }
  if (transept) {
    const at = behind + long * 0.22;
    const [deep, high] = [width * 0.42, height * 0.9];
    out.box(0, at, transept, deep, -3, high * 0.76, wall, null).gableAcross(0, at, transept, deep, high * 0.76, high * 0.2, TILES, plain, 0.4);
  }
  // The front, a little higher than the roof, with a door and a round window.
  const deep = 1.4;
  if (nave) {
    const inner = width * 0.46;
    out.box(0, ahead + deep / 2, width * 1.02, deep, -3, height * 0.62, face).box(0, ahead + deep / 2, inner, deep, height * 0.62, height * 0.9, face);
    out.gable(0, ahead + deep / 2, inner, deep, height * 0.9, height * 0.15, face, face, 0.1);
  } else {
    const [half, low, high] = [width * 0.51, eaves + 1, height + 1.4];
    out.box(0, ahead + deep / 2, half * 2, deep, -3, low, face);
    out.gable(0, ahead + deep / 2, half * 2, deep, low, high - low, face, face, 0);
  }
  const door = Math.min(4.4, width * 0.16);
  out.box(0, ahead + deep, door, 0.5, 0, door * 1.7, DARK);
  if (width > 18) for (const s of [-1, 1]) out.box(s * width * 0.33, ahead + deep, door * 0.62, 0.5, 0, door * 1.1, DARK);
  const eye = circle(0, 0, Math.min(2.6, width * 0.08), 12).map(([u, v]) => [-u, ahead + deep + 0.3, height * (nave ? 0.74 : 0.6) + v] as const);
  for (let k = 1; k + 1 < eye.length; k++) out.triangle(eye[0]!, eye[k]!, eye[k + 1]!, DARK);

  if (atrium) {
    // The yard before the church, between halls of arches.
    const [hall, tall] = [Math.min(7, width * 0.18), height * 0.4];
    const arches = patterned(COTTO, MATERIAL.arcade, 5, tall * 0.92);
    const middle = depth / 2 - atrium / 2;
    for (const s of [-1, 1]) out.box(s * (width / 2 - hall / 2), middle, hall, atrium, -3, tall, arches, null).gable(s * (width / 2 - hall / 2), middle, hall, atrium, tall, hall * 0.28, TILES, COTTO, 0.3);
    out.box(0, depth / 2 - hall / 2, width - 2 * hall, hall, -3, tall, arches, null).gableAcross(0, depth / 2 - hall / 2, width - 2 * hall, hall, tall, hall * 0.28, TILES, COTTO, 0.3);
    out.lid(rectangle(0, middle - hall / 2, width - 2 * hall, atrium - hall), 0.3, S.paving);
  }
  if (tribune) {
    // Bramante's cube with its three bays, the drum with its gallery, and the lantern.
    const { side, height: cube, top } = tribune;
    const cy = -depth / 2 + side * 0.68;
    const trim = patterned(COTTO, MATERIAL.recessed, 3, cube * 0.48);
    out.box(0, cy, side, side, -3, cube, trim, TILES).box(0, cy, side * 1.03, side * 1.03, cube * 0.55, cube * 0.58, PALE).box(0, cy, side * 1.03, side * 1.03, cube - 1, cube, PALE);
    for (const [dx, dy, from] of [[1, 0, 270], [-1, 0, 90], [0, -1, 180]] as const) {
      const [x, z, r] = [(dx * side) / 2, cy + (dy * side) / 2, side * 0.27];
      out.round(x, z, -3, cube * 0.72, r, r, trim, 14, [from, from + 180]).round(x, z, cube * 0.72, cube * 0.84, r + 0.4, r * 0.4, TILES, 14, [from, from + 180]);
    }
    const drum = cube + (top - cube) * 0.52;
    out.round(0, cy, cube, drum, side * 0.45, side * 0.45, patterned(PALE, MATERIAL.colonnade, 2.4, (drum - cube) * 0.5), 16);
    pyramid(out, 0, cy, ring(0, cy, side * 0.96, 16), drum, top - (top - drum) * 0.35, TILES, 0.12);
    out.prism(ring(0, cy, side * 0.1), top - (top - drum) * 0.36, top - 1, patterned(PALE, MATERIAL.arcade, 1.4, 3));
    pyramid(out, 0, cy, ring(0, cy, side * 0.12), top - 1, top + 1, TILES);
  } else {
    const r = width * (nave ? 0.2 : 0.18);
    out.round(0, behind, -3, height * 0.62, r, r, patterned(plain, MATERIAL.arcade, 3, height * 0.6), 14, [180, 360]).round(0, behind, height * 0.62, height * 0.76, r + 0.4, 0.2, TILES, 14, [180, 360]);
  }
  if (lantern) {
    // Eight sides with a gallery of small arches under a low roof, in rings where it is a tall tower as Chiaravalle's.
    const { along, across, top, spire } = lantern;
    const drum = height * 0.8 + (top - height * 0.8) * (spire ? 0.34 : 0.76);
    out.prism(ring(0, along, across), height * 0.6, drum, patterned(COTTO, MATERIAL.arcade, across * 0.13, (drum - height * 0.6) * 0.32), null);
    if (!spire) pyramid(out, 0, along, ring(0, along, across * 1.05), drum, top, TILES);
    else {
      let [z, w] = [drum, across];
      for (const [share, to] of [[0.62, 0.62], [0.36, 0.84]] as const) {
        const next = height * 0.8 + (top - height * 0.8) * to;
        pyramid(out, 0, along, ring(0, along, w * 1.04), z, z + 1.4, TILES, share * 0.96);
        w = across * share;
        out.prism(ring(0, along, w), z, next, patterned(COTTO, MATERIAL.arcade, w * 0.2, (next - z) / 2), null);
        z = next;
      }
      pyramid(out, 0, along, ring(0, along, w * 1.06), z, top, TILES);
    }
  }
  for (const { x, y: ty, side, height: tall, tip = 'flat', stone } of towers) {
    const skin = stone ? { ...PALE, colour: [178, 158, 130] as const } : COTTO;
    out.box(x, ty, side, side, -3, tall * 0.84, patterned(skin, MATERIAL.windows, side, tall * 0.16), null);
    out.box(x, ty, side * 1.04, side * 1.04, tall * 0.84, tall, patterned(skin, MATERIAL.arcade, side * 0.34, tall * 0.13), skin);
    if (tip === 'cone') out.round(x, ty, tall, tall + side * 1.5, side * 0.46, 0.1, TILES, 10);
    else out.hip(x, ty, side * 1.04, side * 1.04, tall, side * 0.28, TILES, 0.3);
  }
}

/** A hall of the commune on two rows of open arches, so one can walk under it, `attic` adding a storey over it. */
export function broletto(out: Solids, { width, depth, height, arches, attic }: Of<'broletto'>): void {
  const foot = height * (attic ? 0.32 : 0.42);
  const eaves = height * 0.86;
  const bay = depth / arches;
  for (const x of [-1, 0, 1]) for (let i = 0; i <= arches; i++) out.box((x * (width - 1.6)) / 2, -depth / 2 + 0.8 + (i * (depth - 1.6)) / arches, 1.5, 1.5, -3, foot * 0.62, PALE);
  // Round arches of brick between the pillars.
  for (const x of [-1, 0, 1]) for (let i = 0; i < arches; i++) {
    const [at, y0] = [(x * (width - 1.6)) / 2, -depth / 2 + 0.8 + (i * (depth - 1.6)) / arches];
    for (let k = 0; k < 6; k++) {
      const [a, b] = [k / 6, (k + 1) / 6];
      const rise = Math.sqrt(1 - Math.max(Math.abs(a * 2 - 1), Math.abs(b * 2 - 1)) ** 2) * foot * 0.34;
      out.box(at, y0 + ((a + b) / 2) * bay * 0.97, 1.3, bay / 6, foot * 0.62 + rise, foot, COTTO);
    }
  }
  out.box(0, 0, width, depth, foot, attic ? height * 0.62 : eaves, patterned(COTTO, MATERIAL.windows, bay, height * 0.4), null);
  if (attic) out.box(0, 0, width, depth, height * 0.62, eaves, patterned(PLASTER, MATERIAL.windows, bay, height * 0.24), null);
  out.box(0, 0, width + 0.5, depth + 0.5, foot - 0.2, foot + 0.3, PALE).hip(0, 0, width, depth, eaves, height - eaves, TILES, 0.6);
}

/** The Pirelli Tower: a slim slab whose ends narrow to an edge, under a roof that floats on it. */
export function pirellone(out: Solids, { width, depth, height, spire }: Of<'pirellone'>): void {
  const plan = (grow: number): Spot[] => {
    const [x, m, y, e] = [width / 2 + grow, width * 0.2, depth / 2 + grow, depth * 0.1 + grow];
    return [[x, -e], [x, e], [m, y], [-m, y], [-x, e], [-x, -e], [-m, -y], [m, -y]];
  };
  const [skin, solid]: [Surface, Surface] = [{ ...S.glass, colour: [150, 164, 168], a: 2.6, b: 3.9 }, { ...S.concrete, colour: [172, 172, 168] }];
  const corners = plan(0);
  corners.forEach((p, i) => out.wall(p, corners[(i + 1) % 8]!, -3, height - 4, i % 4 === 0 ? { ...DARK, colour: [70, 72, 74] } : skin));
  for (const s of [-1, 1]) for (const at of [-0.33, -0.11, 0.11, 0.33]) {
    const x = at * width;
    const y = Math.abs(at) < 0.2 ? depth / 2 : depth / 2 - ((Math.abs(at) - 0.2) / 0.3) * depth * 0.4;
    out.box(x, s * y, 2, 0.9, -3, height - 4, solid);
  }
  out.lid(corners, height - 4, solid).prism(plan(0.7), height - 1.2, height, { ...S.marble }).box(0, 0, width * 0.3, depth * 0.5, height - 4, height - 1.2, solid);
  if (spire) out.box(0, 0, 5, 5, height, height + (spire - height) * 0.4, solid).box(0, 0, 2.4, 2.4, height, spire, solid);
}

/** Two houses of the customs beside the road through a gate of the town, `gap` apart, with porches of columns to the road out. */
export function caselli(out: Solids, { width, depth, height, gap }: Of<'caselli'>): void {
  const wide = (width - gap) / 2;
  const stone: Surface = { ...PALE };
  for (const s of [-1, 1]) {
    const x = (s * (gap + wide)) / 2;
    out.box(x, -depth * 0.08, wide, depth * 0.84, -3, height * 0.82, patterned(stone, MATERIAL.windows, wide / 3, height * 0.4), null);
    out.box(x, 0, wide, depth, height * 0.72, height * 0.82, stone).hip(x, 0, wide, depth, height * 0.82, height * 0.18, TILES, 0.3);
    for (const at of [-0.4, -0.14, 0.14, 0.4]) out.column(x + at * wide, depth * 0.44, 0, height * 0.72, stone, height / 18);
    out.box(x, depth * 0.4, wide, depth * 0.2, -3, 0.5, stone);
  }
}

/** A row of columns taken from an older building, with a wall of brick on them and an arch over the middle. */
export function colonne(out: Solids, { width, height, count }: Of<'colonne'>): void {
  const step = width / count;
  const old: Surface = { ...S.travertine, colour: [206, 196, 178] };
  const top = height * 0.86;
  for (let i = 0; i < count; i++) {
    // The gap in the middle is wider, for the arch.
    const x = (i - (count - 1) / 2) * step * 0.97 + (i < count / 2 ? -0.02 : 0.02) * width;
    out.box(x, 0, 1.7, 1.7, -2, height * 0.1, old).column(x, 0, height * 0.1, top - height * 0.1, old, height / 21);
  }
  for (const s of [-1, 1]) out.box(s * (width / 4 + 1), 0, width / 2 - 2, 1.4, top, height * 0.97, COTTO);
  for (let k = 0; k < 6; k++) {
    const [a, b] = [(k / 6) * 5 - 2.5, ((k + 1) / 6) * 5 - 2.5];
    const rise = Math.sqrt(Math.max(0, 6.25 - Math.min(Math.abs(a), Math.abs(b)) ** 2));
    out.box((a + b) / 2, 0, b - a, 1.4, top + rise, top + 3.4, COTTO);
  }
}
