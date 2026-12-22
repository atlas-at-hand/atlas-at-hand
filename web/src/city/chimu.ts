// Solids for the buildings of the Moche and the Chimú at Chan Chan: the walled palaces (ciudadela), the stepped platforms of
// adobe with their ramps, walls and painted fronts (huaca), and the boats of reed that fishermen stand up on the beach
// (caballitos). landmarks.ts calls them. Sizes are those of the recipe in content/chan_chan/landmarks.yaml, and every height
// counts from the ground.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];
type Rect = readonly [x: number, y: number, width: number, depth: number];

const tone = (material: Surface['material'], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** Walls of adobe plastered with mud, the paler floors, roofs of mats and earth, and thatch. */
const CLAY = tone(MATERIAL.plain, [206, 178, 136]);
const FLOOR = tone(MATERIAL.plain, [222, 202, 164]);
const ROOF = tone(MATERIAL.thatch, [178, 150, 106]);
/** Nets, fish and waves cut in the plaster at the foot of a court's walls. */
const RELIEF = tone(MATERIAL.carved, [224, 200, 158], 1.2);
/** The worn adobe of ruins, the earth between them, and sand. */
const WORN = tone(MATERIAL.plain, [176, 150, 114]);
const EARTH = tone(MATERIAL.sand, [190, 168, 130]);
const PIT = tone(MATERIAL.plain, [120, 98, 72]);
const REEDS = tone(MATERIAL.thatch, [192, 164, 104]);
const SHEET = tone(MATERIAL.plain, [226, 222, 210]);
/** The colours of the Moche's fronts, a different one on each step, and the white and ochre of the Chimú's. */
const PAINT: Record<'moche' | 'chimu', readonly Surface[]> = {
  moche: [tone(MATERIAL.plain, [172, 74, 52]), tone(MATERIAL.plain, [226, 214, 190]), tone(MATERIAL.plain, [208, 156, 74])],
  chimu: [tone(MATERIAL.carved, [226, 212, 182], 1.6), tone(MATERIAL.carved, [208, 170, 112], 1.6)],
};

/** A wall between two points that narrows from `foot` metres at the ground to `head` at its top. */
function batter(out: Solids, a: Flat, b: Flat, low: number, high: number, foot: number, head: number, side: Surface, top: Surface = side): void {
  const long = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (long < 0.3 || high <= low) return;
  const [nx, ny] = [(b[1] - a[1]) / long, -(b[0] - a[0]) / long];
  const at = (p: Flat, off: number, z: number) => [p[0] + nx * off, p[1] + ny * off, z] as const;
  const [f, h] = [foot / 2, head / 2];
  out.quad(at(a, f, low), at(b, f, low), at(b, h, high), at(a, h, high), side);
  out.quad(at(b, -f, low), at(a, -f, low), at(a, -h, high), at(b, -h, high), side);
  out.quad(at(a, h, high), at(b, h, high), at(b, -h, high), at(a, -h, high), top);
  out.quad(at(b, f, low), at(b, -f, low), at(b, -h, high), at(b, h, high), side);
  out.quad(at(a, -f, low), at(a, f, low), at(a, h, high), at(a, -h, high), side);
}

/** The same wall with a doorway `wide` across at the share `at` of its length. */
function doored(out: Solids, a: Flat, b: Flat, at: number, wide: number, low: number, high: number, foot: number, head: number, side: Surface): void {
  const long = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const point = (s: number): Flat => [a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s];
  batter(out, a, point(Math.max(0, at - wide / 2 / long)), low, high, foot, head, side);
  batter(out, point(Math.min(1, at + wide / 2 / long)), b, low, high, foot, head, side);
}

/** A broken wall: stretches of about 24 metres, each left to a height of its own around the share `rest`, a few of them gone. */
function broken(out: Solids, a: Flat, b: Flat, high: number, foot: number, rest: number, random: () => number): void {
  const long = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const parts = Math.max(1, Math.round(long / 24));
  for (let i = 0; i < parts; i++) {
    const point = (s: number): Flat => [a[0] + ((b[0] - a[0]) * s) / parts, a[1] + ((b[1] - a[1]) * s) / parts];
    const gone = random() < 0.12 * (1.4 - rest);
    const top = gone ? 0.8 : high * Math.min(1, rest * (0.7 + random() * 0.6));
    batter(out, point(i), point(i + 1), -4, top, foot * 1.25, foot * 0.3, WORN);
  }
}

/** A slope of earth `wide` across that climbs from `low` to `high` over `run` metres along y, its top at `y`. */
function slope(out: Solids, x: number, y: number, wide: number, run: number, low: number, high: number, side: Surface, top: Surface): void {
  const [l, r, end] = [x - wide / 2, x + wide / 2, y + run];
  const ahead = run > 0;
  const [p, q] = ahead ? [l, r] : [r, l];
  out.quad([p, end, low], [q, end, low], [q, y, high], [p, y, high], top);
  out.quad([q, end, -1], [q, y, -1], [q, y, high], [q, end, low], side);
  out.quad([p, y, -1], [p, end, -1], [p, end, low], [p, y, high], side);
}

/** A rectangle's sides, anticlockwise from its south-west corner. */
const sides = (x: number, y: number, w: number, d: number): [Flat, Flat][] => {
  const r = rectangle(x, y, w, d) as Flat[];
  return r.map((p, i) => [p, r[(i + 1) % 4]!]);
};

/** A sunken court with benches along its walls, reliefs at their foot, a doorway in the north and a ramp up to its south side. */
function plaza(out: Solids, x: number, y: number, w: number, d: number, high: number, roofs: boolean): void {
  out.lid(rectangle(x, y, w, d), 0.12, FLOOR);
  const [south, east, north, west] = sides(x, y, w, d);
  doored(out, north![0], north![1], 0.5, 3, -1, high, 1.6, 0.9, CLAY);
  for (const [a, b] of [east!, west!]) batter(out, a, b, -1, high, 1.6, 0.9, CLAY);
  doored(out, south![0], south![1], 0.5, 6, -1, high, 1.6, 0.9, CLAY);
  for (const s of [-1, 1]) {
    out.box(x + s * (w / 2 - 2.4), y, 3, d - 2, 0, 0.9, CLAY, FLOOR);
    out.box(x + s * (w / 2 - 0.86), y, 0.1, d - 3, 0.9, Math.min(high - 0.6, 2.8), RELIEF, null);
    out.box(x + s * (w / 4 + 1.5), y - d / 2 + 2.6, w / 2 - 5, 3.4, 0, 1.3, RELIEF, FLOOR);
  }
  slope(out, x, y - d / 2 + 4, 5, 9, 0.12, 1.3, CLAY, FLOOR);
  out.box(x, y - d / 2 + 2, 5, 4, 0, 1.3, CLAY, FLOOR);
  if (roofs) out.box(x, y - d / 2 - 2.4, w * 0.5, 4, 3.4, 3.7, ROOF);
}

/**
 * Small yards side by side between walls: in some of them a room open to the front in the shape of a U (audiencia) under a
 * gable of thatch, in others rows of storerooms under flat roofs. `stores` is the share of yards that hold storerooms, and
 * `open` leaves all roofs out, so that the rooms show as cells. Nothing stands in `keep` (x, y, width, depth), the ground of a well.
 */
function warren(out: Solids, x0: number, x1: number, y0: number, y1: number, stores: number, open: boolean, random: () => number, keep?: Rect): void {
  const [w, d] = [x1 - x0, y1 - y0];
  if (w < 10 || d < 9) return;
  const [across, along] = [Math.max(1, Math.round(w / 23)), Math.max(1, Math.round(d / 19))];
  const [cw, cd] = [w / across, d / along];
  out.lid(rectangle((x0 + x1) / 2, (y0 + y1) / 2, w, d), 0.1, FLOOR);
  const free = (x: number, y: number, a: number, b: number) => !keep || Math.abs(x - keep[0]) > (keep[2] + a) / 2 || Math.abs(y - keep[1]) > (keep[3] + b) / 2;
  for (let i = 0; i <= across; i++) {
    for (let j = 0; j < along; j++) if (free(x0 + i * cw, y0 + (j + 0.5) * cd, 1.2, cd)) batter(out, [x0 + i * cw, y0 + j * cd], [x0 + i * cw, y0 + (j + 1) * cd], -0.5, 3.6, 1.2, 0.6, CLAY);
  }
  for (let j = 0; j <= along; j++) {
    for (let i = 0; i < across; i++) if (free(x0 + (i + 0.5) * cw, y0 + j * cd, cw, 1.2)) doored(out, [x0 + i * cw, y0 + j * cd], [x0 + (i + 1) * cw, y0 + j * cd], 0.15 + random() * 0.7, 2, -0.5, 3.6, 1.2, 0.6, CLAY);
  }
  for (let i = 0; i < across; i++) {
    for (let j = 0; j < along; j++) {
      const [x, y] = [x0 + (i + 0.5) * cw, y0 + (j + 0.5) * cd];
      const what = random();
      if (!free(x, y, cw - 2, cd - 2)) continue;
      if (what < stores) {
        // Storerooms along two sides of the yard, their high thresholds dark in the shade.
        for (const s of [-1, 1]) {
          const at = x + s * (cw / 2 - 3.4);
          if (open) {
            const rooms = Math.max(2, Math.round((cd - 4) / 3.4));
            for (const e of [-1.6, 1.6]) out.box(at + e, y, 0.5, cd - 4, 0, 1.7, CLAY);
            for (let k = 0; k <= rooms; k++) out.box(at, y - (cd - 4) / 2 + (k * (cd - 4)) / rooms, 3, 0.5, 0, 1.7, CLAY);
          } else {
            out.box(at, y, 3.8, cd - 4, 0, 2.7, CLAY, ROOF);
            out.box(at - s * 1.95, y, 0.08, cd - 6, 0.9, 1.9, tone(MATERIAL.blocks, [128, 104, 78]), null);
          }
        }
      } else if (what < stores + 0.45 * (1 - stores) + 0.12) {
        // An audiencia: three walls around a floor a step above the yard.
        const [u, v] = [6.4, 5.4];
        const back = y - cd / 2 + v / 2 + 3;
        out.box(x, back, u, v, 0, 0.4, CLAY, FLOOR);
        out.box(x, back - v / 2 + 0.6, u, 1.2, 0.4, 3, RELIEF, CLAY);
        for (const s of [-1, 1]) out.box(x + s * (u / 2 - 0.6), back, 1.2, v, 0.4, 3, RELIEF, CLAY);
        if (!open) out.gableAcross(x, back, u, v, 3, 1.7, ROOF, CLAY, 0.5);
      } else if (!open && what < 0.92) {
        out.box(x + cw * 0.2, y - cd * 0.22, cw * 0.4, 4, 0, 2.6, CLAY, ROOF);
      }
    }
  }
}

/** The burial platform: a low pyramid in two steps with a ramp on its north side, its chamber and cells dug open once it is `dug`. */
function tomb(out: Solids, x: number, y: number, w: number, d: number, high: number, look: 'whole' | 'dug' | 'worn'): void {
  const [side, top] = look === 'whole' ? [CLAY, FLOOR] : [WORN, WORN];
  const tall = look === 'worn' ? high * 0.75 : high;
  step(out, x, y, w, d, -1, tall * 0.55, tall * 0.2, side, top);
  step(out, x, y - d * 0.06, w * 0.8, d * 0.74, tall * 0.55, tall, tall * 0.18, side, top);
  slope(out, x, y + d * 0.31, 4, Math.max(d * 0.3, 8), 0.1, tall, side, top);
  if (look === 'whole') return;
  // The looters' pit where the king's chamber was, and the smaller cells in rows around it.
  out.box(x, y - d * 0.06, w * 0.22, d * 0.24, tall, tall + 0.06, PIT, PIT);
  for (const s of [-1, 1]) for (const t of [-0.3, 0, 0.3]) out.box(x + s * w * 0.27, y - d * 0.06 + t * d * 0.7, w * 0.12, d * 0.1, tall, tall + 0.06, PIT, PIT);
}

/** A block whose sides lean in by `lean` metres. */
function step(out: Solids, x: number, y: number, w: number, d: number, low: number, high: number, lean: number, side: Surface, top: Surface, front: Surface = side): void {
  const [foot, head] = [rectangle(x, y, w, d), rectangle(x, y, Math.max(1, w - 2 * lean), Math.max(1, d - 2 * lean))];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    // The third side of the ring looks out of the front.
    const long = Math.hypot(foot[j]![0] - from[0], foot[j]![1] - from[1]);
    const rise = high - low;
    out.quad([from[0], from[1], low], [foot[j]![0], foot[j]![1], low], [head[j]![0], head[j]![1], high], [head[i]![0], head[i]![1], high], from[1] > y && foot[j]![1] > y ? front : side,
      [[0, 0], [long, 0], [long, rise], [0, rise]]);
  });
  out.lid(head, high, top);
}

/**
 * A walled palace of Chan Chan, its gate in the front, which looks north: a great court with benches, yards with audiencias and
 * storerooms, a second court, the burial `platform` (x, y, width, depth and height, from the middle), and an open sector in the
 * south with a walk-in `well`. Its outer walls are `height` high. `early` is without the platform. `ruin` leaves the share
 * `rest` of the walls, and `floor` is a palace dug out and mended: walls and cells without roofs, with sheds over the reliefs
 * where it has `covers`.
 */
export function ciudadela(out: Solids, { width, depth, height, platform, well, rest = 0.55, covers }: Of<'ciudadela'>, look: Look, seed = 0): void {
  const random = dice(seed + 7);
  const [w, d] = [width / 2, depth / 2];
  const flip = random() < 0.5 ? -1 : 1;
  const ruin = look === 'ruin';
  const open = look === 'floor';
  const [first, second] = [d - depth * 0.37, d - depth * 0.7];
  const [south, east, north, west] = sides(0, 0, width, depth);
  const across: [number, number][] = [[first, 0.5 + flip * 0.2], [second, 0.5 - flip * 0.3]];
  if (well) {
    // Banks around the water, with the ramp by which people walked down to it.
    const [x, y, ww, wd] = well;
    out.lid(rectangle(x, y, ww + 14, wd + 14), 0.06, ruin ? EARTH : FLOOR);
    out.lid(rectangle(x, y, ww + 6, wd + 6), 0.1, tone(MATERIAL.grass, [112, 122, 70]));
    // Reeds and scrub have filled the wells of the palaces that nobody keeps.
    if (!ruin) out.lid(rectangle(x, y, ww, wd), 0.16, S.water);
  }
  const keep: Rect | undefined = well && [well[0], well[1], well[2] + 14, well[3] + 14];
  if (ruin) {
    for (const [a, b] of [south!, east!, north!, west!]) broken(out, a, b, height, 4.5, rest, random);
    for (const [y] of across) broken(out, [-w, y], [w, y], height * 0.7, 3, rest * 0.9, random);
    // The yards of the north and the middle as low lines of melted walls.
    const lines = (x0: number, x1: number, y0: number, y1: number) => {
      const [n, m] = [Math.max(1, Math.round((x1 - x0) / 34)), Math.max(1, Math.round((y1 - y0) / 30))];
      for (let i = 1; i < n; i++) if (random() < 0.85) broken(out, [x0 + ((x1 - x0) * i) / n, y0], [x0 + ((x1 - x0) * i) / n, y1], 3.6, 2.4, rest, random);
      for (let j = 1; j < m; j++) if (random() < 0.85) broken(out, [x0, y0 + ((y1 - y0) * j) / m], [x1, y0 + ((y1 - y0) * j) / m], 3.6, 2.4, rest, random);
    };
    lines(-w, w, first, d);
    if (!well || well[1] < second) lines(-w, w, second, first);
    if (platform) tomb(out, ...platform, 'worn');
    return;
  }
  out.lid(rectangle(0, 0, width, depth), 0.04, open ? EARTH : FLOOR);
  const tall = open ? height * 0.6 : height;
  doored(out, north![0], north![1], 0.5 + flip * 0.12, 3, -4, tall, 4.5, 1.2, CLAY);
  for (const [a, b] of [south!, east!, west!]) batter(out, a, b, -4, tall, 4.5, 1.2, CLAY);
  for (const [y, at] of across) doored(out, [-w, y], [w, y], at, 3, -1, tall * 0.75, 3, 1, CLAY);
  // The great court lies behind the gate, and the yards fill the rest of the northern sector.
  const edge = 9;
  const [pw, pd] = [Math.min(width * 0.42, 78), Math.min(depth * 0.19, 78)];
  const px = -flip * (w - edge - pw / 2);
  const py = d - edge - pd / 2;
  plaza(out, px, py, pw, pd, open ? 3 : 4.6, !open);
  const inner = px + (flip * pw) / 2 + flip * 4;
  const [ax, bx] = flip > 0 ? [inner, w - edge] : [-w + edge, inner];
  warren(out, ax, bx, first + 5, d - edge, 0.35, open, random, keep);
  warren(out, px - pw / 2, px + pw / 2, first + 5, py - pd / 2 - 7, 0.45, open, random, keep);
  // The middle: a smaller court, storerooms in rows, and the burial platform in a yard of its own.
  const middle = first - second;
  const [qw, qd] = [pw * 0.7, Math.min(middle * 0.42, 50)];
  const qx = -flip * (w - edge - qw / 2);
  plaza(out, qx, first - 7 - qd / 2, qw, qd, open ? 2.6 : 4, false);
  const tombs = platform && Math.abs(platform[1] - (first + second) / 2) < middle / 2;
  const [gx, hx] = tombs && platform ? (platform[0] > 0 ? [-w + edge, platform[0] - platform[2] / 2 - 9] : [platform[0] + platform[2] / 2 + 9, w - edge]) : [-w + edge, w - edge];
  warren(out, gx, hx, second + 5, first - 12 - qd, 0.75, open, random, keep);
  const [kx, lx] = flip > 0 ? [qx + qw / 2 + 4, hx] : [gx, qx - qw / 2 - 4];
  warren(out, kx, lx, first - 9 - qd, first - 5, 0.7, open, random, keep);
  if (platform && look !== 'early') {
    const [x, y, tw, td, th] = platform;
    for (const [a, b] of sides(x, y, tw + 14, td + 20)) batter(out, a, b, -1, open ? 2.6 : 4.5, 1.8, 0.9, CLAY);
    tomb(out, x, y, tw, td, th, open ? 'dug' : 'whole');
  }
  if (!open) {
    // Kitchens and houses of cane in the open sector in the south.
    for (let i = 0; i < 14; i++) {
      const [x, y] = [(random() - 0.5) * (width - 40), -d + 14 + random() * (second + d - 30)];
      if (well && Math.abs(x - well[0]) < well[2] / 2 + 12 && Math.abs(y - well[1]) < well[3] / 2 + 12) continue;
      out.box(x, y, 6 + random() * 5, 4 + random() * 3, 0, 2.3, tone(MATERIAL.blocks, [184, 152, 100]), ROOF);
    }
  }
  if (covers) {
    // Sheds of today on thin posts over the walls with reliefs.
    const shed = (x: number, y: number, sw: number, sd: number) => {
      out.box(x, y, sw, sd, 4.6, 4.8, SHEET);
      for (const s of [-1, 1]) for (const t of [-1, 0, 1]) out.box(x + (sw > sd ? (t * sw) / 2.1 : (s * sw) / 2.2), y + (sw > sd ? (s * sd) / 2.2 : (t * sd) / 2.1), 0.2, 0.2, 0, 4.6, S.wood);
    };
    for (const s of [-1, 1]) shed(px + (s * pw) / 2, py, 7, pd);
    shed((ax + bx) / 2, first + 24, Math.abs(bx - ax) * 0.8, 26);
    if (platform) shed(platform[0], platform[1] + platform[3] * 0.62, platform[2], 6);
  }
}

/**
 * A platform of adobe, `width` by `depth` and `height` high, or several: each of the `parts` has its middle to the right and
 * ahead of the landmark's, its width, depth and top, and into how many steps it is cut. `walls` close a court (x, y, width,
 * depth, height), `ramps` climb (x, y of the top, width, run towards the front, from, to), and `paint` colours the steps of the
 * front. As a ruin it is worn and gullied, and a `roof` (x, y, width, depth, top) is a shed of today over what was dug out.
 */
export function huaca(out: Solids, shape: Of<'huaca'>, look: Look, seed = 0): void {
  const { width, depth, height, paint, walls = [], ramps = [], roof } = shape;
  const parts = shape.parts ?? [[0, 0, width, depth, height, 3] as const];
  const ruin = look === 'ruin';
  const random = dice(seed + 13);
  const colours = !ruin && paint ? PAINT[paint] : [];
  for (const [x, y, w, d, top, tiers = 1] of parts) {
    if (ruin) {
      // Rain has rounded its edges, and gullies run down its sides.
      const high = top * 0.92;
      const cuts = Math.max(2, tiers);
      const back = Math.min(w, d) * 0.14;
      for (let i = 0; i < cuts; i++) {
        const inset = back * (i / cuts);
        step(out, x + (random() - 0.5) * back * 0.4, y + (random() - 0.5) * back * 0.4, w - 2 * inset, d - 2 * inset, i ? (high * i) / cuts : -3, (high * (i + 1)) / cuts, Math.min(back, high * 0.5) * 0.6, WORN, WORN);
      }
      const gullies = Math.min(14, Math.round((w + d) / 22));
      for (let i = 0; i < gullies; i++) {
        const along = random() - 0.5;
        const right = random() < 0.5;
        const s = random() < 0.5 ? -1 : 1;
        const spur = 3 + random() * 5;
        const [gx, gy] = right ? [x + s * (w / 2 - 1), y + along * d * 0.9] : [x + along * w * 0.9, y + s * (d / 2 - 1)];
        step(out, gx, gy, right ? 7 : spur, right ? spur : 7, -3, high * (0.2 + random() * 0.45), 1.4, WORN, WORN);
      }
      continue;
    }
    const setback = tiers > 1 ? Math.min(3.2, (Math.min(w, d) * 0.3) / tiers) : 0;
    for (let i = 0; i < tiers; i++) {
      const [low, high] = [i ? (top * i) / tiers : -3, (top * (i + 1)) / tiers];
      step(out, x, y, w - 2 * setback * i, d - 2 * setback * i, low, high, Math.min(1.2, (high - low) * 0.12), CLAY, FLOOR, colours.length ? colours[i % colours.length]! : CLAY);
    }
    // Low walls and roofs of mats around the top, where it is wide enough for a court.
    const [tw, td] = [w - 2 * setback * tiers - 2, d - 2 * setback * tiers - 2];
    if (tw > 18 && td > 18) {
      const [south, east, north, west] = sides(x, y, tw, td);
      doored(out, north![0], north![1], 0.5, 4, top, top + 2.4, 1, 0.7, CLAY);
      for (const [a, b] of [south!, east!, west!]) batter(out, a, b, top, top + 2.4, 1, 0.7, CLAY);
      out.box(x, y - td / 2 + 3, tw * 0.7, 5, top + 2.6, top + 2.9, ROOF);
      out.box(x - tw * 0.3, y, 6, 6, top, top + 3, colours[0] ?? CLAY, ROOF);
    }
  }
  for (const [x, y, w, d, high] of walls) {
    const [south, east, north, west] = sides(x, y, w, d);
    if (ruin) {
      for (const [a, b] of [south!, east!, north!, west!]) broken(out, a, b, high, 2.4, 0.5, random);
      continue;
    }
    out.lid(rectangle(x, y, w, d), 0.08, FLOOR);
    doored(out, north![0], north![1], 0.5, 4, -3, high, 2.2, 1, CLAY);
    for (const [a, b] of [south!, east!, west!]) batter(out, a, b, -3, high, 2.2, 1, CLAY);
    if (colours.length) for (const s of [-1, 1]) out.box(x + s * (w / 2 - 1.2), y, 0.1, d - 4, 0.6, high * 0.8, colours[0]!, null);
  }
  if (!ruin) for (const [x, y, wide, run, low, high] of ramps) slope(out, x, y, wide, run, low, high, CLAY, FLOOR);
  if (roof) {
    const [x, y, w, d, top] = roof;
    const under = parts.reduce((most, p) => (Math.abs(p[0] - x) < p[2] / 2 && Math.abs(p[1] - y) < p[3] / 2 ? Math.max(most, p[4] * 0.8) : most), 0);
    out.box(x, y, w, d, top - 0.3, top, SHEET);
    for (const s of [-1, 1]) for (let t = -1; t <= 1; t += 0.5) out.box(x + (s * w) / 2.05, y + (t * d) / 2.05, 0.3, 0.3, under - 2, top - 0.3, S.wood);
  }
}

/** Boats of bundled reeds, `count` of them stood on their sterns to dry in a row along the front, their bows curving up to `height`. */
export function caballitos(out: Solids, { width, height, count }: Of<'caballitos'>, seed = 0): void {
  const random = dice(seed + 3);
  for (let i = 0; i < count; i++) {
    const x = -width / 2 + ((i + 0.5) * width) / count + (random() - 0.5) * 0.4;
    const y = (random() - 0.5) * 1.6;
    const tall = height * (0.85 + random() * 0.2);
    let [low, back] = [0, 0];
    for (const [share, wide, thick, lean] of [[0.45, 0.8, 0.55, 0.1], [0.75, 0.62, 0.45, 0.25], [0.92, 0.36, 0.3, 0.6], [1, 0.16, 0.16, 1]] as const) {
      out.box(x, y - back, wide, thick, low, tall * share, REEDS);
      [low, back] = [tall * share, lean * 0.8];
    }
  }
}
