// Solids for Florence: its cathedral, its baptistery, the palaces of the commune and the Ponte Vecchio. landmarks.ts
// calls them. Sizes are those of the recipes in content/florence/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The brown sandstone of the city's towers and palaces. */
export const PIETRAFORTE: Surface = { ...S.travertine, colour: [178, 148, 106] };
/** White marble of Carrara, and the panels of green serpentine between it, seen from some way off. */
const WHITE: Surface = { ...S.marble, colour: [232, 226, 212] };
const PANELS: Surface = { ...S.marble, colour: [206, 206, 190] };
const GREEN: Surface = { ...S.marble, colour: [116, 134, 114] };
/** Bare brick and stone, where the marble never came. */
const ROUGH: Surface = { ...S.brick, colour: [168, 136, 100] };
/** The red-brown brick of Siena, for the churches and palaces there (siena.ts). */
export const MATTONE: Surface = { ...S.brick, colour: [172, 112, 82] };
const RED: Surface = { ...S.tiles, colour: [174, 92, 66] };
const DARK = S.dark;

/** The eight corners of an octagon with a flat side to the front, `across` from side to side. */
const eight = (x: number, y: number, across: number): (readonly [number, number])[] => {
  const r = across / 2 / Math.cos(Math.PI / 8);
  return Array.from({ length: 8 }, (_, i) => [x + r * Math.cos(((i + 0.5) * Math.PI) / 4), y + r * Math.sin(((i + 0.5) * Math.PI) / 4)] as const);
};

/** A dome of eight sides in the pointed curve of Brunelleschi, with a rib of marble on each corner. `share` of it is built. */
function pointed(out: Solids, x: number, y: number, low: number, across: number, rise: number, skin: Surface, rib: number, share = 1): number {
  const rings = 9;
  // An arc whose middle lies beyond the axis, so that the sides meet in a point and are cut off under the lantern.
  const [open, bend] = [0.14, 1.28];
  const at = (i: number) => {
    const z = (i / rings) * share;
    const reach = Math.sqrt(Math.max(0, bend * bend - (z * Math.sqrt(bend * bend - (bend - 1 + open) ** 2)) ** 2)) - (bend - 1);
    return { r: reach, z: low + z * rise };
  };
  for (let i = 0; i < rings; i++) {
    const [a, b] = [at(i), at(i + 1)];
    const [foot, head] = [eight(x, y, across * a.r), eight(x, y, across * b.r)];
    const slope = Math.hypot(b.z - a.z, ((a.r - b.r) * across) / 2);
    foot.forEach((p, j) => {
      const k = (j + 1) % 8;
      const [q, u, v] = [foot[k]!, head[k]!, head[j]!];
      const length = Math.hypot(q[0] - p[0], q[1] - p[1]);
      out.quad([...p, a.z], [...q, a.z], [...u, b.z], [...v, b.z], skin, [[0, 0], [length, 0], [length, slope], [0, slope]]);
      if (!rib) return;
      // The rib stands out of the corner, as a wedge with two faces.
      const out1 = (c: readonly [number, number], by: number) => {
        const [dx, dy] = [c[0] - x, c[1] - y];
        const d = Math.hypot(dx, dy) || 1;
        return [x + (dx / d) * (d + by), y + (dy / d) * (d + by)] as const;
      };
      const side = (c: readonly [number, number], s: number) => {
        const [dx, dy] = [c[0] - x, c[1] - y];
        const d = Math.hypot(dx, dy) || 1;
        return [c[0] - (dy / d) * s, c[1] + (dx / d) * s] as const;
      };
      const [pe, ve] = [out1(p, rib * 0.7), out1(v, rib * 0.7)];
      const [pl, vl, pr, vr] = [side(p, rib), side(v, rib * 0.7), side(p, -rib), side(v, -rib * 0.7)];
      out.quad([...pr, a.z], [...pe, a.z], [...ve, b.z], [...vr, b.z], WHITE);
      out.quad([...pe, a.z], [...pl, a.z], [...vl, b.z], [...ve, b.z], WHITE);
    });
  }
  return at(rings).z;
}

/**
 * Santa Maria del Fiore, its front to the west. Its place is the middle of its length, `depth`, and the dome stands
 * over the back. `built` says how far it had come: the nave with a church's small `end`, the drum, the dome without
 * its lantern, or all of it. `front` clads its front in the marble of 1887.
 */
export function fiore(out: Solids, { width, depth, height, drum, top, across, built = 'whole', front = false }: Of<'fiore'>): void {
  const middle = -depth / 2 + width * 0.52;
  const [nave, aisles, wall] = [across * 0.38, across * 0.76, patterned(PANELS, MATERIAL.windows, 11, height * 0.8)];
  const from = middle + across * 0.42;
  const long = depth / 2 - from;
  const y = from + long / 2;
  // The nave between its aisles, all under tiles.
  out.box(0, y, aisles, long, -3, height * 0.62, wall, null);
  for (const side of [-1, 1]) {
    const [inner, outer] = [(side * nave) / 2, (side * aisles) / 2];
    const [a, b] = side === 1 ? [y - long / 2, y + long / 2] : [y + long / 2, y - long / 2];
    out.quad([outer, a, height * 0.62], [outer, b, height * 0.62], [inner, b, height * 0.76], [inner, a, height * 0.76], S.tiles);
  }
  out.box(0, y, nave, long, height * 0.6, height * 0.92, patterned(PANELS, MATERIAL.windows, 20, height * 0.32), null);
  out.gable(0, y, nave, long, height * 0.92, height * 0.12, S.tiles, WHITE, 0.4);
  // The front: rough stone until the 19th century.
  const face = front ? patterned(WHITE, MATERIAL.recessed, aisles / 9, height * 0.3) : ROUGH;
  out.box(0, depth / 2 + 0.7, aisles * 1.02, 1.6, -3, height * 0.74, face, WHITE);
  out.box(0, depth / 2 + 0.7, nave * 1.1, 1.6, height * 0.74, height * 1.02, face, WHITE);
  for (const x of [-0.31, 0, 0.31]) {
    const wide = x ? 3.6 : 5.4;
    out.box(x * aisles, depth / 2 + 1.6, wide, 0.4, 0, wide * 1.9, DARK);
  }
  if (front) {
    out.gable(0, depth / 2 + 0.7, nave * 1.1, 1.6, height * 1.02, height * 0.13, WHITE, WHITE, 0.1);
    out.round(0, depth / 2 + 1.6, height * 0.76, height * 0.761, 0.1, 0.1, DARK, 4);
    for (const x of [-0.5, -0.19, 0.19, 0.5]) out.box(x * aisles, depth / 2 + 1, 2.4, 2.4, -3, height * (Math.abs(x) > 0.4 ? 0.82 : 1.12), WHITE);
  }
  if (built === 'nave') return;
  // Three apses of five sides around the crossing, each under a half dome of tiles, with small round ones between them.
  const reach = width / 2 - across * 0.27;
  for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1]] as const) {
    const [x, back] = [dx * reach * 0.86, middle + dy * reach * 0.86];
    const ring = eight(x, back, across * 0.6);
    out.prism(eight(x, back, across * 0.74), -3, height * 0.45, patterned(PANELS, MATERIAL.windows, 9, height * 0.45), S.tiles);
    out.prism(ring, height * 0.45, height * 0.74, patterned(PANELS, MATERIAL.windows, 8, height * 0.3), null);
    pointed(out, x, back, height * 0.74, across * 0.6, height * 0.24, RED, 0);
  }
  for (const [dx, dy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) {
    const [x, back] = [dx * across * 0.44, middle + dy * across * 0.44];
    out.round(x, back, height * 0.6, height * 0.86, across * 0.13, across * 0.13, patterned(WHITE, MATERIAL.arcade, 3, height * 0.24), 14);
    out.round(x, back, height * 0.86, height * 1, across * 0.135, 0.2, RED, 14);
  }
  // The drum with a round window in each side.
  out.prism(eight(0, middle, across * 1.04), -3, height * 0.92, PANELS, S.tiles);
  const sides = eight(0, middle, across);
  out.prism(sides, height * 0.92, drum, built === 'whole' ? PANELS : ROUGH, S.paving);
  sides.forEach((p, i) => {
    const q = sides[(i + 1) % 8]!;
    const [mx, my] = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - middle];
    const d = Math.hypot(mx, my);
    const [nx, ny] = [mx / d, my / d];
    const z = height * 0.92 + (drum - height * 0.92) * 0.45;
    for (const [r, off, skin] of [[3.4, 0.25, WHITE], [2.5, 0.45, DARK]] as const) {
      const ring = circle(0, 0, r, 12).map(([u, v]) => [mx + nx * off - ny * u, middle + my + ny * off + nx * u, z + v] as const);
      for (let k = 1; k + 1 < ring.length; k++) out.triangle(ring[0]!, ring[k]!, ring[k + 1]!, skin);
    }
  });
  out.prism(eight(0, middle, across * 1.05), drum - 1.2, drum, WHITE);
  if (built === 'drum') return;
  const rise = (top - drum) * 0.62;
  const head = pointed(out, 0, middle, drum, across, rise, RED, across * 0.018);
  out.prism(eight(0, middle, across * 0.17), head - 1, head + 0.6, WHITE);
  if (built === 'dome') return;
  // The lantern of marble with its buttresses, its cone and the gilded ball.
  const lantern = top - head;
  out.prism(eight(0, middle, across * 0.09), head, head + lantern * 0.56, patterned(WHITE, MATERIAL.arcade, 1.9, lantern * 0.5));
  for (const [x, v] of eight(0, middle, across * 0.15)) out.box(x, v, 0.8, 0.8, head, head + lantern * 0.3, WHITE);
  out.round(0, middle, head + lantern * 0.56, head + lantern * 0.86, across * 0.05, 0.3, WHITE, 8);
  out.dome(0, middle, head + lantern * 0.9, 1.2, 1.2, S.gold, { sides: 10, rings: 3 }).round(0, middle, head + lantern * 0.84, head + lantern * 0.9, 0.3, 1.2, S.gold, 10);
  out.box(0, middle, 0.25, 0.25, head + lantern * 0.9, top, S.gold);
}

/** The baptistery: eight sides `width` across in three storeys of white and green marble under a white pyramid with a lantern, and a square choir at its back. */
export function battistero(out: Solids, { width, height, bare = false }: Of<'battistero'>): void {
  const walls = height * 0.66;
  const skin = bare ? patterned(ROUGH, MATERIAL.blocks, 0, 0) : PANELS;
  const ring = eight(0, 0, width);
  out.prism(ring, -3, walls * 0.4, bare ? skin : patterned(PANELS, MATERIAL.recessed, width / 7.2, walls * 0.36), null);
  out.prism(ring, walls * 0.4, walls * 0.78, bare ? skin : patterned(PANELS, MATERIAL.arcade, width / 7.2, walls * 0.36), null);
  out.prism(ring, walls * 0.78, walls, skin, null);
  if (!bare) {
    for (const z of [0.39, 0.77]) out.prism(eight(0, 0, width * 1.012), walls * z, walls * (z + 0.025), GREEN);
    for (const [x, y] of eight(0, 0, width * 0.985)) out.box(x, y, 1.6, 1.6, -3, walls, GREEN, null);
  }
  out.prism(eight(0, 0, width * 1.03), walls, walls + 0.6, WHITE);
  const eaves = eight(0, 0, width * 1.02);
  const eye = eight(0, 0, width * 0.1);
  const crown = height * 0.88;
  eaves.forEach((p, i) => {
    const j = (i + 1) % 8;
    out.quad([...p, walls + 0.6], [...eaves[j]!, walls + 0.6], [...eye[j]!, crown], [...eye[i]!, crown], bare ? S.tiles : WHITE);
  });
  out.prism(eye, crown - 0.5, height * 0.95, WHITE).round(0, 0, height * 0.95, height, width * 0.055, 0.1, WHITE, 8);
  out.box(0, -width / 2 - 3, width * 0.36, 9, -3, walls * 0.76, bare ? skin : patterned(PANELS, MATERIAL.windows, 5, walls * 0.4), WHITE);
}

/** Merlons around a rectangle, square or with the swallow's tail of the Ghibellines, which shows as a slot. */
function merlons(out: Solids, x: number, y: number, width: number, depth: number, z: number, stone: Surface, size: number, tail = false): void {
  const ring = rectangle(x, y, width - size * 0.6, depth - size * 0.6);
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const count = Math.max(2, Math.round(length / (size * 2.1)));
    const across = i % 2 === 1;
    for (let k = 0; k < count; k++) {
      const [px, py] = [from[0] + ((to[0] - from[0]) * k) / count, from[1] + ((to[1] - from[1]) * k) / count];
      if (!tail) out.box(px, py, across ? size * 0.6 : size, across ? size : size * 0.6, z, z + size * 1.4, stone);
      else for (const s of [-0.3, 0.3]) out.box(px + (across ? 0 : s * size), py + (across ? s * size : 0), across ? size * 0.6 : size * 0.4, across ? size * 0.4 : size * 0.6, z, z + size * 1.6, stone);
    }
  });
}

/**
 * A palace of the commune, of brown stone: a block up to `height`, with a gallery that stands out on corbels where it has
 * one and merlons around its top, and a `tower` at metres right and ahead of its middle, `side` wide, up to its gallery at
 * `height` and to the point of its belfry at `top`. `plain` leaves the merlons out.
 */
export function comune(out: Solids, { width, depth, height, tower, gallery = false, plain = false, court, brick = false }: Of<'comune'>): void {
  const skin = brick ? MATTONE : PIETRAFORTE;
  const wall = patterned(skin, MATERIAL.windows, 5, height * 0.29);
  const crown = gallery ? height * 0.84 : height;
  out.box(0, 0, width, depth, -3, crown, wall, gallery ? null : S.tiles);
  if (gallery) {
    out.box(0, 0, width + 2.4, depth + 2.4, crown - 1.6, crown, patterned(skin, MATERIAL.arcade, 1.6, 1.6), skin);
    out.box(0, 0, width + 2.4, depth + 2.4, crown, height, patterned(skin, MATERIAL.windows, 4, height - crown), S.tiles);
  }
  const over = gallery ? 2.4 : 0;
  if (!plain) merlons(out, 0, 0, width + over, depth + over, height, skin, 1.7);
  if (court) out.box(court[0], court[1], court[2], court[3], height, height + 0.15, DARK);
  if (!tower) return;
  const { at: [x, y], side, height: high, top } = tower;
  const stone = patterned(skin, MATERIAL.blocks, 0, 0);
  const point = top ?? high;
  out.box(x, y, side, side, gallery || !plain ? 0 : -3, high - (top ? 4.5 : 0), stone, S.paving);
  if (!top) return merlons(out, x, y, side, side, high, skin, 1.2);
  // The gallery around the tower, the open belfry on four round pillars, and its pyramid.
  out.box(x, y, side + 2.6, side + 2.6, high - 5.6, high - 4.5, patterned(skin, MATERIAL.arcade, 1.3, 1.1), skin);
  out.box(x, y, side + 2.6, side + 2.6, high - 4.5, high, stone, S.paving);
  merlons(out, x, y, side + 2.6, side + 2.6, high, skin, 1.3, true);
  const belfry = (point - high) * 0.62;
  for (const [px, py] of rectangle(x, y, side * 0.62, side * 0.62)) out.round(px, py, high, high + belfry, side * 0.1, side * 0.1, stone, 8);
  out.box(x, y, side * 0.9, side * 0.9, high + belfry, high + belfry + 1.8, skin);
  merlons(out, x, y, side * 0.9, side * 0.9, high + belfry + 1.8, skin, 0.9, true);
  const [low, ring] = [high + belfry + 1.8, rectangle(x, y, side * 0.66, side * 0.66)];
  ring.forEach((from, i) => out.triangle([...from, low], [...ring[(i + 1) % 4]!, low], [x, y, point], S.lead));
}

/**
 * The Ponte Vecchio, its length along its front: three flat arches of stone, `deck` above the water, houses with shops on
 * both sides with a gap in the middle, and where it has a `corridor`, the grand dukes' passage over the shops on its left.
 */
export function shopbridge(out: Solids, { width, depth, height, deck, corridor = false }: Of<'shopbridge'>): void {
  const stone = patterned(PIETRAFORTE, MATERIAL.blocks, 0, 0);
  const [spans, pier] = [3, 6];
  const span = (depth - pier * (spans - 1)) / spans;
  const steps = 10;
  const thick = 1.3;
  // Each arch is a flat part of a circle, drawn as slabs from its curve up to the deck.
  for (let s = 0; s < spans; s++) {
    const from = -depth / 2 + s * (span + pier);
    const rise = deck - thick - 1;
    for (let i = 0; i < steps; i++) {
      const [a, b] = [from + (span * i) / steps, from + (span * (i + 1)) / steps];
      const curve = (t: number) => 1 + rise * (1 - (2 * t - 1) ** 2);
      const [za, zb] = [curve(i / steps), curve((i + 1) / steps)];
      for (const side of [1, -1]) {
        const x = (side * width) / 2;
        const [p, q, zp, zq] = side === 1 ? [a, b, za, zb] : [b, a, zb, za];
        out.quad([x, p, zp], [x, q, zq], [x, q, deck], [x, p, deck], stone, [[p, zp], [q, zq], [q, deck], [p, deck]]);
      }
      out.quad([-width / 2, a, za], [-width / 2, b, zb], [width / 2, b, zb], [width / 2, a, za], stone);
    }
    if (s) {
      const y = from - pier / 2;
      out.box(0, y, width, pier, -3, deck, stone, null);
      for (const side of [1, -1]) {
        const x = (side * width) / 2;
        const nose = [[x, y - pier / 2], [x + side * pier * 0.6, y], [x, y + pier / 2]] as const;
        out.prism(side === 1 ? nose : [...nose].reverse(), -3, deck * 0.7, stone);
      }
    }
  }
  out.lid(rectangle(0, 0, width, depth), deck, S.paving);
  // Shops of plaster in ochre and yellow, each a little different, that lean out over the river on wooden struts.
  const tints: Surface[] = [[214, 176, 112], [224, 196, 142], [204, 158, 104], [218, 186, 128], [196, 150, 108]].map((c) => ({ ...S.plaster, colour: c as [number, number, number] }));
  const gap = 14;
  const [street, each] = [width * 0.3, 5.2];
  const count = Math.floor((depth / 2 - gap / 2) / each);
  for (const side of [-1, 1]) {
    for (const half of [-1, 1]) {
      for (let i = 0; i < count; i++) {
        const n = (i * 7 + (half + 1) * 3 + (side + 1) * 5) % 11;
        const y = half * (gap / 2 + each * (i + 0.5));
        const deep = (width - street) / 2 + 1.2 + (n % 3) * 0.7;
        const x = side * (street / 2 + deep / 2);
        const high = deck + (height - deck) * (corridor && side === -1 ? 0.62 : 0.66 + (n % 4) * 0.06);
        out.box(x, y, deep, each, deck - (n % 3 ? 0.6 : 0), high, patterned(tints[n % 5]!, MATERIAL.windows, 2.6, 3.1), corridor && side === -1 ? S.tiles : null);
        if (!(corridor && side === -1)) out.gableAcross(x, y, deep, each, high, 1.1, S.tiles, tints[n % 5]!, 0.3);
      }
    }
  }
  if (corridor) {
    // Vasari's corridor runs over the upstream shops and on open arches across the gap.
    const x = -(street / 2 + 2.8);
    const low = deck + (height - deck) * 0.62;
    out.box(x, 0, 4, depth, low, height - 0.9, patterned(tints[1]!, MATERIAL.windows, 5, height - low - 0.9), null).gable(x, 0, 4, depth, height - 0.9, 0.9, S.tiles, tints[1]!, 0.3);
    for (const y of [-gap / 2, -gap / 6, gap / 6, gap / 2]) out.box(x, y, 4, 1, deck, low, tints[1]!);
  }
}

/** Giotto's bell tower: a square of white, green and red marble with eight-sided buttresses, and windows that grow from storey to storey. */
export function giotto(out: Solids, { side, height, built = 4 }: Of<'giotto'>): void {
  const body = side * 0.86;
  // The foot with its reliefs, two storeys of narrow windows and the tall belfry.
  const storeys: [number, number, Surface][] = [
    [-3, 0.27, PANELS], [0.27, 0.45, patterned(PANELS, MATERIAL.recessed, body / 2, height * 0.17)], [0.45, 0.63, patterned(PANELS, MATERIAL.recessed, body / 2, height * 0.17)],
    [0.63, 0.96, patterned(PANELS, MATERIAL.arcade, body / 1.6, height * 0.3)],
  ];
  for (const [low, high, skin] of storeys.slice(0, built)) {
    const z = high * height;
    out.box(0, 0, body, body, low < 0 ? low : low * height, z, skin, null);
    out.box(0, 0, body * 1.03, body * 1.03, z - 0.8, z, WHITE).box(0, 0, body * 1.015, body * 1.015, z - 1.5, z - 0.8, GREEN);
  }
  const stands = built < 4 ? (storeys[built - 1]?.[1] ?? 0) : 0.97;
  for (const [x, y] of rectangle(0, 0, side * 0.84, side * 0.84)) out.prism(eight(x, y, side * 0.2), -3, height * stands, WHITE);
  if (built < 4) return;
  out.box(0, 0, side * 1.08, side * 1.08, height * 0.96, height, patterned(WHITE, MATERIAL.arcade, 1.4, height * 0.03), RED);
}

/** An eight-sided chapel or crossing: walls `width` across up to `height`, and a pointed dome of red tiles under a lantern up to `top`. */
export function ottagono(out: Solids, { width, height, top, foot = 0, stone = 'plaster' }: Of<'ottagono'>): void {
  const wall = { plaster: S.plaster, stone: PIETRAFORTE, marble: PANELS, brick: MATTONE }[stone];
  cupola(out, 0, 0, foot - 3, width, height, top, wall);
}

function cupola(out: Solids, x: number, y: number, low: number, across: number, drum: number, top: number, wall: Surface): void {
  out.prism(eight(x, y, across), low, drum, patterned(wall, MATERIAL.windows, across * 0.41, (drum - low) * 0.5), null);
  out.prism(eight(x, y, across * 1.05), drum - 0.5, drum + 0.3, S.travertine);
  const lantern = Math.min((top - drum) * 0.3, across * 0.3);
  const head = pointed(out, x, y, drum + 0.3, across, top - drum - lantern, RED, 0);
  out.prism(eight(x, y, across * 0.14), head - 0.5, head + lantern * 0.6, WHITE).round(x, y, head + lantern * 0.6, top, across * 0.08, 0.1, S.lead, 8);
}

/**
 * A church of Florence: a nave under a gable between low aisles, chapels across its back where it has a `transept` that
 * wide, and a front of patterned marble, of plaster or stone, or left rough as most were. `tower` stands at metres right
 * and ahead of its middle, with a pyramid on it, and `dome` over the nave at a share of its depth from the middle.
 */
export function toscana(out: Solids, { width, depth, height, transept, front = 'rough', tower, dome, open, brick = false }: Of<'toscana'>): void {
  const [bare, stone] = brick ? [MATTONE, MATTONE] : [ROUGH, PIETRAFORTE];
  const nave = open ? width : width * 0.46;
  const wall = patterned(bare, MATERIAL.windows, 7, height * 0.5);
  const top = height * 0.86;
  if (!open) {
    out.box(0, 0, width, depth, -3, height * 0.46, wall, null);
    for (const side of [-1, 1]) {
      const [a, b] = side === 1 ? [-depth / 2, depth / 2] : [depth / 2, -depth / 2];
      const [near, far] = [(side * nave) / 2, (side * width) / 2];
      out.quad([far, a, height * 0.46], [far, b, height * 0.46], [near, b, height * 0.6], [near, a, height * 0.6], S.tiles);
      // The ends of the lean-to roofs, back and front.
      for (const y of [-depth / 2, depth / 2]) {
        const [p, q] = (y > 0) === (side > 0) ? [far, near] : [near, far];
        const rise = (x: number) => (x === near ? height * 0.6 : height * 0.46);
        out.quad([p, y, height * 0.46], [q, y, height * 0.46], [q, y, rise(q)], [p, y, rise(p)], bare);
      }
    }
  }
  out.box(0, 0, nave, depth, open ? -3 : height * 0.44, top, wall, null).gable(0, 0, nave, depth, top, height - top, S.tiles, bare, 0.5);
  if (transept) {
    const deep = nave * 0.95;
    const y = -depth / 2 + deep * 0.75;
    out.box(0, y, transept, deep, -3, top, wall, null).gableAcross(0, y, transept, deep, top, height - top, S.tiles, bare, 0.5);
    out.box(0, y - deep * 0.8, transept * 0.9, deep * 0.6, -3, height * 0.55, wall, S.tiles);
  }
  const y = depth / 2 + 0.6;
  if (front === 'marble') {
    // Two storeys of white and green marble, with scrolls drawn as slopes between them.
    out.box(0, y, width * 1.02, 1.4, -3, height * 0.5, patterned(PANELS, MATERIAL.arcade, width / 7, height * 0.42), WHITE);
    out.box(0, y, width * 1.03, 1.7, height * 0.5, height * 0.56, GREEN);
    out.box(0, y, nave * 1.1, 1.4, height * 0.56, height * 0.9, patterned(PANELS, MATERIAL.recessed, nave / 4, height * 0.3), WHITE);
    if (!open) for (const side of [-1, 1]) {
      const [p, q] = [side * nave * 0.55, side * width * 0.47];
      const face = [[p, height * 0.56], [q, height * 0.56], [p, height * 0.8]] as const;
      const [a, b, c] = side === 1 ? face : [face[1], face[0], face[2]];
      out.triangle([a[0], y + 0.7, a[1]], [b[0], y + 0.7, b[1]], [c[0], y + 0.7, c[1]], PANELS);
      out.triangle([b[0], y - 0.7, b[1]], [a[0], y - 0.7, a[1]], [c[0], y - 0.7, c[1]], PANELS);
    }
    out.gable(0, y, nave * 1.1, 1.4, height * 0.9, height * 0.17, WHITE, PANELS, 0.2);
  } else if (front === 'gothic') {
    // Three pointed gables of marble, as on Santa Croce since 1863.
    out.box(0, y, width * 1.02, 1.4, -3, height * 0.62, patterned(PANELS, MATERIAL.recessed, width / 9, height * 0.3), WHITE);
    out.box(0, y, nave * 1.1, 1.4, height * 0.62, height * 0.92, patterned(PANELS, MATERIAL.recessed, nave / 3, height * 0.28), WHITE);
    out.gable(0, y, nave * 1.1, 1.4, height * 0.92, height * 0.26, WHITE, PANELS, 0.1);
    for (const side of [-1, 1]) out.gable((side * (width + nave)) / 4, y, (width - nave) / 2, 1.4, height * 0.62, height * 0.16, WHITE, PANELS, 0.1);
    for (const x of [-0.5, -0.24, 0.24, 0.5]) {
      const high = height * (Math.abs(x) > 0.4 ? 0.74 : 1.04);
      out.box(x * width, y + 0.3, 2, 2, -3, high, WHITE, null).round(x * width, y + 0.3, high, high + 5, 1.1, 0.1, WHITE, 8);
    }
  } else if (front !== 'rough') {
    const skin = { plaster: S.plaster, stone: { ...PIETRAFORTE, colour: [196, 176, 140] as const } }[front];
    out.box(0, y, width * 1.02, 1.4, -3, height * (open ? 0.5 : 0.56), patterned(skin, MATERIAL.colonnade, width / 6, height * 0.42), S.travertine);
    out.box(0, y, nave * 1.08, 1.4, height * 0.5, height * 0.95, patterned(skin, MATERIAL.recessed, nave / 3, height * 0.4), S.travertine);
    out.gable(0, y, nave * 1.08, 1.4, height * 0.95, height * 0.13, S.travertine, skin, 0.3);
  }
  for (const x of open ? [0] : [-0.33, 0, 0.33]) out.box(x * width, y + (front === 'rough' ? 0 : 0.7), x ? 2.4 : 3.6, 0.5, 0, x ? 4.6 : 7, DARK);
  if (dome) cupola(out, 0, dome.along * depth, height * 0.5, dome.diameter, dome.drum, dome.top, S.plaster);
  if (tower) {
    const { x, y: ahead, side, height: high, top: point = high * 1.18 } = tower;
    out.box(x, ahead, side, side, -3, high * 0.72, patterned(stone, MATERIAL.blocks, 0, 0), null);
    out.box(x, ahead, side, side, high * 0.72, high, patterned(stone, MATERIAL.openArcade, side / 2, high * 0.12), null);
    out.box(x, ahead, side * 1.08, side * 1.08, high - 0.5, high, S.travertine);
    if (point <= high) return merlons(out, x, ahead, side * 1.08, side * 1.08, high, stone, 1.1);
    const ring = rectangle(x, ahead, side, side);
    ring.forEach((from, i) => out.triangle([...from, high], [...ring[(i + 1) % 4]!, high], [x, ahead, point], S.tiles));
  }
}
