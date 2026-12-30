// Solids for the stepped buildings of Caral and the Supe valley: platforms in terraces behind plastered walls of stone, a wide
// stair up the front, rooms on top, courts between walls, and the round plaza sunk into the ground before many of them.
// landmarks.ts calls them. Sizes are those of the recipe in content/caral/landmarks.yaml, and every height counts from the
// ground, in which the pipeline digs a hole for the plaza's floor (atlas/derivations/caral/mounds.py).

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { dice, rectangle, type Solids } from './solids';

type Supe = Extract<Shape, { kind: 'supe' }>;
type Flat = readonly [number, number];

const tone = (material: Surface['material'], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** The coats of clay paint, one after the other through the centuries: white, then yellow, red and grey. */
const COATS = {
  white: tone(MATERIAL.plain, [226, 216, 194]),
  yellow: tone(MATERIAL.plain, [212, 182, 118]),
  red: tone(MATERIAL.plain, [176, 104, 76]),
  grey: tone(MATERIAL.plain, [168, 160, 146]),
} as const;
const FLOOR = tone(MATERIAL.plain, [210, 194, 160]);
/** Mats and cane over poles of willow, and walls of cane with clay on it. */
const MATS = tone(MATERIAL.thatch, [184, 160, 114]);
const CANE = tone(MATERIAL.blocks, [196, 172, 126]);
/** The bare stone of walls that were dug out, their fill, and the sand and rubble over ruins. */
const STONE = tone(MATERIAL.blocks, [172, 152, 122]);
const FILL = tone(MATERIAL.plain, [182, 162, 130]);
const RUBBLE = tone(MATERIAL.sand, [178, 156, 122]);
const SAND = tone(MATERIAL.sand, [190, 168, 128]);
const MONOLITH = tone(MATERIAL.plain, [138, 126, 110]);
const HEARTH = tone(MATERIAL.plain, [84, 72, 60]);

/** How far each terrace stands back behind the one below it, in metres. */
const setback = (w: number, d: number, steps: number) => Math.min(3.4, (Math.min(w, d) * 0.3) / steps);
/** How far a stair runs for each metre it climbs. */
const RUN = 1.35;
/** Half the width of the ways down into a round plaza. */
const GAP = 1.5;

/** A block whose sides lean in by `lean` metres. */
function terrace(out: Solids, x: number, y: number, w: number, d: number, low: number, high: number, lean: number, side: Surface, top: Surface): void {
  const [foot, head] = [rectangle(x, y, w, d), rectangle(x, y, w - 2 * lean, d - 2 * lean)];
  foot.forEach((a, i) => {
    const j = (i + 1) % 4;
    const [b, c, e] = [foot[j]!, head[j]!, head[i]!];
    const long = Math.hypot(b[0] - a[0], b[1] - a[1]);
    out.quad([a[0], a[1], low], [b[0], b[1], low], [c[0], c[1], high], [e[0], e[1], high], side, [[0, 0], [long, 0], [long, high - low], [0, high - low]]);
  });
  out.lid(head, high, top);
}

/** A flight of steps `wide` across that comes down the front from `top` at `y`, and where its foot is. */
function flight(out: Solids, x: number, y: number, wide: number, top: number, run: number, side: Surface, tread: Surface): void {
  const steps = Math.max(2, Math.min(24, Math.round(top / 0.6)));
  const deep = run / steps;
  for (let i = 0; i < steps; i++) out.box(x, y + deep * (i + 0.5), wide, deep, -2, (top * (steps - i)) / (steps + 0.5), side, tread);
}

/** Walls around a room with a doorway in the front. */
function room(out: Solids, x: number, y: number, w: number, d: number, low: number, high: number, wall: Surface, door = 1.6, thick = 0.6): void {
  out.box(x, y - d / 2 + thick / 2, w, thick, low, high, wall);
  for (const s of [-1, 1]) {
    out.box(x + s * (w - thick) / 2, y, thick, d - 2 * thick, low, high, wall);
    const part = (w - door) / 2;
    if (part > 0.2) out.box(x + s * (door + part) / 2, y + d / 2 - thick / 2, part, thick, low, high, wall);
  }
}

/** The rooms on top of a platform: a hall open to the sky at the head of the stair, a fire in its floor, and smaller rooms behind and beside it. */
function crown(out: Solids, x: number, y: number, w: number, d: number, z: number, look: Look, wall: Surface, random: () => number): void {
  if (w < 7 || d < 6) return;
  const [open, cane] = [look === 'floor', look === 'early'];
  const [side, high] = open ? [STONE, 0.9] : cane ? [CANE, 2.1] : [wall, 2.3];
  const [hw, hd] = [Math.min(w * 0.44, 18), Math.min(d * 0.5, 14)];
  const front = y + d / 2 - 0.8 - hd / 2;
  room(out, x, front, hw, hd, z, z + high * 0.8, side, Math.min(3, hw * 0.3));
  if (hw > 6 && hd > 5) {
    // A low bench along the back of the hall, and the hearth.
    out.box(x, front - hd / 2 + 1.3, hw - 1.6, 1.2, z, z + 0.45, side, FLOOR);
    out.box(x, front + hd * 0.1, 1.1, 1.1, z, z + 0.08, HEARTH);
  }
  const lots: [number, number, number, number][] = [];
  const back = d - hd - 2.2;
  const across = Math.max(1, Math.round(w / 9));
  if (back > 3) for (let i = 0; i < across; i++) lots.push([x - w / 2 + ((i + 0.5) * w) / across, y - d / 2 + 0.6 + back / 2, w / across - 0.6, back]);
  const beside = (w - hw) / 2 - 1.4;
  if (beside > 3) for (const s of [-1, 1]) lots.push([x + s * (hw / 2 + 0.8 + beside / 2), front - 0.6, beside, hd - 1.2]);
  for (const [rx, ry, rw, rd] of lots) {
    if (random() < 0.12) continue;
    const top = z + high * (0.85 + random() * 0.25);
    room(out, rx, ry, rw, rd, z, top, side, 1.2, 0.5);
    if (!open && random() < 0.75) out.box(rx, ry, rw + 0.4, rd + 0.4, top, top + 0.18, MATS);
  }
}

/** A mound that sand and fallen walls made of a platform: rounded corners, uneven sides, and a trace of its terraces. */
function mound(out: Solids, x: number, y: number, w: number, d: number, top: number, random: () => number): void {
  const round = 40;
  const spread = Math.min(4, top * 0.35);
  const wobble = Array.from({ length: round }, () => random() - 0.5);
  const smooth = wobble.map((v, i) => (v + wobble[(i + 1) % round]! + wobble[(i + round - 1) % round]!) / 2);
  const profile: readonly (readonly [inset: number, high: number])[] = [[-spread - 2, -2.5], [-spread, 0.02], [0, 0.3], [0.16, 0.42], [0.22, 0.66], [0.42, 0.76], [0.5, 0.94], [0.8, 1]];
  const rings = profile.map(([inset, high], k) => Array.from({ length: round }, (_, i) => {
    const a = ((i + 0.5) * 2 * Math.PI) / round;
    const [c, s] = [Math.cos(a), Math.sin(a)];
    // A square with rounded corners.
    const out_ = 1 / (Math.abs(c) ** 4.5 + Math.abs(s) ** 4.5) ** (1 / 4.5);
    const [hw, hd] = [w / 2, d / 2].map((half) => (k < 2 ? half - inset : half * (1 - inset))) as [number, number];
    // The top is flat and even, or the creases of its triangles would meet in a star.
    const calm = k < 6 ? 1 : 0;
    const bent = 1 + smooth[i]! * 0.13 * calm;
    const z = high < 0 ? high : top * high * (1 + smooth[i]! * 0.07 * calm);
    return [x + c * out_ * hw * bent, y + s * out_ * hd * bent, z] as const;
  }));
  for (let k = 0; k + 1 < rings.length; k++) {
    for (let i = 0; i < round; i++) {
      const j = (i + 1) % round;
      out.quad(rings[k]![i]!, rings[k]![j]!, rings[k + 1]![j]!, rings[k + 1]![i]!, k % 2 ? RUBBLE : SAND);
    }
  }
  const last = rings.at(-1)!;
  const middle = [x, y, top] as const;
  for (let i = 0; i < round; i++) out.triangle(last[i]!, last[(i + 1) % round]!, middle, SAND);
}

/**
 * The round plaza: a ring of masonry between two walls that stands `rise` above the ground, its floor `deep` below it, with a
 * stair on the side of the building and another across from it. Tall stones may stand beside the stairs, and `seats` are the
 * rows on the inside of the ring where people sat.
 */
function plaza(out: Solids, [x, y, outer, inner, deep, rise]: NonNullable<Supe['plaza']>, look: Look, wall: Surface, stones: number, seats: number): void {
  const [R, r] = [outer / 2, inner / 2];
  const at = (radius: number, a: number): Flat => [x + Math.cos(a) * radius, y + Math.sin(a) * radius];
  if (look === 'ruin') {
    // Sand has filled it, and a low bank shows where the ring was.
    const n = 32;
    const ring = (radius: number) => Array.from({ length: n }, (_, i) => at(radius * (1 + 0.02 * Math.sin(i * 2.7)), (i * 2 * Math.PI) / n));
    const bank: readonly (readonly [number, number])[] = [[R + 2, -0.6], [R - 0.5, rise * 0.45], [r + 1.5, rise * 0.5], [r - 2, -0.25], [r * 0.4, -0.45]];
    for (let k = 0; k + 1 < bank.length; k++) {
      const [a, b] = [ring(bank[k]![0]), ring(bank[k + 1]![0])];
      a.forEach((p, i) => {
        const j = (i + 1) % n;
        out.quad([...p, bank[k]![1]], [...a[j]!, bank[k]![1]], [...b[j]!, bank[k + 1]![1]], [...b[i]!, bank[k + 1]![1]], k === 1 ? RUBBLE : SAND);
      });
    }
    out.lid(ring(r * 0.4), -0.45, SAND);
    return;
  }
  const [side, top] = look === 'floor' ? [STONE, FILL] : [wall, FLOOR];
  const half = [Math.asin(Math.min(0.9, GAP / R)), Math.asin(Math.min(0.9, GAP / r))] as const;
  const parts = 20;
  const rows = Math.max(0, seats);
  // The inner wall as one step or, with seats, as several.
  const steps: [radius: number, z: number][] = rows ? Array.from({ length: rows }, (_, i) => [r + i * 0.9, -deep + ((i + 1) * (deep + rise)) / rows]) : [[r, rise]];
  for (const turn of [0, Math.PI]) {
    // From the stair at the back, which is a quarter turn behind x, around to the one at the front.
    const from = turn - Math.PI / 2;
    const span = (i: number, gap: number) => from + gap + ((Math.PI - 2 * gap) * i) / parts;
    for (let i = 0; i < parts; i++) {
      const [oa, ob] = [at(R, span(i, half[0])), at(R, span(i + 1, half[0]))];
      out.quad([...oa, -2], [...ob, -2], [...ob, rise], [...oa, rise], side);
      let low = -deep - 0.4;
      steps.forEach(([radius, z], k) => {
        const gap = Math.asin(Math.min(0.9, GAP / radius));
        const [a, b] = [at(radius, span(i, gap)), at(radius, span(i + 1, gap))];
        out.quad([...b, low], [...a, low], [...a, z], [...b, z], side);
        const next = steps[k + 1]?.[0];
        const wide = next === undefined ? half[0] : Math.asin(Math.min(0.9, GAP / next));
        const [c, d] = [at(next ?? R, span(i, wide)), at(next ?? R, span(i + 1, wide))];
        out.quad([...a, z], [...c, z], [...d, z], [...b, z], top);
        low = z;
      });
    }
  }
  out.lid(Array.from({ length: 40 }, (_, i) => at(r + 0.1, (i * Math.PI) / 20)), -deep, top);
  for (const s of [-1, 1]) {
    // The way through the ring, between two cheeks, and its steps down to the floor.
    for (const e of [-1, 1]) {
      const [p, q] = [[x + e * GAP, y + s * R] as const, [x + e * GAP, y + s * (r - 0.2)] as const];
      const [a, b] = e * s > 0 ? [q, p] : [p, q];
      out.quad([...b, -deep - 0.4], [...a, -deep - 0.4], [...a, rise], [...b, rise], side);
    }
    const n = Math.max(3, Math.round(deep / 0.35));
    for (let i = 0; i < n; i++) {
      const long = (R - r) / n;
      out.box(x, y + s * (R - long * (i + 0.5)), 2 * GAP, long, -deep - 0.4, 0.05 - (deep * i) / n, side, top);
    }
    if (stones) for (const e of [-1, 1]) out.box(x + e * (GAP + 0.7), y + s * (r + 0.9), 0.75, 0.55, 0, rise + stones, MONOLITH);
  }
}

/**
 * A building of `parts`, each with its middle to the right and ahead of the landmark's, its width, depth and top, and into how
 * many terraces it is cut; without them it is one platform of the building's own size. The `stairs` (x, y of the top, width,
 * top) climb the front, a `run` of their own or as steep as usual. `rooms` stand on the parts whose numbers it names, else on
 * the highest. `walls` close courts (x, y, width, depth, height). `early` has rooms of poles and cane, `floor` is a building
 * dug out and mended, its walls of bare stone, and `ruin` a mound of sand and rubble.
 */
export function supe(out: Solids, shape: Supe, look: Look, seed = 0): void {
  const { width, depth, height, stairs = [], walls = [], paint = 'white', stones = 0, seats = 0 } = shape;
  const parts = shape.parts ?? [[0, 0, width, depth, height, 3] as const];
  const highest = parts.reduce((best, p, i) => (p[4] > parts[best]![4] ? i : best), 0);
  const rooms = shape.rooms ?? (parts.length ? [highest] : []);
  const random = dice(seed + 29);
  const [ruin, open] = [look === 'ruin', look === 'floor'];
  const coat = open ? STONE : COATS[paint];
  parts.forEach(([x, y, w, d, top, steps = 3], i) => {
    // Sand covers the small parts together with the large ones they lean on.
    if (ruin && parts.length > 1 && Math.min(w, d) < 9) return;
    if (ruin) return mound(out, x, y, w, d, top * 0.94, random);
    const back = setback(w, d, steps);
    for (let k = 0; k < steps; k++) {
      const [low, high] = [k ? (top * k) / steps : -4, (top * (k + 1)) / steps];
      terrace(out, x, y, w - 2 * back * k, d - 2 * back * k, low, high, Math.min(0.5, (high - low) * 0.09), coat, open ? FILL : FLOOR);
    }
    if (rooms.includes(i)) crown(out, x, y, w - 2 * back * (steps - 1) - 2.4, d - 2 * back * (steps - 1) - 2.4, top, look, coat, random);
  });
  if (!ruin) for (const [x, y, wide, top, run = top * RUN] of stairs) flight(out, x, y, wide, top, run, coat, open ? FILL : FLOOR);
  for (const [x, y, w, d, high] of walls) {
    if (ruin) {
      // The foot of the wall as a low bank.
      for (const s of [-1, 1]) {
        terrace(out, x, y + (s * d) / 2, w + 2, 2.4, -1, high * 0.3, high * 0.25, SAND, SAND);
        terrace(out, x + (s * w) / 2, y, 2.4, d, -1, high * 0.3, high * 0.25, SAND, SAND);
      }
    } else room(out, x, y, w, d, -2, open ? high * 0.6 : high, coat, 4, 0.9);
  }
  if (shape.plaza) plaza(out, shape.plaza, look, coat, stones, seats);
}
