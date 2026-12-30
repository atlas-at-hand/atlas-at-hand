// Solids for the buildings of Dubrovnik (ragusan): the round towers Minčeta and Bokar with their corbelled crowns, Fort Lovrijenac on its
// rock, Onofrio's two fountains, the Sponza and the Rector's Palace behind their porticos, the small churches with a bell-cote on the
// gable, the baroque ones, large houses, the ten halls of the Lazareti, the knight Orlando under his flag, the cross on Srđ, and what came by sea and rail: cruise ships,
// small boats and the tram. landmarks.ts calls them. Sizes are those of the recipe in content/dubrovnik/landmarks.yaml, and heights count from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'ragusan' }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** The pale limestone of Korčula and Vrnik, new, worn and in rough walls. */
const STONE = tone(MATERIAL.plain, [222, 212, 192]);
const WORN = tone(MATERIAL.blocks, [196, 184, 160]);
const WALLS = tone(MATERIAL.blocks, [210, 199, 175]);
const FLOOR = tone(MATERIAL.terrace, [206, 196, 174]);
const ROOF = tone(MATERIAL.tiles, [184, 104, 72]);
const SHADE = tone(MATERIAL.plain, [66, 60, 54]);
const WATER = tone(MATERIAL.water, [92, 138, 142]);
const LEAD = tone(MATERIAL.plain, [122, 134, 136]);
const BRONZE = tone(MATERIAL.plain, [104, 118, 98]);
const WHITE = tone(MATERIAL.plain, [242, 242, 240]);
const CREAM = tone(MATERIAL.plain, [226, 208, 160]);
const NAVY = tone(MATERIAL.plain, [40, 58, 92]);
const RED = tone(MATERIAL.plain, [176, 48, 44]);
const floors = (across: number, up: number, colour: readonly [number, number, number] = [218, 207, 184]) => tone(MATERIAL.windows, colour, across, up);

/** A building of Dubrovnik `width` across its front and `depth` deep. */
export function ragusan(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'rondel': return rondel(out, shape, look, seed);
    case 'lovrijenac': return lovrijenac(out, shape);
    case 'fountain': return fountain(out, shape);
    case 'sponza': return palace(out, shape, look, seed, true);
    case 'rector': return palace(out, shape, look, seed, false);
    case 'chapel': return chapel(out, shape, look, seed);
    case 'church': return church(out, shape, look, seed);
    case 'house': return house(out, shape);
    case 'lazaret': return lazaret(out, shape);
    case 'orlando': return orlando(out, shape);
    case 'cross': return cross(out, shape);
    case 'liner': return liner(out, shape);
    case 'tram': return tram(out, shape);
    case 'boats': return boats(out, shape);
  }
}

/** Merlons along the edge of a flat top that runs anticlockwise. */
function crown(out: Solids, ring: readonly Flat[], z: number, every: number, size: number, surface = WALLS): void {
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % ring.length]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const count = Math.max(1, Math.round(length / every));
    const [dx, dy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    for (let j = 0; j < count; j++) {
      const at = ((j + 0.5) * length) / count;
      const [x, y] = [a[0] + dx * at - dy * 0.4, a[1] + dy * at + dx * 0.4];
      const [hx, hy] = [(dx * size) / 2, (dy * size) / 2];
      const [nx, ny] = [-dy * 0.35, dx * 0.35];
      out.prism([[x - hx - nx, y - hy - ny], [x + hx - nx, y + hy - ny], [x + hx + nx, y + hy + ny], [x - hx + nx, y - hy + ny]], z, z + 1.7, surface);
    }
  });
}

const circle = (r: number, sides: number): Flat[] => Array.from({ length: sides }, (_, i): Flat => [r * Math.cos((i / sides) * 2 * Math.PI), r * Math.sin((i / sides) * 2 * Math.PI)]);

/** A great round tower: a sloping foot, a crown that stands out on corbels under merlons, and on Minčeta a slim second tower on top. */
function rondel(out: Solids, { width, height, turret }: Recipe, look: Look, seed: number): void {
  const r = width / 2;
  const body = turret ? height * 0.7 : height;
  if (look !== 'whole') return ragged(out, circle(r, 20), 0, height * 0.3, WORN, 2.4, seed);
  out.round(0, 0, -8, body * 0.45, r * 1.06, r, WALLS, 28).round(0, 0, body * 0.45, body - 3.4, r, r, WALLS, 28);
  // The corbels, dark between them, and the parapet over them.
  out.round(0, 0, body - 3.4, body - 1.8, r, r + 1.3, tone(MATERIAL.arcade, [190, 178, 154], 1.6, 1.4), 28);
  out.round(0, 0, body - 1.8, body - 0.2, r + 1.3, r + 1.3, WALLS, 28);
  out.disc(0, 0, body - 1.2, r + 1.3, FLOOR, 28);
  crown(out, circle(r + 1.3, 24), body - 0.2, 2.6, 1.5);
  if (turret) {
    out.round(0, 0, body - 1.2, height - 2, r * 0.46, r * 0.46, WALLS, 20);
    out.round(0, 0, height - 2, height - 1.2, r * 0.46, r * 0.56, WORN, 20).round(0, 0, height - 1.2, height - 0.2, r * 0.56, r * 0.56, WALLS, 20);
    out.disc(0, 0, height - 0.8, r * 0.56, FLOOR, 20);
    crown(out, circle(r * 0.56, 14), height - 0.4, 1.9, 1.1);
  }
}

/** A fort that fills the top of a sea rock: high blind walls towards the sea, three floors of terraces, and a court with arches. The front looks at the town. */
function lovrijenac(out: Solids, { width, depth, height }: Recipe): void {
  const [w, d] = [width / 2, depth / 2];
  const ring: Flat[] = [[-w * 0.62, -d], [w * 0.5, -d], [w, -d * 0.2], [w * 0.7, d * 0.75], [w * 0.1, d], [-w, d * 0.45], [-w, -d * 0.45]];
  const low = height * 0.78;
  out.prism(ring, -12, low, WALLS, FLOOR);
  crown(out, ring, low, 3, 1.8);
  // The higher part on the side of the sea, with its own platform.
  const upper: Flat[] = [[-w * 0.6, -d * 0.97], [w * 0.48, -d * 0.97], [w * 0.94, -d * 0.2], [w * 0.5, d * 0.12], [-w * 0.55, d * 0.1], [-w * 0.95, -d * 0.4]];
  out.prism(upper, low - 1, height, WALLS, FLOOR);
  crown(out, upper, height, 3, 1.8);
  // The court, seen as a dark well with a pale floor.
  out.box(0, -d * 0.3, width * 0.3, depth * 0.24, height, height + 0.05, SHADE);
  out.wall([w * 0.02, d * 0.99], [-w * 0.1, d * 0.93], 0, 3.4, SHADE);
}

/** A cistern with sixteen sides, a carved mask with a spout on each, under a dome of rough brick that lost its ornaments in 1667, or the small fountain with its cup. */
function fountain(out: Solids, { width, height, turret }: Recipe): void {
  const r = width / 2;
  if (turret) {
    out.round(0, 0, -0.5, 0.3, r * 1.15, r * 1.15, FLOOR, 8).disc(0, 0, 0.3, r * 1.15, FLOOR, 8);
    out.round(0, 0, 0.3, 1.2, r, r, STONE, 8).disc(0, 0, 1.05, r, WATER, 8);
    out.column(0, 0, 1, height * 0.42, STONE, 0.3).round(0, 0, height * 0.55, height * 0.68, 0.3, r * 0.5, STONE, 12).disc(0, 0, height * 0.68, r * 0.5, WATER, 12);
    return void out.dome(0, 0, height * 0.68, r * 0.2, height * 0.32, STONE, { sides: 8, rings: 3 });
  }
  const eaves = height * 0.56;
  out.round(0, 0, -1, 0.35, r * 1.22, r * 1.22, FLOOR, 16).disc(0, 0, 0.35, r * 1.22, FLOOR, 16);
  out.round(0, 0, 0.35, 1.2, r * 1.12, r * 1.12, STONE, 16).round(0, 0, 1.2, 1.2, r * 1.12, r, STONE, 16);
  out.disc(0, 0, 1.0, r * 1.1, WATER, 16);
  out.round(0, 0, 0, eaves, r, r, STONE, 16);
  for (let i = 0; i < 16; i++) {
    const angle = (i / 16) * 2 * Math.PI;
    out.column(r * Math.cos(angle), r * Math.sin(angle), 1, eaves - 1, WORN, 0.17);
  }
  out.round(0, 0, eaves, eaves + 0.4, r + 0.3, r + 0.35, STONE, 16).disc(0, 0, eaves + 0.4, r + 0.35, STONE, 16);
  out.dome(0, 0, eaves + 0.4, r * 0.86, height - eaves - 0.4, tone(MATERIAL.plain, [190, 164, 136]), { sides: 16, rings: 5 });
}

/** A palace around a court with arcades on two floors. Its front has a portico of round arches: under Gothic windows and an attic with merlons on the Sponza, between two low corner towers on the Rector's Palace. */
function palace(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number, sponza: boolean): void {
  const front = depth / 2;
  if (look !== 'whole') {
    ragged(out, rectangle(0, 0, width, depth), 0, height * 0.55, WORN, 1.2, seed);
    return ragged(out, rectangle(0, 0, width * 0.4, depth * 0.4), 0, height * 0.35, WORN, 1, seed + 3);
  }
  const porch = 4.6;
  const floor = height * (sponza ? 0.36 : 0.48);
  const [cw, cd] = [width * 0.36, depth * 0.36];
  const wall = floors(3.2, height - floor > 7 ? (height - floor) / 2 : height - floor);
  // Four wings around the court. The front wing stands back behind the portico on the ground floor.
  const wings: [number, number, number, number][] = [
    [0, -(depth + cd) / 4, width, (depth - cd) / 2],
    [-(width + cw) / 4, 0, (width - cw) / 2, cd],
    [(width + cw) / 4, 0, (width - cw) / 2, cd],
  ];
  for (const [x, y, w, d] of wings) out.box(x, y, w, d, -3, height, wall, null);
  const deep = (depth - cd) / 2;
  out.box(0, front - (deep + porch) / 2, width, deep - porch, -3, floor, WALLS, null).box(0, front - deep / 2, width, deep, floor, height, wall, null);
  out.lid(rectangle(0, front - porch / 2, width, porch), 0.25, FLOOR);
  const side = sponza ? 0 : width * 0.2;
  const bays = 5;
  const open = width - side * 2;
  for (const flank of sponza ? [] : [-1, 1]) out.box(flank * (width - side) / 2, front - porch / 2, side, porch, -3, floor, WALLS, null);
  for (let i = 0; i <= bays; i++) out.column(-open / 2 + 0.6 + ((open - 1.2) * i) / bays, front - 0.5, 0, floor * 0.68, STONE, 0.42);
  // The arches as a band over the columns.
  out.box(0, front - 0.5, open, 0.8, floor * 0.82, floor, STONE);
  for (let i = 0; i <= bays; i++) out.box(-open / 2 + 0.6 + ((open - 1.2) * i) / bays, front - 0.5, 1.5, 0.8, floor * 0.66, floor * 0.84, STONE);
  // The court and its arcades.
  out.lid(rectangle(0, 0, cw, cd), 0.2, FLOOR);
  const ring = rectangle(0, 0, cw, cd);
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % 4]!;
    out.wall(b, a, 0.2, height * 0.5, tone(MATERIAL.arcade, [214, 203, 180], 3, height * 0.25)).wall(b, a, height * 0.5, height, tone(MATERIAL.arcade, [214, 203, 180], 2.2, height * 0.25));
  });
  // Tiled roofs that fall to the street and to the court.
  const outer = rectangle(0, 0, width + 0.8, depth + 0.8);
  const inner = rectangle(0, 0, cw - 0.6, cd - 0.6);
  outer.forEach((a, i) => {
    const j = (i + 1) % 4;
    const [b, c, d] = [outer[j]!, inner[j]!, inner[i]!];
    const middle = (p: Flat, q: Flat): Flat => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
    const [e, f] = [middle(a, d), middle(b, c)];
    const rise = height + 2.3;
    out.quad([...a, height], [...b, height], [...f, rise], [...e, rise], ROOF).quad([...e, rise], [...f, rise], [...c, height], [...d, height], ROOF);
  });
  if (sponza) {
    // The attic with its niche for St Blaise, under merlons.
    out.box(0, front - 0.6, width, 1, height, height + 1.4, STONE);
    crown(out, [[width / 2, front - 0.1], [-width / 2, front - 0.1]], height + 1.4, 1.7, 0.8, STONE);
    out.box(0, front - 0.6, 2.4, 1.2, height * 0.72, height + 3, STONE).box(0, front + 0.05, 1.1, 0.2, height * 0.76, height * 0.95, SHADE);
  }
}

/** A small church: one nave under tiles, a round window and a door in the gable front, and a bell-cote with one or three openings on top. Some have a low dome or an apse. */
function chapel(out: Solids, { width, depth, height, bells = 1, dome, porch }: Recipe, look: Look, seed: number): void {
  const front = depth / 2;
  if (look !== 'whole') return ragged(out, rectangle(0, 0, width, depth), 0, height * 0.6, WORN, 0.8, seed);
  const eaves = height * 0.74;
  out.box(0, 0, width, depth, -4, eaves, WALLS, null).gable(0, 0, width, depth, eaves, height - eaves, ROOF, WALLS, 0.25);
  out.round(0, -front, -4, eaves * 0.82, width * 0.3, width * 0.3, WALLS, 10, [180, 360]).round(0, -front, eaves * 0.82, eaves * 1.02, width * 0.33, 0.1, ROOF, 10, [180, 360]);
  out.box(0, front - 0.2, width, 0.6, eaves * 0.98, height + 0.25, STONE);
  const door = Math.min(1.9, width * 0.26);
  out.box(0, front + 0.12, door + 0.7, 0.3, -1, height * 0.42, STONE).box(0, front + 0.2, door, 0.32, 0, height * 0.37, SHADE);
  out.box(0, front + 0.14, door * 0.75, 0.12, height * 0.58, height * 0.58 + door * 0.75, SHADE);
  // The bell-cote: a wall with openings on the gable.
  const [w, tall] = [bells * 1.3 + 0.7, Math.min(3.4, height * 0.36)];
  const foot = height + 0.2;
  out.box(0, front - 0.25, w, 0.7, foot, foot + 0.5, STONE).box(0, front - 0.25, w, 0.7, foot + tall * 0.72, foot + tall, STONE);
  for (let i = 0; i <= bells; i++) out.box(-w / 2 + 0.25 + ((w - 0.5) * i) / bells, front - 0.25, 0.5, 0.7, foot, foot + tall, STONE);
  for (let i = 0; i < bells; i++) out.round(-w / 2 + 0.25 + ((w - 0.5) * (i + 0.5)) / bells, front - 0.25, foot + tall * 0.36, foot + tall * 0.66, 0.34, 0.16, BRONZE, 8);
  if (dome) out.round(0, 0, eaves, dome * 0.8, width * 0.3, width * 0.3, WALLS, 12).round(0, 0, dome * 0.8, dome, width * 0.34, 0.1, ROOF, 12);
  if (porch) {
    out.lid(rectangle(0, front + porch / 2, width, porch), 0.2, FLOOR);
    for (const x of [-0.46, -0.16, 0.16, 0.46]) out.column(x * width, front + porch - 0.3, 0, eaves * 0.55, STONE, 0.2);
    out.quad([-width / 2 - 0.3, front + porch + 0.2, eaves * 0.55], [width / 2 + 0.3, front + porch + 0.2, eaves * 0.55], [width / 2 + 0.3, front, eaves * 0.8], [-width / 2 - 0.3, front, eaves * 0.8], ROOF);
  }
}

/** A baroque church: a high nave under tiles between low aisles, a stone front with pilasters and a gable, and on some a transept, a dome of lead on a drum or two small bell towers. */
function church(out: Solids, { width, depth, height, transept, dome, towers }: Recipe, look: Look, seed: number): void {
  const front = depth / 2;
  if (look !== 'whole') return ragged(out, rectangle(0, 0, width, depth), 0, height * 0.6, WORN, 1, seed);
  const [nave, low, rise] = [width * 0.56, height * 0.6, height * 0.14];
  const side = floors(width * 0.22, low);
  out.box(0, 0, width, depth, -4, low, side, null).hip(0, 0, width, depth, low, height * 0.12, ROOF, 0.3);
  out.box(0, 0, nave, depth - 0.6, low, height, floors(nave * 0.36, height - low), null).gable(0, 0, nave, depth - 0.6, height, rise, ROOF, WALLS, 0.3);
  const crossing = -depth * 0.16;
  if (transept) out.box(0, crossing, transept, nave, -4, height, side, null).gableAcross(0, crossing, transept, nave, height, rise, ROOF, WALLS, 0.3);
  // The front: two orders of pilasters, the upper one narrower, a cornice between them and a low gable.
  const half = height * 0.62;
  const upper = nave + 1.6;
  out.box(0, front, width + 0.6, 1.2, -4, half, STONE).box(0, front, upper, 1.2, half, height + 0.6, STONE);
  out.box(0, front + 0.2, width + 1.2, 1.6, half, half + 0.7, STONE).box(0, front + 0.2, upper + 0.8, 1.6, height + 0.6, height + 1.2, STONE);
  out.gable(0, front, upper, 1.2, height + 1.2, rise, STONE, STONE, 0.2);
  for (const x of [-0.48, -0.27, -0.13, 0.13, 0.27, 0.48]) {
    out.box(x * width, front + 0.8, width * 0.035, 0.6, 0, half, WORN);
    if (Math.abs(x) < 0.3) out.box(x * width, front + 0.8, width * 0.035, 0.5, half + 0.7, height + 0.6, WORN);
  }
  const door = width * 0.13;
  out.box(0, front + 0.62, door, 0.3, 0, half * 0.5, SHADE).box(0, front + 0.62, door * 0.9, 0.3, half + height * 0.1, height * 0.94, SHADE);
  out.box(0, front + 1.6, width * 0.5, 3.2, -4, 0.5, FLOOR);
  if (dome) {
    const r = Math.min(width, depth) * 0.23;
    const drum = Math.max(height + rise + 0.5, dome - r * 2.1);
    const y = transept ? crossing : 0;
    out.box(0, y, r * 2.2, r * 2.2, height * 0.8, height + rise * 0.8, WALLS, ROOF);
    out.round(0, y, height, drum, r, r, floors(r * 0.7, drum - height), 20).round(0, y, drum, drum + 0.5, r + 0.4, r + 0.4, STONE, 20);
    out.dome(0, y, drum + 0.4, r * 1.02, r * 1.1, LEAD, { sides: 20, rings: 6 });
    out.round(0, y, drum + r * 1.05, dome - 1, r * 0.2, r * 0.2, STONE, 8).round(0, y, dome - 1, dome, r * 0.24, 0.1, LEAD, 8);
  }
  if (towers) {
    for (const x of [-1, 1]) {
      const at = x * (width / 2 - 2);
      out.box(at, front - 1.8, 4, 4, half, towers * 0.76, WALLS, null).box(at, front - 1.8, 4.2, 4.2, towers * 0.76, towers * 0.9, tone(MATERIAL.openArcade, [222, 212, 192], 2.1, towers * 0.13), STONE);
      out.dome(at, front - 1.8, towers * 0.9, 1.9, towers * 0.08, LEAD, { sides: 8, rings: 3 });
    }
  }
}

/** A large stone house with rows of windows under a tiled roof. */
function house(out: Solids, { width, depth, height }: Recipe): void {
  const eaves = height * 0.84;
  out.box(0, 0, width, depth, -4, eaves, floors(3, 3.4), null).hip(0, 0, width, depth, eaves, height - eaves, ROOF, 0.4);
  out.box(0, depth / 2 + 0.1, 1.9, 0.3, -1, 3, STONE).box(0, depth / 2 + 0.2, 1.3, 0.3, 0, 2.6, SHADE);
}

/** Ten long halls side by side with their gables to the sea, a walled court between each pair, and houses for the guards along the road. The front is the sea's side. */
function lazaret(out: Solids, { width, depth, height }: Recipe): void {
  const halls = 10;
  const step = width / (halls * 1.5);
  const long = depth * 0.78;
  const wall = floors(3, height * 0.6);
  out.box(0, 0, width, depth, -6, 0.2, WALLS, FLOOR);
  for (let pair = 0; pair < halls / 2; pair++) {
    const left = -width / 2 + pair * step * 3;
    for (const x of [left + step * 0.5, left + step * 2.5]) out.box(x, depth / 2 - long / 2, step, long, -4, height * 0.68, wall, null).gable(x, depth / 2 - long / 2, step, long, height * 0.68, height * 0.32, ROOF, WALLS, 0.2);
    // The court between them, closed by a wall towards the sea.
    out.box(left + step * 1.5, depth / 2 - 0.4, step, 0.8, -4, height * 0.42, WALLS);
    out.box(left + step * 1.5, -depth / 2 + depth * 0.1, step * 0.8, depth * 0.2, -4, height * 0.8, wall, null).hip(left + step * 1.5, -depth / 2 + depth * 0.1, step * 0.8, depth * 0.2, height * 0.8, height * 0.22, ROOF, 0.2);
  }
  out.box(0, -depth / 2 + 0.4, width, 0.8, -4, height * 0.5, WALLS);
}

/** A stone pillar with a knight carved on it, sword in hand, and the flag of the republic with St Blaise over him. */
function orlando(out: Solids, { height, turret }: Recipe): void {
  const pillar = height * (turret ? 0.45 : 0.9);
  out.box(0, 0, 2.6, 2.6, -1, 0.5, STONE).box(0, 0, 1.9, 1.9, 0.5, 0.9, STONE).box(0, 0, 1.1, 1.1, 0.9, pillar, WORN).box(0, 0, 1.6, 1.6, pillar, pillar + 0.35, STONE);
  out.box(0, 0.7, 0.7, 0.4, 1.1, pillar * 0.8, STONE).dome(0, 0.72, pillar * 0.8, 0.24, 0.42, STONE, { sides: 8, rings: 3 }).box(0.45, 0.85, 0.12, 0.12, pillar * 0.4, pillar * 0.95, WORN);
  if (turret) {
    out.column(0, 0, pillar, height - pillar, WORN, 0.09);
    out.quad([0.1, 0, height - 2.2], [3, 0.4, height - 2.4], [3, 0.4, height - 0.5], [0.1, 0, height - 0.3], WHITE).quad([3, 0.36, height - 2.4], [0.1, -0.04, height - 2.2], [0.1, -0.04, height - 0.3], [3, 0.36, height - 0.5], WHITE);
  }
}

/** A white cross on a stepped foot. */
function cross(out: Solids, { height }: Recipe): void {
  const thick = height * 0.09;
  out.box(0, 0, height * 0.5, height * 0.5, -2, height * 0.05, STONE).box(0, 0, height * 0.3, height * 0.3, height * 0.05, height * 0.12, STONE);
  out.box(0, 0, thick, thick, height * 0.12, height, WHITE).box(0, 0, height * 0.52, thick, height * 0.66, height * 0.66 + thick, WHITE);
}

/** A cruise ship: a hull with a sharp bow at the front, a dozen decks of balconies, lifeboats along the side, and a funnel. */
function liner(out: Solids, { width, depth, height }: Recipe): void {
  const [w, d] = [width / 2, depth / 2];
  const hull = (share: number, bow: number, stern: number): Flat[] => [[-w * share, -d + stern], [w * share, -d + stern], [w * share, d * 0.66 - bow], [w * share * 0.62, d * 0.86 - bow], [0, d - bow], [-w * share * 0.62, d * 0.86 - bow], [-w * share, d * 0.66 - bow]];
  const decks = tone(MATERIAL.balconies, [238, 239, 238], 3, 3);
  out.prism(hull(1, 0, 0), -2, height * 0.12, NAVY, null).prism(hull(1, 0, 0), height * 0.12, height * 0.26, WHITE, FLOOR);
  out.prism(hull(0.94, depth * 0.09, depth * 0.03), height * 0.26, height * 0.62, decks, FLOOR);
  out.prism(hull(0.86, depth * 0.15, depth * 0.07), height * 0.62, height * 0.76, decks, FLOOR);
  for (const side of [-1, 1]) for (let y = -d * 0.66; y < d * 0.5; y += 13) out.box(side * w * 0.96, y, w * 0.12, 9, height * 0.27, height * 0.32, tone(MATERIAL.plain, [226, 124, 52]), WHITE);
  out.box(0, d * 0.02, w * 0.9, depth * 0.1, height * 0.76, height * 0.765, WATER).box(0, d * 0.4, w * 1.2, depth * 0.05, height * 0.76, height * 0.84, WHITE);
  out.box(0, -d * 0.52, w * 0.7, depth * 0.07, height * 0.76, height, NAVY, SHADE).column(0, d * 0.4, height * 0.84, height * 0.14, WHITE, 0.6);
}

/** Small boats of today moored in rows, `width` along a row and `depth` from the first row to the last, some with an awning. */
function boats(out: Solids, { width, depth }: Recipe): void {
  const rows = Math.max(1, Math.round(depth / 11));
  const count = Math.max(1, Math.round(width / 4.4));
  for (let row = 0; row < rows; row++) {
    for (let i = 0; i < count; i++) {
      const chance = Math.abs(Math.sin((row * 31 + i + 1) * 12.9898) * 43758.5453) % 1;
      if (chance < 0.25) continue;
      const long = 5 + chance * 3.4;
      const back = out.shift(((i + 0.5) / count - 0.5) * width, ((row + 0.5) / rows - 0.5) * depth, 0, (row % 2 ? 180 : 0) + (chance - 0.6) * 24);
      const hull: Flat[] = [[-long * 0.16, -long / 2], [long * 0.16, -long / 2], [long * 0.17, long * 0.12], [0, long / 2], [-long * 0.17, long * 0.12]];
      out.prism(hull, -0.4, 0.75, chance > 0.8 ? NAVY : WHITE, tone(MATERIAL.plain, [196, 176, 142]));
      if (chance > 0.55) out.box(0, -long * 0.08, long * 0.24, long * 0.28, 0.75, 1.9, WHITE);
      back();
    }
  }
}

/** A tram car of the narrow gauge with a trailer, cream over red, with its pole to the wire. */
function tram(out: Solids, { width, depth, height }: Recipe): void {
  const car = depth * 0.47;
  for (const [i, y] of [depth * 0.265, -depth * 0.265].entries()) {
    out.box(0, y, width, car, 0.5, height * 0.42, RED).box(0, y, width * 0.98, car, height * 0.42, height * 0.84, tone(MATERIAL.windows, [226, 208, 160], 1.3, height * 0.42)).box(0, y, width * 1.04, car * 1.02, height * 0.84, height * 0.94, CREAM);
    out.box(0, y, width * 0.8, car * 0.7, 0, 0.5, SHADE);
    if (!i) out.box(0, y, 0.12, 0.12, height * 0.94, height * 1.35, SHADE).box(0, y, width * 0.8, 0.12, height * 1.35, height * 1.4, SHADE);
  }
}
