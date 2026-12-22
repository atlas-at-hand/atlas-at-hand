// Solids for Persepolis and its plain: the columned halls of the Achaemenids (apadana), the terrace they stand on with its double
// stair (takht), cliffs (crag) with the royal tombs cut like crosses (cruciform) and the reliefs of the Sasanians (relief), the
// Cube of Zoroaster (kaba) and the tents of 1971 (tentcity). landmarks.ts calls them. Sizes are those of the recipe in
// content/persepolis/landmarks.yaml, and every height counts from the ground or, on the terrace, from its top.

import earcut from 'earcut';
import { type Colour, MATERIAL, type Surface } from './materials';
import type { Look, Shape, Side } from './model';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];
/** From `u0` to `u1` along a side and from `v0` to `v1` out of it. */
type Span = readonly [u0: number, u1: number, v0: number, v1: number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
/** The grey limestone of the Mountain of Mercy, dressed, in blocks, and trodden as a floor. */
const STONE = plain([158, 152, 140]);
const BLOCKS: Surface = { material: MATERIAL.blocks, colour: [160, 153, 140] };
const FLOOR: Surface = { material: MATERIAL.terrace, colour: [188, 176, 154] };
/** Mud brick under a greenish grey plaster, the earth of the flat roofs, the cedar beams, the glazed bricks along the top and the dark of a door. */
const PLASTER = plain([196, 186, 158]);
const ROOF: Surface = { material: MATERIAL.terrace, colour: [182, 162, 128] };
const CEDAR = plain([122, 78, 52]);
const GLAZE = plain([66, 120, 134]);
const SHADE = plain([52, 44, 38]);
/** Mud brick turned to a heap: red from the fire, and then grey-brown and grown over. */
const FALLEN = plain([170, 140, 106]);
const RUBBLE: Surface = { material: MATERIAL.sand, colour: [172, 152, 118] };
/** The bare ground on the ruined terrace and the gravel there today. */
const DUST: Surface = { material: MATERIAL.sand, colour: [178, 160, 124] };
/** The cliffs, the smoothed rock of a tomb and the shaded edge that the cutters left around it. */
const CLIFF: Surface = { material: MATERIAL.sand, colour: [214, 192, 156] };
const CLIFF_TOP = plain([178, 160, 128]);
const SMOOTH = plain([206, 188, 156]);
const EDGE = plain([112, 96, 76]);
const FIGURE = plain([222, 206, 176]);

/** Where a side's wall line lies: `u` runs along it to the right of one who looks at it from outside, `v` out of it. */
function sided(side: Side, width: number, depth: number): { length: number; to: (u: number, v: number) => Flat } {
  switch (side) {
    case 'front': return { length: width, to: (u, v) => [-u, depth / 2 + v] };
    case 'back': return { length: width, to: (u, v) => [u, -depth / 2 - v] };
    case 'right': return { length: depth, to: (u, v) => [width / 2 + v, u] };
    case 'left': return { length: depth, to: (u, v) => [-width / 2 - v, -u] };
  }
}

function block(out: Solids, to: (u: number, v: number) => Flat, [u0, u1, v0, v1]: Span, low: number, high: number, sides: Surface, top: Surface | null = sides): void {
  const [a, b] = [to(u0, v0), to(u1, v1)];
  out.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]), low, high, sides, top);
}

/** Stepped merlons along the edges of a flat roof. */
function merlons(out: Solids, x0: number, y0: number, x1: number, y1: number, z: number): void {
  const along = (ax: number, ay: number, bx: number, by: number) => {
    const count = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / 3.4));
    for (let i = 0; i < count; i++) {
      const [x, y] = [ax + ((bx - ax) * (i + 0.5)) / count, ay + ((by - ay) * (i + 0.5)) / count];
      const [w, d] = ax === bx ? [0.7, 1.9] : [1.9, 0.7];
      out.box(x, y, w, d, z, z + 0.7, PLASTER).box(x, y, w === 0.7 ? 0.7 : 0.9, d === 0.7 ? 0.7 : 0.9, z + 0.7, z + 1.4, PLASTER);
    }
  };
  along(x0 + 0.4, y0, x0 + 0.4, y1);
  along(x1 - 0.4, y0, x1 - 0.4, y1);
  along(x0, y0 + 0.4, x1, y0 + 0.4);
  along(x0, y1 - 0.4, x1, y1 - 0.4);
}

/** A mass of mud brick with a band of glazed bricks under its merlons. */
function mass(out: Solids, x0: number, y0: number, x1: number, y1: number, low: number, high: number): void {
  const [x, y, w, d] = [(x0 + x1) / 2, (y0 + y1) / 2, Math.abs(x1 - x0), Math.abs(y1 - y0)];
  out.box(x, y, w, d, low, high - 1.1, PLASTER, null).box(x, y, w + 0.2, d + 0.2, high - 1.1, high - 0.5, GLAZE, null).box(x, y, w, d, high - 0.5, high, PLASTER, ROOF);
  merlons(out, Math.min(x0, x1), Math.min(y0, y1), Math.max(x0, x1), Math.max(y0, y1), high);
}

/** A Persian column: a bell for its base, a slender shaft, and a capital with two bulls back to back, `across` the beams or along them. */
function column(out: Solids, x: number, y: number, low: number, high: number, across: boolean): void {
  const tall = high - low;
  const r = Math.max(0.28, tall / 24);
  out.round(x, y, low, low + r * 1.7, r * 1.9, r * 1.35, STONE, 8);
  const neck = high - Math.max(1, tall * 0.16);
  out.round(x, y, low + r * 1.7, neck, r, r * 0.86, STONE, 8);
  out.round(x, y, neck, high - tall * 0.07, r * 1.15, r * 1.35, STONE, 6);
  const [w, d] = across ? [r * 6, r * 1.9] : [r * 1.9, r * 6];
  out.box(x, y, w, d, high - tall * 0.07, high, STONE);
}

/** What the diggers found of a column: its base. */
const base = (out: Solids, x: number, y: number, low: number, tall: number): void => {
  const r = Math.max(0.3, tall / 24) * 1.8;
  out.round(x, y, low, low + r * 0.75, r, r * 0.8, STONE, 7).disc(x, y, low + r * 0.75, r * 0.8, STONE, 7);
};

/** A frame of stone for a door or a window: two jambs and a lintel with the hollow moulding of Egypt. */
function frame(out: Solids, to: (u: number, v: number) => Flat, u: number, v: number, wide: number, low: number, high: number, deep: number): void {
  const jamb = Math.max(0.45, wide * 0.26);
  for (const side of [-1, 1]) block(out, to, [u + side * (wide / 2 + jamb / 2) - jamb / 2, u + side * (wide / 2 + jamb / 2) + jamb / 2, v - deep / 2, v + deep / 2], low, high, STONE);
  block(out, to, [u - wide / 2 - jamb * 1.3, u + wide / 2 + jamb * 1.3, v - deep * 0.6, v + deep * 0.6], high, high + jamb * 1.4, STONE);
}

/** A bull that guards a gate, as high as `tall`, looking out: its forelegs, chest and head, and its body along the jamb. */
function bull(out: Solids, to: (u: number, v: number) => Flat, u: number, v: number, tall: number): void {
  const w = tall * 0.26;
  block(out, to, [u - w, u + w, v - tall * 0.8, v + tall * 0.1], tall * 0.34, tall * 0.74, STONE);
  for (const [du, dv] of [[-0.6, 0], [0.6, 0], [-0.6, -0.68], [0.6, -0.68]] as const) block(out, to, [u + du * w - w * 0.28, u + du * w + w * 0.28, v + dv * tall - tall * 0.05, v + dv * tall + tall * 0.06], 0, tall * 0.36, STONE);
  block(out, to, [u - w * 0.7, u + w * 0.7, v - tall * 0.06, v + tall * 0.24], tall * 0.7, tall, STONE);
}

/** A double stair that climbs `high` metres to the middle of a side from both ends, along its wall. */
function doubleStair(out: Solids, to: (u: number, v: number) => Flat, v: number, wide: number, high: number, low = 0, landing = 3): void {
  const run = Math.max(3, high * 3.2);
  block(out, to, [-landing, landing, v, v + wide], low - 1, low + high, BLOCKS, FLOOR);
  for (const side of [-1, 1] as const) flight(out, to, side * (landing + run), side * landing, v, v + wide, low, low + high);
}

/** A flight of low steps along a wall, from the ground at `u0` up to `high` at `u1`, drawn as a slope with its parapet. */
function flight(out: Solids, to: (u: number, v: number) => Flat, u0: number, u1: number, v0: number, v1: number, low: number, high: number): void {
  const steps = Math.min(16, Math.max(3, Math.round((high - low) / 0.45)));
  for (let i = 0; i < steps; i++) {
    const [a, b] = [u0 + ((u1 - u0) * i) / steps, u0 + ((u1 - u0) * (i + 1)) / steps];
    block(out, to, [Math.min(a, b), Math.max(a, b), v0, v1], low - 1, low + ((high - low) * (i + 1)) / steps, BLOCKS, FLOOR);
  }
}

/**
 * A columned hall of the Achaemenids: `width` by `depth` over its walls, which are `wall` thick, with `columns` in rows across and along, `column`
 * high, on a `plinth`. `porches` stand on its sides with rows of columns, between corner towers where `towers` says how much higher these are, and
 * `rooms` lean on the others. `stairs` lead up the plinth, and `bulls` guard doors.
 *
 * `ruin` is what the fire left: mounds of brick, frames of stone and the columns still `standing`. `floor` is the hall since its excavation, `early`
 * one whose building stopped.
 */
export function apadana(out: Solids, shape: Of<'apadana'>, look: Look, seed = 0): void {
  const { width, depth, height, columns: [nx, ny], column: tall, wall, porches = [], rooms = [], towers, plinth = 0, stairs = [], bulls = [], doors = 1, frames, standing = 0 } = shape;
  const random = dice(seed + 17);
  const whole = look === 'whole';
  const top = plinth + height;
  const spots: { x: number; y: number; across: boolean }[] = [];
  const [iw, id] = [width - 2 * wall, depth - 2 * wall];
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) spots.push({ x: -iw / 2 + (iw * (i + 1)) / (nx + 1), y: -id / 2 + (id * (j + 1)) / (ny + 1), across: true });
  const inside = spots.length;

  // The plinth reaches under the porches and the rooms.
  const reach = (side: Side) => Math.max(0, ...porches.filter((p) => p.side === side).map((p) => p.deep), ...rooms.filter((r) => r.side === side).map((r) => r.deep));
  const [px0, px1, py0, py1] = [-width / 2 - reach('left'), width / 2 + reach('right'), -depth / 2 - reach('back'), depth / 2 + reach('front')];
  if (plinth) out.box((px0 + px1) / 2, (py0 + py1) / 2, px1 - px0 + 1.2, py1 - py0 + 1.2, -1.5, plinth, BLOCKS, look === 'ruin' ? RUBBLE : FLOOR);
  else if (!whole) out.lid(rectangle((px0 + px1) / 2, (py0 + py1) / 2, px1 - px0, py1 - py0), 0.12, look === 'ruin' ? RUBBLE : FLOOR);

  for (const { side, rows, count, deep, wide } of porches) {
    const { length, to } = sided(side, width, depth);
    const run = wide ?? length;
    for (let i = 0; i < count; i++) for (let j = 0; j < rows; j++) {
      const [x, y] = to(-run / 2 + (run * (i + 0.5)) / count, (deep * (j + 0.75)) / (rows + 0.25));
      spots.push({ x, y, across: side === 'front' || side === 'back' });
    }
    if (!whole) continue;
    // The beams of cedar over the columns, and the roof of earth.
    block(out, to, [-run / 2, run / 2, 0, deep], top - 1.9, top - 1.1, CEDAR);
    block(out, to, [-run / 2, run / 2, 0, deep + 0.4], top - 1.1, top, PLASTER, ROOF);
    const [a, b] = [to(-run / 2, 0), to(run / 2, deep)];
    merlons(out, Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1]), top);
  }

  if (whole) {
    mass(out, -width / 2, -depth / 2, width / 2, depth / 2, plinth, top + (porches.length ? 0.9 : 0));
    // Only the columns of the porches can be seen under the roofs.
    for (const s of spots.slice(inside)) column(out, s.x, s.y, plinth, top - 1.9, s.across);
  } else {
    const order = spots.map((_, i) => i).sort((a, b) => hash(a, seed) - hash(b, seed));
    // Those of the porches stood out longer than those between the falling walls of the hall.
    const last = [...order.filter((i) => i >= inside), ...order.filter((i) => i < inside)];
    const up = new Set((porches.length > 1 ? last : order).slice(0, standing));
    spots.forEach((s, i) => {
      if (up.has(i)) column(out, s.x, s.y, plinth, plinth + tall * (look === 'early' ? 0.35 + 0.3 * hash(i, 3) : 1), s.across);
      else if (look === 'floor' || (look === 'ruin' && random() < 0.12)) base(out, s.x, s.y, plinth, tall);
      else if (look === 'early' && random() < 0.5) out.round(s.x, s.y, plinth, plinth + 0.8 + random() * 1.5, tall / 22, tall / 24, STONE, 8);
    });
  }

  for (const side of ['front', 'right', 'back', 'left'] as const) {
    const { length, to } = sided(side, width, depth);
    const porch = porches.find((p) => p.side === side);
    const room = rooms.find((r) => r.side === side);
    const door = Math.min(tall * 0.5, 11);
    const wide = door * 0.42;
    const bay = length / doors;
    for (let i = 0; i < doors; i++) {
      const u = -length / 2 + bay * (i + 0.5);
      if (room && whole) continue;
      if (whole) block(out, to, [u - wide / 2, u + wide / 2, 0, 0.12], plinth, plinth + door, SHADE);
      if (frames || whole) frame(out, to, u, whole ? 0.1 : -wall / 2, wide, plinth, plinth + door, whole ? 0.5 : Math.min(wall, 1.8));
      if (!frames) continue;
      // Windows and niches of stone between the doors.
      const windows = Math.max(1, Math.floor(bay / 2 / 5.5));
      for (let k = 1; k <= windows; k++) for (const s of [-1, 1]) {
        const at = u + s * (wide + ((bay / 2 - wide) * k) / (windows + 0.4));
        if (Math.abs(at) > length / 2 - 1.5) continue;
        if (whole) block(out, to, [at - 0.7, at + 0.7, 0, 0.12], plinth + door * 0.25, plinth + door * 0.75, SHADE);
        else if (random() < 0.75) frame(out, to, at, -wall / 2, 1.3, plinth, plinth + door * 0.6, Math.min(wall, 1.4));
      }
    }
    // Walls of mud brick, as heaps after the fire and as low stubs, capped again, since the excavation.
    if (look === 'ruin' || look === 'floor') {
      const high = look === 'ruin' ? Math.min(3.2, height * 0.22) : 0.9;
      stubs(out, to, -length / 2, length / 2, -wall, 0, plinth, high, wide, bay, look === 'ruin' ? FALLEN : PLASTER, random);
    }
    if (room) {
      if (whole) {
        const [a, b] = [to(-length / 2, 0), to(length / 2, room.deep)];
        mass(out, a[0], a[1], b[0], b[1], plinth, plinth + room.height);
      } else if (look !== 'early') {
        const high = look === 'ruin' ? 1.8 : 0.8;
        const surface = look === 'ruin' ? FALLEN : PLASTER;
        stubs(out, to, -length / 2, length / 2, room.deep - 1.2, room.deep, plinth, high, 1.4, 14, surface, random);
        for (let u = -length / 2; u <= length / 2 + 0.1; u += length / Math.max(2, Math.round(length / 9))) block(out, to, [u - 0.6, u + 0.6, 0, room.deep], plinth, plinth + high * (0.6 + random() * 0.5), surface);
      }
    }
    if (porch && towers !== undefined) {
      const run = porch.wide ?? length;
      const w = porch.deep * 0.85;
      for (const s of [-1, 1]) {
        const [a, b] = [to(s * (run / 2), 0), to(s * (run / 2 + w), porch.deep)];
        if (whole) mass(out, a[0], a[1], b[0], b[1], plinth, top + towers);
        else if (look !== 'early') out.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]), plinth, plinth + (look === 'ruin' ? 2.6 : 0.9), look === 'ruin' ? FALLEN : PLASTER);
      }
    }
    const ahead = Math.max(porch?.deep ?? 0, room?.deep ?? 0);
    if (stairs.includes(side) && plinth) doubleStair(out, to, ahead + 0.6, Math.max(2.2, plinth * 1.3), plinth, 0, Math.max(3, length * 0.08));
    if (bulls.includes(side)) {
      // They stand at the jambs of the gate, or at the ends of the porch.
      const at = porch ? (porch.wide ?? length) / 2 - 2 : wide / 2 + 1.1;
      const beast = porch ? tall * 0.35 : door * 0.62;
      const undo = out.shift(0, 0, plinth);
      for (const s of [-1, 1]) bull(out, to, s * at, porch ? porch.deep - 1 : 1, beast);
      undo();
    }
  }
}

/** The same number between 0 and 1 for the same column, so that those that fall later stand until then. */
function hash(i: number, seed: number): number {
  const v = Math.sin((i + 1) * 12.9898 + (seed % 997) * 0.731) * 43758.5453;
  return v - Math.floor(v);
}

/** A wall along a side that is left as pieces of uneven height, with gaps at the doors in the middle of each `bay`. */
function stubs(out: Solids, to: (u: number, v: number) => Flat, u0: number, u1: number, v0: number, v1: number, low: number, high: number, gap: number, bay: number, surface: Surface, random: () => number): void {
  const pieces = Math.max(2, Math.round((u1 - u0) / 6));
  for (let i = 0; i < pieces; i++) {
    const [a, b] = [u0 + ((u1 - u0) * i) / pieces, u0 + ((u1 - u0) * (i + 1)) / pieces];
    const middle = ((((a + b) / 2 - u0) % bay) + bay) % bay;
    if (Math.abs(middle - bay / 2) < gap * 0.7) continue;
    block(out, to, [a, b, v0, v1], low - 0.5, low + high * (0.55 + random() * 0.45), surface);
  }
}

/** Whether a place lies inside a ring. */
function holds(ring: readonly Flat[], x: number, y: number): boolean {
  return ring.reduce((odd, [ax, ay], i) => {
    const [bx, by] = ring[(i + 1) % ring.length]!;
    return ay > y !== by > y && x < ax + ((bx - ax) * (y - ay)) / (by - ay) ? !odd : odd;
  }, false);
}

function lid(out: Solids, ring: readonly Flat[], z: number, surface: Surface): void {
  const corners = earcut(ring.flatMap(([x, y]) => [x, y]));
  for (let i = 0; i < corners.length; i += 3) {
    const [a, b, c] = [ring[corners[i]!]!, ring[corners[i + 1]!]!, ring[corners[i + 2]!]!];
    const up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0;
    out.triangle([a[0], a[1], z], [...(up ? b : c), z] as [number, number, number], [...(up ? c : b), z] as [number, number, number], surface);
  }
}

/**
 * The terrace: walls of great blocks along `trace`, from `drop` metres below its top, with a parapet while it is `whole`. `steps` are lower or higher
 * parts of its top, and `stair` is the double stair that climbs its wall at a place, turned the way it faces: each half goes away from the middle to
 * a landing and turns back to the top. `early` is the terrace while it was being built.
 */
export function takht(out: Solids, { trace, drop, steps = [], stair }: Of<'takht'>, look: Look): void {
  let along = 0;
  // How high the floor lies behind a place on the edge.
  const floor = (x: number, y: number) => Math.max(0, ...steps.filter((s) => holds(s.trace, x, y)).map((s) => s.height));
  trace.forEach((a, i) => {
    const b = trace[(i + 1) % trace.length]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    out.wall(a, b, -drop, 0, BLOCKS, along);
    const [nx, ny] = [(b[1] - a[1]) / length, -(b[0] - a[0]) / length];
    // No parapet stands where the stair arrives.
    const open = stair && Math.abs((stair.at[0] - a[0]) * nx + (stair.at[1] - a[1]) * ny) < 3 && Math.hypot(stair.at[0] - (a[0] + b[0]) / 2, stair.at[1] - (a[1] + b[1]) / 2) < length / 2;
    const pieces = Math.max(1, Math.round(length / 7));
    for (let k = 0; look === 'whole' && !open && length > 3 && k < pieces; k++) {
      const at = (t: number): Flat => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
      const [c, d, m] = [at(k / pieces), at((k + 1) / pieces), at((k + 0.5) / pieces)];
      const z = floor(m[0] - nx * 2.5, m[1] - ny * 2.5);
      out.prism([c, d, [d[0] - nx * 0.9, d[1] - ny * 0.9], [c[0] - nx * 0.9, c[1] - ny * 0.9]], z, z + 1.3, PLASTER);
      for (const t of [0.25, 0.75]) {
        const [x, y] = at((k + t) / pieces);
        out.box(x - nx * 0.45, y - ny * 0.45, 0.9, 0.9, z + 1.3, z + 2.3, PLASTER);
      }
    }
    along += length;
  });
  const top = look === 'whole' ? FLOOR : DUST;
  lid(out, trace, 0, top);
  for (const { trace: ring, height } of steps) {
    ring.forEach((a, i) => out.wall(a, ring[(i + 1) % ring.length]!, -2, height, BLOCKS));
    lid(out, ring, height, top);
  }
  if (!stair) return;
  const { at: [x, y], turn, width, height, top: head = 0 } = stair;
  const [sin, cos] = [Math.sin((turn * Math.PI) / 180), Math.cos((turn * Math.PI) / 180)];
  // `u` runs along the wall and `v` out of it. The upper flights lie against the wall and the lower ones before them.
  const spot = (u: number, v: number): Flat => [x + cos * u + sin * v, y - sin * u + cos * v];
  const slab = (u0: number, u1: number, v0: number, v1: number, high: number) => {
    const ring = [spot(Math.min(u0, u1), v0), spot(Math.min(u0, u1), v1), spot(Math.max(u0, u1), v1), spot(Math.max(u0, u1), v0)].reverse();
    const area = ring.reduce((sum, p, i) => sum + p[0] * ring[(i + 1) % 4]![1] - ring[(i + 1) % 4]![0] * p[1], 0);
    out.prism(area > 0 ? ring : ring.reverse(), head - height - 2, head + high, BLOCKS, FLOOR);
  };
  const [run, half, share] = [height * 1.95, 4, 0.56];
  slab(-half, half, 0, width, 0);
  for (const s of [-1, 1]) {
    const count = 14;
    for (let i = 0; i < count; i++) {
      const [t0, t1] = [i / count, (i + 1) / count];
      // From the foot in the middle out to the landing, and back up along the wall.
      slab(s * (half + run * t0), s * (half + run * t1), width, 2 * width, -height * (1 - share * t1));
      slab(s * (half + run * (1 - t0)), s * (half + run * (1 - t1)), 0, width, -height * (1 - share) * (1 - t1));
    }
    slab(s * (half + run), s * (half + run + width), 0, 2 * width, -height * (1 - share));
  }
}

/** A cliff along `path`, whose face looks to the right of one who walks it, `height` metres high and running back `deep` metres into the hill. */
export function crag(out: Solids, { path, height, deep }: Of<'crag'>): void {
  const random = dice(path.length * 13 + Math.round(height));
  const points: Flat[] = [];
  path.forEach((a, i) => {
    const b = path[i + 1];
    if (!b) return void points.push(a);
    const pieces = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 16));
    for (let k = 0; k < pieces; k++) points.push([a[0] + ((b[0] - a[0]) * k) / pieces, a[1] + ((b[1] - a[1]) * k) / pieces]);
  });
  const last = points.length - 1;
  const tops = points.map((_, i) => {
    const end = Math.min(1, 0.35 + (Math.min(i, last - i) / Math.max(1, last)) * 3);
    return height * end * (0.86 + random() * 0.2);
  });
  const back = points.map((p, i): Flat => {
    const [a, b] = [points[Math.max(0, i - 1)]!, points[Math.min(last, i + 1)]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [p[0] - ((b[1] - a[1]) / length) * deep, p[1] + ((b[0] - a[0]) / length) * deep];
  });
  let along = 0;
  for (let i = 0; i < last; i++) {
    const [a, b, c, d] = [points[i]!, points[i + 1]!, back[i + 1]!, back[i]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    // The face, straight at its foot where the tombs are cut, and the slope behind its edge.
    out.quad([a[0], a[1], -4], [b[0], b[1], -4], [b[0], b[1], tops[i + 1]!], [a[0], a[1], tops[i]!], CLIFF, [[along, 0], [along + length, 0], [along + length, tops[i + 1]!], [along, tops[i]!]]);
    out.quad([a[0], a[1], tops[i]!], [b[0], b[1], tops[i + 1]!], [c[0], c[1], tops[i + 1]! * 0.75], [d[0], d[1], tops[i]! * 0.75], CLIFF_TOP);
    along += length;
  }
  for (const i of [0, last]) {
    const [a, d] = [points[i]!, back[i]!];
    const [p, q] = i === 0 ? [d, a] : [a, d];
    out.quad([p[0], p[1], -4], [q[0], q[1], -4], [q[0], q[1], tops[i]! * (i === 0 ? 1 : 0.75)], [p[0], p[1], tops[i]! * (i === 0 ? 0.75 : 1)], CLIFF_TOP);
  }
}

/** A person or a god in relief, facing out, `tall` metres high. */
function figure(out: Solids, x: number, y: number, z: number, tall: number, surface = FIGURE): void {
  out.box(x, y, tall * 0.26, 0.24, z, z + tall * 0.8, surface).box(x, y, tall * 0.15, 0.26, z + tall * 0.8, z + tall, surface);
}

/** A rider in relief, who looks to the right if `way` is 1 and to the left if it is -1. */
function rider(out: Solids, x: number, y: number, z: number, tall: number, way: number): void {
  const w = tall * 0.8;
  out.box(x, y, w, 0.3, z + tall * 0.28, z + tall * 0.58, FIGURE).box(x + way * w * 0.55, y, w * 0.24, 0.3, z + tall * 0.42, z + tall * 0.76, FIGURE);
  for (const leg of [-0.42, -0.26, 0.26, 0.42]) out.box(x + leg * w, y, w * 0.09, 0.28, z, z + tall * 0.3, FIGURE);
  figure(out, x - way * w * 0.05, y + 0.05, z + tall * 0.42, tall * 0.62);
}

/**
 * A tomb of an Achaemenid king: a cross `height` high cut into the cliff, its foot `lift` metres above the ground. Its middle bar is the front of a
 * palace, `width` wide, with four columns and a door, and the arm above holds the king before the fire. The front looks out of the cliff at y = 0.
 * `early` is one that was left unfinished, without its lower half.
 */
export function cruciform(out: Solids, { width, height, lift = 0, cut }: Of<'cruciform'>, look: Look): void {
  if (cut) {
    // The rock around it, cut back into the slope, and the level ground before it.
    out.box(0, -cut[1] / 2 - 0.2, cut[0], cut[1], -6, cut[2], CLIFF, CLIFF_TOP);
  }
  const arm = width * 0.58;
  const [z1, z2] = [lift + height * 0.3, lift + height * 0.63];
  const panel = (w: number, low: number, high: number) => {
    // A shaded edge stands for the depth of the cutting.
    out.box(0, 0, w + 0.9, 0.5, low - 0.4, high + 0.5, EDGE).box(0, 0.15, w, 0.5, low, high, SMOOTH);
  };
  if (look !== 'early') panel(arm, lift, z1);
  panel(arm, z2, lift + height);
  panel(width, z1, z2);
  const bar = z2 - z1;
  if (look !== 'early') {
    for (const x of [-0.375, -0.125, 0.125, 0.375]) {
      out.round(x * width, 0.4, z1, z1 + bar * 0.76, bar * 0.055, bar * 0.05, FIGURE, 8).box(x * width, 0.55, bar * 0.36, 0.7, z1 + bar * 0.76, z1 + bar * 0.86, FIGURE);
    }
    out.box(0, 0.35, bar * 0.2, 0.3, z1, z1 + bar * 0.5, SHADE).box(0, 0.4, bar * 0.36, 0.5, z1 + bar * 0.5, z1 + bar * 0.58, FIGURE);
  }
  out.box(0, 0.45, width * 0.98, 0.6, z1 + bar * 0.88, z2 - 0.1, FIGURE);
  // The throne carried by two rows of the peoples, the king on it before the altar of the fire, and the winged figure above.
  const up = lift + height - z2;
  for (const row of [0, 1]) for (let i = 0; i < 12; i++) figure(out, (-0.38 + (0.76 * (i + 0.5)) / 12) * arm, 0.45, z2 + up * (0.05 + row * 0.2), up * 0.17);
  for (const row of [0.235, 0.44]) out.box(0, 0.45, arm * 0.84, 0.35, z2 + up * (row - 0.012), z2 + up * (row + 0.012), FIGURE);
  figure(out, -arm * 0.22, 0.5, z2 + up * 0.5, up * 0.32);
  out.box(arm * 0.2, 0.5, arm * 0.12, 0.35, z2 + up * 0.46, z2 + up * 0.68, FIGURE);
  out.box(0, 0.5, arm * 0.3, 0.3, z2 + up * 0.8, z2 + up * 0.85, FIGURE).box(0, 0.5, arm * 0.05, 0.3, z2 + up * 0.78, z2 + up * 0.95, FIGURE);
}

/** A relief cut into the rock, `width` by `height`, its foot `lift` above the ground: a panel with `riders` who meet, or `people` who stand. */
export function relief(out: Solids, { width, height, lift = 0.8, riders = 0, people = 0, rock }: Of<'relief'>): void {
  if (rock) out.box(0, -rock[0] / 2, width + 3, rock[0], -2, rock[1], CLIFF, CLIFF_TOP);
  out.box(0, 0, width + 0.5, 0.4, lift - 0.25, lift + height + 0.3, EDGE).box(0, 0.1, width, 0.4, lift, lift + height, SMOOTH);
  const room = riders ? width * (riders === 1 ? 0.45 : 0.62) : 0;
  for (let i = 0; i < riders; i++) rider(out, riders === 1 ? -width * 0.12 : -room / 2 + (room * (i + 0.5)) / riders, 0.4, lift + height * 0.06, height * 0.86, i % 2 || riders === 1 ? -1 : 1);
  for (let i = 0; i < people; i++) {
    const x = riders ? (i % 2 ? 1 : -1) * (room / 2 + (width / 2 - room / 2) * ((Math.floor(i / 2) + 0.6) / Math.ceil(people / 2 + 0.2))) : -width / 2 + (width * (i + 0.5)) / people;
    figure(out, x, 0.38, lift + height * 0.05, height * (riders ? 0.62 : i === Math.floor(people / 2) ? 0.88 : 0.72));
  }
}

/** The Cube of Zoroaster: a tower of white limestone on three steps, with blind windows of black stone in three rows, and a stair to its door. */
export function kaba(out: Solids, { side, height, stair }: Of<'kaba'>, look: Look): void {
  const white = plain([214, 204, 182]);
  const black = plain([70, 68, 66]);
  for (let i = 0; i < 3; i++) out.box(0, 0, side + 2.4 - i * 0.8, side + 2.4 - i * 0.8, -1.5, 0.3 * (i + 1), STONE);
  const foot = 0.9;
  out.box(0, 0, side, side, foot, height - 0.7, { material: MATERIAL.blocks, colour: white.colour }, null).box(0, 0, side + 0.3, side + 0.3, height - 0.7, height - 0.2, white).hip(0, 0, side, side, height - 0.2, 0.5, white, 0.1);
  // Corners stand out a little, as pilasters.
  for (const x of [-1, 1]) for (const y of [-1, 1]) out.box((x * (side - 0.9)) / 2, (y * (side - 0.9)) / 2, 1.1, 1.1, foot, height - 0.7, white);
  const tall = height - foot;
  for (const face of ['front', 'right', 'back', 'left'] as const) {
    const { to } = sided(face, side, side);
    for (const [z, w, h] of [[0.86, 0.6, 0.9], [0.64, 1, 1.2], [0.4, 0.9, 1.3]] as const) {
      if (face === 'front' && z === 0.4) continue;
      for (const s of [-1, 1]) block(out, to, [s * side * 0.21 - w / 2, s * side * 0.21 + w / 2, 0, 0.14], foot + tall * z - h / 2, foot + tall * z + h / 2, black);
    }
  }
  const { to } = sided('front', side, side);
  const door = foot + tall * 0.42;
  block(out, to, [-0.5, 0.5, 0, 0.16], door, door + 1.9, SHADE);
  block(out, to, [-0.9, 0.9, 0, 0.3], door + 1.9, door + 2.3, white);
  if (!stair) return;
  // The thirty steps are broken at the top.
  const count = 12;
  const kept = look === 'whole' ? count : Math.round(count * 0.6);
  for (let i = 0; i < kept; i++) block(out, to, [-1.1, 1.1, 0.2 + stair * (1 - (i + 1) / count), 0.2 + stair * (1 - i / count)], -1, (door * (i + 1)) / count, STONE);
}

/** The tents of 1971: `rows` avenues of tents in a star around a fountain, `radius` out, and the two great tents of the feast. As a ruin only the frames of iron stand. */
export function tentcity(out: Solids, { radius, rows, tents, great }: Of<'tentcity'>, look: Look): void {
  const cloth = [plain([60, 112, 158]), plain([216, 196, 140])];
  const red = plain([150, 52, 56]);
  const iron = plain([120, 116, 112]);
  const ruin = look === 'ruin';
  out.disc(0, 0, 0.15, 17, FLOOR, 28).round(0, 0, 0, 0.8, 11, 11, STONE, 24).disc(0, 0, 0.6, 10.5, { material: MATERIAL.water, colour: [92, 130, 140] }, 24);
  if (!ruin) out.round(0, 0, 0, 7, 0.9, 0.2, plain([224, 232, 236]), 8);
  const tent = (x: number, y: number, r: number, wall: number, top: number, skin: Surface) => {
    if (ruin) {
      for (const [px, py] of circle(x, y, r, 8)) {
        out.box(px, py, 0.25, 0.25, -0.5, wall, iron);
        out.triangle([px, py, wall], [px + 0.2, py + 0.2, wall], [x, y, top], iron).triangle([px + 0.2, py + 0.2, wall], [px, py, wall], [x, y, top], iron);
      }
      return;
    }
    out.round(x, y, -0.5, wall, r, r, skin, 12).round(x, y, wall - 0.5, wall, r + 0.3, r + 0.3, red, 12).round(x, y, wall, top, r + 0.4, 0.3, skin, 12);
  };
  const each = Math.ceil(tents / rows);
  for (let a = 0; a < rows; a++) {
    const angle = (a / rows) * 2 * Math.PI + Math.PI / 2 + Math.PI / rows;
    const [dx, dy] = [Math.cos(angle), Math.sin(angle)];
    for (let i = 0; i < each; i++) {
      const out_ = 34 + ((radius - 34) * Math.floor(i / 2)) / Math.max(1, Math.ceil(each / 2) - 1);
      const s = i % 2 ? 1 : -1;
      tent(dx * out_ - dy * s * 13, dy * out_ + dx * s * 13, 6.4, 3.4, 7.6, cloth[(a + (i >> 1)) % 2]!);
    }
  }
  if (!great) return;
  // The tent of honour, round, and the banqueting hall, a long one, both on the way to the terrace.
  const { honour, hall: [w, d], ahead } = great;
  tent(0, ahead, honour / 2, 6, 15, plain([226, 214, 178]));
  const y = ahead + honour / 2 + d / 2 + 10;
  if (ruin) for (let x = -w / 2; x <= w / 2; x += w / 7) for (const s of [-1, 1]) out.box(x, y + (s * d) / 2, 0.4, 0.4, -0.5, 7, iron);
  else out.box(0, y, w, d, -0.5, 7, cloth[0]!, null).hip(0, y, w, d, 7, 6, cloth[0]!, 0.6).box(0, y, w + 0.5, d + 0.5, 6.4, 7, red, null);
}
