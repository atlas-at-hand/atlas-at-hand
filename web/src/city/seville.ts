// Solids for Seville: the Giralda as a minaret and as a bell tower, the Golden Tower, the cathedral, the Plaza de España of
// 1929 and the timber parasols of 2011. landmarks.ts calls them. Sizes are those of the recipes in content/seville/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, type Point, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [x: number, y: number];

/** The Giralda's brick, the paler brick of its lattice panels, the limestone of its foot and of the cathedral, and white marble. */
const BRICK: Surface = { ...S.brick, colour: [206, 164, 126] };
const PANEL: Surface = { material: MATERIAL.carved, colour: [214, 178, 140], a: 1.4 };
const STONE: Surface = { material: MATERIAL.blocks, colour: [208, 188, 150] };
const PALE: Surface = { ...S.travertine, colour: [222, 206, 172] };
const TERRACE: Surface = { ...S.paving, colour: [198, 184, 156] };
/** The straw-coloured plaster of the Golden Tower. */
const STRAW: Surface = { material: MATERIAL.blocks, colour: [216, 194, 148] };
/** The brick of 1929 and the blue and white tiles on its domes. */
const RED: Surface = { ...S.brick, colour: [190, 122, 84] };
const AZULEJO: Surface = { ...S.lead, colour: [94, 124, 156] };
/** Laminated timber under its coat. */
const TIMBER: Surface = { material: MATERIAL.lattice, colour: [226, 210, 172], a: 3, b: 3 };

/** Merlons with pointed caps around a ring, `apart` metres from one to the next. */
function merlons(out: Solids, ring: readonly Flat[], z: number, size: number, apart: number, surface: Surface): void {
  ring.forEach(([ax, ay], i) => {
    const [bx, by] = ring[(i + 1) % ring.length]!;
    const count = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / apart));
    for (let k = 0; k < count; k++) {
      const t = (k + 0.5) / count;
      const [x, y] = [ax + (bx - ax) * t, ay + (by - ay) * t];
      out.round(x, y, z, z + size * 1.2, size * 0.7, size * 0.7, surface, 4);
      out.round(x, y, z + size * 1.2, z + size * 1.9, size * 0.7, 0.02, surface, 4);
    }
  });
}

/**
 * The minaret of 1198 and what became of it. A square shaft of brick with a panel of lattice on either side of its windows and a
 * band of arches under the top. With `orbs`, a smaller tower above it under four gilded balls. With `cross`, a plain bell frame and
 * a cross instead of the balls. With `belfry`, the bell stage of 1568, three stages above it and a turning bronze figure.
 */
export function giralda(out: Solids, { side: s, height, crown }: Of<'giralda'>): void {
  const top = 50.5;
  out.box(0, 0, s + 0.3, s + 0.3, -3, 3, STONE);
  out.box(0, 0, s, s, 3, top, BRICK, TERRACE);
  const arches = patterned(BRICK, MATERIAL.arcade, s * 0.075, 3.6);
  for (const [dx, dy] of [[0, 1], [0, -1], [1, 0], [-1, 0]] as const) {
    // Everything on a side stands out a little from the wall.
    const plate = (along: number, wide: number, low: number, high: number, surface: Surface, out_ = 0.14) =>
      out.box(dx * (s / 2) + dy * along, dy * (s / 2) + dx * along, dx ? out_ * 2 : wide, dy ? out_ * 2 : wide, low, high, surface, BRICK);
    for (const along of [-s * 0.31, s * 0.31]) plate(along, s * 0.27, 20, 42, PANEL);
    for (const low of [8, 15, 22.5, 30, 37.5]) plate(0, s * 0.2, low, low + 4.4, patterned(PALE, MATERIAL.arcade, s * 0.1, 3.8), 0.2);
    plate(0, s * 0.9, 44, 48.4, arches, 0.16);
  }
  out.box(0, 0, s + 0.7, s + 0.7, 49.6, top, PALE);
  if (crown === 'belfry') {
    const [bells, clock, stars, round] = [62.5, 71.5, 78.5, 84.5];
    out.box(0, 0, s * 0.96, s * 0.96, top, bells, patterned(PALE, MATERIAL.arcade, s * 0.19, 9.6), null);
    out.box(0, 0, s + 0.5, s + 0.5, bells, bells + 1.3, PALE);
    // The bronze lilies in their urns at the corners.
    for (const [x, y] of rectangle(0, 0, s * 0.92, s * 0.92)) out.round(x, y, bells + 1.3, bells + 3.2, 0.55, 0.4, PALE, 6).round(x, y, bells + 3.2, bells + 5.4, 0.3, 0.05, S.bronze, 5);
    out.box(0, 0, s * 0.6, s * 0.6, bells + 1.3, clock, patterned(PALE, MATERIAL.arcade, s * 0.2, 7), null);
    out.box(0, 0, s * 0.64, s * 0.64, clock - 0.6, clock + 0.6, PALE);
    out.box(0, 0, s * 0.46, s * 0.46, clock + 0.6, stars, patterned(PALE, MATERIAL.arcade, s * 0.15, 5.4), null);
    out.box(0, 0, s * 0.5, s * 0.5, stars - 0.4, stars + 0.4, PALE);
    out.round(0, 0, stars + 0.4, round, s * 0.18, s * 0.17, patterned(PALE, MATERIAL.arcade, 1.6, 5), 12);
    out.dome(0, 0, round, s * 0.18, 3.4, STONE, { sides: 12, rings: 3 });
    out.round(0, 0, round + 3.2, height - 6.4, 0.7, 0.5, STONE, 8);
    // The Giraldillo: a globe, and a woman with a shield and a palm branch.
    out.dome(0, 0, height - 6.2, 0.9, 0.9, S.bronze, { sides: 8, rings: 2 });
    out.round(0, 0, height - 5.4, height - 1.6, 0.75, 0.5, S.bronze, 8).round(0, 0, height - 1.6, height - 0.6, 0.35, 0.3, S.bronze, 6);
    out.box(0.95, 0, 0.9, 0.12, height - 4.4, height - 1.8, S.bronze).box(-0.8, 0, 0.16, 0.16, height - 4, height, S.bronze);
    return;
  }
  merlons(out, rectangle(0, 0, s * 0.94, s * 0.94), top, 0.8, 2.2, BRICK);
  const body = 65.5;
  out.box(0, 0, s * 0.5, s * 0.5, top, body - 3, patterned(BRICK, MATERIAL.arcade, s * 0.25, 9), null);
  out.box(0, 0, s * 0.51, s * 0.51, body - 3, body, PANEL, TERRACE);
  merlons(out, rectangle(0, 0, s * 0.46, s * 0.46), body, 0.55, 1.6, BRICK);
  if (crown === 'cross') {
    out.dome(0, 0, body, s * 0.18, 1.4, S.tiles, { sides: 8, rings: 2 });
    out.box(0, 0, 0.12, 0.12, body + 1, height, S.dark).box(0, 0, 1.3, 0.12, height - 1.3, height - 1.15, S.dark);
    return;
  }
  out.dome(0, 0, body, s * 0.2, 2.6, S.tiles, { sides: 12, rings: 3 });
  const mast = body + 2.4;
  out.round(0, 0, mast, height, 0.16, 0.08, S.gold, 5);
  let z = mast + 0.6;
  for (const share of [0.42, 0.28, 0.18, 0.12]) {
    const r = ((height - mast - 1.2) * share) / 2;
    out.dome(0, 0, z + r, r, r, S.gold, { sides: 12, rings: 4 }).round(0, 0, z, z + r, r * 0.25, r, S.gold, 12);
    z += 2 * r;
  }
}

/** The Golden Tower: twelve sides and merlons, a slim second tower above, and with `lantern` the round top of 1760 under a gilded dome. */
export function torreoro(out: Solids, { diameter, height, lantern }: Of<'torreoro'>): void {
  const r = diameter / 2;
  const first = height * (lantern ? 0.55 : 0.67);
  const second = height * (lantern ? 0.79 : 0.96);
  out.prism(circle(0, 0, r * 1.02, 12), -3, 2, STONE);
  out.prism(circle(0, 0, r, 12), 2, first, STRAW, TERRACE);
  out.round(0, 0, first * 0.72, first * 0.84, r * 1.01, r * 1.01, patterned(STRAW, MATERIAL.arcade, r * 0.26, first * 0.1), 12);
  out.round(0, 0, first - 1, first, r * 1.03, r * 1.03, PALE, 12);
  merlons(out, circle(0, 0, r * 0.94, 12), first, 0.85, 2.0, STRAW);
  const slim = r * 0.52;
  out.prism(circle(0, 0, slim, 12), first, second, STRAW, TERRACE);
  out.round(0, 0, first + (second - first) * 0.35, second - 0.8, slim * 1.02, slim * 1.02, patterned(STRAW, MATERIAL.arcade, slim * 0.52, (second - first) * 0.5), 12);
  merlons(out, circle(0, 0, slim * 0.9, 12), second, 0.6, 1.9, STRAW);
  if (!lantern) return;
  const drum = height * 0.92;
  out.round(0, 0, second, drum, slim * 0.55, slim * 0.55, patterned(PALE, MATERIAL.arcade, slim * 0.43, (drum - second) * 0.8), 10);
  out.dome(0, 0, drum, slim * 0.62, (height - drum) * 0.7, S.gold, { sides: 10, rings: 3 });
  out.round(0, 0, drum + (height - drum) * 0.65, height, 0.12, 0.05, S.gold, 4);
}

/**
 * The cathedral: a broad rectangle of chapels and aisles under flat roofs, with a higher nave and transept, a crossing higher
 * still, flying buttresses with pinnacles, and a round chapel behind. The front, with its three doors, is +y. With `works`, as it stood half
 * built: the walls around, the aisles over the front half, and pillars behind.
 */
export function hispalense(out: Solids, { width: w, depth: d, height: h, works }: Of<'hispalense'>): void {
  const [low, mid] = [h * 0.42, h * 0.72];
  const [aisles, nave, bays] = [w * 0.7, w * 0.215, 9];
  const lancets = patterned(STONE, MATERIAL.arcade, d / bays / 2, low * 0.5);
  const bay = d / bays;
  if (works) {
    rectangle(0, 0, w, d).forEach((from, i, ring) => {
      const to = ring[(i + 1) % 4]!;
      out.wall(from, to, -3, low * 0.8, lancets).wall(to, from, 0.2, low * 0.8, STONE);
    });
    out.lid(rectangle(0, 0, w, d), 0.2, TERRACE);
    out.box(0, d * 0.27, aisles, d * 0.42, 0, mid * 0.9, STONE, TERRACE);
    for (let i = 1; i < 5; i++) {
      for (const x of [-aisles / 2, -nave / 2, nave / 2, aisles / 2]) out.round(x, d * 0.06 - i * bay, 0, mid * (0.75 - i * 0.12), 1.5, 1.5, STONE, 8);
    }
    return;
  }
  out.box(0, 0, w, d, -3, low, lancets, TERRACE);
  const crossing = -d * 0.12;
  const upper = patterned(STONE, MATERIAL.arcade, bay / 2, (mid - low) * 0.8);
  out.box(0, 0, aisles, d * 0.94, low, mid, upper, TERRACE);
  const clerestory = patterned(STONE, MATERIAL.arcade, bay / 2, (h - mid) * 0.8);
  out.box(0, 0, nave, d * 0.95, mid, h, clerestory, TERRACE);
  out.box(0, crossing, w * 0.99, nave, low, h * 0.98, clerestory, TERRACE);
  out.box(0, crossing, nave * 1.02, nave * 1.02, h * 0.98, h * 1.1, upper, TERRACE);
  const pinnacle = (x: number, y: number, z: number, tall: number) =>
    out.box(x, y, 1.3, 1.3, z, z + tall * 0.5, STONE, null).round(x, y, z + tall * 0.5, z + tall, 0.8, 0.05, STONE, 4);
  for (let i = 0; i <= bays; i++) {
    const y = -d * 0.47 + (d * 0.94 * i) / bays;
    if (Math.abs(y - crossing) < nave / 2 + 1) continue;
    for (const side of [-1, 1]) {
      pinnacle((side * w) / 2 - side * 0.8, y, low, 6.5);
      pinnacle((side * aisles) / 2 - side * 0.7, y, mid, 6);
      // Two flights of flying buttresses, each a slim beam that rises to the wall it props.
      beam(out, [(side * w) / 2 - side, y, low + 3], [(side * aisles) / 2, y, mid - 1.5]);
      beam(out, [(side * aisles) / 2 - side, y, mid + 2.6], [(side * nave) / 2, y, h - 1.5]);
    }
  }
  for (const [x, y] of rectangle(0, crossing, nave, nave)) pinnacle(x, y, h * 1.1, 6);
  // The Royal Chapel of the 16th century, half round, behind.
  out.round(0, -d / 2 + 1, -3, h * 0.6, nave * 0.62, nave * 0.62, STONE, 20).dome(0, -d / 2 + 1, h * 0.6, nave * 0.6, h * 0.2, TERRACE, { sides: 20, rings: 4 });
  // The three doors of the front, each in a gabled frame, and its round windows.
  for (const [x, wide, tall] of [[0, nave * 0.8, h * 0.62], [-aisles * 0.36, nave * 0.55, low * 0.95], [aisles * 0.36, nave * 0.55, low * 0.95]] as const) {
    out.box(x, d / 2 + 0.6, wide, 1.6, -2, tall * 0.8, patterned(PALE, MATERIAL.arcade, wide, tall * 0.72), null);
    out.gable(x, d / 2 + 0.6, wide, 1.6, tall * 0.8, tall * 0.2, PALE, PALE, 0.1);
  }
  rose(out, 0, d * 0.475 + 0.1, h * 0.86, nave * 0.24);
}

/** A slim beam of stone between two points that share their y. */
function beam(out: Solids, [ax, y, az]: Point, [bx, , bz]: Point, thick = 0.9): void {
  const half = 0.45;
  const [l, r] = ax < bx ? [[ax, az], [bx, bz]] as const : [[bx, bz], [ax, az]] as const;
  for (const side of [-1, 1]) {
    const [p, q] = side < 0 ? [l, r] : [r, l];
    out.quad([p[0], y + side * half, p[1] - thick], [q[0], y + side * half, q[1] - thick], [q[0], y + side * half, q[1]], [p[0], y + side * half, p[1]], STONE);
  }
  out.quad([l[0], y - half, l[1]], [r[0], y - half, r[1]], [r[0], y + half, r[1]], [l[0], y + half, l[1]], STONE);
  out.quad([l[0], y + half, l[1] - thick], [r[0], y + half, r[1] - thick], [r[0], y - half, r[1] - thick], [l[0], y - half, l[1] - thick], STONE);
}

/** A round window in a wall that faces the front. */
function rose(out: Solids, x: number, y: number, z: number, r: number): void {
  const ring = circle(0, 0, r, 14);
  ring.forEach(([ax, az], i) => {
    const [bx, bz] = ring[(i + 1) % ring.length]!;
    out.triangle([x, y, z], [x + bx, y, z + bz], [x + ax, y, z + az], S.dark);
  });
}

/**
 * The Plaza de España: a building bent along half an oval, open to the front, `width` from tower to tower and `reach` deep, with a
 * gallery of arches along the square, a higher block in the middle and two on the way to it, and a tower at each end. A canal
 * follows it under four bridges, and a fountain stands in the middle. Its place is the middle of the open side.
 */
export function hemiciclo(out: Solids, { width, reach, depth, height: h, towers }: Of<'hemiciclo'>): void {
  const [a, b] = [width / 2, reach - depth / 2];
  /** A point of the half oval, `inward` metres towards the square. */
  const spot = (t: number, inward = 0): Flat => {
    const [nx, ny] = [b * Math.cos(t), -a * Math.sin(t)];
    const norm = Math.hypot(nx, ny);
    return [a * Math.cos(t) - (nx / norm) * inward, -b * Math.sin(t) - (ny / norm) * inward];
  };
  const steps = 44;
  const [gallery, floor] = [depth / 2 + 4, h * 0.46];
  const arches = patterned(PALE, MATERIAL.arcade, 4.2, floor * 0.9);
  const windows = patterned(RED, MATERIAL.windows, 4.2, h * 0.5);
  let along = 0;
  for (let i = 0; i < steps; i++) {
    const [t, u] = [(Math.PI * i) / steps, (Math.PI * (i + 1)) / steps];
    const ring = (inward: number) => [spot(t, inward), spot(u, inward)] as const;
    const [g0, g1] = ring(gallery);
    const [i0, i1] = ring(depth / 2);
    const [r0, r1] = ring(0);
    const [o0, o1] = ring(-depth / 2);
    const length = Math.hypot(g1[0] - g0[0], g1[1] - g0[1]);
    // The gallery and its roof walk, the storey above, and the plain brick of the back.
    out.wall(g0, g1, -1, floor, arches, along).wall(i0, i1, floor, h, windows, along).wall(o1, o0, -2, h, windows, along);
    out.quad([...g0, floor], [...g1, floor], [...i1, floor], [...i0, floor], TERRACE);
    out.quad([...i0, h], [...i1, h], [...r1, h + 3.4], [...r0, h + 3.4], S.tiles, [[0, 0], [length, 0], [length, 9], [0, 9]]);
    out.quad([...o1, h], [...o0, h], [...r0, h + 3.4], [...r1, h + 3.4], S.tiles, [[0, 0], [length, 0], [length, 9], [0, 9]]);
    along += length;
  }
  // The floor of the square, and the canal between the square and the building.
  const oval = (share: number, z: number, surface: Surface) => {
    for (let i = 0; i < steps; i++) {
      const [t, u] = [(Math.PI * i) / steps, (Math.PI * (i + 1)) / steps];
      out.triangle([0, 0, z], [a * share * Math.cos(u), -b * share * Math.sin(u), z], [a * share * Math.cos(t), -b * share * Math.sin(t), z], surface);
    }
  };
  oval(0.9, 0.15, { ...TERRACE, colour: [206, 178, 144] });
  oval(0.79, 0.3, S.water);
  oval(0.69, 0.45, { ...TERRACE, colour: [214, 190, 156] });
  /** A block across the building at an angle of the oval, `out_` metres nearer to the square than its middle line. */
  const block = (t: number, wide: number, deep: number, low: number, high: number, sides: Surface, top: Surface | null, inward = 0): readonly Flat[] => {
    const [x, y] = spot(t, inward);
    const [fx, fy] = [spot(t, inward + 1)[0] - x, spot(t, inward + 1)[1] - y];
    const ring = ([[-1, -1], [1, -1], [1, 1], [-1, 1]] as const).map(([p, q]): Flat => [x + fy * p * (wide / 2) + fx * q * (deep / 2), y - fx * p * (wide / 2) + fy * q * (deep / 2)]);
    out.prism(ring, low, high, sides, top);
    return ring;
  };
  const front = patterned(RED, MATERIAL.arcade, 5, h * 0.55);
  block(Math.PI / 2, 46, depth + 12, -2, h + 6, front, S.tiles);
  block(Math.PI / 2, 30, 5, -1, h + 9, patterned(PALE, MATERIAL.arcade, 6, h * 0.7), TERRACE, depth / 2 + 5);
  for (const t of [Math.PI * 0.27, Math.PI * 0.73]) block(t, 24, depth + 9, -2, h + 4, front, S.tiles);
  for (const t of [0.14, 0.38, 0.62, 0.86]) {
    // The four bridges for the old kingdoms of Spain.
    const at = (share: number, side: number): Flat => {
      const angle = Math.PI * t;
      const [x, y] = [a * share * Math.cos(angle), -b * share * Math.sin(angle)];
      const norm = Math.hypot(x, y);
      return [x - (y / norm) * side, y + (x / norm) * side];
    };
    const ends = [0.67, 0.71, 0.77, 0.81] as const;
    const rise = [0.5, 2.6, 2.6, 0.3] as const;
    for (let i = 0; i < 3; i++) {
      const [p, q, r, s] = [at(ends[i]!, -3), at(ends[i + 1]!, -3), at(ends[i + 1]!, 3), at(ends[i]!, 3)];
      const [z0, z1] = [rise[i]!, rise[i + 1]!];
      out.quad([...p, z0], [...q, z1], [...r, z1], [...s, z0], PALE);
      out.quad([...q, z1 - 0.6], [...p, z0 - 0.6], [...p, z0 + 1], [...q, z1 + 1], AZULEJO).quad([...s, z0 - 0.6], [...r, z1 - 0.6], [...r, z1 + 1], [...s, z0 + 1], AZULEJO);
      out.quad([...p, z0 - 0.6], [...q, z1 - 0.6], [...q, z1 + 1], [...p, z0 + 1], AZULEJO).quad([...r, z1 - 0.6], [...s, z0 - 0.6], [...s, z0 + 1], [...r, z1 + 1], AZULEJO);
    }
  }
  const pool = -b * 0.4;
  out.round(0, pool, 0.4, 1.1, 13, 13, PALE, 24).disc(0, pool, 1.05, 12.4, S.water, 24).round(0, pool, 1, 3.4, 1.2, 0.5, PALE, 10).disc(0, pool, 3.4, 3, PALE, 12);
  for (const side of [-1, 1]) {
    const x = side * a;
    const wide = 12;
    out.box(x, 0, wide + 8, wide + 8, -2, h * 1.05, front, TERRACE);
    out.box(x, 0, wide, wide, h * 1.05, towers * 0.6, patterned(RED, MATERIAL.windows, 5, 8), null);
    out.box(x, 0, wide + 1.2, wide + 1.2, towers * 0.6, towers * 0.62, PALE);
    out.box(x, 0, wide * 0.9, wide * 0.9, towers * 0.62, towers * 0.76, patterned(PALE, MATERIAL.arcade, wide * 0.3, towers * 0.11), TERRACE);
    for (const [cx, cy] of rectangle(x, 0, wide * 0.85, wide * 0.85)) out.round(cx, cy, towers * 0.76, towers * 0.8, 0.8, 0.1, AZULEJO, 6);
    out.round(x, 0, towers * 0.76, towers * 0.86, wide * 0.32, wide * 0.32, patterned(PALE, MATERIAL.arcade, 2.4, towers * 0.08), 8);
    out.dome(x, 0, towers * 0.86, wide * 0.34, towers * 0.07, AZULEJO, { sides: 8, rings: 3 });
    out.round(x, 0, towers * 0.92, towers, 0.7, 0.06, AZULEJO, 6);
  }
}

/** Where the six parasols stand, as shares of the width and the depth, and how wide each is as a share of the width. */
const PARASOLS = [[-0.16, -0.36, 0.33], [0.19, -0.24, 0.31], [-0.14, -0.07, 0.36], [0.17, 0.09, 0.34], [-0.13, 0.23, 0.34], [0.12, 0.38, 0.32]] as const;

/** Six parasols of a timber grid that run into each other over the square, on trunks that widen upwards. */
export function setas(out: Solids, { width, depth, height }: Of<'setas'>): void {
  const [sides, rings] = [36, 5];
  out.box(0, 0, width * 0.62, depth * 0.52, -2, 4.6, S.concrete, TERRACE);
  for (const [i, step] of [1, 2, 3].entries()) out.box(0, depth * 0.26 + 1.5 + i * 3, width * 0.4, 3, -2, 4.6 - step * 1.2, S.concrete, TERRACE);
  for (const [i, [px, py, share]] of PARASOLS.entries()) {
    const [x, y, r] = [px * width, py * depth, share * width];
    const crest = height * (0.92 + 0.08 * Math.cos(i * 2.1));
    const edge = (k: number) => r * (1 + 0.1 * Math.sin((k / sides) * 6 * Math.PI + i * 1.7) + 0.06 * Math.sin((k / sides) * 4 * Math.PI + i));
    /** The upper face rises from the middle and falls again at the edge, and the lower one runs down into the trunk. */
    const point = (k: number, ring: number, under: boolean): Point => {
      const t = ring / rings;
      const angle = (k / sides) * 2 * Math.PI;
      const far = edge(k) * t;
      const above = crest - 2.6 * (1 - Math.sin(Math.PI * Math.min(1, t * 1.15) * 0.8 + 0.2)) - 1.4 * t * t;
      const z = under ? Math.min(above - 0.6, crest - 3.4 - 9 * (1 - t) ** 2.2) : above;
      return [x + far * Math.cos(angle), y + far * Math.sin(angle), under && ring === rings ? above - 2.2 : z];
    };
    for (let k = 0; k < sides; k++) {
      for (let ring = 0; ring < rings; ring++) {
        out.quad(point(k, ring, false), point(k, ring + 1, false), point(k + 1, ring + 1, false), point(k + 1, ring, false), TIMBER);
        out.quad(point(k + 1, ring, true), point(k + 1, ring + 1, true), point(k, ring + 1, true), point(k, ring, true), TIMBER);
      }
      const [p, q, s, t] = [point(k, rings, true), point(k + 1, rings, true), point(k + 1, rings, false), point(k, rings, false)];
      out.quad(p, q, s, t, { ...TIMBER, material: MATERIAL.plain });
    }
    out.round(x, y, -1, crest - 12, 2.6, 3.4, S.concrete, 14).round(x, y, crest - 12, crest - 4, 3.4, r * 0.42, { ...TIMBER, material: MATERIAL.plain }, 14);
  }
}
