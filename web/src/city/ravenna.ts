// Solids for Ravenna: the plain brick basilicas of the 5th and 6th centuries, San Vitale, the mausoleum of Theoderic, small
// churches in the shape of a cross, and round bell towers. landmarks.ts calls them. Sizes are those of the recipes in
// content/ravenna/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, type Point, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Spot = readonly [number, number];

/** The thin pale brick of Ravenna, laid in thick mortar. */
const BRICK: Surface = { ...S.brick, colour: [188, 134, 102] };
const TILES: Surface = { ...S.tiles, colour: [176, 112, 82] };
const PLASTER: Surface = { ...S.plaster, colour: [222, 206, 170] };
/** The white limestone of Istria. */
const ISTRIA: Surface = { ...S.travertine, colour: [218, 211, 194], material: MATERIAL.blocks };
const PLAIN_ISTRIA: Surface = { ...ISTRIA, material: MATERIAL.plain };
const DARK = S.dark;

/** A ring of corners, `across` from side to side, with a flat side to the front. */
function ring(x: number, y: number, across: number, sides: number): Spot[] {
  const r = across / 2 / Math.cos(Math.PI / sides);
  const turn = Math.PI / 2 - Math.PI / sides;
  return Array.from({ length: sides }, (_, i) => [x + r * Math.cos(turn + (i * 2 * Math.PI) / sides), y + r * Math.sin(turn + (i * 2 * Math.PI) / sides)] as const);
}

/** A roof from one ring up to a smaller one, or to a point. */
function slopes(out: Solids, foot: readonly Spot[], low: number, head: readonly Spot[] | Spot, high: number, surface: Surface): void {
  foot.forEach((p, i) => {
    const j = (i + 1) % foot.length;
    const q = foot[j]!;
    if (typeof head[0] === 'number') out.triangle([...p, low], [...q, low], [...(head as Spot), high], surface);
    else out.quad([...p, low], [...q, low], [...(head as Spot[])[j]!, high], [...(head as Spot[])[i]!, high], surface);
  });
}

/** An apse at the back of a church: round inside and with five sides outside, as Ravenna built them. */
function apse(out: Solids, x: number, y: number, r: number, high: number, wall: Surface): void {
  const sides = 5;
  for (const [low, top, r0, r1, surface] of [[-3, high, r, r, wall], [high, high + r * 0.62, r + 0.4, 0.2, TILES]] as const) {
    out.round(x, y, low, top, r0, r1, surface, sides, [180, 360]);
  }
}

/** A round bell tower of brick, whose windows grow wider towards the top, under a low roof. */
export function cilindro(out: Solids, { diameter, height, x = 0, y = 0 }: { diameter: number; height: number; x?: number; y?: number }): void {
  const r = diameter / 2;
  const top = height - r * 0.55;
  const slits = top * 0.42;
  out.round(x, y, -3, slits, r, r, patterned(BRICK, MATERIAL.windows, r * 2, top * 0.2), 18);
  out.round(x, y, slits, top * 0.72, r, r, patterned(BRICK, MATERIAL.windows, r, top * 0.12), 18);
  out.round(x, y, top * 0.72, top, r, r, patterned(BRICK, MATERIAL.arcade, r * 0.7, top * 0.14), 18);
  out.round(x, y, top, top + 0.4, r + 0.3, r + 0.3, BRICK, 18).round(x, y, top + 0.4, height, r + 0.35, 0.1, TILES, 18);
}

/**
 * An early Christian basilica of Ravenna, with bare brick outside: a high nave with a row of windows between low aisles, an apse,
 * a hall across the front (`narthex` metres deep) and before that a yard (`atrium`). `depth` runs from the apse to the front
 * of the hall or the yard. `tower` is a bell tower, round where it has a `diameter`.
 */
export function ravennate(out: Solids, { width, depth, height, five, narthex = 0, atrium = 0, transept, front = 'brick', tower }: Of<'ravennate'>): void {
  const nave = width * (five ? 0.36 : 0.46);
  const r = nave * 0.4;
  const [back, ahead] = [-depth / 2 + r, depth / 2 - narthex - atrium];
  const [long, y] = [ahead - back, (ahead + back) / 2];
  const [aisle, join, eaves] = [height * 0.4, height * 0.58, height * 0.82];
  const niches = patterned(BRICK, MATERIAL.arcade, 6, aisle * 0.96);
  out.box(0, y, width, long, -3, aisle, niches, null);
  out.box(0, y, nave, long, aisle - 1, eaves, patterned(BRICK, MATERIAL.arcade, 4.4, eaves - join), null).gable(0, y, nave, long, eaves, height - eaves, TILES, BRICK, 0.5);
  for (const s of [-1, 1]) {
    const [edge, near] = [(s * width) / 2 + s * 0.4, (s * nave) / 2];
    const [a, b] = s > 0 ? [back - 0.4, ahead + 0.4] : [ahead + 0.4, back - 0.4];
    out.quad([edge, a, aisle], [edge, b, aisle], [near, b, join], [near, a, join], TILES);
    for (const [at, first, second] of [[ahead, s > 0 ? edge : near, s > 0 ? near : edge], [back, s > 0 ? near : edge, s > 0 ? edge : near]] as const) {
      out.triangle([first, at, aisle], [second, at, aisle], [near, at, join], BRICK);
    }
    // A small room at the end of each aisle.
    if (width > 20) apse(out, s * (width + nave) * 0.25, back, (width - nave) * 0.14, aisle * 0.8, BRICK);
  }
  apse(out, 0, back, r, height * 0.6, patterned(BRICK, MATERIAL.arcade, r * 0.62, height * 0.56));
  if (transept) out.box(0, back + nave * 0.4, transept, nave * 0.8, -3, eaves * 0.94, niches, null).gableAcross(0, back + nave * 0.4, transept, nave * 0.8, eaves * 0.94, height * 0.15, TILES, BRICK, 0.4);

  const door = Math.min(3.6, width * 0.13);
  const stone = { brick: DARK, marble: S.marble, plaster: DARK }[front];
  if (front === 'plaster') out.box(0, ahead + 0.3, nave, 0.6, aisle, eaves, PLASTER);
  // Three windows in a row, high in the front.
  for (const x of [-0.2, 0, 0.2]) out.box(x * nave, ahead + 0.4, nave * 0.11, 0.6, join + (eaves - join) * 0.2, join + (eaves - join) * (x ? 0.95 : 1.25), DARK);
  const hall = aisle * 0.92;
  if (narthex) {
    const at = ahead + narthex / 2;
    out.box(0, at, width * 1.04, narthex, -3, hall, patterned(front === 'marble' ? S.marble : BRICK, MATERIAL.arcade, width / 7, hall * 0.92), null);
    out.quad([-width * 0.53, ahead + narthex + 0.4, hall], [width * 0.53, ahead + narthex + 0.4, hall], [width * 0.53, ahead, hall + narthex * 0.36], [-width * 0.53, ahead, hall + narthex * 0.36], TILES);
    for (const s of [-1, 1]) {
      const [p, q] = s > 0 ? [ahead, ahead + narthex] : [ahead + narthex, ahead];
      out.triangle([s * width * 0.52, p, hall], [s * width * 0.52, q, hall], [s * width * 0.52, ahead, hall + narthex * 0.34], BRICK);
    }
  }
  out.box(0, ahead + narthex, door + 1, 0.5, 0, door * 1.7, stone === DARK ? S.travertine : stone).box(0, ahead + narthex + 0.2, door, 0.5, 0, door * 1.5, DARK);
  if (atrium) {
    // Halls of arches around the yard.
    const deep = Math.min(5, width * 0.16);
    const tall = aisle * 0.7;
    const arches = patterned(BRICK, MATERIAL.arcade, 4, tall * 0.92);
    const middle = depth / 2 - atrium / 2;
    for (const s of [-1, 1]) out.box(s * (width - deep) / 2, middle, deep, atrium, -3, tall, arches, null).gable(s * (width - deep) / 2, middle, deep, atrium, tall, deep * 0.25, TILES, BRICK, 0.3);
    out.box(0, (depth - deep) / 2, width - 2 * deep, deep, -3, tall, arches, null).gableAcross(0, (depth - deep) / 2, width - 2 * deep, deep, tall, deep * 0.25, TILES, BRICK, 0.3);
    out.lid(rectangle(0, middle - deep / 2, width - 2 * deep, atrium - deep), 0.3, S.paving);
  }
  if (tower) belltower(out, tower);
}

function belltower(out: Solids, { x, y, diameter, side = 5, height }: NonNullable<Of<'ravennate'>['tower']>): void {
  if (diameter) {
    cilindro(out, { diameter, height, x, y });
    return;
  }
  const top = height - side * 0.4;
  out.box(x, y, side, side, -3, top * 0.6, patterned(BRICK, MATERIAL.windows, side, top * 0.2), null).box(x, y, side, side, top * 0.6, top, patterned(BRICK, MATERIAL.arcade, side / 3, top * 0.13), null);
  out.hip(x, y, side, side, top, side * 0.4, TILES, 0.4);
}

/**
 * San Vitale: eight sides around eight higher ones, `width` from side to side, with a low roof over a dome that nobody sees from outside.
 * The hall before it (`narthex` metres deep) stands askew to the choir between two round towers with stairs. One of them carries the
 * bells up to `belfry`. `early` is the church before that.
 */
export function vitale(out: Solids, { width, height, narthex = 5, belfry }: Of<'vitale'>): void {
  const [low, drum] = [height * 0.47, height * 0.84];
  const inner = width * 0.52;
  const [outside, inside] = [ring(0, 0, width, 8), ring(0, 0, inner, 8)];
  out.prism(outside, -3, low, patterned(BRICK, MATERIAL.windows, width * 0.14, low * 0.5), null);
  slopes(out, ring(0, 0, width + 0.9, 8), low, ring(0, 0, inner, 8), height * 0.62, TILES);
  out.prism(inside, height * 0.55, drum, patterned(BRICK, MATERIAL.windows, inner * 0.41, drum - height * 0.6), null);
  slopes(out, ring(0, 0, inner + 0.8, 8), drum, [0, 0], height, TILES);
  // Broad flat piers on the corners, which bear the dome's thrust.
  for (const [x, y] of outside) out.box(x * 1.01, y * 1.01, 1.9, 1.9, -3, low - 0.4, BRICK);
  for (const [x, y] of inside) out.box(x, y, 1.3, 1.3, height * 0.6, drum - 0.4, BRICK);
  // The choir with its high gable, and the apse between two round rooms.
  const [choir, reach] = [width * 0.29, width * 0.5];
  out.box(0, -reach * 0.78, choir, reach * 0.62, -3, height * 0.64, patterned(BRICK, MATERIAL.arcade, choir / 3, height * 0.3), null).gable(0, -reach * 0.78, choir, reach * 0.62, height * 0.64, height * 0.1, TILES, BRICK, 0.4);
  apse(out, 0, -reach * 1.08, choir * 0.46, height * 0.42, patterned(BRICK, MATERIAL.arcade, choir * 0.3, height * 0.4));
  for (const s of [-1, 1]) {
    out.round(s * choir * 0.96, -reach * 0.98, -3, height * 0.3, 3.6, 3.6, patterned(BRICK, MATERIAL.windows, 5, 6), 12).round(s * choir * 0.96, -reach * 0.98, height * 0.3, height * 0.38, 3.9, 0.1, TILES, 12);
  }
  // The hall, along the side between the front and the right, and its towers.
  const angle = Math.PI / 8;
  const [c, s] = [Math.cos(angle), Math.sin(angle)];
  const away = width / 2 + narthex / 2 - 0.5;
  const at = (along: number, ahead: number): Spot => [along * c - ahead * s, along * s + ahead * c];
  const half = width * 0.42;
  const hall = [at(-half, away - narthex / 2), at(half, away - narthex / 2), at(half, away + narthex / 2), at(-half, away + narthex / 2)];
  const top = low * 0.55;
  out.prism(hall, -3, top, patterned(BRICK, MATERIAL.arcade, width / 9, top * 0.9), null);
  const ridge = [at(-half, away), at(half, away)] as const;
  out.quad([...hall[2]!, top], [...hall[3]!, top], [...ridge[0], top + 2], [...ridge[1], top + 2], TILES).quad([...hall[0]!, top], [...hall[1]!, top], [...ridge[1], top + 2], [...ridge[0], top + 2], TILES);
  out.triangle([...hall[1]!, top], [...hall[2]!, top], [...ridge[1], top + 2], BRICK).triangle([...hall[3]!, top], [...hall[0]!, top], [...ridge[0], top + 2], BRICK);
  for (const side of [-1, 1]) {
    const [x, y] = at(side * width * 0.27, width / 2 + 0.6);
    const high = side > 0 && belfry ? belfry : height * 0.62;
    out.round(x, y, -3, high, 2.9, 2.9, patterned(BRICK, MATERIAL.windows, 6, 5), 14).round(x, y, high, high + 1.8, 3.2, 0.1, TILES, 14);
  }
}

/**
 * The mausoleum of Theoderic: ten sides of white stone, a smaller storey on them, and one block of stone for its dome, with the
 * twelve lugs that lifted it. `diameter` is that of the lower storey.
 */
export function teodorico(out: Solids, { diameter, height }: Of<'teodorico'>): void {
  const [low, ledge, base] = [height * 0.42, height * 0.74, height * 0.8];
  const lower = ring(0, 0, diameter, 10);
  const side = diameter * 0.325;
  out.prism(lower, -3, low, ISTRIA);
  // A deep niche under an arch on every side, and the door in front.
  lower.forEach((p, i) => {
    const q = lower[(i + 1) % 10]!;
    const mid: Spot = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
    const [ux, uy] = [(q[0] - p[0]) / side, (q[1] - p[1]) / side];
    const [nx, ny] = [uy, -ux];
    const [w, z] = [side * 0.29, low * 0.52];
    const arch: Spot[] = [[-w, 0], [w, 0], [w, z], ...[30, 60, 90, 120, 150].map((a): Spot => [w * Math.cos((a * Math.PI) / 180), z + w * Math.sin((a * Math.PI) / 180)]), [-w, z]];
    const spot = ([u, v]: Spot) => [mid[0] + ux * u + nx * 0.08, mid[1] + uy * u + ny * 0.08, v] as const;
    for (let k = 1; k + 1 < arch.length; k++) out.triangle(spot(arch[0]!), spot(arch[k]!), spot(arch[k + 1]!), { ...DARK, colour: [118, 108, 92] });
  });
  out.prism(ring(0, 0, diameter * 1.02, 10), low - 0.45, low, PLAIN_ISTRIA);
  out.prism(ring(0, 0, diameter * 0.78, 10), low, ledge, patterned(ISTRIA, MATERIAL.recessed, side * 0.36, (ledge - low) * 1.1));
  out.round(0, 0, ledge, base, diameter * 0.4, diameter * 0.41, PLAIN_ISTRIA, 24).disc(0, 0, base, diameter * 0.41, PLAIN_ISTRIA);
  out.box(0, diameter * 0.385, 1.6, 0.6, low, low + 2.9, DARK);
  const r = diameter * 0.4;
  out.round(0, 0, base, base + (height - base) * 0.3, r, r, PLAIN_ISTRIA, 24).dome(0, 0, base + (height - base) * 0.3, r, (height - base) * 0.7, PLAIN_ISTRIA, { sides: 24, rings: 6 });
  for (const [x, y] of circle(0, 0, r * 0.97, 12)) out.box(x, y, 0.9, 0.9, base + (height - base) * 0.2, base + (height - base) * 0.62, PLAIN_ISTRIA);
}

/** A small church in the shape of a cross, with a square tower under a low roof where its arms meet, as the so-called mausoleum of Galla Placidia. */
export function sacello(out: Solids, { width, depth, height, arm = width * 0.42, tower = height * 1.4 }: Of<'sacello'>): void {
  const eaves = height * 0.78;
  const wall = patterned(BRICK, MATERIAL.recessed, arm * 0.5, eaves * 1.1);
  out.box(0, 0, arm, depth, -3, eaves, wall, null).gable(0, 0, arm, depth, eaves, height - eaves, TILES, BRICK, 0.3);
  out.box(0, 0, width, arm, -3, eaves, wall, null).gableAcross(0, 0, width, arm, eaves, height - eaves, TILES, BRICK, 0.3);
  if (tower > height) out.box(0, 0, arm * 1.02, arm * 1.02, 0, tower - arm * 0.16, patterned(BRICK, MATERIAL.windows, arm, height * 0.5), null).hip(0, 0, arm * 1.02, arm * 1.02, tower - arm * 0.16, arm * 0.16, TILES, 0.35);
  out.box(0, depth / 2, arm * 0.26, 0.4, 0, eaves * 0.5, DARK);
}

/** Galleys of the fleet moored side by side, low and long, with a ram at the bow, a row of oars drawn in, and the mast laid up or standing. */
export function liburna(out: Solids, { length, count, spacing }: Of<'liburna'>): void {
  const beam = length * 0.17;
  const hull: Surface = { ...S.wood, colour: [112, 76, 52] };
  const deck: Surface = { ...S.wood, colour: [176, 146, 104] };
  const side = (x: number, share: number, z: number): Point[] =>
    ([[0, -0.5], [0.34, -0.42], [0.5, -0.2], [0.5, 0.22], [0.28, 0.42], [0, 0.5]] as const).map(([across, along]) => [x + across * beam * share, along * length * (0.9 + 0.1 * share), z + (Math.abs(along) > 0.4 ? 1 : 0)] as const);
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * spacing;
    for (const turn of [1, -1]) {
      const [low, high] = [side(x, 0.55 * turn, -2.6), side(x, turn, 1.7)];
      for (let k = 0; k + 1 < low.length; k++) {
        const [a, b, c, d] = [low[k]!, low[k + 1]!, high[k + 1]!, high[k]!];
        if (turn > 0) out.quad(a, b, c, d, hull).quad([x, d[1], 1.5], d, c, [x, c[1], 1.5], deck);
        else out.quad(b, a, d, c, hull).quad(d, [x, d[1], 1.5], [x, c[1], 1.5], c, deck);
      }
      // The oars lie together along the side.
      out.box(x + turn * beam * 0.56, 0, 0.5, length * 0.5, 0.9, 1.3, deck);
    }
    // The stern curls up, and the ram lies at the water.
    out.box(x, -length * 0.49, 0.5, 1.2, 1.5, 4.4, hull).box(x, length * 0.52, 0.8, 2.4, -1.2, -0.2, S.bronze);
    if (i % 3 !== 1) out.round(x, length * 0.06, 1.5, length * 0.42, 0.22, 0.12, hull, 6).box(x, length * 0.06, beam * 2.1, 0.3, length * 0.36, length * 0.38, S.plaster);
  }
}

/** A cooling tower: a shell of concrete drawn in below its top, open to the sky, on slanting legs. */
export function refrigerante(out: Solids, { diameter, height }: Of<'refrigerante'>): void {
  const shell: Surface = { ...S.concrete, material: MATERIAL.plain, colour: [186, 182, 174] };
  const [foot, waist] = [height * 0.07, height * 0.74];
  const radius = (z: number): number => (diameter / 2) * Math.sqrt(0.32 + 0.68 * ((z - waist) / waist) ** 2);
  const steps = 9;
  for (let i = 0; i < steps; i++) {
    const [a, b] = [foot + ((height - foot) * i) / steps, foot + ((height - foot) * (i + 1)) / steps];
    out.round(0, 0, a, b, radius(a), radius(b), shell, 28);
  }
  // The dark throat a little below the rim, and the shade between the legs.
  out.disc(0, 0, height - 1.5, radius(height) * 0.94, S.dark, 28).round(0, 0, -2, foot, radius(0) * 0.9, radius(foot) * 0.9, S.dark, 20);
  for (const [x, y] of circle(0, 0, radius(foot * 0.4), 20)) out.box(x, y, 0.9, 0.9, -2, foot + 0.5, shell);
}
