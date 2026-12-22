// Solids for the buildings of Tokyo and Edo: halls of temples and shrines under one great roof, pagodas, the keeps and
// turrets of the castle on their stone bases, the low halls of a palace, gates of shrines and the tall towers of today.
// landmarks.ts calls them. Sizes are those of the recipe in content/tokyo/landmarks.yaml.

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import earcut from 'earcut';
import type { Line, Look, Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: Colour): Surface => ({ material, colour });
/** Grey fired tiles, and roofs of copper gone green. */
const KAWARA = tone(MATERIAL.tiles, [92, 96, 102]);
const COPPER = tone(MATERIAL.plain, [108, 150, 132]);
const BARK = tone(MATERIAL.tiles, [104, 82, 66]);
/** Lacquer of vermilion, bare dark wood, and white plaster. */
const WALLS: Record<string, Colour> = { red: [176, 62, 44], wood: [112, 84, 62], white: [232, 228, 218], black: [58, 54, 52] };
const ISHIGAKI = tone(MATERIAL.blocks, [168, 160, 146]);
const PLINTH = tone(MATERIAL.plain, [190, 182, 168]);

const roofOf = (roof: 'tiles' | 'copper' | 'bark' | undefined) => (roof === 'copper' ? COPPER : roof === 'bark' ? BARK : KAWARA);
const wallOf = (wall: string | undefined, fallback = 'wood') => WALLS[wall ?? fallback] ?? WALLS[fallback]!;

/** A frustum on four sides, from a rectangle on the ground to a smaller one above: a base of stones, or a slope. */
function battered(out: Solids, [w0, d0]: Flat, low: number, [w1, d1]: Flat, high: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(0, 0, w0, d0), rectangle(0, 0, w1, d1)];
  const rise = Math.hypot(high - low, (w0 - w1) / 2);
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    const [to, up, beside] = [foot[j]!, head[j]!, head[i]!];
    const [long, short] = [Math.hypot(to[0] - from[0], to[1] - from[1]), Math.hypot(up[0] - beside[0], up[1] - beside[1])];
    out.quad([...from, low], [...to, low], [...up, high], [...beside, high], side, [[0, 0], [long, 0], [(long + short) / 2, rise], [(long - short) / 2, rise]]);
  });
  if (top) out.lid(head, high, top);
}

/** A roof that slopes from all four sides and ends in a small gable on top, as Japanese halls have it (irimoya). */
function irimoya(out: Solids, x: number, y: number, width: number, depth: number, low: number, rise: number, roof: Surface, ends: Surface, over: number): void {
  const along = depth >= width;
  out.hip(x, y, width, depth, low, rise * 0.62, roof, over);
  const [w, d] = along ? [width * 0.52, depth * 0.86] : [width * 0.86, depth * 0.52];
  const base = low + rise * 0.42;
  if (along) out.gable(x, y, w, d, base, rise * 0.58, roof, ends, 0.3);
  else out.gableAcross(x, y, w, d, base, rise * 0.58, roof, ends, 0.3);
}

/** A hall of a temple or a shrine: a low body on a stone floor under one great roof, or two (a skirt roof below). */
export function hondo(out: Solids, { width, depth, height, eaves, roofs = 1, wall, roof, gable }: Of<'hondo'>, look: Look): void {
  const walls = wallOf(wall);
  const sides = patterned(tone(MATERIAL.plain, walls), MATERIAL.colonnade, 3, eaves * 0.9);
  const ends = tone(MATERIAL.plain, walls);
  const cover = roofOf(roof);
  const over = Math.min(width, depth) * 0.12;
  out.box(0, 0, width, depth, -1.5, 1.2, PLINTH);
  if (look === 'ruin') return;
  if (roofs === 2) {
    // The lower roof runs around the body as a skirt, and the upper body stands inside it.
    const low = eaves * 0.55;
    out.box(0, 0, width * 0.86, depth * 0.86, 1.2, low, sides, null);
    out.hip(0, 0, width * 0.86, depth * 0.86, low, (height - low) * 0.18, cover, over * 0.8);
    out.box(0, 0, width * 0.66, depth * 0.66, low, eaves, sides, null);
    irimoya(out, 0, 0, width * 0.66, depth * 0.66, eaves, height - eaves, cover, ends, over);
    return;
  }
  out.box(0, 0, width * 0.84, depth * 0.84, 1.2, eaves, sides, null);
  if (gable) {
    // A roof with plain slopes on two sides, as in many gates and storehouses.
    if (depth >= width) out.gable(0, 0, width * 0.84, depth * 0.84, eaves, height - eaves, cover, ends, over);
    else out.gableAcross(0, 0, width * 0.84, depth * 0.84, eaves, height - eaves, cover, ends, over);
    return;
  }
  irimoya(out, 0, 0, width * 0.84, depth * 0.84, eaves, height - eaves, cover, ends, over);
}

/** A pagoda of Japan: storeys growing narrower, each under a wide roof, and a mast of rings on top. */
export function gojunoto(out: Solids, { side, height, storeys, wall }: Of<'gojunoto'>): void {
  const walls = tone(MATERIAL.plain, wallOf(wall, 'red'));
  const mast = height * 0.3;
  const body = height - mast;
  const step = body / storeys;
  out.box(0, 0, side * 1.3, side * 1.3, -1.5, 1.2, PLINTH);
  for (let i = 0; i < storeys; i++) {
    const wide = side * (1 - (0.38 * i) / Math.max(1, storeys - 1));
    const low = 1.2 + i * step;
    out.box(0, 0, wide, wide, low, low + step * 0.55, patterned(walls, MATERIAL.colonnade, wide / 3, step * 0.5), null);
    out.hip(0, 0, wide * 1.15, wide * 1.15, low + step * 0.55, step * 0.42, KAWARA, wide * 0.42);
  }
  out.round(0, 0, body, height, 0.55, 0.25, S.bronze, 8);
  for (let i = 0; i < 9; i++) out.round(0, 0, body + mast * (0.12 + i * 0.07), body + mast * (0.12 + i * 0.07) + 0.35, 1.1, 1.1, S.bronze, 8);
}

/** The keep or a turret of a castle: a base of stones that leans back, and storeys of white plaster, each under a roof. */
export function tenshu(out: Solids, { width, depth, base, height, storeys, wall, roof }: Of<'tenshu'>, look: Look): void {
  if (base > 0) battered(out, [width * 1.18, depth * 1.18], -3, [width, depth], base, ISHIGAKI, tone(MATERIAL.plain, [176, 168, 150]));
  if (look === 'ruin') return;
  const plaster = tone(MATERIAL.plain, wallOf(wall, 'white'));
  const cover = roofOf(roof);
  const step = (height - base) / (storeys + 0.6);
  for (let i = 0; i < storeys; i++) {
    const shrink = 1 - (0.42 * i) / Math.max(1, storeys - 1 || 1);
    const [w, d] = [width * shrink, depth * shrink];
    const low = base + i * step;
    out.box(0, 0, w, d, low, low + step * 0.8, patterned(plaster, MATERIAL.windows, 3.2, step * 0.8), null);
    if (i < storeys - 1) out.hip(0, 0, w, d, low + step * 0.8, step * 0.3, cover, Math.max(1.2, w * 0.08));
    else irimoya(out, 0, 0, w, d, low + step * 0.8, height - low - step * 0.8, cover, plaster, Math.max(1.2, w * 0.1));
  }
}

/** The low halls of a palace, one beside the other as geese fly, each under its own roof, around small gardens. */
export function goten(out: Solids, { width, depth, height, halls, wall, roof }: Of<'goten'>, look: Look): void {
  const walls = tone(MATERIAL.plain, wallOf(wall, 'white'));
  const sides = patterned(walls, MATERIAL.timber, 1.9, 3);
  const cover = roofOf(roof);
  const eaves = Math.max(3.5, height * 0.42);
  if (look === 'ruin') return void out.box(0, 0, width, depth, -1.5, 0.8, PLINTH);
  const [w, d] = [width / (halls * 0.7 + 0.3), depth / (halls * 0.7 + 0.3)];
  for (let i = 0; i < halls; i++) {
    // Each hall stands a little behind and to the side of the one before it.
    const x = -width / 2 + w / 2 + (width - w) * (halls > 1 ? i / (halls - 1) : 0.5);
    const y = depth / 2 - d / 2 - (depth - d) * (halls > 1 ? i / (halls - 1) : 0.5);
    out.box(x, y, w * 0.9, d * 0.9, -1.5, eaves, sides, null);
    irimoya(out, x, y, w * 0.9, d * 0.9, eaves, height - eaves, cover, walls, 1.4);
  }
}

/** The gate of a shrine: two posts and two beams across, the upper one longer. */
export function torii(out: Solids, { width, height, wall }: Of<'torii'>): void {
  const colour = tone(MATERIAL.plain, wallOf(wall, 'red'));
  const thick = Math.max(0.5, height * 0.06);
  for (const side of [-1, 1]) out.round((side * width) / 2, 0, -1, height * 0.92, thick, thick * 0.85, colour, 10);
  out.box(0, 0, width + thick * 2.2, thick * 1.2, height * 0.72, height * 0.72 + thick, colour);
  out.box(0, 0, width + thick * 5, thick * 1.6, height * 0.9, height, wall === 'wood' ? colour : tone(MATERIAL.plain, WALLS.black!));
}

/** A tall tower of steel: a shaft that turns from three legs at its foot into a round mast, with decks for visitors. */
export function spindle(out: Solids, { diameter, height, decks }: Of<'spindle'>): void {
  const white = patterned(tone(MATERIAL.plain, [226, 230, 232]), MATERIAL.lattice, 4, 4);
  const r = diameter / 2;
  const ring = (z: number, at: number, k: number) => [z, r * (1 - 0.72 * at), k] as const;
  const shaft = height * 0.78;
  const levels = [0, 0.1, 0.25, 0.45, 0.65, 0.85, 1].map((at) => ring(at * shaft, at, 0));
  levels.slice(1).forEach(([high, top], i) => {
    const [low, foot] = levels[i]!;
    out.round(0, 0, low, high, foot, top, white, 18);
  });
  for (const [at, wide, thick] of decks) {
    out.round(0, 0, at - thick / 2, at + thick / 2, wide / 2, wide / 2, patterned(S.glass, MATERIAL.glass, 2, 3), 24).disc(0, 0, at + thick / 2, wide / 2, S.concrete, 24);
  }
  out.round(0, 0, shaft, height, r * 0.2, r * 0.06, white, 10);
}

/** Shells, broken pots and earth in low heaps along a bow, grassed over where they are old. The open side faces the shore. */
const SHELLS = tone(MATERIAL.sand, [186, 178, 158]);
export function kaizuka(out: Solids, { width, depth, height, heaps }: Of<'kaizuka'>): void {
  for (let i = 0; i < heaps; i++) {
    // From one end of the bow to the other, round its back, which lies at +y.
    const turn = Math.PI * (0.15 + (0.7 * i) / Math.max(1, heaps - 1));
    const [x, y] = [-Math.cos(turn) * width * 0.4, Math.sin(turn) * depth * 0.4 - depth * 0.1];
    const r = Math.min(width, depth) * (0.11 + 0.04 * ((i * 7) % 3));
    const high = height * (0.7 + 0.15 * ((i * 5) % 3));
    out.round(x, y, -1, high * 0.5, r, r * 0.7, SHELLS, 16).round(x, y, high * 0.5, high, r * 0.7, r * 0.2, S.grass, 16);
  }
}

/** Wet rice fields: young rice standing in water in each field, inside a low rim of earth. Each field is level, a step
 *  higher or lower than the next, with earth down to the ground under it. `z` is the height of the landmark's foot. */
const BANK = tone(MATERIAL.grass, [128, 118, 84]);
const STREAM = tone(MATERIAL.water, [62, 92, 96]);
export function tanbo(out: Solids, { fields, stream }: Of<'tanbo'>, z: number): void {
  fields.forEach(([high, ring], i) => {
    const top = high - z;
    out.prism(ring, top - 2.5, top, BANK, null);
    // The rim: the field's outline, with the water drawn a little inside it.
    const corners = earcut(ring.flat());
    const [mx, my] = ring.reduce(([sx, sy], [x, y]) => [sx + x / ring.length, sy + y / ring.length], [0, 0]);
    const inner = ring.map(([x, y]) => {
      const d = Math.hypot(x - mx, y - my) || 1;
      return [x - ((x - mx) / d) * 0.7, y - ((y - my) / d) * 0.7] as const;
    });
    // Each field a little greener or wetter than the next, as the water and the rice in them differ.
    const k = ((i * 7) % 5) / 4;
    const rice = tone(MATERIAL.grass, [Math.round(98 + 20 * k), Math.round(126 + 16 * k), Math.round(86 - 12 * k)]);
    for (let c = 0; c < corners.length; c += 3) {
      const [a, first, second] = [corners[c]!, corners[c + 1]!, corners[c + 2]!];
      const [pa, pb, pc] = [ring[a]!, ring[first]!, ring[second]!];
      const up = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0]) > 0;
      const [b, d] = up ? [first, second] : [second, first];
      out.triangle([...ring[a]!, top], [...ring[b]!, top], [...ring[d]!, top], BANK);
      out.triangle([...inner[a]!, top + 0.05], [...inner[b]!, top + 0.05], [...inner[d]!, top + 0.05], rice);
    }
  });
  if (!stream) return;
  for (let i = 0; i + 1 < stream.length; i++) {
    const [[ax, ay, az], [bx, by, bz]] = [stream[i]!, stream[i + 1]!];
    const length = Math.hypot(bx - ax, by - ay) || 1;
    const [nx, ny] = [((by - ay) / length) * 1.1, (-(bx - ax) / length) * 1.1];
    out.quad([ax + nx, ay + ny, az - z], [bx + nx, by + ny, bz - z], [bx - nx, by - ny, bz - z], [ax - nx, ay - ny, az - z], STREAM);
  }
}

/**
 * A bank of earth grown over with grass, its sides sloping to a narrow top, with a ditch along its outside. A `loess`
 * bank is the bare, washed-down rampart of a town long left, as at Afrasiab in Samarkand.
 */
const TURF = tone(MATERIAL.grass, [112, 116, 72]);
const LOESS = tone(MATERIAL.sand, [184, 162, 124]);
const DITCH = tone(MATERIAL.grass, [74, 80, 56]);
/** The direction across a line at one of its points, to its right, longer at a bend so that both sides run on without a gap. */
export function across(points: Line['points'], i: number): readonly [number, number] {
  const step = (k: number): readonly [number, number] => {
    const [a, b] = [points[k]!, points[k + 1]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [(b[1] - a[1]) / length, -(b[0] - a[0]) / length];
  };
  const [before, after] = [step(Math.max(i - 1, 0)), step(Math.min(i, points.length - 2))];
  const [x, y] = [before[0] + after[0], before[1] + after[1]];
  const share = 2 / Math.max(x * x + y * y, 0.9);
  return [x * share, y * share];
}

export function bank(out: Solids, { points: all, width, ditch, surface, joined }: Line): void {
  const points = joined ? all.filter((p, i) => !i || Math.hypot(p[0] - all[i - 1]![0], p[1] - all[i - 1]![1]) >= 0.5) : all;
  const cover = surface === 'loess' ? LOESS : TURF;
  for (let i = 0; i + 1 < points.length; i++) {
    const [a, b] = [points[i]!, points[i + 1]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 0.5) continue;
    const [nx, ny] = [(b[1] - a[1]) / length, -(b[0] - a[0]) / length];
    // Points carry the ground under them less 1.5 metres, and the top.
    const [ga, gb] = [a[2] + 1.5, b[2] + 1.5];
    const [na, nb] = joined ? [across(points, i), across(points, i + 1)] : [[nx, ny] as const, [nx, ny] as const];
    const at = (p: typeof a, side: number, off: number, z: number) => {
      const [mx, my] = p === a ? na : nb;
      return [p[0] + mx * side * off, p[1] + my * side * off, z] as const;
    };
    if (joined && i === 0) out.quad(at(a, -1, width / 2, ga - 1), at(a, 1, width / 2, ga - 1), at(a, 1, width * 0.15, a[3]), at(a, -1, width * 0.15, a[3]), cover);
    if (joined && i + 2 === points.length) out.quad(at(b, 1, width / 2, gb - 1), at(b, -1, width / 2, gb - 1), at(b, -1, width * 0.15, b[3]), at(b, 1, width * 0.15, b[3]), cover);
    for (const side of [1, -1]) {
      const [p, q, gp, gq] = side === 1 ? [a, b, ga, gb] : [b, a, gb, ga];
      out.quad(at(p, side, width / 2, gp - 1), at(q, side, width / 2, gq - 1), at(q, side, width * 0.15, q[3]), at(p, side, width * 0.15, p[3]), cover);
    }
    out.quad(at(a, 1, width * 0.15, a[3]), at(b, 1, width * 0.15, b[3]), at(b, -1, width * 0.15, b[3]), at(a, -1, width * 0.15, a[3]), cover);
    if (ditch) {
      const [side, wide] = ditch;
      const [p, q, gp, gq] = side === 1 ? [a, b, ga, gb] : [b, a, gb, ga];
      out.quad(at(p, side, width / 2 + wide, gp + 0.12), at(q, side, width / 2 + wide, gq + 0.12), at(q, side, width / 2, gq + 0.12), at(p, side, width / 2, gp + 0.12), DITCH);
    }
  }
}

/**
 * A rampart of the 17th and 18th centuries: a flat top of grass `width` wide and `height` high, a face of brick with a
 * parapet on the side of its ditch, and a slope of grass down to the town behind it.
 */
const FACE = { ...S.brick, material: MATERIAL.blocks };
export function rampart(out: Solids, { points, width, height, ditch }: Line): void {
  const [side, wide] = ditch ?? [1, 0];
  let along = 0;
  for (let i = 0; i + 1 < points.length; i++) {
    const [a, b] = [points[i]!, points[i + 1]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 0.5) continue;
    const [nx, ny] = [(b[1] - a[1]) / length, -(b[0] - a[0]) / length];
    // Points carry the ground under them less 1.5 metres, and the top.
    const ground = [a[2] + 1.5, b[2] + 1.5] as const;
    const top = [a[3], b[3]] as const;
    const at = (p: typeof a, off: number, z: number) => [p[0] + nx * off, p[1] + ny * off, z] as const;
    // A strip between two distances from the line, each at its height over the ground or the top, with its face up or outward.
    const strip = (o1: number, z1: (k: 0 | 1) => number, o2: number, z2: (k: 0 | 1) => number, surface: Surface, faced = false) => {
      const [[hi, zh], [lo, zl]] = side * o1 >= side * o2 ? [[o1, z1], [o2, z2]] : [[o2, z2], [o1, z1]];
      const [ph, pl] = [side * hi, side * lo];
      const uv = (k: 0 | 1, z: number) => [along + k * length, z - ground[k]] as [number, number];
      const quad = side === 1
        ? [at(a, ph, zh(0)), at(b, ph, zh(1)), at(b, pl, zl(1)), at(a, pl, zl(0))]
        : [at(b, ph, zh(1)), at(a, ph, zh(0)), at(a, pl, zl(0)), at(b, pl, zl(1))];
      const uvs = side === 1 ? [uv(0, zh(0)), uv(1, zh(1)), uv(1, zl(1)), uv(0, zl(0))] : [uv(1, zh(1)), uv(0, zh(0)), uv(0, zl(0)), uv(1, zl(1))];
      out.quad(quad[0]!, quad[1]!, quad[2]!, quad[3]!, surface, faced ? (uvs as [[number, number], [number, number], [number, number], [number, number]]) : undefined);
    };
    const [foot, low, up, cap] = [(k: 0 | 1) => ground[k] - 1, (k: 0 | 1) => top[k], (k: 0 | 1) => top[k] + 1.3, width / 2 - 1.6];
    // The brick face, leaning back a little, up to the parapet.
    strip(width / 2 + height * 0.18, foot, width / 2, up, FACE, true);
    strip(width / 2, up, cap, up, FACE);
    strip(cap, up, cap - 0.05, low, FACE);
    // The grass top and the slope behind it.
    strip(cap - 0.05, low, -width / 2, low, TURF);
    strip(-width / 2, low, -width / 2 - height * 1.3, foot, TURF);
    if (wide) strip(width / 2 + height * 0.18 + wide, (k) => ground[k] + 0.12, width / 2 + height * 0.18, (k) => ground[k] + 0.12, DITCH);
    along += length;
  }
}
