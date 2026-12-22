// Solids for Siena: its striped cathedral and the nave that was never finished, the town hall with its tower, the shell of
// the Campo, the gates and the fountain houses. landmarks.ts calls them. Sizes are those of the recipes in
// content/siena/landmarks.yaml.

import { MATTONE } from './florence';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [x: number, y: number];

/** White marble, and the dark green one of Prato between it, which looks black. */
const WHITE: Surface = { ...S.marble, colour: [230, 224, 209] };
const GREEN: Surface = { ...S.marble, colour: [74, 80, 76] };
const PINK: Surface = { ...S.marble, colour: [208, 170, 150] };
/** The grey-white limestone of the Montagnola, on ground floors and on the crown of the tower. */
const STONE: Surface = { ...S.travertine, colour: [208, 198, 178] };
const DARK = S.dark;

/** Walls around a ring in courses of white and dark marble, each `course` high. */
function striped(out: Solids, ring: readonly Flat[], low: number, high: number, course = 1.6, top: Surface | null = null): void {
  const count = Math.max(1, Math.round((high - low) / course));
  for (let i = 0; i < count; i++) out.prism(ring, low + ((high - low) * i) / count, low + ((high - low) * (i + 1)) / count, i % 2 ? GREEN : WHITE, i === count - 1 ? top : null);
}

interface Opening {
  /** Metres to the right of the wall's middle. */
  x: number;
  wide: number;
  /** Where its arch begins, and its point. */
  spring: number;
  top: number;
}

/** An upright wall along x, `width` by `thick`, with pointed openings from the ground that one can see through. */
function pierced(out: Solids, x: number, y: number, width: number, thick: number, high: number, openings: readonly Opening[], skin: Surface, { foot = -3, base = 0, cap = skin }: { foot?: number; base?: number; cap?: Surface } = {}): void {
  const steps = 6;
  let from = x - width / 2;
  const solid = (to: number) => {
    if (to - from > 0.05) out.box((from + to) / 2, y, to - from, thick, foot, high, skin, null);
  };
  for (const { x: at, wide, spring, top } of openings) {
    const [left, right] = [x + at - wide / 2, x + at + wide / 2];
    solid(left);
    // Each side of a pointed arch is an arc around a point beyond the other side.
    const curve = (t: number) => spring + (top - spring) * Math.sqrt(Math.max(0, 1 - Math.abs(2 * t - 1) ** 1.8));
    for (let i = 0; i < steps * 2; i++) {
      const [t, u] = [i / (steps * 2), (i + 1) / (steps * 2)];
      const [a, b, za, zb] = [left + wide * t, left + wide * u, curve(t), curve(u)];
      for (const side of [1, -1]) {
        const v = y + (side * thick) / 2;
        const [p, q, zp, zq] = side === 1 ? [b, a, zb, za] : [a, b, za, zb];
        out.quad([p, v, zp], [q, v, zq], [q, v, high], [p, v, high], skin, [[p, zp], [q, zq], [q, high], [p, high]]);
      }
      out.quad([a, y + thick / 2, za], [b, y + thick / 2, zb], [b, y - thick / 2, zb], [a, y - thick / 2, za], skin);
    }
    if (base > 0) out.box(x + at, y, wide, thick, foot, base, skin);
    from = right;
  }
  solid(x + width / 2);
  out.lid(rectangle(x, y, width, thick), high, cap);
}

/** Square merlons along the edge of a flat roof. */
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

/** A roof that slopes to one side, from `high` at x = `inner` down to `low` at `outer`. */
function lean(out: Solids, inner: number, outer: number, back: number, front: number, high: number, low: number, ends: Surface): void {
  const right = outer > inner;
  const [a, b] = right ? [back, front] : [front, back];
  out.quad([outer, a, low], [outer, b, low], [inner, b, high], [inner, a, high], S.tiles);
  for (const y of [back, front]) {
    const [p, q] = (y === front) === right ? [outer, inner] : [inner, outer];
    out.triangle([p, y, low], [q, y, low], [inner, y, high], ends);
  }
}

/**
 * The cathedral, its front ahead: a nave between aisles in stripes, a transept `width` wide, a dome of six sides below and
 * twelve above over the crossing, and the striped bell tower at metres right and ahead of its middle, whose windows grow
 * from storey to storey. `built` leaves out what came later: `dome` has no front, a lower nave and a short choir, `tower` no bell tower either.
 */
export function assunta(out: Solids, { width, depth, height, body, along, across, drum, top, tower, front = true, lantern = true }: Of<'assunta'>): void {
  const middle = along * depth;
  const [nave, low] = [body * 0.42, height * 0.56];
  const wide = (y: number, w: number, d: number) => rectangle(0, y, w, d);
  // The aisles under lean-to roofs, and the nave above them with its row of windows.
  striped(out, wide(0, body, depth), -3, low);
  for (const side of [-1, 1]) lean(out, (side * nave) / 2, (side * body) / 2, -depth / 2, depth / 2, height * 0.68, low, WHITE);
  striped(out, wide(0, nave, depth), low, height * 0.92);
  out.gable(0, 0, nave, depth, height * 0.92, height * 0.1, S.tiles, WHITE, 0.4);
  const bays = Math.round(depth / 9);
  for (let i = 0; i < bays; i++) {
    const y = -depth / 2 + (depth * (i + 0.5)) / bays;
    out.box(0, y, nave + 0.3, 2.2, height * 0.7, height * 0.86, DARK, null);
    out.box(0, y, body + 0.3, 1.8, low * 0.35, low * 0.8, DARK, null);
  }
  // The transept, two bays deep, with a gable at each end.
  const deep = across * 1.05;
  striped(out, wide(middle, width, deep), -3, height * 0.88);
  out.gableAcross(0, middle, width, deep, height * 0.88, height * 0.12, S.tiles, WHITE, 0.4);
  // The drum with its two rows of small columns, the dome under lead, and the lantern of the 17th century.
  const six = circle(0, middle, (across / 2) * 1.08, 6);
  out.prism(six, height * 0.8, drum * 0.8, WHITE, S.lead);
  const row = (z0: number, z1: number, r: number) => out.round(0, middle, z0, z1, r, r, patterned(WHITE, MATERIAL.arcade, 1.7, z1 - z0), 12).disc(0, middle, z1, r, STONE, 12);
  row(drum * 0.8, drum * 0.9, (across / 2) * 1.02);
  row(drum * 0.9, drum, (across / 2) * 0.94);
  const rise = (top - drum) * (lantern ? 0.62 : 0.9);
  out.dome(0, middle, drum, (across / 2) * 0.92, rise, S.lead, { sides: 12, rings: 6, open: across * 0.06 });
  if (lantern) {
    out.round(0, middle, drum + rise - 0.6, top - (top - drum) * 0.14, across * 0.075, across * 0.075, patterned(WHITE, MATERIAL.arcade, 1.2, (top - drum) * 0.2), 10);
    out.dome(0, middle, top - (top - drum) * 0.14, across * 0.085, (top - drum) * 0.1, S.lead, { sides: 10, rings: 3 }).round(0, middle, top - (top - drum) * 0.05, top, 0.35, 0.1, S.gold, 6);
  }
  if (front) {
    // The front: three deep doors under round arches, the great round window, three pointed gables and pinnacles.
    const y = depth / 2 + 1;
    out.box(0, y, body * 1.04, 2.4, -3, height * 0.44, WHITE);
    out.box(0, y, body * 1.05, 2.7, height * 0.44, height * 0.48, GREEN);
    for (const x of [-0.33, 0, 0.33]) {
      out.box(x * body, y + 0.2, body * 0.2, 2.4, 0, height * 0.2, PINK).box(x * body, y + 0.35, body * 0.11, 2.4, 0, height * 0.17, DARK);
      out.gable(x * body, y + 0.2, body * 0.24, 2.6, height * 0.26, height * 0.17, WHITE, PINK, 0.05);
    }
    out.box(0, y, nave * 1.2, 2, height * 0.48, height * 0.96, WHITE);
    for (const side of [-1, 1]) {
      out.box((side * (body + nave)) / 4, y, (body - nave) / 2, 2, height * 0.48, height * 0.66, patterned(WHITE, MATERIAL.arcade, 1.8, height * 0.12), WHITE);
      out.gable((side * (body + nave)) / 4, y, (body - nave) / 2, 2, height * 0.66, height * 0.2, WHITE, PINK, 0.05);
    }
    const ring = (r: number, off: number, skin: Surface) => {
      const points = circle(0, 0, r, 16).map(([u, v]) => [-u, y + off, height * 0.72 + v] as const);
      for (let k = 1; k + 1 < points.length; k++) out.triangle(points[0]!, points[k]!, points[k + 1]!, skin);
    };
    ring(nave * 0.34, 1.05, PINK);
    ring(nave * 0.28, 1.1, DARK);
    out.gable(0, y, nave * 1.2, 2, height * 0.96, height * 0.26, WHITE, PINK, 0.05);
    for (const x of [-0.5, -0.25, 0.25, 0.5]) {
      const high = height * (Math.abs(x) > 0.4 ? 0.74 : 1.02);
      out.box(x * body * 1.02, y + 0.2, 2.6, 2.8, -3, high, WHITE, null).round(x * body * 1.02, y + 0.2, high, high + 6, 1.4, 0.1, WHITE, 8);
    }
  }
  if (tower) belltower(out, tower.at, tower.side, tower.height, tower.top);
}

/** The bell tower in stripes: six storeys with one more window in each, a pyramid of eight sides, and small ones on its corners. */
function belltower(out: Solids, [x, y]: Flat, side: number, height: number, top: number): void {
  striped(out, rectangle(x, y, side, side), -3, height, 1.7, STONE);
  for (let i = 0; i < 6; i++) {
    const [low, storey] = [height * (0.4 + i * 0.1), height * 0.075];
    const wide = (side * 0.86 * (i + 1)) / 6.4;
    for (const [w, d] of [[wide, side + 0.3], [side + 0.3, wide]] as const) out.box(x, y, w, d, low, low + storey, DARK, null);
    // The small columns between the windows.
    for (let k = 1; k <= i; k++) {
      const at = -wide / 2 + (wide * k) / (i + 1);
      out.box(x + at, y, 0.3, side + 0.6, low, low + storey, WHITE, null).box(x, y + at, side + 0.6, 0.3, low, low + storey, WHITE, null);
    }
  }
  out.round(x, y, height, top, side * 0.42, 0.1, STONE, 8);
  for (const [u, v] of rectangle(x, y, side * 0.84, side * 0.84)) out.round(u, v, height, height + (top - height) * 0.5, side * 0.08, 0.05, WHITE, 6);
}

/**
 * The new nave that was given up: the tall front wall ahead with its great open window, the arcade of one aisle in striped
 * marble on its left, roofed where it is `closed`, and the bases of the other row on its right.
 */
export function nuovo(out: Solids, { width, depth, height, aisle, bays, closed = false, built = 1 }: Of<'nuovo'>): void {
  const high = height * built;
  const y = depth / 2 - 1.5;
  const nave = width - 2 * aisle;
  if (built >= 0.6) {
    // The front wall over the nave and that aisle.
    pierced(out, -aisle / 2, y, nave + aisle, 3, high, [{ x: aisle / 2, wide: nave * 0.42, spring: high * 0.62, top: high * 0.86 }], MATTONE, { base: height * 0.42, cap: STONE });
    out.box(0, y + 1.6, nave * 0.3, 0.5, 0, height * 0.24, WHITE).box(0, y + 1.8, nave * 0.2, 0.5, 0, height * 0.2, DARK);
    out.box(-nave / 2, y, 3.4, 4, -3, high, WHITE);
  }
  const step = (depth - 3) / bays;
  const row = aisle - width / 2;
  const arch = height * 0.5;
  for (let i = 0; i <= bays; i++) {
    const at = -depth / 2 + step * i;
    striped(out, rectangle(row, at, 1.9, 1.9), -3, arch * 0.7, 1.2, WHITE);
    // What was begun of the other row of pillars.
    if (built < 1 || i % 2 === 0) out.box(-row, at, 2.2, 2.2, -3, 1.2, STONE);
  }
  // The wall over the arches, drawn along y.
  const curve = (t: number) => arch * (0.7 + 0.24 * Math.sqrt(Math.max(0, 1 - (2 * t - 1) ** 2)));
  for (let i = 0; i < bays; i++) for (let k = 0; k < 8; k++) {
    const [t, u] = [k / 8, (k + 1) / 8];
    const [a, b] = [-depth / 2 + step * (i + t), -depth / 2 + step * (i + u)];
    for (const side of [1, -1]) {
      const x = row + side * 0.7;
      const [p, q, zp, zq] = side === 1 ? [a, b, curve(t), curve(u)] : [b, a, curve(u), curve(t)];
      out.quad([x, p, zp], [x, q, zq], [x, q, arch * 1.12], [x, p, arch * 1.12], WHITE, [[p, zp], [q, zq], [q, arch], [p, arch]]);
    }
    out.quad([row - 0.7, a, curve(t)], [row - 0.7, b, curve(u)], [row + 0.7, b, curve(u)], [row + 0.7, a, curve(t)], GREEN);
  }
  out.lid(rectangle(row, -1.5, 1.4, depth - 3), arch * 1.12, WHITE);
  // The aisle behind it, walled in and used as rooms.
  const wall = patterned(MATTONE, MATERIAL.windows, 7, arch * 0.5);
  if (closed) {
    out.box(row - aisle / 2, -1.5, aisle, depth - 3, -3, arch * 1.02, wall, null);
    lean(out, row, -width / 2, -depth / 2, depth / 2 - 3, arch * 1.3, arch * 1.02, MATTONE);
  } else out.box(0.6 - width / 2, -1.5, 1.2, depth - 3, -3, arch * 0.9, wall);
}

/**
 * The town hall: stone below with a row of pointed arches, brick above with rows of windows of three lights, and merlons. The
 * middle `centre` wide stands up to `height`, with a small belfry of two arches, and the wings up to `wings`.
 */
export function pubblico(out: Solids, { width, depth, height, centre, wings }: Of<'pubblico'>): void {
  const stone = height * 0.21;
  const floors = (from: number, to: number, x: number, wide: number) => {
    // Pointed windows of three lights, dark, framed in stone.
    const rows = Math.max(1, Math.round((to - from) / (height * 0.24)));
    const count = Math.max(2, Math.round(wide / 5.6));
    for (let r = 0; r < rows; r++) {
      const low = from + ((to - from) * (r + 0.24)) / rows;
      const high = low + ((to - from) * 0.5) / rows;
      for (let k = 0; k < count; k++) {
        const at = x - wide / 2 + (wide * (k + 0.5)) / count;
        out.box(at, 0, 3, depth + 0.25, low, high, DARK, null).box(at, 0, 3.5, depth + 0.3, high, high + 0.5, STONE);
        for (const s of [-0.5, 0.5]) out.box(at + s, 0, 0.22, depth + 0.4, low, high, WHITE, null);
      }
    }
  };
  const arches = (x: number, wide: number) => {
    const count = Math.max(2, Math.round(wide / 5.6));
    for (let k = 0; k < count; k++) {
      const at = x - wide / 2 + (wide * (k + 0.5)) / count;
      out.box(at, depth / 2 + 0.05, 2.6, 0.3, 0, stone * 0.56, DARK);
      out.gable(at, depth / 2 + 0.05, 2.6, 0.3, stone * 0.56, stone * 0.22, DARK, DARK, 0);
    }
  };
  const side = (width - centre) / 2;
  for (const s of [-1, 1]) {
    const x = (s * (centre + side)) / 2;
    out.box(x, 0, side, depth, -3, stone, STONE, null).box(x, 0, side, depth, stone, wings, MATTONE, S.tiles);
    floors(stone, wings, x, side);
    arches(x, side);
    merlons(out, x, 0, side, depth, wings, MATTONE, 1.3);
  }
  out.box(0, 0.4, centre, depth, -3, stone, STONE, null).box(0, 0.4, centre, depth, stone, height, MATTONE, S.tiles);
  floors(stone, height, 0, centre);
  arches(0, centre);
  merlons(out, 0, 0.4, centre, depth, height, MATTONE, 1.4);
  for (const s of [-1, 1]) out.box((s * (centre - 3)) / 2, depth / 2 - 1.4, 3, 3, height, height * 1.12, MATTONE, S.tiles);
  // The coat of arms of Christ, a round disc of copper.
  const disc = circle(0, 0, 2.2, 14).map(([u, v]) => [-u, depth / 2 + 0.75, height * 0.87 + v] as const);
  for (let k = 1; k + 1 < disc.length; k++) out.triangle(disc[0]!, disc[k]!, disc[k + 1]!, S.gold);
}

/**
 * The Torre del Mangia: a plain shaft of brick `side` wide, a crown of white stone that stands out on brackets from `height`,
 * a smaller storey for the bells under a frame of iron up to `top`. `bare` is the shaft before its crown.
 */
export function mangia(out: Solids, { side, height, top, bare = false }: Of<'mangia'>): void {
  out.box(0, 0, side, side, -3, height, patterned(MATTONE, MATERIAL.windows, side, height * 0.12), S.paving);
  if (bare) return;
  const crown = (top - height) * 0.46;
  for (let i = 0; i < 4; i++) {
    const out_ = side + ((i + 1) * side * 0.4) / 4;
    out.box(0, 0, out_, out_, height + (crown * 0.45 * i) / 4, height + (crown * 0.45 * (i + 1)) / 4, STONE);
  }
  const wide = side * 1.4;
  out.box(0, 0, wide, wide, height + crown * 0.45, height + crown * 0.82, STONE, S.paving);
  merlons(out, 0, 0, wide, wide, height + crown * 0.82, STONE, 1.2);
  // The belfry: four piers of white stone with an arch on each side, and its own merlons.
  const [low, high] = [height + crown * 0.82, height + (top - height) * 0.76];
  const cell = side * 0.86;
  for (const [x, y] of rectangle(0, 0, cell * 0.74, cell * 0.74)) out.box(x, y, cell * 0.26, cell * 0.26, low, high, STONE);
  out.box(0, 0, cell * 1.12, cell * 1.12, high - (high - low) * 0.26, high, STONE);
  merlons(out, 0, 0, cell * 1.12, cell * 1.12, high, STONE, 0.9);
  // The great bell in its frame.
  for (const [x, y] of rectangle(0, 0, 2, 2)) out.box(x, y, 0.2, 0.2, high, top, DARK);
  out.round(0, 0, high + (top - high) * 0.15, high + (top - high) * 0.8, 1.2, 0.5, S.bronze, 10).box(0, 0, 2.2, 2.2, top - 0.3, top, DARK);
}

/**
 * The shell of the Campo: `rays` run from its foot by the town hall to its rim, each a row of points at metres east and north of
 * its place and above it, which the pipeline takes from the ground. Red brick between them, and a strip of pale stone on each.
 */
export function conca(out: Solids, { rays }: Of<'conca'>): void {
  const lift = 0.35;
  const up = (p: readonly [number, number, number], more = 0) => [p[0], p[1], p[2] + lift + more] as const;
  // Whichever way the rays run, the floor looks up.
  const floor = (a: readonly [number, number, number], b: readonly [number, number, number], c: readonly [number, number, number], d: readonly [number, number, number], skin: Surface) => {
    const turn = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]);
    if (turn > 0) out.quad(a, b, c, d, skin);
    else out.quad(a, d, c, b, skin);
  };
  const brick: Surface = { ...S.paving, colour: [178, 118, 92] };
  const pale: Surface = { ...S.travertine, colour: [214, 204, 184] };
  rays.forEach((ray, i) => {
    const next = rays[i + 1];
    ray.forEach((p, k) => {
      const q = ray[k + 1];
      if (!q) return;
      if (next) floor(up(p), up(q), up(next[k + 1]!), up(next[k]!), brick);
      const length = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
      const [nx, ny] = [(-(q[1] - p[1]) / length) * 0.35, ((q[0] - p[0]) / length) * 0.35];
      floor(up([p[0] - nx, p[1] - ny, p[2]], 0.08), up([q[0] - nx, q[1] - ny, q[2]], 0.08), up([q[0] + nx, q[1] + ny, q[2]], 0.08), up([p[0] + nx, p[1] + ny, p[2]], 0.08), pale);
    });
  });
}

/**
 * A gate of the city walls in brick: a tower `width` wide with a pointed way through it, under merlons. `fore` is the outer gate:
 * metres ahead, and its height, with walls around the yard between the two.
 */
export function portone(out: Solids, { width, depth, height, way = 4.4, fore, plain = false }: Of<'portone'>): void {
  const gate = (y: number, wide: number, deep: number, high: number) => {
    pierced(out, 0, y, wide, deep, high, [{ x: 0, wide: way, spring: Math.min(high * 0.5, way * 1.1), top: Math.min(high * 0.74, way * 1.75) }], MATTONE, { cap: S.paving });
    if (!plain) merlons(out, 0, y, wide, deep, high, MATTONE, 1.2);
    // A taller blind arch over the way, as a painting's frame.
    const frame = Math.min(high * 0.82, way * 2.3);
    for (const side of [-1, 1]) out.box(side * way * 0.72, y + deep / 2 + 0.15, 0.5, 0.4, 0, frame, STONE);
    out.box(0, y + deep / 2 + 0.15, way * 1.6, 0.4, frame, frame + 0.5, STONE);
  };
  gate(0, width, depth, height);
  if (!fore) return;
  const [ahead, high] = fore;
  const thick = 1.8;
  gate(ahead, width * 0.94, 3, high);
  for (const side of [-1, 1]) {
    const x = side * (width * 0.47 - thick / 2);
    out.box(x, ahead / 2, thick, ahead, -3, high * 0.8, MATTONE);
    for (let y = depth / 2 + 1.5; y < ahead - 2; y += 2.6) out.box(x + side * 0.5, y, 0.8, 1.3, high * 0.8, high * 0.8 + 1.6, MATTONE);
  }
}

/** A fountain house: pointed arches on its front, a pool under vaults behind them, a flat roof, and merlons where it has them. */
export function fonte(out: Solids, { width, depth, height, arches, merlons: crowned = false, stone = false }: Of<'fonte'>): void {
  const skin = stone ? { ...STONE, material: MATERIAL.blocks } : MATTONE;
  const pitch = width / arches;
  const open = Array.from({ length: arches }, (_, i) => ({ x: (i - (arches - 1) / 2) * pitch, wide: pitch * 0.72, spring: height * 0.42, top: height * 0.74 }));
  pierced(out, 0, depth / 2 - 0.7, width, 1.4, height, open, skin, { base: 0.9 });
  out.box(0, -depth / 2 + 0.6, width, 1.2, -3, height, skin);
  for (const side of [-1, 1]) out.box((side * (width - 1.2)) / 2, 0, 1.2, depth, -3, height, skin);
  out.lid(rectangle(0, 0, width - 2, depth - 2), 0.6, S.water);
  // The roof is a terrace. Its underside is the vault, seen from below.
  out.lid(rectangle(0, 0, width, depth), height, S.paving);
  out.lid([...rectangle(0, 0, width - 2, depth - 2)].reverse(), height * 0.8, DARK);
  if (crowned) merlons(out, 0, 0, width, depth, height, skin, 1.1);
}
