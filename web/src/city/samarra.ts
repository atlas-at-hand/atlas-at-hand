// Solids for the buildings of Samarra: the spiral minarets, palaces and mosques inside long walls with half-round towers, the
// three great arches of the Public Gate, an eight-sided tomb, and the mound from which the caliph watched the races. landmarks.ts
// calls them. Sizes are those of the recipe in content/samarra/landmarks.yaml, and every height counts from the ground.

import { tomb } from './cairo';
import { type Colour, MATERIAL, patterned, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (colour: Colour, material: Surface['material'] = MATERIAL.plain): Surface => ({ material, colour });
/** Baked brick, walls of rammed earth under plaster, white stucco, and the flat roofs of earth. */
const BRICK = tone([200, 164, 114]);
const EARTH = tone([200, 176, 136]);
const STUCCO = tone([226, 214, 188]);
const ROOF = tone([182, 158, 120]);
const COURT = tone([208, 192, 158], MATERIAL.terrace);
const DUST = tone([186, 164, 126], MATERIAL.sand);
const FALLEN = tone([178, 148, 108]);
const SHADE = tone([74, 56, 40]);
const WATER = tone([84, 112, 108], MATERIAL.water);

/** A tower that a ramp climbs in `turns` rounds, anticlockwise, on a square foot `base` wide and `podium` high. `broken` has lost part of its top. */
export function malwiya(out: Solids, { base, podium, diameter, height, turns, ramp, broken }: Of<'malwiya'>): void {
  out.box(0, 0, base, base, -2, podium, patterned(BRICK, MATERIAL.recessed, 3, podium), BRICK);
  // The house at the top, round with eight niches.
  const crown = height * 0.115;
  const [foot, head] = [diameter / 2, Math.max(3, height * 0.058) + 1.4];
  const steps = 28;
  const all = turns * steps;
  const top = height - crown;
  const radius = (i: number) => foot + ((head - foot) * Math.max(0, Math.min(i, all))) / all;
  // The way up starts on the side of the mosque, which the front faces.
  const spot = (i: number, r: number, z: number) => {
    const angle = Math.PI / 2 + (i / steps) * 2 * Math.PI;
    return [r * Math.cos(angle), r * Math.sin(angle), z] as const;
  };
  const rise = (i: number) => podium + ((top - podium) * Math.max(0, i)) / all;
  for (let i = 0; i < all; i++) {
    const [low0, low1] = [i < steps ? podium - 0.5 : rise(i - steps), i + 1 < steps ? podium - 0.5 : rise(i + 1 - steps)];
    const [r0, r1] = [radius(i), radius(i + 1)];
    out.quad(spot(i, r0, low0), spot(i + 1, r1, low1), spot(i + 1, r1, rise(i + 1)), spot(i, r0, rise(i)), BRICK);
    const [in0, in1] = [i + steps > all ? 0 : radius(i + steps), i + 1 + steps > all ? 0 : radius(i + 1 + steps)];
    out.quad(spot(i, r0, rise(i)), spot(i + 1, r1, rise(i + 1)), spot(i + 1, in1, rise(i + 1)), spot(i, in0, rise(i)), DUST);
  }
  const wide = head - 1.2;
  const niches = patterned(BRICK, MATERIAL.arcade, (2 * Math.PI * wide) / 8, crown * 0.85);
  if (broken) {
    out.round(0, 0, rise(all - steps), height - crown * 0.45, wide, wide, niches, 16).disc(0, 0, height - crown * 0.45, wide, FALLEN, 16);
    out.round(0, 0, height - crown * 0.45, height, wide, wide, BRICK, 9, [20, 205]).round(0, 0, height - crown * 0.45, height, wide - 0.8, wide - 0.8, BRICK, 9, [205, 20]);
  } else out.round(0, 0, rise(all - steps), height, wide, wide, niches, 16).disc(0, 0, height, wide, BRICK, 16);
  if (!ramp) return;
  // A sloping bridge from the mosque to the foot.
  const [long, across] = ramp;
  for (let i = 0; i < 6; i++) out.box(0, base / 2 + long * ((i + 0.5) / 6), across, long / 6, -2, (podium * (5.5 - i)) / 6, BRICK, DUST);
}

/** A wall `thick` along a ring, seen from both sides, with half-round towers about `spacing` metres apart outside it. */
function curtain(out: Solids, ring: readonly Flat[], thick: number, high: number, spacing: number, stone: Surface, doors = 0): void {
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % ring.length]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    // Out of the wall lies to the right of the way round.
    const [nx, ny] = [uy, -ux];
    const at = (along: number, away: number): Flat => [a[0] + ux * along + nx * away, a[1] + uy * along + ny * away];
    out.prism([at(0, 0), at(length, 0), at(length, -thick), at(0, -thick)], -2, high, stone, ROOF);
    const count = Math.max(1, Math.round(length / spacing));
    const r = Math.min(1.9, thick * 0.9);
    const turn = (Math.atan2(ny, nx) * 180) / Math.PI;
    for (let k = 1; k < count; k++) {
      const [x, y] = at((k * length) / count, 0);
      out.round(x, y, -2, high, r, r, stone, 5, [turn - 90, turn + 90]).lid([at((k * length) / count - r, 0), at((k * length) / count + r, 0), at((k * length) / count, r)].reverse(), high, ROOF);
    }
    for (let k = 0; k < doors; k++) {
      const middle = ((Math.floor(((k + 0.5) * count) / doors) + 0.5) * length) / count;
      const side = Math.min(2, (length / count) * 0.22);
      out.wall(at(middle - side, 0.08), at(middle + side, 0.08), 0, high * 0.55, SHADE).wall(at(middle + side, -thick - 0.08), at(middle - side, -thick - 0.08), 0, high * 0.55, SHADE);
    }
    const [x, y] = a;
    if (spacing < length) out.round(x, y, -2, high, r * 1.3, r * 1.3, stone, 8).disc(x, y, high, r * 1.3, ROOF, 8);
  });
}

/**
 * A palace, a mansion or a mosque of the caliphs: long walls with towers, and inside them `blocks` of rooms under flat roofs,
 * `courts` with arcades and `domes`. `aisles` makes it a mosque instead, with halls of pillars around a court. As a `ruin` its
 * walls are broken, as a `floor` only the outer wall stands, and under `grass` low banks show where the walls were.
 */
export function samarran(out: Solids, recipe: Of<'samarran'>, look: Look, seed = 0): void {
  const shape = { ...recipe, courts: [...(recipe.courts ?? []), ...apartments(recipe)] };
  const { width, depth, height, towers = 15, wall = 2.2, blocks = [], courts, domes = [], aisles, brick, piers, doors = 1, pool, dry } = shape;
  const stone = brick ? BRICK : EARTH;
  const ring = rectangle(0, 0, width, depth);
  if (look === 'grass') return banks(out, shape);
  if (look === 'floor') {
    curtain(out, ring, wall, height, towers, stone, doors);
    out.lid(rectangle(0, 0, width - 2 * wall, depth - 2 * wall), 0.1, DUST);
    return;
  }
  if (look === 'ruin') {
    ragged(out, ring, 0, piers ? height * 0.35 : height * 0.75, FALLEN, wall, seed + 3);
    if (aisles && piers) return arcades(out, shape, aisles, seed);
    blocks.forEach(([x, y, w, d, h], i) => {
      ragged(out, rectangle(x, y, w, d), 0, h * 0.45, FALLEN, 1.8, seed + 17 + i);
      out.box(x, y, w * 0.86, d * 0.86, -1, Math.min(1.6, h * 0.15), FALLEN, DUST);
    });
    return;
  }
  curtain(out, ring, wall, height, towers, stone, doors);
  out.lid(rectangle(0, 0, width - 2 * wall, depth - 2 * wall), 0.08, blocks.length || aisles ? COURT : DUST);
  if (aisles) return halls(out, shape, aisles);
  for (const [x, y, w, d, h] of blocks) {
    // Rooms around a middle, with the arches of an iwan on each side of a great one.
    const great = h > 7;
    out.box(x, y, w, d, -1.5, h, great ? patterned(STUCCO, MATERIAL.recessed, 6, h * 0.8) : patterned(stone, MATERIAL.windows, 9, 9), ROOF);
    if (!great) continue;
    const span = Math.min(12, w * 0.16, d * 0.16);
    for (const [ax, ay, bx, by] of [[span, d / 2, -span, d / 2], [-span, -d / 2, span, -d / 2], [w / 2, -span, w / 2, span], [-w / 2, span, -w / 2, -span]] as const) {
      const [nx, ny] = [Math.sign(by - ay), Math.sign(ax - bx)];
      out.wall([x + ax + nx * 0.3, y + ay + ny * 0.3], [x + bx + nx * 0.3, y + by + ny * 0.3], 0, h + 1.5, patterned(STUCCO, MATERIAL.arcade, 2 * span, h));
      out.wall([x + bx + nx * 0.3, y + by + ny * 0.3], [x + ax + nx * 0.3, y + ay + ny * 0.3], h, h + 1.5, STUCCO);
    }
  }
  for (const [x, y, w, d] of courts) {
    // A court with rooms around it: a low ring of roofs, and arches towards the middle.
    const deep = Math.min(7, w * 0.2, d * 0.2);
    const high = Math.min(5.5, height);
    const [o, i] = [rectangle(x, y, w, d), rectangle(x, y, w - 2 * deep, d - 2 * deep)];
    o.forEach((from, k) => {
      const next = (k + 1) % 4;
      out.wall(from, o[next]!, -1.5, high, stone).wall(i[next]!, i[k]!, 0, high, patterned(STUCCO, MATERIAL.arcade, 4.5, high * 0.9));
      out.lid([from, o[next]!, i[next]!, i[k]!], high, ROOF);
    });
    out.lid(i, 0.2, COURT);
  }
  for (const [x, y, diameter, top] of domes) tomb(out, x, y, top - diameter * 1.05, { diameter, top });
  if (pool) out.round(pool[0], pool[1], 0, 0.6, pool[2] / 2, pool[2] / 2, STUCCO, 24).disc(pool[0], pool[1], 0.6, pool[2] / 2 - 0.5, dry ? STUCCO : WATER, 24);
}

/** The rows of small courts along both sides of a mansion, where its blocks and other courts leave room. */
function apartments({ width, depth, wall = 2.2, wings, blocks = [], courts = [] }: Of<'samarran'>): [number, number, number, number][] {
  if (!wings) return [];
  const [across, along] = wings;
  const count = Math.floor((depth - 2 * wall - 4) / along);
  const step = (depth - 2 * wall - 4) / count;
  const taken = [...blocks.map(([x, y, w, d]) => [x, y, w, d] as const), ...courts];
  const out: [number, number, number, number][] = [];
  for (const side of [-1, 1]) {
    for (let i = 0; i < count; i++) {
      const [x, y, w, d] = [side * (width / 2 - wall - 1 - across / 2), -depth / 2 + wall + 2 + step * (i + 0.5), across, step - 2];
      if (taken.every(([a, b, c, e]) => Math.abs(a - x) > (c + w) / 2 || Math.abs(b - y) > (e + d) / 2)) out.push([x, y, w, d]);
    }
  }
  return out;
}

/** The roofed halls of a mosque around its court, on arches, with the deepest hall at the back towards Mecca. */
function halls(out: Solids, { width, depth, height, wall = 2.2 }: Of<'samarran'>, [wide, deep, ahead]: readonly [number, number, number]): void {
  const [w, d, high] = [width / 2 - wall, depth / 2 - wall, height - 0.8];
  const [left, right, back, front] = [-wide / 2, wide / 2, ahead - deep / 2, ahead + deep / 2];
  for (const part of [[-w, -d, w, back], [-w, front, w, d], [-w, back, left, front], [right, back, w, front]] as const) {
    out.lid([[part[0], part[1]], [part[2], part[1]], [part[2], part[3]], [part[0], part[3]]], high, ROOF);
  }
  const inner = rectangle(0, ahead, wide, deep);
  inner.forEach((from, k) => {
    const to = inner[(k + 1) % 4]!;
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    out.wall(to, from, 0, high, patterned(STUCCO, MATERIAL.arcade, long / Math.max(3, Math.round(long / 5)), high * 0.92));
  });
  out.lid(inner, 0.25, COURT);
  // The fountain in the middle of the court.
  out.round(0, ahead, 0, 1.4, 4, 4, STUCCO, 12).disc(0, ahead, 1.2, 3.6, WATER, 12);
}

/** Rows of brick arches that stand on without their roof, around the court of a mosque. */
function arcades(out: Solids, { width, depth, height, piers = 16 }: Of<'samarran'>, [wide, deep, ahead]: readonly [number, number, number], seed: number): void {
  const random = dice(seed + 9);
  const [w, d] = [width / 2 - 8, depth / 2 - 8];
  const high = height;
  out.lid(rectangle(0, 0, width - 5, depth - 5), 0.1, DUST);
  const row = (x: number, from: number, to: number) => {
    const count = Math.max(1, Math.round((to - from) / 5.5));
    for (let k = 0; k <= count; k++) {
      const y = from + ((to - from) * k) / count;
      out.box(x, y, 2.1, 2.1, -1.5, high * 0.62, BRICK);
      // Here and there an arch has fallen.
      if (k === count || random() < 0.12) continue;
      const span = (to - from) / count;
      out.box(x, y + span / 2, 1.7, span * 0.62, high * 0.72, high, BRICK, DUST);
      for (const side of [-1, 1]) out.box(x, y + span / 2 + side * span * 0.38, 1.9, span * 0.26, high * 0.6, high, BRICK, DUST);
    }
  };
  for (let i = 0; i <= piers; i++) {
    const x = -w + (2 * w * i) / piers;
    row(x, -d, ahead - deep / 2);
    row(x, ahead + deep / 2, d);
    if (Math.abs(x) > wide / 2) row(x, ahead - deep / 2 + 5.5, ahead + deep / 2 - 5.5);
  }
}

/** Low banks of earth where walls and rooms stood, as they show from the air. */
function banks(out: Solids, { width, depth, blocks = [], courts = [], aisles }: Of<'samarran'>): void {
  const line = (x: number, y: number, w: number, d: number, thick: number, high: number) => {
    const [o, i] = [rectangle(x, y, w + thick, d + thick), rectangle(x, y, w - thick, d - thick)];
    const middle = rectangle(x, y, w, d);
    o.forEach((from, k) => {
      const next = (k + 1) % 4;
      const [a, b, c, e, f, g] = [from, o[next]!, middle[next]!, middle[k]!, i[next]!, i[k]!];
      out.quad([...a, -0.3], [...b, -0.3], [...c, high], [...e, high], DUST).quad([...e, high], [...c, high], [...f, -0.3], [...g, -0.3], DUST);
    });
  };
  line(0, 0, width, depth, 7, 1.3);
  for (const [x, y, w, d, h] of blocks) {
    line(x, y, w, d, 6, h > 7 ? 1.6 : 1);
    if (h > 7) out.box(x, y, w * 0.5, d * 0.5, -0.5, 1, DUST);
  }
  for (const [x, y, w, d] of courts) line(x, y, w, d, 5, 0.9);
  if (aisles) line(0, aisles[2], aisles[0], aisles[1], 5, 0.8);
}

/** Three deep halls open to the front under pointed vaults, the middle one higher and wider: the Public Gate of the caliphs' palace. */
export function amma(out: Solids, { width, depth, height, plastered }: Of<'amma'>): void {
  const stone = plastered ? STUCCO : BRICK;
  const great = width * 0.3;
  const small = width * 0.17;
  const pier = (width - great - 2 * small) / 4;
  // Each opening: its middle, its width, where its arch springs and how high it rises.
  const spans = [[-(great / 2 + pier + small / 2), small, height * 0.42, height * 0.7], [0, great, height * 0.48, height * 0.92], [great / 2 + pier + small / 2, small, height * 0.42, height * 0.7]] as const;
  let left = -width / 2;
  for (const [x, w, spring, top] of spans) {
    out.box((left + x - w / 2) / 2, 0, x - w / 2 - left, depth, -2, height, stone, ROOF);
    left = x + w / 2;
    const bays = 10;
    for (let i = 0; i < bays; i++) {
      const [a, b] = [x - w / 2 + (w * i) / bays, x - w / 2 + (w * (i + 1)) / bays];
      const lift = (at: number) => spring + (top - spring) * Math.sqrt(Math.max(0, 1 - Math.abs((at - x) / (w / 2)) ** 1.6));
      const under = (lift(a) + lift(b)) / 2;
      out.box((a + b) / 2, 0, b - a, depth, under, height, stone, ROOF);
      out.lid([[a, depth / 2], [b, depth / 2], [b, -depth / 2], [a, -depth / 2]], under, SHADE);
    }
    // The back wall with its door.
    out.box(x, -depth / 2 + 0.8, w, 1.6, -2, top, stone);
    out.wall([x + w * 0.22, -depth / 2 + 1.7], [x - w * 0.22, -depth / 2 + 1.7], 0, spring * 0.75, SHADE);
  }
  out.box((left + width / 2) / 2, 0, width / 2 - left, depth, -2, height, stone, ROOF);
}

/** A small tomb with eight sides: a walk with an arch in each side around a room under a dome, on a low terrace. */
export function sulaybiyya(out: Solids, { diameter, height, dome }: Of<'sulaybiyya'>, look: Look, seed = 0): void {
  const r = diameter / 2;
  const side = 2 * r * Math.sin(Math.PI / 8);
  out.round(0, 0, -2, 1.2, r + 6, r + 4, DUST, 8).disc(0, 0, 1.2, r + 4, COURT, 8);
  const inner = r * 0.6;
  if (look === 'ruin') {
    ragged(out, circle(0, 0, r, 8).slice(0, 5), 1.2, height * 0.8, FALLEN, 1.5, seed + 5, false);
    ragged(out, circle(0, 0, inner, 8), 1.2, height * 1.25, FALLEN, 1.2, seed + 7);
    return;
  }
  out.round(0, 0, 1.2, height, r, r, patterned(BRICK, MATERIAL.arcade, side, height * 0.8), 8).disc(0, 0, height, r, ROOF, 8);
  const high = height * 1.3;
  out.round(0, 0, height, high, inner, inner, BRICK, 8).disc(0, 0, high, inner, ROOF, 8);
  if (dome) tomb(out, 0, 0, high, dome);
}

/** A round mound with a flat top, a ditch around it and a pavilion for those who watched the races. */
export function viewmound(out: Solids, { diameter, height, top, moat, pavilion }: Of<'viewmound'>, look: Look): void {
  if (moat) {
    const [inside, outside] = [diameter / 2, diameter / 2 + moat];
    const [a, b] = [circle(0, 0, inside, 40), circle(0, 0, outside, 40)];
    const bed = look === 'whole' ? WATER : tone([150, 136, 100], MATERIAL.sand);
    a.forEach((p, i) => {
      const next = (i + 1) % 40;
      out.quad([...p, 0.15], [...b[i]!, 0.15], [...b[next]!, 0.15], [...a[next]!, 0.15], bed);
    });
  }
  out.round(0, 0, -1, height, diameter / 2, top / 2, DUST, 32).disc(0, 0, height, top / 2, COURT, 32);
  if (!pavilion) return;
  if (look === 'whole') {
    out.box(0, 0, pavilion, pavilion, height, height + 5, patterned(STUCCO, MATERIAL.arcade, pavilion / 3, 4.4), ROOF);
    out.box(0, 0, pavilion * 0.4, pavilion * 0.4, height + 5, height + 7, STUCCO, ROOF);
  } else ragged(out, rectangle(0, 0, pavilion, pavilion), height, height + 1.4, FALLEN, 1, 5);
}
