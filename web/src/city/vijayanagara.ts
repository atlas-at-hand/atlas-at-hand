// Solids for the buildings of Vijayanagara: gate towers (gopura), pillared halls (mandapa), temples in their courts
// (koil), rows of shops along a chariot street (salu), the platform of the Mahanavami (dibba), palaces of timber on
// platforms of stone (aramane), the Lotus Mahal (kamal), the stables of the elephants (gajashala), baths (snana), watch
// towers (kaval), the stone chariot (ratha), figures cut from boulders (murti) and stepped tanks (kalyani).
// landmarks.ts calls them. Sizes are those of the recipes in content/vijayanagara/landmarks.yaml, and every height
// counts from the ground.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { KoilPart, Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, type Point, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];
type Axis = 'x' | 'y';

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number]): Surface => ({ material, colour });
/** The pinkish grey granite of the hills: walls of blocks, pillars and slabs, and what lies in the weather. */
const WALL = tone(MATERIAL.blocks, [172, 156, 138]);
const GRANITE = tone(MATERIAL.plain, [178, 162, 144]);
const SLAB = tone(MATERIAL.plain, [160, 147, 131]);
const PAVING = tone(MATERIAL.terrace, [186, 172, 152]);
/** Limewash: finished temples were white from roof to foot, with their details picked out in bright colours. */
const LIME = tone(MATERIAL.plain, [226, 216, 196]);
const OCHRE = tone(MATERIAL.plain, [190, 108, 72]);
const SHADE = tone(MATERIAL.plain, [92, 82, 74]);
/** Brick under lime plaster, once painted, and the bare brick where the plaster fell. */
const PLASTER = tone(MATERIAL.plain, [224, 206, 170]);
const BRICK = tone(MATERIAL.plain, [158, 112, 84]);
/** Painted wood, roofs of copper plates over it, and gilded finials. */
const TIMBER = tone(MATERIAL.plain, [140, 74, 52]);
const COPPER = tone(MATERIAL.plain, [122, 92, 72]);
const GILT = S.gold;
/** The dark green stone on the west side of the platform. */
const CHLORITE = tone(MATERIAL.blocks, [98, 112, 98]);
const GRASS = tone(MATERIAL.grass, [124, 128, 82]);
const EARTH = tone(MATERIAL.sand, [180, 150, 116]);
/** The still, green water of a tank. */
const POND = tone(MATERIAL.water, [74, 96, 78]);

/** The four corners of a box in the plan of a building whose way through runs along `axis`: `u` across the way and `v` along it. */
const spot = (axis: Axis, x: number, y: number, u: number, v: number): Flat => (axis === 'y' ? [x + u, y + v] : [x + v, y - u]);
const boxed = (out: Solids, axis: Axis, x: number, y: number, u: number, v: number, w: number, d: number, low: number, high: number, sides: Surface, top: Surface | null = sides) => {
  const [px, py] = spot(axis, x, y, u, v);
  out.box(px, py, axis === 'y' ? w : d, axis === 'y' ? d : w, low, high, sides, top);
};

/** A roof like a barrel, `length` across the way and `deep` along it, as on every gate tower. */
function barrel(out: Solids, axis: Axis, x: number, y: number, length: number, deep: number, low: number, rise: number, surface: Surface): void {
  const parts = 8;
  const at = (side: number, i: number): Point => {
    const a = (Math.PI * i) / parts;
    return [...spot(axis, x, y, (side * length) / 2, (Math.cos(a) * deep) / 2), low + Math.sin(a) * rise];
  };
  for (let i = 0; i < parts; i++) out.quad(at(1, i), at(1, i + 1), at(-1, i + 1), at(-1, i), surface);
  for (const side of [1, -1]) {
    for (let i = 1; i < parts - 1; i++) {
      const [a, b, c] = [at(side, 0), at(side, i), at(side, i + 1)];
      if (side === 1) out.triangle(a, c, b, surface);
      else out.triangle(a, b, c, surface);
    }
  }
}

/**
 * A gate tower: a base of granite with the way through it, and storeys of brick and plaster that step back to a roof like
 * a barrel. A ruin keeps its base and a stump of brick.
 */
function gateTower(out: Solids, axis: Axis, x: number, y: number, width: number, depth: number, height: number, look: Look, seed: number): void {
  const base = height > 20 ? Math.min(11, height * 0.24) : height * 0.5;
  const way = Math.min(5, width * 0.24);
  const wing = (width - way) / 2;
  if (look === 'floor') {
    for (const s of [-1, 1]) boxed(out, axis, x, y, (s * (way + wing)) / 2, 0, wing, depth, -1.5, 1.2, WALL, PAVING);
    return;
  }
  for (const s of [-1, 1]) {
    boxed(out, axis, x, y, (s * (way + wing)) / 2, 0, wing, depth, -1.5, base, WALL, SLAB);
    // Mouldings at the foot, and flat pillars on the faces.
    boxed(out, axis, x, y, (s * (way + wing)) / 2, 0, wing + 0.7, depth + 0.7, -1.5, base * 0.16, GRANITE);
    for (const v of [-1, 1]) {
      for (const u of [0.22, 0.78]) boxed(out, axis, x, y, s * (way / 2 + wing * u), (v * depth) / 2, 0.8, 0.5, 0, base * 0.9, GRANITE);
    }
  }
  boxed(out, axis, x, y, 0, 0, way, depth, base * 0.72, base, WALL, SLAB);
  boxed(out, axis, x, y, 0, 0, width + 1.2, depth + 1.2, base - 0.35, base, SLAB);
  const rest = height - base;
  if (look === 'ruin') {
    const [w, d] = [width * 0.78, depth * 0.72];
    const ring = rectangle(x, y, axis === 'y' ? w : d, axis === 'y' ? d : w);
    ragged(out, ring, base, base + rest * 0.42, BRICK, 1.3, seed + 3, true, { foot: base, least: 0.2, gaps: 0.12, part: 3 });
    return;
  }
  const roof = Math.min(rest * 0.24, depth * 0.55);
  const tiers = Math.max(1, Math.round((rest - roof) / (height > 30 ? 4 : 2.8)));
  const step = (rest - roof) / tiers;
  for (let i = 0; i < tiers; i++) {
    const k = i / tiers;
    const [w, d, z] = [width * 0.94 * (1 - 0.42 * k), depth * 0.88 * (1 - 0.46 * k), base + i * step];
    boxed(out, axis, x, y, 0, 0, w, d, z, z + step, patterned(PLASTER, MATERIAL.colonnade, 1.5, step * 0.86), PLASTER);
    boxed(out, axis, x, y, 0, 0, w + 0.7, d + 0.7, z + step * 0.86, z + step, i % 2 ? PLASTER : OCHRE);
    for (const s of [-1, 1]) {
      // The bay in the middle of each storey, with its window.
      boxed(out, axis, x, y, 0, (s * d) / 2, w * 0.24, 1.1, z, z + step * 1.08, PLASTER);
      boxed(out, axis, x, y, 0, s * (d / 2 + 0.5), w * 0.09, 0.3, z + step * 0.1, z + step * 0.72, SHADE);
    }
  }
  const [w, d, z] = [width * 0.94 * 0.55, depth * 0.88 * 0.5, height - roof];
  boxed(out, axis, x, y, 0, 0, w, d, z, z + roof * 0.3, PLASTER);
  barrel(out, axis, x, y, w * 1.06, d * 1.16, z + roof * 0.25, roof * 0.63, PLASTER);
  const finials = Math.max(3, Math.min(9, Math.round(w / 1.8)));
  for (let i = 0; i < finials; i++) {
    const [px, py] = spot(axis, x, y, ((i + 0.5) / finials - 0.5) * w, 0);
    out.round(px, py, height - roof * 0.13, height, 0.32, 0.05, GILT, 5);
  }
}

/** Pillars in a grid, all but `fallen` of them, never more than some two hundred. */
function pillars(out: Solids, x: number, y: number, w: number, d: number, low: number, high: number, random: () => number, fallen = 0, surface = GRANITE, thick = 0.75): void {
  const pitch = Math.max(3.2, Math.sqrt((w * d) / 200));
  const [across, along] = [w, d].map((side) => Math.max(1, Math.round((side - 1) / pitch))) as [number, number];
  for (let i = 0; i <= across; i++) {
    for (let j = 0; j <= along; j++) {
      const lost = random() < fallen;
      const top = lost ? low + (high - low) * (0.15 + random() * 0.4) : high;
      if (lost && random() < 0.5) continue;
      out.box(x + ((i / across) * 2 - 1) * (w / 2 - 0.7), y + ((j / along) * 2 - 1) * (d / 2 - 0.7), thick, thick, low, top, surface);
    }
  }
}

/** A hall of granite pillars on a platform, under slabs with deep eaves. A ruin has lost some of its slabs, and its floor alone is left of one that was of wood. */
function hall(out: Solids, x: number, y: number, w: number, d: number, h: number, look: Look, seed: number, { base = Math.min(1.4, h * 0.22), closed = false, lift = 0, bare = look !== 'whole' } = {}): void {
  const random = dice(seed + 7);
  const [stone, slab] = bare ? [GRANITE, SLAB] : [LIME, LIME];
  const low = lift + base;
  out.box(x, y, w + 1, d + 1, lift - 1.5, lift + base * 0.5, WALL, PAVING);
  out.box(x, y, w + 0.3, d + 0.3, lift, low, GRANITE, PAVING);
  if (look === 'floor') return;
  const high = lift + h - 0.75;
  const ruined = look === 'ruin';
  if (closed) out.box(x, y, w - 1.4, d - 1.4, low, high, bare ? WALL : LIME, SLAB);
  else pillars(out, x, y, w, d, low, high, random, ruined ? 0.12 : 0, stone);
  if (!ruined) {
    out.box(x, y, w + 1.8, d + 1.8, high, high + 0.35, slab, SLAB);
    out.box(x, y, w + 0.4, d + 0.4, high + 0.35, lift + h, bare ? GRANITE : OCHRE, SLAB);
    return;
  }
  const [across, along] = [Math.max(1, Math.round(w / 6)), Math.max(1, Math.round(d / 6))];
  for (let i = 0; i < across; i++) {
    for (let j = 0; j < along; j++) {
      if (random() < 0.28 && across * along > 1) continue;
      out.box(x + ((i + 0.5) / across - 0.5) * w, y + ((j + 0.5) / along - 0.5) * d, w / across + 0.02, d / along + 0.02, high, high + 0.5, SLAB);
    }
  }
}

/** A shrine: a dark room of granite blocks, with a tower of brick and plaster over it, or a stepped pyramid of stone. */
function shrine(out: Solids, x: number, y: number, w: number, d: number, h: number, top: number, look: Look, stepped: boolean): void {
  out.box(x, y, w + 1, d + 1, -1.5, Math.min(1.2, h * 0.25), GRANITE, PAVING);
  if (look === 'floor') return;
  const white = look === 'whole' && !stepped;
  out.box(x, y, w, d, 0, h, white ? LIME : WALL, SLAB);
  out.box(x, y, w + 1.2, d + 1.2, h - 0.4, h, white ? OCHRE : SLAB, SLAB);
  const rise = top - h;
  if (rise < 0.5) return;
  const side = Math.min(w, d);
  if (stepped) {
    const steps = Math.max(4, Math.round(rise / 0.7));
    for (let i = 0; i < steps; i++) {
      const s = side * (1 - i / (steps + 1.2));
      out.box(x, y, s, s, h + (rise * 0.86 * i) / steps, h + (rise * 0.86 * (i + 1)) / steps, SLAB);
    }
    out.box(x, y, side * 0.2, side * 0.2, h + rise * 0.86, top, SLAB);
    return;
  }
  const ruined = look === 'ruin';
  const skin = ruined ? BRICK : PLASTER;
  const tiers = Math.max(1, Math.min(4, Math.round((rise * 0.6) / 2.2)));
  const storey = (rise * 0.6) / tiers;
  const kept = ruined ? Math.max(1, tiers - 1) : tiers;
  for (let i = 0; i < kept; i++) {
    const s = side * 0.92 * (1 - 0.42 * (i / tiers));
    const z = h + i * storey;
    out.box(x, y, s, s, z, z + storey, ruined ? skin : patterned(skin, MATERIAL.colonnade, 1.2, storey * 0.85), skin);
    out.box(x, y, s + 0.5, s + 0.5, z + storey * 0.85, z + storey, skin);
  }
  if (ruined) {
    out.box(x + side * 0.05, y, side * 0.4, side * 0.45, h + kept * storey, h + kept * storey + rise * 0.14, skin);
    return;
  }
  const r = side * 0.29;
  const neck = h + rise * 0.6;
  out.round(x, y, neck, neck + rise * 0.09, r * 0.85, r * 0.85, skin, 8);
  out.dome(x, y, neck + rise * 0.09, r, rise * 0.22, skin, { sides: 12, rings: 4 });
  out.round(x, y, neck + rise * 0.29, top, r * 0.16, 0.04, GILT, 6);
}

export function gopura(out: Solids, { width, depth, height }: Of<'gopura'>, look: Look, seed = 0): void {
  gateTower(out, 'y', 0, 0, width, depth, height, look, seed);
}

export function mandapa(out: Solids, { width, depth, height, base, closed, storeys = 1, lime }: Of<'mandapa'>, look: Look, seed = 0): void {
  const each = height / storeys;
  for (let i = 0; i < storeys; i++) {
    const k = 1 - i * 0.16;
    hall(out, 0, 0, width * k, depth * k, each, look, seed + i * 31, { closed, base: i ? 0.2 : base, lift: i * each, bare: !lime || look !== 'whole' });
    if (look === 'floor') return;
  }
}

/**
 * A temple in its court: a wall `height` high around `width` by `depth`, with pillared walks along it `cloister` deep and
 * gate towers in its sides, and the shrines, halls and basins in it. Without a height it stands in the open.
 */
export function koil(out: Solids, { width, depth, height, gates = [], cloister, parts = [], stepped }: Of<'koil'>, look: Look, seed = 0): void {
  const [w, d] = [width / 2, depth / 2];
  if (height > 0) {
    out.lid(rectangle(0, 0, width, depth), 0.12, look === 'whole' ? PAVING : EARTH);
    // The four sides, each from its left end to its right as one sees it from outside, with an opening at every gate.
    const sides = { front: [[w, d], [-w, d]], left: [[-w, d], [-w, -d]], back: [[-w, -d], [w, -d]], right: [[w, -d], [w, d]] } as const;
    for (const [side, [a, b]] of Object.entries(sides) as [keyof typeof sides, readonly [Flat, Flat]][]) {
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const at = (t: number): Flat => [a[0] + ((b[0] - a[0]) * t) / length, a[1] + ((b[1] - a[1]) * t) / length];
      const gate = gates.find((g) => g.side === side);
      const middle = length / 2 + (gate?.along ?? 0);
      const runs = gate ? [[0, middle - gate.width / 2], [middle + gate.width / 2, length]] : [[0, length]];
      const [nx, ny] = [(b[1] - a[1]) / length, -(b[0] - a[0]) / length];
      for (const [from, to] of runs as [number, number][]) {
        if (to - from < 1) continue;
        const [p, q] = [at(from), at(to)];
        const inner = (at: Flat, by: number): Flat => [at[0] - nx * by, at[1] - ny * by];
        if (look === 'ruin') ragged(out, [p, q], 0, height, WALL, -1.1, seed + from * 3 + side.length, false, { least: 0.45, gaps: 0.07, part: 9 });
        else out.prism([q, p, inner(p, 1.1), inner(q, 1.1)], -1.5, look === 'floor' ? 0.9 : height, look === 'whole' && !stepped ? LIME : WALL, SLAB);
        if (cloister && look !== 'floor') {
          const random = dice(seed + from + side.length * 11);
          const bays = Math.max(1, Math.round((to - from) / 4.5));
          const high = height * 0.8;
          for (let i = 0; i < bays; i++) {
            if (look === 'ruin' && random() < 0.35) continue;
            const [m, n] = [at(from + ((to - from) * i) / bays), at(from + ((to - from) * (i + 1)) / bays)];
            out.prism([inner(n, 1.1), inner(m, 1.1), inner(m, cloister), inner(n, cloister)], high - 0.5, high, SLAB);
            const foot = inner(m, cloister - 0.5);
            out.box(foot[0], foot[1], 0.6, 0.6, 0, high - 0.5, GRANITE);
          }
        }
      }
    }
    for (const g of gates) {
      const along = g.along ?? 0;
      const [x, y] = g.side === 'front' ? [-along, d] : g.side === 'back' ? [along, -d] : g.side === 'left' ? [-w, -along] : [w, along];
      gateTower(out, g.side === 'front' || g.side === 'back' ? 'y' : 'x', x, y, g.width, g.depth, g.height, look, seed + g.side.length);
    }
  }
  parts.forEach((part, i) => piece(out, part, look, seed + i * 17, stepped ?? false));
}

function piece(out: Solids, { as, at: [x, y], size: [w, d, h], top = 0 }: KoilPart, look: Look, seed: number, stepped: boolean): void {
  if (as === 'shrine') shrine(out, x, y, w, d, h, top, look, stepped);
  else if (as === 'gopura') gateTower(out, 'y', x, y, w, d, h, look, seed);
  else if (as === 'pool') {
    out.box(x, y, w + 2, d + 2, -1, 0.7, WALL, PAVING);
    out.lid(rectangle(x, y, w, d), 0.8, look === 'whole' ? S.water : GRASS);
  } else if (as === 'chariot') {
    const back = out.shift(x, y, 0);
    ratha(out, { kind: 'ratha', width: w, depth: d, height: h, ...(top ? { tower: top } : {}) }, look);
    back();
  } else hall(out, x, y, w, d, h, look, seed, { closed: as === 'closed', bare: stepped || look !== 'whole' });
}

/** Two rows of open shops of granite pillars on both sides of a street `width` wide, each `deep`. `standing` is the share of its bays that a ruin keeps. */
export function salu(out: Solids, { length, width, deep, height, standing = 0.5 }: Of<'salu'>, look: Look, seed = 0): void {
  const random = dice(seed + 19);
  const bay = 6;
  const bays = Math.max(1, Math.round(length / bay));
  let kept = true;
  for (const side of [-1, 1]) {
    const y = side * (width / 2 + deep / 2);
    for (let i = 0; i < bays; i++) {
      const x = ((i + 0.5) / bays - 0.5) * length;
      const long = length / bays;
      // Neighbours stand or fall together, so that a row breaks into stretches.
      if (look === 'ruin' && random() < 0.4) kept = random() < standing;
      out.box(x, y, long, deep, -1.5, 0.7, WALL, PAVING);
      if (look === 'floor') continue;
      if (look === 'ruin' && !kept) {
        if (random() < 0.4) out.box(x, y - (side * deep) / 2 + side * 0.5, 0.6, 0.6, 0.7, height * (0.4 + random() * 0.5), GRANITE);
        continue;
      }
      for (const u of [-0.25, 0.25]) {
        out.box(x + u * long, y - side * (deep / 2 - 0.5), 0.6, 0.6, 0.7, height - 0.5, GRANITE);
        out.box(x + u * long, y, 0.6, 0.6, 0.7, height - 0.5, GRANITE);
      }
      out.box(x, y + side * (deep / 2 - 0.4), long, 0.8, 0.7, height - 0.5, WALL);
      out.box(x, y - side * 0.4, long, deep + 0.8, height - 0.5, height, SLAB);
    }
  }
}

/** A platform of stone in `tiers` of (width, depth, height), with a stair on its front, and while it was whole a pavilion of painted wood `pavilion` metres high on it. */
export function dibba(out: Solids, { tiers, pavilion, facing }: Of<'dibba'>, look: Look, seed = 0): void {
  let z = 0;
  tiers.forEach(([w, d, h], i) => {
    out.box(0, 0, w, d, i ? z : -1.5, z + h, WALL, PAVING);
    // Bands of carving, one over the other.
    for (const k of [0.3, 0.62, 0.96]) out.box(0, 0, w + 0.5, d + 0.5, z + h * k - 0.35, z + h * k, GRANITE);
    if (facing && i) out.box(0, d / 2 + 0.2, w * 0.98, 0.5, z, z + h * 0.94, CHLORITE);
    z += h;
  });
  // Stairs up the front, tier by tier, and one up the right side.
  z = 0;
  for (const [w, d, h] of tiers) {
    const steps = Math.max(3, Math.round(h / 0.9));
    for (let i = 0; i < steps; i++) {
      const [out_, high] = [(steps - i) * 0.75, z + (h * (i + 1)) / steps];
      out.box(0, d / 2 + out_ / 2, w * 0.16, out_, z - 0.5, high, GRANITE);
      if (z === 0) out.box(w / 2 + out_ / 2, 0, out_, d * 0.14, -1.5, high, GRANITE);
    }
    z += h;
  }
  if (!pavilion || look === 'floor') return;
  const [w, d] = tiers.at(-1)!;
  if (look === 'ruin') {
    ragged(out, rectangle(0, 0, w * 0.8, d * 0.8), z, z + 1.4, SHADE, 1, seed + 5);
    return;
  }
  woodenHall(out, w * 0.84, d * 0.84, z, pavilion, 2);
}

/** A hall of painted pillars, `storeys` high, each under a roof of copper plates that steps back from the one below. */
function woodenHall(out: Solids, w: number, d: number, low: number, height: number, storeys: number): void {
  const each = (height * 0.72) / storeys;
  let z = low;
  for (let i = 0; i < storeys; i++) {
    const k = 1 - i * 0.24;
    const [sw, sd] = [w * k, d * k];
    out.box(0, 0, sw * 0.62, sd * 0.62, z, z + each * 0.8, i ? patterned(PLASTER, MATERIAL.windows, 2.4, each) : PLASTER, null);
    pillars(out, 0, 0, sw, sd, z, z + each * 0.8, dice(3), 0, TIMBER, 0.55);
    out.hip(0, 0, sw, sd, z + each * 0.78, each * 0.34, COPPER, 1.3);
    z += each;
  }
  const k = 1 - storeys * 0.24;
  out.box(0, 0, w * k, d * k, z - each * 0.1, z + height * 0.06, patterned(PLASTER, MATERIAL.windows, 2, 2));
  out.hip(0, 0, w * k, d * k, z + height * 0.06, height * 0.2, COPPER, 1);
  out.round(0, 0, z + height * 0.22, low + height, 0.35, 0.05, GILT, 5);
}

/** A palace: halls of wood and plaster on a platform of stone in steps, `plinth` metres high, that rises to the back. Fire left the platform, earth covered it, and the excavators cleared it. */
export function aramane(out: Solids, { width, depth, height, plinth, storeys = 2, wings }: Of<'aramane'>, look: Look, seed = 0): void {
  if (look === 'grass') {
    out.prism(rectangle(0, 0, width + 5, depth + 5), -1.5, plinth * 0.4, GRASS);
    out.prism(rectangle(0, 0, width - 1, depth - 1), plinth * 0.4, plinth * 0.95, GRASS);
    return;
  }
  out.box(0, 0, width, depth, -1.5, plinth * 0.5, WALL, PAVING);
  out.box(0, -depth * 0.08, width * 0.92, depth * 0.8, 0, plinth, WALL, PAVING);
  out.box(0, -depth * 0.08, width * 0.92 + 0.5, depth * 0.8 + 0.5, plinth - 0.35, plinth, GRANITE, PAVING);
  for (const s of [-1, 1]) out.box(s * width * 0.1, depth / 2 + 0.6, 0.8, 2.4, -1, plinth * 0.7, GRANITE);
  out.box(0, depth / 2 + 0.6, width * 0.18, 1.6, -1, plinth * 0.25, GRANITE);
  if (wings) {
    // Two arms reach forward around a yard, as in most of the palaces.
    for (const s of [-1, 1]) out.box(s * (width / 2 - wings / 2), depth * 0.3, wings, depth * 0.4, 0, plinth * 0.8, WALL, PAVING);
  }
  if (look === 'floor') return;
  if (look === 'ruin') {
    ragged(out, rectangle(0, -depth * 0.08, width * 0.8, depth * 0.66), plinth, plinth + height * 0.16, SHADE, 1, seed + 9, true, { least: 0.1, gaps: 0.35 });
    return;
  }
  const back = out.shift(0, -depth * 0.08, 0);
  woodenHall(out, width * 0.82, depth * 0.7, plinth, height - plinth, storeys);
  back();
}

/** The Lotus Mahal: a pavilion with a plan like a cross with stepped corners, open arches below, a storey with small windows, and nine pyramids of plaster on its roof. */
export function kamal(out: Solids, { width, height }: Of<'kamal'>, look: Look): void {
  const skin = look === 'whole' ? PLASTER : tone(MATERIAL.plain, [206, 184, 152]);
  const [base, first, eaves] = [1.3, height * 0.36, height * 0.62];
  const arms = [[width, width * 0.46], [width * 0.46, width], [width * 0.76, width * 0.76]] as const;
  for (const [w, d] of arms) {
    out.box(0, 0, w + 1.4, d + 1.4, -1.5, base, GRANITE, PAVING);
    out.box(0, 0, w, d, base, first, patterned(skin, MATERIAL.arcade, w === d ? 4 : width * 0.23, first - base), null);
    out.box(0, 0, w + 1.6, d + 1.6, first - 0.1, first + 0.3, skin);
    out.box(0, 0, w, d, first + 0.3, eaves, patterned(skin, MATERIAL.windows, 2.3, eaves - first), skin);
    out.box(0, 0, w + 1.8, d + 1.8, eaves - 0.25, eaves + 0.1, skin);
  }
  const pyramid = (x: number, y: number, side: number, low: number, top: number) => {
    const steps = 5;
    for (let i = 0; i < steps; i++) {
      const s = side * (1 - i / (steps + 0.6));
      out.box(x, y, s, s, low + ((top - low) * 0.82 * i) / steps, low + ((top - low) * 0.82 * (i + 1)) / steps, skin);
    }
    out.dome(x, y, low + (top - low) * 0.82, side * 0.14, (top - low) * 0.18, skin, { sides: 8, rings: 3 });
  };
  const arm = width * 0.35;
  for (const [x, y] of [[arm, 0], [-arm, 0], [0, arm], [0, -arm]] as const) pyramid(x, y, width * 0.26, eaves + 0.1, height * 0.88);
  for (const [x, y] of rectangle(0, 0, width * 0.5, width * 0.5)) pyramid(x, y, width * 0.2, eaves + 0.1, height * 0.82);
  pyramid(0, 0, width * 0.3, eaves + 0.1, height);
}

/** The stables: a row of `bays` high rooms with arched doors, under domes of two kinds in turn, and the stump of a tower over the one in the middle. */
export function gajashala(out: Solids, { width, depth, height, bays }: Of<'gajashala'>, look: Look): void {
  const skin = look === 'whole' ? PLASTER : tone(MATERIAL.plain, [196, 172, 142]);
  const eaves = height * 0.62;
  out.box(0, 0, width + 1, depth + 2, -1.5, 0.8, GRANITE, PAVING);
  out.box(0, 0, width, depth, 0.8, eaves, skin);
  out.box(0, 0, width + 1.2, depth + 1.4, eaves - 0.5, eaves - 0.2, skin);
  const each = width / bays;
  for (let i = 0; i < bays; i++) {
    const x = (i + 0.5 - bays / 2) * each;
    // The door, an arch in the dark, within a shallow frame.
    out.box(x, depth / 2, each * 0.62, 0.3, 0.8, eaves * 0.84, skin);
    out.box(x, depth / 2 + 0.1, each * 0.42, 0.3, 0.8, eaves * 0.6, SHADE);
    out.round(x, depth / 2 - 0.05, eaves * 0.5, eaves * 0.72, each * 0.21, each * 0.03, SHADE, 8);
    const middle = i === (bays - 1) / 2;
    if (middle) {
      out.box(x, 0, each * 0.86, depth * 0.8, eaves, height * 0.86, patterned(skin, MATERIAL.arcade, each * 0.28, height * 0.2), skin);
      if (look === 'whole') out.hip(x, 0, each * 0.86, depth * 0.8, height * 0.86, height * 0.14, skin, 0.3);
      continue;
    }
    const plain = Math.abs(i - (bays - 1) / 2) % 2 === 1;
    const r = Math.min(each, depth) * 0.44;
    out.round(x, 0, eaves, eaves + height * 0.06, r, r, skin, plain ? 14 : 8);
    out.dome(x, 0, eaves + height * 0.06, r, height * (plain ? 0.27 : 0.3), skin, { sides: plain ? 14 : 8, rings: plain ? 5 : 3 });
  }
}

/** A bath: plain walls around a pool with an arcade, or with eight `sides` an open walk of pillars around a pool with a small pavilion on it. */
export function snana(out: Solids, { width, height, sides, pool = 0.5, dry }: Of<'snana'>, look: Look): void {
  const skin = look === 'whole' ? PLASTER : tone(MATERIAL.plain, [196, 174, 146]);
  const water = dry || look !== 'whole' ? tone(MATERIAL.plain, [150, 140, 116]) : S.water;
  if (sides === 8) {
    const r = width / 2;
    const ring = (at: number) => circle(0, 0, at, 8);
    out.prism(ring(r), -1.5, 0.6, WALL, PAVING);
    out.prism(ring(r * pool), 0.6, 0.9, GRANITE, water);
    const posts = circle(0, 0, r * 0.94, 24);
    const inner = circle(0, 0, r * (pool + 0.06), 24);
    for (const [i, [x, y]] of [...posts, ...inner].entries()) if (look === 'whole' || i % 5 !== 2) out.box(x, y, 0.5, 0.5, 0.6, height - 0.4, GRANITE);
    const [outer, near] = [ring(r + 0.5), ring(r * pool)];
    outer.forEach((p, i) => {
      const j = (i + 1) % 8;
      if (look !== 'whole' && i % 4 === 1) return;
      out.prism([p, outer[j]!, near[j]!, near[i]!], height - 0.4, height, SLAB);
    });
    out.prism(ring(r * pool * 0.3), 0.6, 1.4, GRANITE, PAVING);
    return;
  }
  const inner = width * pool;
  const side = (width - inner) / 2;
  out.box(0, 0, width + 5, width + 5, -1.5, 0.15, GRANITE, EARTH);
  for (const s of [-1, 1]) {
    out.box(0, (s * (width - side)) / 2, width, side, -1, height, skin, S.paving);
    out.box((s * (width - side)) / 2, 0, side, inner, -1, height, skin, S.paving);
  }
  const arch = patterned(skin, MATERIAL.arcade, inner / 5, height * 0.72);
  out.prism([...rectangle(0, 0, inner, inner)].reverse(), 0.3, height * 0.8, arch, null);
  out.lid(rectangle(0, 0, inner, inner), 0.3, water);
  // A parapet, and balconies that hang over the pool.
  for (const s of [-1, 1]) {
    out.box(0, (s * width) / 2, width, 0.6, height, height + 0.7, skin).box((s * width) / 2, 0, 0.6, width, height, height + 0.7, skin);
    for (const u of [-0.25, 0.25]) {
      out.box(u * inner, s * (inner / 2 - 0.6), 2.2, 1.3, height * 0.42, height * 0.86, skin);
      out.box(s * (inner / 2 - 0.6), u * inner, 1.3, 2.2, height * 0.42, height * 0.86, skin);
    }
  }
}

/** A watch tower: a tall shaft that narrows, with a room behind arches at the top under a stepped roof. */
export function kaval(out: Solids, { width, height, sides = 4 }: Of<'kaval'>, look: Look, seed = 0): void {
  const r = (width / 2) * (sides === 4 ? Math.SQRT2 : 1.08);
  const at = (i: number, k: number): Flat => {
    const a = ((i + 0.5) / sides) * 2 * Math.PI;
    return [Math.cos(a) * r * k, Math.sin(a) * r * k];
  };
  const ring = (k: number) => Array.from({ length: sides }, (_, i) => at(i, k));
  const skin = look === 'whole' ? PLASTER : tone(MATERIAL.plain, [190, 168, 140]);
  const [shaft, room] = [height * 0.6, height * 0.82];
  for (let i = 0; i < sides; i++) out.quad([...at(i, 1.12), -1.5], [...at(i + 1, 1.12), -1.5], [...at(i + 1, 0.9), shaft], [...at(i, 0.9), shaft], WALL);
  if (look === 'floor') return;
  if (look === 'ruin') {
    ragged(out, ring(0.92), shaft, room, skin, 0.7, seed + 2, true, { foot: shaft, part: 2.5, least: 0.4 });
    return;
  }
  out.prism(ring(1.2), shaft - 0.2, shaft + 0.2, skin);
  const side = Math.hypot(at(1, 0.95)[0] - at(0, 0.95)[0], at(1, 0.95)[1] - at(0, 0.95)[1]);
  out.prism(ring(0.95), shaft + 0.2, room, patterned(skin, MATERIAL.arcade, side / 2, room - shaft), skin);
  out.prism(ring(1.22), room - 0.15, room + 0.2, skin);
  for (let i = 0; i < 4; i++) out.prism(ring(0.86 * (1 - i * 0.22)), room + 0.2 + (height - room) * 0.22 * i, room + 0.2 + (height - room) * 0.22 * (i + 1), skin);
}

/** The shrine of Garuda in the form of a chariot of granite on wheels, with elephants before it. The tower of brick once on it reached up to `tower`. */
export function ratha(out: Solids, { width, depth, height, tower }: Of<'ratha'>, look: Look): void {
  out.box(0, 0, width * 1.5, depth * 1.35, -1, 0.45, GRANITE, PAVING);
  out.box(0, 0, width, depth, 0.45, height * 0.32, WALL, SLAB);
  for (const s of [-1, 1]) {
    for (const y of [-depth * 0.26, depth * 0.26]) {
      const [r, x] = [height * 0.19, s * (width / 2 + 0.25)];
      const wheel = Array.from({ length: 12 }, (_, i): Point => [x, y + Math.cos((i / 6) * Math.PI) * r, 0.45 + r + Math.sin((i / 6) * Math.PI) * r]);
      for (let i = 1; i < 11; i++) {
        if (s === 1) out.triangle(wheel[0]!, wheel[i]!, wheel[i + 1]!, GRANITE);
        else out.triangle(wheel[0]!, wheel[i + 1]!, wheel[i]!, GRANITE);
      }
    }
    // The two small elephants that seem to pull it.
    out.box(s * width * 0.28, depth * 0.62, width * 0.24, depth * 0.2, 0.45, height * 0.22, GRANITE);
  }
  pillars(out, 0, 0, width * 0.94, depth * 0.94, height * 0.32, height * 0.88, dice(5), 0, GRANITE, 0.4);
  out.box(0, 0, width * 0.62, depth * 0.62, height * 0.32, height * 0.88, WALL);
  out.box(0, 0, width * 1.16, depth * 1.12, height * 0.88, height, SLAB);
  if (tower && look === 'whole') shrineTop(out, width * 0.8, height, tower);
}

function shrineTop(out: Solids, side: number, low: number, top: number): void {
  const rise = top - low;
  out.box(0, 0, side, side, low, low + rise * 0.36, PLASTER);
  out.box(0, 0, side * 0.74, side * 0.74, low + rise * 0.36, low + rise * 0.6, PLASTER);
  out.dome(0, 0, low + rise * 0.6, side * 0.34, rise * 0.3, PLASTER, { sides: 10, rings: 4 });
  out.round(0, 0, low + rise * 0.88, top, 0.2, 0.04, GILT, 5);
}

/** A figure cut from one boulder: the man-lion Narasimha under the hoods of a snake, Ganesha, a lingam or Shiva's bull. */
export function murti(out: Solids, { height: h, of }: Of<'murti'>, look: Look): void {
  const stone = look === 'whole' ? GRANITE : SLAB;
  if (of === 'linga') {
    out.box(0, 0, h * 1.3, h * 1.3, -1, 0.3, WALL, S.water);
    out.round(0, 0, 0, h * 0.4, h * 0.46, h * 0.4, stone, 14).disc(0, 0, h * 0.4, h * 0.4, stone, 14);
    out.round(0, 0, h * 0.4, h * 0.8, h * 0.23, h * 0.23, stone, 12);
    out.dome(0, 0, h * 0.8, h * 0.23, h * 0.2, stone, { sides: 12, rings: 4 });
    return;
  }
  if (of === 'nandi') {
    out.box(0, 0, h * 0.9, h * 1.6, -1, h * 0.18, WALL, PAVING);
    for (const [y, r, z] of [[-h * 0.35, h * 0.34, 0.46], [0, h * 0.36, 0.5], [h * 0.3, h * 0.34, 0.52]] as const) {
      out.round(0, y, h * 0.18, h * z, r, r * 0.98, stone, 10);
      out.dome(0, y, h * z, r * 0.98, h * 0.24, stone, { sides: 10, rings: 3 });
    }
    out.round(0, h * 0.5, h * 0.6, h, h * 0.2, h * 0.13, stone, 8).disc(0, h * 0.5, h, h * 0.13, stone, 8);
    out.box(0, h * 0.7, h * 0.2, h * 0.3, h * 0.64, h * 0.88, stone);
    return;
  }
  const w = h * 0.62;
  out.box(0, 0, w * 1.2, h * 0.56, -1, h * 0.12, stone);
  // Crossed legs, the belly, the shoulders and the head.
  out.box(0, h * 0.08, w * 1.05, h * 0.42, h * 0.12, h * 0.26, stone);
  out.round(0, 0, h * 0.26, h * 0.48, w * 0.32, w * 0.36, stone, 10);
  out.dome(0, 0, h * 0.48, w * 0.36, h * 0.17, stone, { sides: 10, rings: 4 });
  const head = of === 'ganesha' ? h * 0.72 : h * 0.68;
  out.round(0, h * 0.03, h * 0.58, head, h * 0.12, h * 0.14, stone, 9);
  out.dome(0, h * 0.03, head, h * 0.14, h * (of === 'ganesha' ? 0.28 : 0.16), stone, { sides: 9, rings: 4 });
  if (of === 'ganesha') {
    out.box(0, h * 0.2, h * 0.08, h * 0.1, h * 0.36, head, stone);
    for (const s of [-1, 1]) out.box(s * h * 0.2, 0, h * 0.14, h * 0.05, h * 0.62, h * 0.84, stone);
    return;
  }
  // The coils behind him and the hoods over his head, within an arch.
  out.box(0, -h * 0.2, w * 0.86, h * 0.1, h * 0.12, h * 0.8, stone);
  for (let i = -3; i <= 3; i++) out.box(i * w * 0.12, -h * 0.12, w * 0.1, h * 0.12, h * 0.76, h * (1 - Math.abs(i) * 0.025), stone);
}

/**
 * A tank lined with steps of stone, `deep` metres deep, that the pipeline digs into the ground, with a paved rim, a pillared
 * walk around it where it has a `walk`, and a small pavilion in the water. `water` is how full it is. A ruin has grass on its steps.
 */
export function kalyani(out: Solids, { width, depth, deep, water = 0.6, pavilion, walk, rim = 9 }: Of<'kalyani'>, look: Look, seed = 0): void {
  const ring = (inner: Flat, outer: Flat, z: number, surface: Surface) => {
    const [a, b] = [rectangle(0, 0, inner[0], inner[1]), rectangle(0, 0, outer[0], outer[1])];
    a.forEach((p, i) => {
      const j = (i + 1) % 4;
      out.quad([...b[i]!, z], [...b[j]!, z], [...a[j]!, z], [...p, z], surface);
    });
  };
  const edge = look === 'whole' ? PAVING : EARTH;
  ring([width, depth], [width + 2 * rim, depth + 2 * rim], 0.15, edge);
  out.prism(rectangle(0, 0, width + 2 * rim, depth + 2 * rim), -2.5, 0.15, edge, null);
  const steps = Math.max(3, Math.round(deep / 1.1));
  const run = Math.min(1.3, (Math.min(width, depth) * 0.3) / steps);
  const drop = (deep + 0.15) / steps;
  const stone = look === 'whole' ? GRANITE : SLAB;
  for (let i = 0; i < steps; i++) {
    const [w, d, z] = [width - 2 * run * i, depth - 2 * run * i, 0.15 - drop * i];
    // The upright face of each step looks into the tank.
    out.prism([...rectangle(0, 0, w, d)].reverse(), z - drop, z, stone, null);
    ring([w - 2 * run, d - 2 * run], [w, d], z - drop, look === 'ruin' && i % 3 === 1 ? GRASS : stone);
  }
  const [bw, bd] = [width - 2 * run * steps, depth - 2 * run * steps];
  out.lid(rectangle(0, 0, bw, bd), -deep + 0.02, look === 'ruin' ? GRASS : PAVING);
  if (water > 0) {
    const level = -deep + deep * water;
    const under = Math.floor((0.15 - level) / drop);
    out.lid(rectangle(0, 0, width - 2 * run * under, depth - 2 * run * under), level, POND);
  }
  if (pavilion) {
    out.box(0, 0, pavilion + 1, pavilion + 1, -deep, -deep * 0.25, WALL, PAVING);
    const back = out.shift(0, 0, -deep * 0.25);
    hall(out, 0, 0, pavilion, pavilion, 3.4, look, seed, { base: 0.2 });
    if (look === 'whole') shrineTop(out, pavilion * 0.62, 3.4, 6.2);
    back();
  }
  if (walk) {
    for (const s of [-1, 1]) {
      hall(out, 0, s * (depth / 2 + walk / 2 + 1.2), width + 2 * walk + 2.4, walk, 3.4, look, seed + s, { base: 0.4 });
      hall(out, s * (width / 2 + walk / 2 + 1.2), 0, walk, depth + 2, 3.4, look, seed + 5 * s, { base: 0.4 });
    }
  }
}
