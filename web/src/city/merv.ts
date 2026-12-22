// Solids for the buildings of Merv that Isfahan's and Bukhara's do not cover: the corrugated mud brick houses of the rich on their
// platforms, the tomb of Sultan Sanjar with its gallery and its outer dome, the ice houses in steps, the two tiled portals behind the
// tombs of the Askhabs, and camps of round felt tents. landmarks.ts calls them. Sizes are those of the recipe in
// content/merv/landmarks.yaml.

import { persianDome } from './isfahan';
import { type Colour, MATERIAL, patterned, type Surface } from './materials';
import type { Look, Shape } from './model';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const EARTH = plain([192, 164, 122]);
const WORN = plain([180, 154, 116]);
const BRICK = plain([204, 172, 126]);
const SHADE = plain([92, 74, 56]);
const GLAZE = plain([70, 132, 160]);
const FELT = [plain([206, 198, 180]), plain([150, 136, 116]), plain([112, 98, 84])];
const FLOOR: Surface = { material: MATERIAL.terrace, colour: [196, 174, 136] };
/** Brick laid in patterns that cast shadows. */
const WOVEN: Surface = { material: MATERIAL.carved, colour: [204, 170, 122], a: 0.9, b: 1.1 };

/** Half an octagon, as shares along a rib and out of the wall. */
const RIB: readonly Flat[] = [[0, 0], [0.12, 0.62], [0.34, 1], [0.66, 1], [0.88, 0.62], [1, 0]];

/**
 * A mud brick house of the rich (köshk): walls of half columns side by side that lean inwards, on a sloping foot `base` high, with a flat roof
 * around a court. `ribs` are the half columns along the width and along the depth. `height` is the top above the ground. As a ruin the roof
 * and pieces of the walls are gone.
 */
export function koshk(out: Solids, { width, depth, height, base, ribs, court }: Of<'koshk'>, look: Look, seed = 0): void {
  const ruin = look === 'ruin';
  const random = dice(seed + Math.round(width * 7 + depth * 3));
  const face = ruin ? WORN : EARTH;
  // The foot: a slope of packed earth around the house.
  const skirt = base * 1.1 + 1;
  const [foot, top] = [rectangle(0, 0, width + skirt * 2, depth + skirt * 2), rectangle(0, 0, width + 0.6, depth + 0.6)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    out.quad([...from, -1], [...foot[j]!, -1], [...top[j]!, base], [...top[i]!, base], face);
  });
  out.lid(top, base, FLOOR);
  const lean = (height - base) * 0.09;
  const thick = Math.min(2.2, width * 0.1);
  const ring = rectangle(0, 0, width, depth);
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const [dx, dy] = [(to[0] - from[0]) / length, (to[1] - from[1]) / length];
    const [nx, ny] = [dy, -dx];
    const count = Math.max(2, i % 2 === 0 ? ribs[0] : ribs[1]);
    const pitch = length / count;
    const bulge = pitch * 0.46;
    let share = 0.7;
    for (let k = 0; k < count; k++) {
      // Neighbours fall together, so that a ruin keeps whole stretches.
      if (ruin) share = Math.min(1, Math.max(0.12, share + (random() - 0.52) * 0.5));
      const high = ruin ? base + (height - base) * share * 0.86 : height;
      const slope = lean * ((high - base) / (height - base));
      const at = (t: number, off: number): Flat => [from[0] + dx * pitch * (k + t) + nx * off, from[1] + dy * pitch * (k + t) + ny * off];
      const low = RIB.map(([t, off]) => at(t, off * bulge - bulge));
      const up = RIB.map(([t, off]) => at(t, off * bulge * 0.9 - bulge - slope));
      const [a, b] = [at(0, -thick - bulge - slope), at(1, -thick - bulge - slope)];
      for (let m = 0; m + 1 < RIB.length; m++) out.quad([...low[m]!, base], [...low[m + 1]!, base], [...up[m + 1]!, high], [...up[m]!, high], face);
      for (let m = 0; m + 1 < RIB.length; m++) out.triangle([...up[m]!, high], [...up[m + 1]!, high], [...(m < RIB.length / 2 - 1 ? a : b), high], FLOOR);
      out.triangle([...up[2]!, high], [...b, high], [...a, high], FLOOR);
      out.wall(b, a, base, high, face);
      if (ruin) out.quad([...low[0]!, base], [...up[0]!, high], [...a, high], [...a, base], face).quad([...low.at(-1)!, base], [...b, base], [...b, high], [...up.at(-1)!, high], face);
      else if (k % 2 === 1 && k < count - 1) {
        // A slit of a window between two half columns, high in the wall.
        const z = base + (height - base) * 0.62;
        const off = -bulge * 0.72 - slope * 0.62;
        out.quad([...at(0.9, off), z], [...at(1.1, off), z], [...at(1.1, off), z + 1.5], [...at(0.9, off), z + 1.5], SHADE);
      }
    }
  });
  const [w, d] = court ?? [0, 0];
  const inset = thick + lean + (width / ribs[0]) * 0.46;
  const [hx, hy] = [width / 2 - inset, depth / 2 - inset];
  if (ruin) {
    // Stubs of the walls between the rooms.
    for (let k = 0; k < 6; k++) {
      const high = base + (height - base) * (0.1 + random() * 0.4);
      const along = k % 2 === 0;
      const place = (random() - 0.5) * 1.3;
      if (along) out.box(place * hx, (k % 4 < 2 ? 1 : -1) * hy * 0.62, 1.4, hy * 0.7, base, high, WORN, FLOOR);
      else out.box((k % 4 < 2 ? 1 : -1) * hx * 0.62, place * hy, hx * 0.7, 1.4, base, high, WORN, FLOOR);
    }
    return;
  }
  const roof = height - 1.1;
  if (court) {
    const inner = rectangle(0, 0, w, d);
    const outer = rectangle(0, 0, hx * 2 + 1, hy * 2 + 1);
    outer.forEach((from, i) => {
      const j = (i + 1) % 4;
      out.quad([...from, roof], [...outer[j]!, roof], [...inner[j]!, roof], [...inner[i]!, roof], FLOOR);
      // The gallery around the court, on two floors.
      out.wall(inner[j]!, inner[i]!, base, roof, patterned(EARTH, MATERIAL.arcade, 3.4, (roof - base) / 2));
    });
  } else out.lid(rectangle(0, 0, hx * 2 + 1, hy * 2 + 1), roof, FLOOR);
}

/**
 * The tomb of Sultan Sanjar: a cube of brick `side` wide with walls up to `wall`, a gallery of arches around its top, and a dome of two
 * shells up to `height`. `glaze` says whether the outer shell with its blue tiles is there. As a ruin the gallery is broken.
 */
export function sanjar(out: Solids, { side, wall, height, dome, glaze }: Of<'sanjar'>, look: Look): void {
  const ruin = look === 'ruin';
  const random = dice(1157);
  const ring = rectangle(0, 0, side, side);
  const gallery = wall + side * 0.23;
  let along = 0;
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    out.wall(from, to, -2, wall, i % 2 ? BRICK : patterned(BRICK, MATERIAL.blocks, 1, 1), along);
    along += side;
    // The gallery stands a little inside the edge: piers with arches between them, eleven to a side.
    const bays = 11;
    const [dx, dy] = [(to[0] - from[0]) / side, (to[1] - from[1]) / side];
    for (let k = 0; k < bays; k++) {
      if (ruin && random() < 0.55) continue;
      const [t0, t1] = [(k * side) / bays, ((k + 1) * side) / bays];
      const spot = (t: number, off: number): Flat => [from[0] + dx * t - dy * off, from[1] + dy * t + dx * off];
      out.wall(spot(t0, 0.3), spot(t1, 0.3), wall, gallery, patterned(BRICK, MATERIAL.openArcade, side / bays, gallery - wall), t0);
      out.wall(spot(t1, 1.1), spot(t0, 1.1), wall, gallery, patterned(BRICK, MATERIAL.openArcade, side / bays, gallery - wall), t0);
      out.quad([...spot(t0, 0.3), gallery], [...spot(t1, 0.3), gallery], [...spot(t1, 1.1), gallery], [...spot(t0, 1.1), gallery], BRICK);
    }
  });
  out.lid(ring, wall, FLOOR);
  // The wall behind the gallery turns the square into eight sides.
  const core = circle(0, 0, side * 0.43, 8);
  out.prism(core, wall, gallery + (ruin ? -0.4 : 0.6), WOVEN, FLOOR);
  const r = dome / 2;
  const drum = gallery + side * 0.13;
  out.round(0, 0, gallery - 1, drum, r * 1.08, r * 1.05, patterned(BRICK, MATERIAL.arcade, 2.6, drum - gallery), 32);
  // The two doors, in the west and the east.
  for (const s of [-1, 1]) out.box(0, (s * side) / 2, 4.4, 0.5, -1, 8.4, WOVEN).box(0, (s * side) / 2 + s * 0.16, 2.4, 0.4, -1, 5.6, SHADE);
  if (glaze) {
    persianDome(out, 0, 0, drum - 0.5, dome, height, 'turquoise');
    return;
  }
  out.dome(0, 0, drum, r, height - drum, ruin ? WORN : BRICK, { sides: 32, rings: 8 });
  // The ribs of the inner shell and the stump of the outer one.
  out.round(0, 0, drum, drum + 1.4, r * 1.06, r * 1.04, BRICK, 32);
}

/** An ice house: a cone of mud brick in rings, each a little further in, over a pit. As a ruin the top has fallen in. */
export function icehouse(out: Solids, { diameter, height, rings = 8 }: Of<'icehouse'>, look: Look): void {
  const ruin = look === 'ruin';
  const kept = ruin ? Math.max(2, Math.round(rings * 0.55)) : rings;
  const face = ruin ? WORN : EARTH;
  const at = (k: number) => (diameter / 2) * (1 - (k / rings) * 0.86);
  for (let k = 0; k < kept; k++) {
    const [z0, z1] = [(height * k) / rings, (height * (k + 1)) / rings];
    out.round(0, 0, k ? z0 - 0.1 : -1, z1, at(k), at(k) - (diameter / rings) * 0.16, face, 28);
    if (k + 1 < kept || !ruin) out.disc(0, 0, z1, at(k) - (diameter / rings) * 0.16, FLOOR, 28);
  }
  const top = (height * kept) / rings;
  if (ruin) {
    // The broken edge, and the dark inside.
    const r = at(kept - 1) - (diameter / rings) * 0.16;
    out.disc(0, 0, top - 0.8, r * 0.98, SHADE, 28);
    circle(0, 0, r * 0.9, 11).forEach(([x, y], i) => out.box(x, y, r * 0.3, r * 0.3, top - 1, top + ((i * 7) % 5) * 0.28, WORN));
  }
  // The door on the front, at the end of a short passage.
  out.box(0, diameter / 2, 3, 3, -1, 3, face, FLOOR).box(0, diameter / 2 + 1.4, 1.2, 0.4, -1, 2.1, SHADE);
}

/** Tall portals side by side, `count` of them, each a deep niche under a pointed arch with blue and turquoise tiles on its front. As a ruin their tiles and tops are gone. */
export function portals(out: Solids, { width, depth, height, count }: Of<'portals'>, look: Look): void {
  const ruin = look === 'ruin';
  const wide = width / count;
  const top = height * (ruin ? 0.84 : 1);
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * wide;
    const [pier, half] = [wide * 0.17, wide / 2];
    const springs = height * 0.5;
    const crown = height * 0.82;
    for (const s of [-1, 1]) out.box(x + s * (half - pier / 2), 0, pier, depth, -1, top, BRICK);
    out.box(x, -depth / 2 + 0.5, wide - pier * 2, 1, -1, top, WOVEN);
    // The arch, in slices from its springs to its crown.
    const open = half - pier;
    const steps = 6;
    for (let k = 0; k < steps; k++) {
      const [t0, t1] = [k / steps, (k + 1) / steps];
      const rise = (t: number) => springs + (crown - springs) * Math.sqrt(Math.max(0, 1 - (1 - t) ** 2.2));
      for (const s of [-1, 1]) {
        const [a, b] = [x - s * open * (1 - t0), x - s * open * (1 - t1)];
        const low = Math.min(rise(t0), rise(t1));
        if (low < top) out.box((a + b) / 2, 0.4, Math.abs(b - a), depth - 0.8, low, top, BRICK);
      }
    }
    if (ruin) continue;
    for (const s of [-1, 1]) out.box(x + s * (half - pier / 2), depth / 2 + 0.05, pier * 0.6, 0.12, 1, top - 0.6, GLAZE);
    out.box(x, depth / 2 + 0.05, wide * 0.9, 0.12, crown + 0.6, top - 0.5, GLAZE);
  }
}

/** A camp of round tents of felt on frames of wood, `count` of them in loose rows inside `radius`. */
export function yurts(out: Solids, { radius, count }: Of<'yurts'>, seed = 0): void {
  const random = dice(seed + count * 13 + 5);
  const step = (radius * 1.72) / Math.sqrt(count);
  const rows = Math.ceil((2 * radius) / step);
  let left = count;
  for (let i = 0; i <= rows; i++) for (let j = 0; j <= rows; j++) {
    const [x, y] = [-radius + (i + random() * 0.6) * step, -radius + (j + random() * 0.6) * step];
    const kind = random();
    if (left <= 0 || Math.hypot(x, y) > radius) continue;
    left--;
    const r = 2.6 + kind * 0.9;
    const felt = FELT[Math.floor(random() * 3)]!;
    out.round(x, y, -0.6, 1.7, r, r, felt, 10);
    out.round(x, y, 1.7, 2.6, r, r * 0.68, felt, 10).round(x, y, 2.6, 3.2, r * 0.68, r * 0.16, felt, 10).disc(x, y, 3.2, r * 0.16, SHADE, 6);
  }
}
