// Solids for Trier: the Porta Nigra as a gate and as a church, the cathedral in each stage of its seventeen centuries, the Church
// of Our Lady, Constantine's audience hall, the hot room of the Imperial Baths and the round cranes by the river. landmarks.ts
// calls them. Sizes are those of the recipes in content/trier/landmarks.yaml, and those of what stands come from the state's 3D
// model.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** The sandstone of the Porta Nigra as it was cut, and after centuries of weather and smoke. */
const FRESH: Surface = { ...S.tuff, colour: [204, 192, 164] };
const BLACK: Surface = { ...S.tuff, colour: [124, 116, 104] };
/** The cathedral's grey sandstone and limestone, the red and yellow stone of Our Lady, and Roman brick. */
const GREY: Surface = { ...S.travertine, colour: [190, 178, 156] };
const PALE: Surface = { ...S.travertine, colour: [206, 190, 160] };
const BRICK: Surface = { ...S.brick, colour: [178, 122, 92] };
const RUBBLE: Surface = { ...S.banded, colour: [186, 158, 130] };
const PLASTER: Surface = { ...S.plaster, colour: [226, 214, 188] };
const SLATE = S.slate;
const TILES = S.tiles;

/** Points on a part of a circle, between two angles in degrees, anticlockwise from x. */
const arc = (x: number, y: number, r: number, from: number, to: number, count = 10): Flat[] =>
  Array.from({ length: count + 1 }, (_, i) => {
    const angle = ((from + ((to - from) * i) / count) * Math.PI) / 180;
    return [x + r * Math.cos(angle), y + r * Math.sin(angle)] as const;
  });

/** Slopes from a ring up to a point. */
function point(out: Solids, ring: readonly Flat[], low: number, x: number, y: number, top: number, skin: Surface): void {
  ring.forEach((from, i) => out.triangle([...from, low], [...ring[(i + 1) % ring.length]!, low], [x, y, top], skin));
}

/** Walls without a roof, `thick` metres thick, along a ring that goes anticlockwise. */
function shell(out: Solids, ring: readonly Flat[], low: number, high: number, skin: Surface, thick = 1.5): void {
  ring.forEach(([ax, ay], i) => {
    const [bx, by] = ring[(i + 1) % ring.length]!;
    const length = Math.hypot(bx - ax, by - ay);
    const [nx, ny] = [(-(by - ay) / length) * thick, ((bx - ax) / length) * thick];
    out.prism([[ax, ay], [bx, by], [bx + nx, by + ny], [ax + nx, ay + ny]], low, high, skin, { ...skin, material: MATERIAL.plain });
  });
}

/** Teeth along the edges of a ring. */
function teeth(out: Solids, ring: readonly Flat[], z: number, skin: Surface, closed = true): void {
  ring.slice(0, closed ? undefined : -1).forEach(([ax, ay], i) => {
    const [bx, by] = ring[(i + 1) % ring.length]!;
    const count = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / 3));
    for (let k = 0; k < count; k++) out.box(ax + ((bx - ax) * (k + 0.5)) / count, ay + ((by - ay) * (k + 0.5)) / count, 1.4, 1.4, z, z + 1.7, skin);
  });
}

/** A square tower with rows of round arches in its upper storeys, under a point as steep as `top` says. */
function tower(out: Solids, x: number, y: number, side: number, eaves: number, top: number, skin: Surface, { plain = 0.4, cap = side + 0.8 } = {}): void {
  const foot = eaves * plain;
  out.box(x, y, side, side, -3, foot, patterned(skin, MATERIAL.windows, side, 9), null);
  const storeys = Math.max(2, Math.round((eaves - foot) / 8));
  for (let i = 0; i < storeys; i++) {
    const [a, b] = [foot + ((eaves - foot) * i) / storeys, foot + ((eaves - foot) * (i + 1)) / storeys];
    out.box(x, y, side, side, a, b, patterned(skin, MATERIAL.arcade, side / 3, (b - a) * 0.98), skin).box(x, y, side + 0.5, side + 0.5, b - 0.5, b, skin);
  }
  if (cap < side) out.hip(x, y, side, side, eaves, side * 0.4, SLATE, 0.4);
  if (top > eaves) point(out, rectangle(x, y, cap, cap), cap < side ? eaves + side * 0.4 * (1 - cap / side) : eaves, x, y, top, SLATE);
}

/**
 * The Porta Nigra, its front to the open country: two towers with round fronts and a double gate between them, with galleries of arches
 * around a small court. The western tower has a storey more than the eastern one. `form` is the bare `gate`, the `church` of Saint
 * Simeon that filled it, with a roof, a bell tower, an apse and steps up to its door on the town's side, or the gate with the `apse`
 * that was left standing. `fresh` is the pale stone before it went dark.
 */
export function nigra(out: Solids, { width, depth, height, form = 'gate', fresh }: Of<'nigra'>, look: Look, seed: number): void {
  const stone = fresh ? FRESH : BLACK;
  const wide = width * 0.29;
  const r = wide / 2;
  const [front, back] = [depth / 2, -depth / 2];
  const levels = [0, 7.6, 15, height * 0.77, height];
  const face = (i: number) => (i ? patterned(stone, MATERIAL.arcade, 2.75, levels[i + 1]! - levels[i]!) : stone);
  const side = (s: number): Flat[] => {
    const x = s * (width / 2 - r);
    return [[x - r, back], [x + r, back], ...arc(x, front - r, r, 0, 180, 10)];
  };
  if (look === 'ruin') {
    for (const s of [-1, 1]) ragged(out, side(s), 0, height, stone, 1.4, seed + s, true, { least: 0.5, gaps: 0 });
    return;
  }
  const church = form === 'church';
  for (const s of [-1, 1]) {
    const ring = side(s);
    const storeys = s < 0 ? 4 : 3;
    for (let i = 0; i < storeys; i++) {
      out.prism(ring, i ? levels[i]! : -3, levels[i + 1]!, face(i), stone);
      const x = s * (width / 2 - r);
      const rim: Flat[] = [[x - r - 0.4, back - 0.4], [x + r + 0.4, back - 0.4], ...arc(x, front - r, r + 0.4, 0, 180, 10)];
      out.prism(rim, levels[i + 1]! - 0.8, levels[i + 1]!, stone);
    }
  }
  const gap = width - 2 * wide;
  // The galleries over the gates, on both sides of the court. The two ways through are dark arches.
  for (const [y, deep] of [[front - r - 2.2, 4.4], [back + 3.2, 4.4]] as const) {
    out.box(0, y, gap, deep, levels[1]!, levels[2]!, face(1), null).box(0, y, gap, deep, levels[2]!, levels[3]!, face(2), stone);
    out.box(0, y, gap, deep + 0.6, levels[3]! - 0.7, levels[3]!, stone).box(0, y, gap, deep + 0.6, levels[2]! - 0.5, levels[2]!, stone);
    for (const x of [-gap / 2 + 0.9, 0, gap / 2 - 0.9]) out.box(x, y, x ? 1.8 : 2.2, deep, -3, levels[1]!, stone);
    for (const x of [-gap / 4, gap / 4]) out.box(x, y, gap / 2 - 1, deep, 6, levels[1]!, stone);
  }
  if (form !== 'gate') {
    // The apse at the eastern end, of about 1150.
    const x = width / 2 - 0.3;
    const high = church ? levels[3]! : 19.6;
    const ring = arc(x, back + 7.4, 5.4, -90, 90, 8);
    out.prism(ring, -3, high, patterned(GREY, MATERIAL.arcade, 2.8, high / 2.6), GREY);
    point(out, ring, high, x, back + 7.4, high + 3.7, SLATE);
  }
  if (!church) return;
  // The nave runs through the middle and the eastern tower, over the closed gates. The western tower holds the bells.
  out.box(0, -1.5, gap, depth - r - 1.6, -3, levels[3]!, stone, null);
  const [from, to] = [-gap / 2, width / 2];
  out.gableAcross((from + to) / 2, -1.5, to - from, depth - r, levels[3]!, 8.5, SLATE, GREY, 0.3);
  const x = -width / 2 + r;
  out.box(x, -1, wide - 1, wide - 1, levels[4]!, levels[4]! + 7, patterned(GREY, MATERIAL.arcade, 3.1, 6.8), GREY);
  point(out, rectangle(x, -1, wide - 0.2, wide - 0.2), levels[4]! + 7, x, -1, levels[4]! + 22, SLATE);
  // Earth covered the ground floor, and wide steps led up to the church.
  const steps = 12;
  for (let i = 0; i < steps; i++) out.box(0, back - 1 - i * 1.2, 17, 1.25, -2, levels[1]! * (1 - i / steps), PALE);
}

/** One of the Romanesque towers and the front between them, with the west apse and two round stair towers. */
function westwork(out: Solids, front: number, wall: number, body: number, high: readonly [left: number, right: number], tops: readonly [left: number, right: number], spire: boolean): void {
  const y = front - 15.6;
  // The front looks west, so its right-hand tower for whoever faces it is the south one, at -x.
  tower(out, -16, y, 11.1, high[0], tops[0], GREY, { cap: spire ? 6 : 11.9 });
  tower(out, 16, y, 11.1, high[1], tops[1], GREY);
  out.box(0, y + 1, 21, 13, -3, wall, patterned(GREY, MATERIAL.recessed, 5.2, wall), null).gable(0, y + 1, 21, 13, wall, body - wall, SLATE, GREY, 0.2);
  // Under the towers' eaves runs a gallery of dwarf arches, over two tall portals.
  for (const x of [-7.6, 7.6]) out.box(x, y + 7.7, 3.8, 0.3, 0, 8.5, S.dark).box(x, y + 7.7, 4.6, 0.4, 14, 20, patterned(GREY, MATERIAL.arcade, 1.5, 3));
  const ring = arc(0, y + 7.4, 6.8, 0, 180, 10);
  out.prism(ring, -3, 20.4, patterned(GREY, MATERIAL.windows, 4.4, 9), GREY).round(0, y + 7.4, 17.8, 20.4, 7, 7, patterned(GREY, MATERIAL.arcade, 1.5, 2.6), 14, [0, 180]);
  point(out, ring, 20.4, 0, y + 7.4, 30, SLATE);
  for (const x of [-22.3, 22.3]) {
    out.round(x, y + 6.4, -3, 34.5, 3.7, 3.7, patterned(GREY, MATERIAL.windows, 5, 8), 12).round(x, y + 6.4, 34.5, 42.4, 4, 0.05, SLATE, 12);
  }
}

/**
 * Trier Cathedral with its front to the west: `depth` long and `width` across. `built` says how far it had come: the Roman `twin`
 * basilicas; the Roman `quadrat`, a tall square hall with a basilica before it; the `west` front of the 11th century; the `choir` of
 * 1196 and its towers; the `gothic` spires; the `baroque` domes, transept and relic chapel after the fire of 1717; or `today`.
 */
export function trierdom(out: Solids, { width, depth, built = 'today' }: Of<'trierdom'>, look: Look, seed: number): void {
  const [front, back] = [depth / 2 - 6, -depth / 2];
  const half = width / 2;
  // The square hall of the 4th century lies in the middle.
  const [square, end] = [front - 49 + 0.5, front - 49 - 41 + 0.5];
  const middle = (square + end) / 2;
  if (look === 'ruin') {
    const roofless = built === 'baroque' || built === 'gothic';
    ragged(out, rectangle(0, middle, width, square - end), 0, 30, RUBBLE, 2, seed, true, { least: roofless ? 0.9 : 0.55, gaps: roofless ? 0 : 0.06 });
    ragged(out, [[half - 0.5, square], [half - 0.5, front - 21], [-half + 0.5, front - 21], [-half + 0.5, square]], 0, 17, RUBBLE, 1.6, seed + 1, false, { least: roofless ? 0.8 : 0.1, gaps: roofless ? 0 : 0.2 });
    if (built === 'gothic') {
      tower(out, -16, front - 15.6, 11.1, 51.5, 51.5, GREY);
      tower(out, 16, front - 15.6, 11.1, 42.2, 42.2, GREY);
    }
    return;
  }
  const nave = (from: number, to: number, wall: number, ridge: number, skin: Surface, roof: Surface, low = 13) => {
    const [mid, long] = [(from + to) / 2, from - to];
    out.box(0, mid, 21, long, -3, wall, patterned(skin, MATERIAL.windows, 7, wall / 2), null).gable(0, mid, 21, long, wall, ridge - wall, roof, skin, 0.3);
    for (const s of [-1, 1]) {
      out.box((s * (half + 10.5)) / 2, mid, half - 10.5, long, -3, low, patterned(skin, MATERIAL.windows, 7, low), null);
      const [far, near, a, b] = [s * half, s * 10.5, s > 0 ? to : from, s > 0 ? from : to];
      out.quad([far, a, low], [far, b, low], [near, b, low + 5], [near, a, low + 5], roof);
      out.triangle([far, to, low], [near, to, low + 5], [near, to, low], skin).triangle([near, to, low], [near, to, low + 5], [far, to, low], skin);
    }
  };
  if (built === 'twin') {
    nave(front, end, 16, 22, BRICK, TILES, 9);
    out.round(0, end, -3, 13, 8, 8, BRICK, 12, [180, 360]).round(0, end, 13, 17, 8.4, 0.1, TILES, 12, [180, 360]);
    return;
  }
  if (built === 'quadrat' || built === 'west') {
    const skin = patterned(RUBBLE, MATERIAL.recessed, 8.2, 30);
    out.box(0, middle, width, square - end, -3, 26, skin, null).hip(0, middle, width, square - end, 26, 7, TILES);
    out.box(0, middle, 17, 17, 28, 37, patterned(RUBBLE, MATERIAL.arcade, 4.2, 9), null).hip(0, middle, 17, 17, 37, 6, TILES);
    if (built === 'quadrat') nave(front, square, 18, 25, RUBBLE, TILES, 11);
    else {
      nave(front - 21, square, 24, 31, GREY, SLATE, 15);
      westwork(out, front, 27, 33, [36, 36], [43, 43], false);
    }
    return;
  }
  const late = built === 'baroque' || built === 'today';
  const [wall, ridge] = late ? [31.9, 38.9] : [28, 37];
  // The nave to the choir, and since the fire of 1717 a transept in place of the middle bays' aisles.
  if (late) {
    nave(front - 21, end, wall, ridge, GREY, SLATE, 20.5);
    out.box(0, middle + 1, width, 20, -3, wall, patterned(GREY, MATERIAL.recessed, 6.6, wall), null).gableAcross(0, middle + 1, width, 20, wall, ridge - wall, SLATE, GREY, 0.3);
  } else {
    nave(front - 21, square, wall - 2, ridge - 3, GREY, SLATE, 16);
    out.box(0, middle, width, square - end, -3, wall, patterned(RUBBLE, MATERIAL.recessed, 8.2, wall), null).hip(0, middle, width, square - end, wall, 10, SLATE);
  }
  // The choir of 1196 with five sides and its gallery, between two slender towers.
  const choir: Flat[] = [[9.6, end + 1], [-9.6, end + 1], [-9.6, end - 9], [-5.6, end - 15], [5.6, end - 15], [9.6, end - 9]].reverse().map(([x, y]) => [x!, y!] as const);
  out.prism(choir, -3, 26.2, patterned(PALE, MATERIAL.windows, 6, 13), null);
  for (const [i, [ax, ay]] of choir.entries()) {
    const [bx, by] = choir[(i + 1) % choir.length]!;
    out.wall([ax * 1.02, ay - 0.15], [bx * 1.02, by - 0.15], 22.6, 26.2, patterned(PALE, MATERIAL.arcade, 1.5, 3.4));
  }
  point(out, choir, 26.2, 0, end - 3, 32, SLATE);
  for (const s of [-1, 1]) {
    const [x, y] = [s * 12.8, end - 1.5];
    if (built === 'baroque') {
      tower(out, x, y, 6.3, 43.4, 43.4, GREY, { plain: 0.6 });
      out.dome(x, y, 43.4, 3.6, 4.4, SLATE, { sides: 12 }).round(x, y, 47, 49.5, 1, 1, SLATE, 8).round(x, y, 49.5, 53, 1.4, 0.05, SLATE, 8);
    } else tower(out, x, y, 6.3, built === 'choir' ? 36 : 43.4, built === 'choir' ? 44 : built === 'gothic' ? 60 : 57, GREY, { plain: 0.6 });
  }
  if (late) {
    // The round chapel that keeps the cathedral's great relic.
    const y = back + 7;
    out.box(0, y + 4, 12, 9, -3, 20.5, PALE, SLATE).round(0, y, -3, 20.5, 6.9, 6.9, patterned(PALE, MATERIAL.recessed, 5.4, 20.5), 16).round(0, y, 20.5, 25, 7.3, 4, SLATE, 16);
    out.round(0, y, 25, 27, 3.2, 3.2, PALE, 12).dome(0, y, 27, 3.5, 3, SLATE, { sides: 12 }).round(0, y, 29.8, 31.7, 0.7, 0.05, SLATE, 6);
  }
  if (built === 'choir') westwork(out, front, 27, 34, [36, 36], [44, 44], false);
  else if (built === 'baroque') westwork(out, front, 31.9, 36.4, [51.5, 42.2], [60, 50], false);
  else {
    westwork(out, front, 31.9, 36.4, [51.5, 42.2], [built === 'gothic' ? 76 : 73.5, 55.3], true);
    for (const [px, py] of rectangle(-16, front - 15.6, 10, 10)) out.box(px, py, 1.6, 1.6, 51.5, 54.5, GREY).round(px, py, 54.5, 58, 1.1, 0.05, SLATE, 6);
  }
}

/**
 * The Church of Our Lady, its front to the west: a cross of four tall arms, a longer one for the choir, with low chapels in the corners
 * between them, so that its plan is a flower of twelve leaves, and a square tower over the middle up to `tower`.
 */
export function liebfrauen(out: Solids, { width, depth, height, tower: top }: Of<'liebfrauen'>, look: Look): void {
  const eaves = height * 0.8;
  const cross = depth / 2 - 21;
  const tall = patterned(PALE, MATERIAL.recessed, 5.6, eaves);
  const low = 16.8;
  const roofless = look === 'ruin';
  // The chapels: two round-ended leaves in each corner of the cross.
  for (const s of [-1, 1]) {
    for (const k of [-1, 1]) {
      for (const [dx, dy] of [[9.5, 15], [15, 9.5]] as const) {
        const ring = arc(s * dx, cross + k * dy, 5.6, 22.5, 337.5 + 0.01, 7);
        out.prism(ring, -3, low, patterned(PALE, MATERIAL.recessed, 4.4, low), PALE);
        if (!roofless) point(out, ring, low, s * dx * 0.7, cross + k * dy * 0.7, low + 6, SLATE);
      }
      out.box(s * 8.5, cross + k * 8.5, 9, 9, -3, low, PALE, roofless ? PALE : SLATE);
    }
  }
  const arms: [x: number, y: number, w: number, d: number][] = [[0, cross + 11.5, 10.6, 17], [0, cross - 13.5, 10.6, 21], [-width / 4 - 1, cross, width / 2 - 2, 10.6], [width / 4 + 1, cross, width / 2 - 2, 10.6]];
  for (const [x, y, w, d] of arms) {
    if (roofless) {
      shell(out, rectangle(x, y, w, d), -3, eaves, tall, 1.4);
      continue;
    }
    out.box(x, y, w, d, -3, eaves, tall, null);
    if (w > d) out.gableAcross(x, y, w, d, eaves, height - eaves, SLATE, PALE, 0.2);
    else out.gable(x, y, w, d, eaves, height - eaves, SLATE, PALE, 0.2);
  }
  // The choir ends in five sides.
  const back = cross - 24;
  const choir = arc(0, back, 5.6, 180, 360, 5);
  out.prism(choir, -3, eaves, tall, PALE);
  if (!roofless) point(out, choir, eaves, 0, back, height, SLATE);
  const high = Math.min(43.2, top * 0.87);
  out.box(0, cross, 12.3, 12.3, eaves - 4, high, patterned(PALE, MATERIAL.recessed, 6.1, high - eaves + 4), PALE);
  if (!roofless) point(out, rectangle(0, cross, 13, 13), high, 0, cross, top, SLATE);
  out.box(0, cross + 20, 4, 0.5, 0, 8, S.dark);
}

/**
 * Constantine's audience hall, its door to the south and its apse at the back: one room 27 metres high under a roof, with two rows of round
 * windows in tall flat arches. `form` is the hall as the Romans built it and Prussia restored it, the archbishop's `castle` in its
 * walls, or a wing of the elector's `palace`. As a ruin its walls stand without a roof.
 */
export function aula(out: Solids, { width, depth, height, form = 'hall', plastered }: Of<'aula'>, look: Look, seed: number): void {
  const r = 11;
  const eaves = height * 0.84;
  const [front, back] = [depth / 2, -depth / 2 + r];
  const skin = patterned(plastered ? PLASTER : BRICK, MATERIAL.recessed, 6.9, eaves);
  const mid = (front + back) / 2;
  const ring: Flat[] = [[-width / 2, front], [-width / 2, back], ...arc(0, back, r, 180, 360, 12), [width / 2, back], [width / 2, front]];
  if (look === 'ruin') {
    shell(out, ring, -3, eaves * 0.86, skin, 2.6);
    ragged(out, ring, eaves * 0.86, eaves, BRICK, 2.6, seed, true, { least: 0.1, gaps: 0.2, foot: eaves * 0.86 });
    return;
  }
  if (form === 'castle') {
    // Walls with teeth, a tower on each corner, and small windows high up.
    const wall = patterned(BRICK, MATERIAL.windows, 7, 12);
    shell(out, ring, -3, eaves, wall, 2.8);
    teeth(out, ring, eaves, BRICK);
    out.lid(ring, eaves - 2.5, S.dark);
    for (const s of [-1, 1]) {
      out.box(s * (width / 2 - 1), front - 1, 6.5, 6.5, -3, eaves + 5, wall, BRICK);
      teeth(out, rectangle(s * (width / 2 - 1), front - 1, 5.6, 5.6), eaves + 5, BRICK);
      out.round(s * (width / 2), back, -3, eaves + 4, 3.4, 3.4, wall, 12).round(s * (width / 2), back, eaves + 4, eaves + 11, 3.8, 0.1, SLATE, 12);
    }
    return;
  }
  const palace = form === 'palace';
  const wall = palace ? patterned(PLASTER, MATERIAL.windows, 4.6, 6.4) : skin;
  out.box(0, mid, width, front - back, -3, eaves, palace ? wall : skin, null);
  out.round(0, back, -3, eaves * 0.94, r, r, palace ? skin : wall, 16, [180, 360]).round(0, back, eaves * 0.94, eaves * 0.94 + 4, r + 0.4, 0.1, palace ? SLATE : TILES, 16, [180, 360]);
  if (palace) out.hip(0, mid, width, front - back, eaves, height - eaves + 5, SLATE);
  else out.gable(0, mid, width, front - back, eaves, height - eaves, TILES, plastered ? PLASTER : BRICK, 0.5).box(0, front + 0.1, 5, 0.4, 0, 9, S.dark);
}

/**
 * The hot room of the Imperial Baths: a hall `width` wide with a great apse to the front and a smaller one at each end, with two rows of large
 * arched windows. Its middle lies `ahead` metres before the middle of the whole bath. `form` says what stands of it: the hall with the
 * horsemen's `court` behind it, the walls of the `castle` that was the corner of the medieval town, or the `ruin` of today.
 */
export function caldarium(out: Solids, { width, depth, height, ahead = 0, court, form = 'ruin' }: Of<'caldarium'>, look: Look, seed: number): void {
  const r = depth * 0.33;
  const small = r * 0.82;
  const half = width / 2 - small;
  const [front, back] = [ahead + depth / 2 - r, ahead - depth / 2];
  const middle = (front + back) / 2;
  const skin = patterned(RUBBLE, MATERIAL.recessed, 6.2, height);
  const apses: [x: number, y: number, r: number, from: number, to: number, share: number][] = [[0, front, r, 0, 180, 1], [-half, middle, small, 90, 270, 0.8], [half, middle, small, -90, 90, 0.8]];
  if (form === 'ruin' || look === 'ruin') {
    for (const [i, [x, y, radius, from, to, share]] of apses.entries()) ragged(out, arc(x, y, radius, from, to, 12), 0, height * share, skin, -2.6, seed + i, false, { least: i ? 0.45 : 0.75, gaps: 0, part: 4 });
    for (const s of [-1, 1]) {
      ragged(out, [[s * r, front], [s * half, front], [s * half, middle + small]], 0, height * 0.85, skin, s * 2.6, seed + 5 + s, false, { least: 0.55, gaps: 0, part: 5 });
      ragged(out, [[s * half, middle - small], [s * half, back], [s * r, back]], 0, height * 0.5, skin, s * 2.4, seed + 9 + s, false, { least: 0.15, gaps: 0.12 });
      // The low walls of the rooms behind it, as they can be seen in the grass.
      ragged(out, [[s * half, back - 4], [s * half, back - 34], [s * 9, back - 34], [s * 9, back - 4]], 0, 3, RUBBLE, s * 1.6, seed + 20 + s, false, { gaps: 0.25 });
    }
    ragged(out, arc(0, back - 16, 7.5, 0, 360, 14), 0, 3.4, RUBBLE, -1.6, seed + 30, true, { gaps: 0.2 });
    return;
  }
  const castle = form === 'castle';
  const wall = castle ? height * 0.86 : height;
  for (const [x, y, radius, from, to, share] of apses) {
    const ring = arc(x, y, radius, from, to, 12);
    out.prism(ring, -3, wall * share, skin, RUBBLE);
    if (castle) teeth(out, ring, wall * share, RUBBLE, false);
    else out.round(x, y, wall * share, wall * share + radius * 0.4, radius + 0.4, 0.1, TILES, 12, [from, to]);
  }
  out.box(0, middle, half * 2, front - back, -3, wall * (castle ? 0.72 : 1), skin, castle ? RUBBLE : null);
  if (castle) {
    teeth(out, rectangle(0, middle, half * 2, front - back), wall * 0.72, RUBBLE);
    out.box(half - 3, back + 4, 9, 9, -3, 24, patterned(RUBBLE, MATERIAL.windows, 5, 8), null).hip(half - 3, back + 4, 9, 9, 24, 8, SLATE);
  } else out.gableAcross(0, middle, half * 2, front - back, wall, 5, TILES, RUBBLE, 0.4);
  if (!court) return;
  // The court for the horsemen, with rows of rooms on three sides.
  const [w, d] = court;
  const far = back - d;
  const row = patterned(PLASTER, MATERIAL.colonnade, 3.6, 4.6);
  out.box(0, far + d / 2, w - 16, d - 8, -2, 0.15, S.sand);
  for (const s of [-1, 1]) out.box(s * (w / 2 - 6), far + d / 2, 12, d, -2, 5.5, row, null).gable(s * (w / 2 - 6), far + d / 2, 12, d, 5.5, 2.8, TILES, PLASTER, 0.4);
  out.box(0, far + 6, w - 24, 12, -2, 5.5, row, null).gableAcross(0, far + 6, w - 24, 12, 5.5, 2.8, TILES, PLASTER, 0.4);
  out.box(0, far + 6, 16, 14, -2, 11, patterned(PLASTER, MATERIAL.arcade, 5.3, 11), null).hip(0, far + 6, 16, 14, 11, 4, TILES);
}

/** A crane in a round tower of stone by the river: a pointed roof that turns, with one long arm or two. */
export function krahnen(out: Solids, { diameter, height, top, arms }: Of<'krahnen'>): void {
  const r = diameter / 2;
  out.round(0, 0, -4, height, r, r, patterned(PLASTER, MATERIAL.windows, 6, height), 20).disc(0, 0, height, r, S.wood, 20);
  out.round(0, 0, height, height + 0.5, r + 0.3, r + 0.3, PALE, 20).round(0, 0, height + 0.5, top, r + 0.7, 0.9, SLATE, 20).round(0, 0, top, top + 1.6, 0.9, 0.05, SLATE, 8);
  const reach = diameter * 1.15;
  for (const s of arms === 2 ? [-1, 1] : [1]) {
    // Each arm is a beam from the middle of the roof, up and out over the water or the quay.
    const [near, far] = [s * r * 0.45, s * reach];
    const [low, high] = [height + 0.8, top + diameter * 0.12];
    const beam: Surface = { ...S.wood, colour: [104, 80, 58] };
    for (const y of [0.45, -0.45]) {
      const [a, b, za, zb] = (y > 0) === (s > 0) ? [far, near, high, low] : [near, far, low, high];
      out.quad([a, y, za - 0.8], [b, y, zb - 0.8], [b, y, zb], [a, y, za], beam);
    }
    const [a, b, za, zb] = s > 0 ? [near, far, low, high] : [far, near, high, low];
    out.quad([a, -0.45, za], [b, -0.45, zb], [b, 0.45, zb], [a, 0.45, za], beam).quad([a, 0.45, za - 0.8], [b, 0.45, zb - 0.8], [b, -0.45, zb - 0.8], [a, -0.45, za - 0.8], beam);
    out.box(far * 0.97, 0, 0.14, 0.14, height * 0.35, high - 0.6, S.dark);
  }
}
