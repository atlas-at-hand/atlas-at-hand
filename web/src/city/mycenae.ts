// Solids for things of Mycenae, Tiryns and Lerna that no other city has: the beehive tombs, the Lion Gate, the grave circles,
// the palace halls with their courts, the vaulted passages in the walls and the round building of Tiryns. landmarks.ts calls
// them. Sizes are those of the recipe in content/mycenae/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, type Point, rectangle, type Solids } from './solids';

type Flat = readonly [number, number];
type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const BOULDERS: Surface = { material: MATERIAL.blocks, colour: [176, 164, 142], a: 2, b: 1.2 };
const CONGLOMERATE: Surface = { material: MATERIAL.blocks, colour: [188, 168, 136], a: 1.6, b: 0.9 };
const RUBBLE: Surface = { material: MATERIAL.blocks, colour: [178, 164, 138] };
const LIMESTONE: Surface = { material: MATERIAL.plain, colour: [206, 198, 180] };
const PLASTER: Surface = { material: MATERIAL.plain, colour: [226, 212, 184] };
const FLOOR: Surface = { material: MATERIAL.plain, colour: [214, 194, 160] };
const EARTH: Surface = { material: MATERIAL.sand, colour: [196, 174, 136] };
const TURF: Surface = { material: MATERIAL.grass, colour: [138, 134, 88] };
const RED: Surface = { material: MATERIAL.plain, colour: [150, 62, 46] };
const GREEN: Surface = { material: MATERIAL.plain, colour: [104, 128, 108] };
const ROOF: Surface = { material: MATERIAL.plain, colour: [184, 160, 124] };
const BURNED: Surface = { material: MATERIAL.plain, colour: [112, 72, 54] };

/** A band of a cone between two rings, over the angles from `from` to `to` in degrees, anticlockwise from the right. */
function band(out: Solids, r0: number, z0: number, r1: number, z1: number, from: number, to: number, surface: Surface, inward = false): void {
  const parts = Math.max(6, Math.round((to - from) / 12));
  const at = (i: number, r: number, z: number): Point => {
    const a = ((from + ((to - from) * i) / parts) * Math.PI) / 180;
    return [r * Math.cos(a), r * Math.sin(a), z];
  };
  for (let i = 0; i < parts; i++) {
    if (inward) out.quad(at(i + 1, r0, z0), at(i, r0, z0), at(i, r1, z1), at(i + 1, r1, z1), surface);
    else out.quad(at(i, r0, z0), at(i + 1, r0, z0), at(i + 1, r1, z1), at(i, r1, z1), surface);
  }
}

/**
 * A beehive tomb: a corbelled chamber `diameter` across and `height` high under a mound, with its middle at the landmark's place, and an open
 * passage (`dromos`, width and length) up to a door (width and height) in a front of cut stone. `columns` are the green half columns of the
 * richest. `ruin` is one whose vault fell in, and `grass` the mound before anybody dug the passage out.
 */
export function beehive(out: Solids, { diameter, height, dromos: [wide, long], door: [dw, dh], columns }: Of<'beehive'>, look: Look, seed = 0): void {
  const r = diameter / 2;
  // The chamber is sunk into the slope, so that a part of its height shows, and the mound spreads around it.
  const top = height * 0.72;
  const foot = r + Math.max(5, height * 0.55);
  if (look === 'grass') {
    for (const [a, za, b, zb] of [[foot, -1, r * 1.05, top * 0.55], [r * 1.05, top * 0.55, r * 0.5, top * 0.8], [r * 0.5, top * 0.8, 0.1, top * 0.84]] as const) band(out, a, za, b, zb, 0, 360, TURF);
    return;
  }
  // The front stands where the passage meets the mound.
  const front = r + Math.max(2.5, r * 0.45);
  const face = Math.max(wide + 1.2, dw + 3.4);
  const high = Math.min(top, dh + 4.4);
  // The mound leaves a gap for the passage.
  const gap = (Math.atan2(wide / 2 + 0.9, front) * 180) / Math.PI;
  const [from, to] = [90 + gap, 450 - gap];
  const fallen = look === 'ruin';
  const crown = fallen ? r * 0.92 : r * 0.42;
  const shoulder = top * (fallen ? 0.72 : 0.66);
  band(out, foot, -1.5, r * 1.12, shoulder, from, to, TURF);
  if (fallen) {
    // An open pit ringed by the lower courses of the vault.
    band(out, r * 1.12, shoulder, crown, shoulder - 0.2, 0, 360, RUBBLE);
    band(out, r, 0.1, crown, shoulder - 0.2, 0, 360, CONGLOMERATE, true);
    out.lid(circle(0, 0, r, 26), 0.15, EARTH);
    ragged(out, circle(0, 0, crown + 0.6, 14), shoulder - 0.4, shoulder + 1.4, RUBBLE, 0.7, seed + 5);
  } else {
    band(out, r * 1.12, shoulder, crown, top * 0.96, 0, 360, TURF);
    band(out, crown, top * 0.96, 0.1, top, 0, 360, TURF);
  }
  // The mound over the door, behind the front.
  out.box(0, (front + r * 0.9) / 2 - 0.2, face, front - r * 0.9, 0, high - 0.4, RUBBLE, TURF);
  const back = front - 0.05;
  const side = (face - dw) / 2;
  for (const s of [-1, 1]) out.box(s * (dw + side) / 2, back - 0.5, side, 1, -1, high, CONGLOMERATE);
  out.box(0, back - 0.5, dw, 1, dh, high, CONGLOMERATE);
  // The lintel, and the triangle above it that takes the weight off.
  out.box(0, back + 0.08, dw + 2.6, 0.2, dh, dh + 0.9, LIMESTONE);
  out.quad([-dw / 2, back + 0.02, 0.05], [dw / 2, back + 0.02, 0.05], [dw / 2 - 0.12, back + 0.02, dh], [-dw / 2 + 0.12, back + 0.02, dh], S.dark);
  if (high - dh > 3) out.triangle([dw * 0.62, back + 0.12, dh + 0.95], [-dw * 0.62, back + 0.12, dh + 0.95], [0, back + 0.12, Math.min(high - 0.3, dh + 3.6)], S.dark);
  if (columns && !fallen) for (const s of [-1, 1]) {
    out.box(s * (dw / 2 + 0.75), back + 0.3, 0.9, 0.7, 0, 0.4, LIMESTONE);
    out.round(s * (dw / 2 + 0.75), back + 0.3, 0.4, dh + 0.6, 0.28, 0.36, GREEN, 9);
    out.round(s * (dw / 2 + 0.75), back + 0.3, dh + 1.3, high - 0.3, 0.2, 0.26, GREEN, 7);
    out.box(s * (dw / 2 + 0.75), back + 0.3, 0.9, 0.7, dh + 0.6, dh + 1, GREEN);
  }
  // The passage between two walls that fall with the slope.
  const end = front + long;
  out.lid([[-wide / 2, front], [wide / 2, front], [wide / 2, end], [-wide / 2, end]], 0.12, FLOOR);
  const steps = Math.max(4, Math.round(long / 4));
  const tall = (k: number) => Math.max(0.3, (high - 0.6) * (1 - k) ** 0.8);
  for (const s of [-1, 1]) for (let i = 0; i < steps; i++) {
    const [y0, y1] = [front + (long * i) / steps, front + (long * (i + 1)) / steps];
    const h = tall((i + 0.35) / steps);
    out.box(s * (wide / 2 + 0.6), (y0 + y1) / 2, 1.2, y1 - y0, -1.5, h, CONGLOMERATE);
    // The hill behind the wall.
    const inner = s * (wide / 2 + 1.2);
    const outer = (k: number) => s * (wide / 2 + 1.2 + tall(k) * 2.1);
    const ring: [Point, Point, Point, Point] = [[outer(i / steps), y0, -1], [outer((i + 1) / steps), y1, -1], [inner, y1, tall((i + 1) / steps)], [inner, y0, tall(i / steps)]];
    if (s > 0) out.quad(...ring, TURF);
    else out.quad(ring[1], ring[0], ring[3], ring[2], TURF);
    if (i === 0) out.triangle(s > 0 ? [outer(0), y0, -1] : [inner, y0, -1], [inner, y0, tall(0)], s > 0 ? [inner, y0, -1] : [outer(0), y0, -1], TURF);
  }
}

/**
 * The Lion Gate: a gate `width` wide between two posts under a lintel, with the slab of the two lions over it, at the back of a court `depth`
 * long between the wall and a bastion, all up to `height`. `ruin` stands without the top of its walls.
 */
export function liongate(out: Solids, { width, depth, height }: Of<'liongate'>, look: Look): void {
  const back = -depth / 2;
  const door = width * 0.95;
  const post = 0.62;
  const court = width + 4.1;
  const wall = look === 'whole' ? height : Math.min(height, door + 4.2);
  const lift = look === 'whole' ? 1 : 0.86;
  out.lid(rectangle(0, 0, court, depth), 0.12, FLOOR);
  // The wall on one side, and on the other the bastion, which stood to the right of an attacker, where no shield covered him.
  out.box(court / 2 + 2.2, 0, 4.4, depth, -2, wall * lift, CONGLOMERATE);
  out.box(-(court / 2 + 3.6), 0, 7.2, depth, -2, wall, CONGLOMERATE);
  const side = (court - width) / 2;
  for (const s of [-1, 1]) {
    out.box(s * (width + side) / 2, back - 1.6, side, 3.6, -1, wall, CONGLOMERATE);
    out.box(s * (width / 2 - post / 2 + 0.1), back + 0.1, post, 1.2, 0, door, LIMESTONE);
  }
  out.box(0, back + 0.05, width + 1.6, 2, door, door + 0.8, LIMESTONE);
  out.quad([-width / 2, back - 0.4, 0.05], [width / 2, back - 0.4, 0.05], [width / 2, back - 0.4, door], [-width / 2, back - 0.4, door], S.dark);
  // The wall steps back over the lintel and leaves a triangle, which the relief fills.
  const [low, peak] = [door + 0.8, door + 4.1];
  const half = 1.9;
  const y = back + 0.12;
  if (wall > peak) out.box(0, back - 1.6, width, 3.2, peak, wall, CONGLOMERATE);
  for (const s of [-1, 1]) {
    const [a, b, c]: [Point, Point, Point] = [[s * width / 2, y - 0.1, low], [s * width / 2, y - 0.1, peak], [0, y - 0.1, peak]];
    if (s > 0) out.triangle(a, b, c, CONGLOMERATE);
    else out.triangle(b, a, c, CONGLOMERATE);
  }
  out.triangle([half, y, low], [-half, y, low], [0, y, peak - 0.1], LIMESTONE);
  out.triangle([-half, y - 0.02, low], [half, y - 0.02, low], [0, y - 0.02, peak - 0.1], LIMESTONE);
  // Two lions with their forepaws on an altar, on either side of a column.
  const carved: Surface = { ...LIMESTONE, colour: [178, 168, 148] };
  out.box(0, y + 0.1, 0.9, 0.24, low + 0.05, low + 0.5, carved);
  out.round(0, y + 0.12, low + 0.5, low + 1.9, 0.1, 0.14, carved, 7);
  out.box(0, y + 0.12, 0.56, 0.24, low + 1.9, low + 2.1, carved);
  for (const s of [-1, 1]) {
    const body: [number, number][] = [[1.5, 0.1], [1.2, 0.1], [0.95, 0.85], [0.5, 0.5], [0.4, 0.62], [0.62, 1.25], [0.38, 1.95], [0.72, 1.85], [1.15, 1.1], [1.55, 0.6]];
    for (let i = 1; i + 1 < body.length; i++) {
      const [p, q, r] = [body[2]!, body[i]!, body[i + 1]!].map(([px, pz]): Point => [s * px, y + 0.18, low + pz]) as [Point, Point, Point];
      out.triangle(p, q, r, carved);
      out.triangle(p, r, q, carved);
    }
  }
}

/**
 * A circle of royal graves, `diameter` across, inside a wall `height` high: of field stones, or of two rings of upright slabs with a lid
 * (`slabs`), with its way in to the front. `stelae` carved stones stand over the graves. `floor` is the circle dug out, with its open shafts.
 */
export function shaftgraves(out: Solids, { diameter, height, stelae, slabs }: Of<'shaftgraves'>, look: Look, seed = 0): void {
  const r = diameter / 2;
  const random = dice(seed + 17);
  const gap = slabs ? 9 : 0;
  const [from, to] = [90 + gap, 450 - gap];
  const thick = slabs ? 1.35 : 1.55;
  const surface = slabs ? LIMESTONE : RUBBLE;
  if (look === 'grass') {
    band(out, r + 1, -1, r - 2, 0.6, 0, 360, TURF);
    out.lid(circle(0, 0, r - 2, 26), 0.6, TURF);
    return;
  }
  out.lid(circle(0, 0, r - thick, 30), 0.1, look === 'floor' ? EARTH : FLOOR);
  const tall = look === 'floor' && !slabs ? height * 0.6 : height;
  band(out, r, -2.5, r, tall, from, to, surface);
  band(out, r - thick, 0, r - thick, tall, from, to, surface, true);
  band(out, r, tall, r - thick, tall, from, to, surface);
  if (slabs) for (const s of [-1, 1]) {
    // The slabs turn inward at the entrance.
    const a = ((90 + s * gap) * Math.PI) / 180;
    out.box((r - thick / 2) * Math.cos(a), (r - thick / 2) * Math.sin(a), 0.3, thick + 0.8, 0, tall, surface);
  }
  const graves: Flat[] = [];
  for (let i = 0; i < Math.max(stelae, 4); i++) {
    const a = i * 2.4 + 0.7;
    const at = (r - 5.5) * Math.sqrt((i + 0.6) / Math.max(stelae, 4));
    graves.push([at * Math.cos(a), at * Math.sin(a)]);
  }
  graves.forEach(([x, y], i) => {
    const [w, d] = [2.4 + random() * 1.6, 3 + random() * 2.4];
    if (look === 'floor') {
      out.box(x, y, w + 0.8, d + 0.8, 0, 0.35, RUBBLE, null);
      out.lid(rectangle(x, y, w, d), 0.2, S.dark);
      return;
    }
    // A low heap over each shaft, and its stone.
    if (!slabs) out.prism(rectangle(x, y, w + 1, d + 1), 0, 0.45, EARTH, EARTH);
    if (i < stelae) out.box(x, y - (slabs ? 0 : d / 2), 1.1, 0.22, 0, 1.75, LIMESTONE);
  });
}

/**
 * The great hall of a Mycenaean palace, `width` across its front and `depth` deep: a porch with two columns, a front room and the hall with the
 * hearth under a raised roof, behind a `court` with columns along its sides. Its front looks into the court. `floor` is what the digs cleared,
 * with the round hearth and the bases of the four columns around it.
 */
export function palatial(out: Solids, { width, depth, height, court: [cw, cd] }: Of<'palatial'>, look: Look, seed = 0): void {
  const front = depth / 2;
  const wall = 1.1;
  const porch = depth * 0.18;
  const inner = front - porch;
  const middle = front + cd / 2;
  if (look === 'grass') {
    out.prism(rectangle(0, cd / 2, Math.max(width, cw), depth + cd), -2, 0.7, TURF);
    return;
  }
  if (look === 'ruin') {
    ragged(out, rectangle(0, 0, width, depth), 0, height * 0.5, BURNED, wall, seed + 3);
    ragged(out, rectangle(0, middle, cw, cd), 0, height * 0.3, BURNED, 0.9, seed + 9);
    out.lid(rectangle(0, 0, width - 1, depth - 1), 0.4, BURNED);
    out.lid(rectangle(0, middle, cw - 1, cd - 1), 0.2, EARTH);
    return;
  }
  // The hearth lies in the middle of the hall behind the front room.
  const hall = (-front + (inner - depth * 0.2)) / 2;
  const reach = Math.min(width, depth * 0.6) * 0.21;
  const spots: Flat[] = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]): Flat => [x! * reach, hall + y! * reach]);
  out.lid(rectangle(0, middle, cw, cd), 0.12, FLOOR);
  if (look === 'floor') {
    const low = 0.7;
    out.lid(rectangle(0, 0, width, depth), 0.14, FLOOR);
    for (const x of [-1, 1]) out.box((x * (width - wall)) / 2, 0, wall, depth, -2, low, RUBBLE);
    for (const y of [-front + wall / 2, inner - depth * 0.2, inner]) out.box(0, y, width, wall * 0.9, -2, low * 0.8, RUBBLE);
    out.round(0, hall, 0.1, 0.3, reach * 0.85, reach * 0.85, LIMESTONE, 18).disc(0, hall, 0.3, reach * 0.85, EARTH, 18);
    for (const [x, y] of spots) out.round(x, y, 0.1, 0.4, 0.45, 0.45, LIMESTONE, 9).disc(x, y, 0.4, 0.45, LIMESTONE, 9);
    return;
  }
  out.box(0, 0, width + 0.6, depth + 0.6, -2.5, 0.5, RUBBLE);
  out.box(0, (inner - front) / 2, width, inner + front, 0.5, height, PLASTER, ROOF);
  for (const x of [-1, 1]) out.box((x * (width - wall)) / 2, (inner + front) / 2, wall, porch, 0.5, height, PLASTER, ROOF);
  // A band of red along the top of the walls, as on the frescoes, and the porch with its two columns, which narrow towards the foot.
  out.box(0, 0, width + 0.3, depth + 0.3, height - 1.1, height - 0.5, RED, null);
  out.box(0, (inner + front) / 2, width, porch, height - 1, height, PLASTER, ROOF);
  for (const x of [-1, 1]) {
    out.round((x * width) / 6, front - 0.6, 0.5, height - 1.4, 0.26, 0.38, RED, 9);
    out.box((x * width) / 6, front - 0.6, 1.1, 1.1, height - 1.4, height - 1, S.dark);
  }
  out.box(0, inner + 0.05, Math.min(3, width * 0.28), 0.1, 0.5, Math.min(height * 0.65, 4), S.dark);
  // The raised roof over the hearth lets the smoke out.
  out.box(0, hall, reach * 2.3, reach * 2.3, height, height + 1.2, S.dark, null);
  out.box(0, hall, reach * 2.7, reach * 2.7, height + 1.2, height + 1.6, PLASTER, ROOF);
  // The court: a covered walk along both sides and the wall across from the hall.
  const [deep, eaves] = [Math.min(3.4, cw * 0.18), height * 0.62];
  const walks: [number, number, number, number][] = [[-(cw - deep) / 2, middle, deep, cd], [(cw - deep) / 2, middle, deep, cd], [0, front + cd - deep / 2, cw - 2 * deep, deep]];
  for (const [x, y, w, d] of walks) out.box(x, y, w, d, eaves - 0.6, eaves, PLASTER, ROOF);
  for (const x of [-1, 1]) {
    out.box((x * (cw + 0.8)) / 2, middle, 0.8, cd, -2.5, eaves, PLASTER, ROOF);
    const count = Math.max(2, Math.round(cd / 4.2));
    for (let i = 0; i < count; i++) out.round(x * (cw / 2 - deep + 0.3), front + ((cd - deep) * (i + 0.5)) / count, 0.12, eaves - 0.6, 0.2, 0.3, RED, 7);
  }
  // Its gateway lies in the far wall.
  for (const x of [-1, 1]) out.box((x * (cw + 3)) / 4, front + cd + 0.4, cw / 2 - 1.5, 0.8, -2.5, eaves, PLASTER, ROOF);
  out.box(0, front + cd + 0.4, 3, 0.8, eaves - 1, eaves, PLASTER, ROOF);
}

/**
 * A passage `width` wide and `depth` long through a wall of boulders `height` high, under a vault that comes to a point, with a dark way in to
 * the front. `steps` go down inside it, and `bays` are the doors of the rooms along its left side.
 */
export function postern(out: Solids, { width, depth, height, bays = 0 }: Of<'postern'>): void {
  const [half, d] = [width / 2, depth / 2];
  const thick = Math.max(1.6, height * 0.45);
  const [spring, peak] = [height * 0.4, height * 0.86];
  const outline: Flat[] = [[half, -1.5], [half, spring], [half * 0.62, (spring + peak) / 2], [half * 0.12, peak], [-half * 0.12, peak], [-half * 0.62, (spring + peak) / 2], [-half, spring], [-half, -1.5]];
  // The front: the wall around the opening.
  const face = (y: number, sign: number) => {
    for (const s of [-1, 1]) {
      const at = (x: number, z: number): Point => [x, y, z];
      const parts: [Point, Point, Point, Point][] = [
        [at(s * half, -1.5), at(s * (half + thick), -1.5), at(s * (half + thick), spring), at(s * half, spring)],
        [at(s * half, spring), at(s * (half + thick), spring), at(s * (half + thick), peak), at(s * half * 0.12, peak)],
        [at(0, peak), at(s * (half + thick), peak), at(s * (half + thick), height), at(0, height)],
      ];
      for (const [a, b, c, e] of parts) {
        if (s * sign > 0) out.quad(b, a, e, c, BOULDERS);
        else out.quad(a, b, c, e, BOULDERS);
      }
    }
  };
  face(d, 1);
  face(-d, -1);
  for (const s of [-1, 1]) out.box(s * (half + thick - 0.05), 0, 0.1, depth, -1.5, height, BOULDERS);
  out.lid(rectangle(0, 0, width + 2 * thick, depth), height, { ...EARTH, material: MATERIAL.sand });
  // The inside of the vault.
  for (let i = 0; i + 1 < outline.length; i++) {
    const [p, q] = [outline[i]!, outline[i + 1]!];
    out.quad([p[0], d, p[1]], [p[0], -d, p[1]], [q[0], -d, q[1]], [q[0], d, q[1]], { ...BOULDERS, colour: [122, 112, 96] });
  }
  out.lid(rectangle(0, 0, width, depth), 0.1, EARTH);
  out.quad([half, -d + 0.4, 0], [-half, -d + 0.4, 0], [-half * 0.12, -d + 0.4, peak], [half * 0.12, -d + 0.4, peak], S.dark);
  out.quad([-half, d - Math.min(2.5, depth * 0.5), 0], [half, d - Math.min(2.5, depth * 0.5), 0], [half * 0.12, d - Math.min(2.5, depth * 0.5), peak], [-half * 0.12, d - Math.min(2.5, depth * 0.5), peak], S.dark);
  // Doors along the outer side, with pointed tops.
  for (let i = 0; i < bays; i++) {
    const y = -d + (depth * (i + 0.5)) / bays;
    const x = -(half + thick) - 0.03;
    out.quad([x, y - 0.8, 0], [x, y - 0.8, spring], [x, y + 0.8, spring], [x, y + 0.8, 0], S.dark);
    out.triangle([x, y - 0.8, spring], [x, y, spring + 1.4], [x, y + 0.8, spring], S.dark);
  }
}

/** The round building of Tiryns, `diameter` across: rings of mud brick on stone behind buttresses, under a wide roof of tiles and slates that peaks at `height`. */
export function rundbau(out: Solids, { diameter, height }: Of<'rundbau'>, look: Look, seed = 0): void {
  const r = diameter / 2;
  const eaves = height * 0.68;
  if (look === 'grass') {
    band(out, r + 1, -1.5, r * 0.6, 1.4, 0, 360, TURF);
    out.lid(circle(0, 0, r * 0.6, 24), 1.4, TURF);
    return;
  }
  if (look === 'ruin') {
    ragged(out, circle(0, 0, r, 24), 0, height * 0.4, BURNED, 1.6, seed + 2);
    out.lid(circle(0, 0, r - 1, 24), 0.4, BURNED);
    return;
  }
  if (look === 'floor') {
    out.lid(circle(0, 0, r, 30), 0.08, EARTH);
    for (const [at, thick] of [[r, 1.6], [r * 0.68, 1.4], [r * 0.38, 1.2]] as const) {
      band(out, at, -1, at, 0.5, 0, 250, RUBBLE);
      band(out, at - thick, 0, at - thick, 0.5, 0, 250, RUBBLE, true);
      band(out, at, 0.5, at - thick, 0.5, 0, 250, RUBBLE);
    }
    return;
  }
  out.round(0, 0, -2, 1.2, r, r, RUBBLE, 44);
  out.round(0, 0, 1.2, eaves, r - 0.2, r - 0.35, { material: MATERIAL.plain, colour: [206, 180, 140] }, 44);
  // Half-round buttresses, side by side.
  const count = 44;
  for (let i = 0; i < count; i++) {
    const a = (i * 2 * Math.PI) / count;
    out.round(r * Math.cos(a), r * Math.sin(a), -2, 1.5, 0.85, 0.75, RUBBLE, 7);
    out.disc(r * Math.cos(a), r * Math.sin(a), 1.5, 0.75, RUBBLE, 7);
  }
  out.box(0, r - 0.2, 2, 0.6, 1, 3.4, S.dark);
  out.round(0, 0, eaves - 0.3, eaves - 0.3, r - 0.4, r + 0.7, S.tiles, 44);
  out.round(0, 0, eaves, height, r + 0.7, 0.3, { ...S.tiles, colour: [164, 116, 88] }, 44);
}
