// Solids for Oxford: colleges around their quadrangles with chapels, gate towers and spires, and the Radcliffe Camera.
// landmarks.ts calls them. Sizes are those of the recipes in content/oxford/landmarks.yaml.

import earcut from 'earcut';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Landmark, Shape } from './model';
import { pitchedRoof, roofSurface } from './roofs';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [x: number, y: number];
type Tower = NonNullable<Of<'quad'>['towers']>[number];

const plain = (hex: readonly [number, number, number]): Surface => ({ material: MATERIAL.plain, colour: hex });
/** Bath and Clipsham stone in the colour of honey, the grey of old rag, clean ashlar, rubble, brick, the stripes of Keble, limewash, beams and concrete. */
const STONES = {
  gold: plain([212, 188, 142]), grey: plain([188, 176, 150]), white: plain([224, 215, 192]), rubble: { material: MATERIAL.blocks, colour: [184, 168, 136] },
  brick: plain([166, 98, 74]), keble: { material: MATERIAL.bands, colour: [172, 100, 80] }, plaster: plain([224, 210, 178]),
  timber: { material: MATERIAL.timber, colour: [218, 204, 172] }, concrete: plain([196, 191, 178]),
} satisfies Record<NonNullable<Of<'quad'>['stone']>, Surface>;
/** The split stone slates of Stonesfield. */
export const STONE_SLATE: Surface = { ...S.tiles, colour: [142, 130, 108] };
const LEAD: Surface = { ...S.lead, colour: [138, 146, 150] };

const between = ([ax, ay]: Flat, [bx, by]: Flat, t: number): Flat => [ax + (bx - ax) * t, ay + (by - ay) * t];

/** Merlons along a wall, each a pair of sheets, since hundreds of them stand on a college. The wall is seen from its right side. */
function crenellate(out: Solids, a: Flat, b: Flat, top: number, stone: Surface, step = 2.4): void {
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const count = Math.floor(length / step);
  if (count < 1) return;
  const [nx, ny] = [((b[1] - a[1]) / length) * 0.45, (-(b[0] - a[0]) / length) * 0.45];
  for (let i = 0; i < count; i++) {
    const [p, q] = [between(a, b, (i + 0.22) / count), between(a, b, (i + 0.78) / count)];
    out.wall(p, q, top - 0.1, top + 0.85, stone);
    out.wall([q[0] - nx, q[1] - ny], [p[0] - nx, p[1] - ny], top - 0.1, top + 0.85, stone);
  }
}

/** The flat top of a building with courts. */
function deck(out: Solids, rings: readonly (readonly Flat[])[], z: number, surface: Surface): void {
  const flat = rings.flat();
  const starts = rings.slice(1).map((_, i) => rings.slice(0, i + 1).reduce((sum, ring) => sum + ring.length, 0));
  const corners = earcut(flat.flat(), starts);
  for (let i = 0; i < corners.length; i += 3) {
    const [a, b, c] = [flat[corners[i]!]!, flat[corners[i + 1]!]!, flat[corners[i + 2]!]!];
    const up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0;
    out.triangle([...a, z], [...(up ? b : c), z], [...(up ? c : b), z], surface);
  }
}

const needle = (out: Solids, x: number, y: number, low: number, high: number, r: number, surface: Surface, sides = 8) => out.round(x, y, low, high, r, 0.06, surface, sides);

/** Grass in a court, with a path of `edge` metres around it. Small courts are paved. */
function lawn(out: Solids, court: readonly Flat[], edge = 3): void {
  const middle: Flat = [court.reduce((sum, [x]) => sum + x, 0) / court.length, court.reduce((sum, [, y]) => sum + y, 0) / court.length];
  const reach = Math.min(...court.map((a, i) => {
    const b = court[(i + 1) % court.length]!;
    return Math.abs((b[0] - a[0]) * (middle[1] - a[1]) - (b[1] - a[1]) * (middle[0] - a[0])) / (Math.hypot(b[0] - a[0], b[1] - a[1]) || 1);
  }));
  if (reach < 7) return;
  const ring = court.map((corner) => between(middle, corner, 1 - edge / reach));
  deck(out, [ring], 0.3, S.grass);
  // Its sides, seen from both, where the ground falls.
  ring.forEach((a, i) => out.wall(a, ring[(i + 1) % ring.length]!, -1, 0.3, S.grass).wall(ring[(i + 1) % ring.length]!, a, -1, 0.3, S.grass));
}

/** A plan with its courts as rings. A court that reaches past the right side leaves it open there. */
function planned(width: number, depth: number, courts: readonly (readonly [x: number, y: number, width: number, depth: number])[]): Flat[][] {
  const [right, front] = [width / 2, depth / 2];
  const open = courts.find(([x, , w]) => x + w / 2 >= right);
  const [low, high, deep] = open ? [open[1] - open[3] / 2, open[1] + open[3] / 2, open[0] - open[2] / 2] : [0, 0, 0];
  const whole: Flat[] = open ? [[-right, -front], [right, -front], [right, low], [deep, low], [deep, high], [right, high], [right, front], [-right, front]] : [...rectangle(0, 0, width, depth)];
  return [whole, ...courts.filter((court) => court !== open).map(([x, y, w, d]) => [...rectangle(x, y, w, d)].reverse())];
}

/** What stands on a tower whose walls end at `low`. */
function crown(out: Solids, { side, height: low, top = low, tip }: Tower, stone: Surface, roof: Surface): void {
  const half = side / 2;
  const rise = top - low;
  switch (tip) {
    case 'spire': {
      needle(out, 0, 0, low, top, half * 0.92, stone);
      // Broaches: a row of gables with windows around its foot.
      for (const [x, y] of [[0, 1], [1, 0], [0, -1], [-1, 0]] as const) needle(out, x * half * 0.66, y * half * 0.66, low, low + rise * 0.2, half * 0.2, stone, 4);
      return;
    }
    case 'ogee': {
      // An octagon with windows, a bell-shaped cap of lead, and a lantern.
      const [drum, cap] = [low + rise * 0.4, low + rise * 0.72];
      out.round(0, 0, low, drum, half * 0.86, half * 0.86, patterned(stone, MATERIAL.arcade, half * 0.66, drum - low), 8);
      out.round(0, 0, drum, drum + rise * 0.14, half * 0.92, half * 0.78, LEAD, 8).round(0, 0, drum + rise * 0.14, cap, half * 0.78, half * 0.24, LEAD, 8);
      out.round(0, 0, cap, cap + rise * 0.12, half * 0.2, half * 0.2, patterned(stone, MATERIAL.arcade, half * 0.16, rise * 0.12), 8);
      return void needle(out, 0, 0, cap + rise * 0.12, top, half * 0.24, LEAD);
    }
    case 'cupola': {
      const drum = low + rise * 0.5;
      out.round(0, 0, low, drum, half * 0.6, half * 0.6, patterned(stone, MATERIAL.arcade, half * 0.46, drum - low), 8);
      out.dome(0, 0, drum, half * 0.68, rise * 0.3, LEAD, { sides: 8, rings: 4 });
      return void needle(out, 0, 0, drum + rise * 0.28, top, half * 0.12, LEAD);
    }
    case 'rotunda': {
      // A ring of columns around a drum, with a spire on it, as on All Saints.
      const drum = low + rise * 0.34;
      out.round(0, 0, low, drum, half * 0.56, half * 0.56, patterned(stone, MATERIAL.arcade, half * 0.44, drum - low), 12);
      for (let i = 0; i < 12; i++) out.column(half * 0.84 * Math.cos((i * Math.PI) / 6), half * 0.84 * Math.sin((i * Math.PI) / 6), low, drum - low, stone, half * 0.07);
      out.round(0, 0, drum, drum + 0.7, half * 0.96, half * 0.96, stone, 16).disc(0, 0, drum + 0.7, half * 0.96, stone, 16);
      out.round(0, 0, drum + 0.7, low + rise * 0.5, half * 0.5, half * 0.46, stone, 8);
      return void needle(out, 0, 0, low + rise * 0.5, top, half * 0.46, stone);
    }
    case 'octagon': {
      const drum = low + rise * 0.86;
      out.round(0, 0, low, drum, half * 0.88, half * 0.88, patterned(stone, MATERIAL.arcade, half * 0.67, (drum - low) / 2), 8);
      return void out.round(0, 0, drum, top, half * 0.98, half * 0.12, roof, 8);
    }
    case 'saddle': return void out.gable(0, 0, side, side, low, rise, roof, stone, 0.2);
    case 'pyramid': return void out.hip(0, 0, side, side, low, rise, roof, 0.3);
    default: return;
  }
}

/** A tower with storeys of windows, bands of stone between them, battlements or a parapet, and pinnacles at its corners. */
function tower(out: Solids, tower: Tower, base: Surface, roof: Surface, foot = -3): void {
  const { at: [x, y], side, height, top = height, tip, pinnacles, sides = 4, turn = 0, from: low = foot, plain: bare } = tower;
  const back = out.shift(x, y, 0, turn);
  const stone = { ...base, material: base.material === MATERIAL.timber ? MATERIAL.plain : base.material };
  const half = side / 2;
  const storeys = Math.max(1, Math.round((height - Math.max(low, 0)) / Math.max(6, side * 0.95)));
  const start = Math.max(low, 0);
  const each = (height - start) / storeys;
  const ring = sides === 4 ? rectangle(0, 0, side, side) : Array.from({ length: sides }, (_, i): Flat => [half * Math.cos((i + 0.5) * 2 * Math.PI / sides), half * Math.sin((i + 0.5) * 2 * Math.PI / sides)]);
  const wide = Math.hypot(ring[1]![0] - ring[0]![0], ring[1]![1] - ring[0]![1]);
  out.prism(ring, low, start, stone, null);
  for (let i = 0; i < storeys; i++) {
    const [z0, z1] = [start + i * each, start + (i + 1) * each];
    // The bells hang behind the largest windows, at the top.
    const face = bare && i < storeys - 1 ? stone : i === storeys - 1 ? patterned(stone, MATERIAL.arcade, wide / (sides > 4 ? 1 : 2), each) : patterned(stone, MATERIAL.windows, wide / 2, each / 2);
    out.prism(ring, z0, z1, face, null);
    if (!bare && i < storeys - 1) out.prism(ring.map(([a, b]): Flat => [a * 1.03, b * 1.03]), z1 - 0.35, z1, stone);
  }
  out.lid(ring, height, LEAD);
  if (tip !== 'saddle' && tip !== 'pyramid') ring.forEach((a, i) => crenellate(out, a, ring[(i + 1) % ring.length]!, height, stone, 1.7));
  if (pinnacles) for (const [px, py] of ring) {
    out.round(px * 0.97, py * 0.97, height * 0.5, height + pinnacles * 0.35, side * 0.075, side * 0.075, stone, 8);
    needle(out, px * 0.97, py * 0.97, height + pinnacles * 0.35, height + pinnacles, side * 0.09, stone);
  }
  if (top > height) crown(out, tower, stone, roof);
  back();
}

/**
 * A college, a hall, a chapel or a church of Oxford, on its outline of today or on a plan of its own: walls of stone around
 * courts, with battlements, buttresses and tall windows where it has them, a pitched roof or one of lead, and its towers.
 */
export function quad(out: Solids, shape: Of<'quad'>, { at, outline }: Pick<Landmark, 'at' | 'outline'>): void {
  const { width, depth, height, storey = 3.6, stone = 'grey', windows = 'small', edge, buttresses, roof, gate, courts = [], towers = [] } = shape;
  const drawn = width === undefined || depth === undefined;
  if (drawn && !outline) return;
  if (drawn) out.at({ x: at[0], y: at[1], z: at[2], turn: 0 });
  const areas: readonly (readonly (readonly Flat[])[])[] = drawn ? outline! : [planned(width, depth, courts)];
  const base: Surface = STONES[stone];
  const face = windows === 'none' ? base : windows === 'tracery' ? patterned(base, MATERIAL.arcade, buttresses ?? 4, height * 0.72)
    : base.material === MATERIAL.timber || base.material === MATERIAL.bands ? { ...base, a: 3, b: storey } : windows === 'wide' ? patterned(base, MATERIAL.flats, 3.6, storey) : patterned(base, MATERIAL.windows, windows === 'sash' ? 3.4 : 2.9, storey);
  const pitched = typeof roof === 'object' ? roof : undefined;
  const cover = pitched ? roofSurface(pitched, STONE_SLATE) : roof === 'glass' ? S.glass : roof === 'flat' ? S.concrete : LEAD;
  for (const rings of areas) {
    for (const ring of rings) {
      let along = 0;
      ring.forEach((a, i) => {
        const b = ring[(i + 1) % ring.length]!;
        const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
        if (windows === 'tracery') {
          // Tall windows stand on a wall as high as a man, in the middle of each bay.
          const bays = Math.max(1, Math.round(length / (buttresses ?? 4)));
          const sill = height * 0.2;
          out.wall(a, b, -4, sill, base).wall(a, b, sill, height, length < 2.5 ? base : patterned(base, MATERIAL.arcade, length / bays, height - sill));
        } else out.wall(a, b, -4, height, length < 2 ? { ...base, material: MATERIAL.plain } : face, along);
        if (edge === 'battlements' && length > 3) crenellate(out, a, b, height, { ...base, material: MATERIAL.plain });
        if (edge === 'balustrade' && length > 3) out.wall(a, b, height, height + 1.1, patterned({ ...base, material: MATERIAL.plain }, MATERIAL.colonnade, 0.75, 1.2));
        if (buttresses && length > buttresses * 1.5) {
          const count = Math.max(1, Math.round(length / buttresses));
          const [ux, uy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
          for (let k = 0; k <= count; k++) {
            const [x, y] = between(a, b, Math.min(1 - 0.5 / length, Math.max(0.5 / length, k / count)));
            const spot = (s: number, o: number): Flat => [x + ux * s + uy * o, y + uy * s - ux * o];
            out.prism([spot(-0.45, 0), spot(-0.45, 1.2), spot(0.45, 1.2), spot(0.45, 0)].reverse(), -3, height * 0.82, { ...base, material: MATERIAL.plain });
          }
        }
        along += length;
      });
    }
    deck(out, rings, height, cover);
    // The lawns of today's courts are the map's own (derivations/oxford/ways.py).
    if (!drawn) for (const court of rings.slice(1)) lawn(out, court);
    if (pitched) pitchedRoof(out, rings, height, pitched, cover, { ...base, material: base.material === MATERIAL.timber ? MATERIAL.timber : MATERIAL.plain, a: 3, b: 3 }, base);
  }
  // The way through a gate, a dark arch on both sides.
  if (gate && !drawn) for (const side of [-1, 1]) {
    const [y, half, spring] = [side * (depth / 2 + 0.06), (gate / 2) * side, gate * 0.85];
    out.quad([half, y, -1], [-half, y, -1], [-half, y, spring], [half, y, spring], S.dark).triangle([half, y, spring], [-half, y, spring], [0, y, gate * 1.35], S.dark);
  }
  const under = pitched ? cover : LEAD;
  for (const one of towers) tower(out, one, one.stone ? STONES[one.stone] : base, under);
}

/** The Radcliffe Camera: a rusticated ground floor of sixteen sides, pairs of columns around the library, and a dome of lead with a lantern. */
export function camera(out: Solids, { diameter, height }: Of<'camera'>): void {
  const stone = STONES.gold;
  const r = diameter / 2;
  const [foot, columns, drum, dome] = [height * 0.17, height * 0.47, height * 0.62, height * 0.86];
  const inner = r * 0.84;
  out.round(0, 0, -3, foot, r, r, patterned({ ...stone, material: MATERIAL.blocks }, MATERIAL.blocks, 0, 0), 32);
  for (let i = 0; i < 8; i++) {
    // Eight doors that were open arches at first, under gables.
    const angle = ((i + 0.5) * Math.PI) / 4;
    const spot = (side: number, z: number, out_ = 0.08): [number, number, number] => [(r + out_) * Math.cos(angle) - side * Math.sin(angle), (r + out_) * Math.sin(angle) + side * Math.cos(angle), z];
    out.quad(spot(-1.3, 0), spot(1.3, 0), spot(1.3, foot * 0.62), spot(-1.3, foot * 0.62), S.dark);
    out.triangle(spot(-2.2, foot * 0.78, 0.3), spot(2.2, foot * 0.78, 0.3), spot(0, foot * 1.0, 0.3), STONES.white);
  }
  out.round(0, 0, foot, foot + 0.6, r * 1.02, r * 1.02, stone, 32).disc(0, 0, foot + 0.6, r * 1.02, stone, 32);
  out.round(0, 0, foot, columns, inner, inner, patterned(stone, MATERIAL.windows, (inner * 2 * Math.PI) / 16, (columns - foot) / 2), 32);
  for (let i = 0; i < 16; i++) for (const side of [-1, 1]) {
    const angle = (i * Math.PI) / 8 + side * 0.058;
    out.column(inner * 1.09 * Math.cos(angle), inner * 1.09 * Math.sin(angle), foot + 0.6, columns - foot - 0.6, STONES.white, r * 0.036);
  }
  out.round(0, 0, columns, columns + 1.7, inner * 1.17, inner * 1.2, stone, 32).disc(0, 0, columns + 1.7, inner * 1.2, stone, 32);
  out.round(0, 0, columns + 1.7, columns + 2.8, inner * 1.15, inner * 1.15, patterned(stone, MATERIAL.colonnade, 0.8, 1.2), 32);
  for (let i = 0; i < 16; i++) {
    const angle = ((i + 0.5) * Math.PI) / 8;
    needle(out, inner * 1.15 * Math.cos(angle), inner * 1.15 * Math.sin(angle), columns + 2.6, columns + 5, 0.4, stone, 6);
  }
  const neck = r * 0.66;
  out.round(0, 0, columns + 1.7, drum, neck, neck, patterned(stone, MATERIAL.arcade, (neck * 2 * Math.PI) / 16, drum - columns - 1.7), 32);
  for (let i = 0; i < 8; i++) {
    // Buttresses hold the drum.
    const angle = (i * Math.PI) / 4;
    const [c, s] = [Math.cos(angle), Math.sin(angle)];
    const spot = (deep: number, side: number): Flat => [(neck + deep) * c - side * s, (neck + deep) * s + side * c];
    out.prism([spot(0, -0.7), spot(1.8, -0.7), spot(1.8, 0.7), spot(0, 0.7)], columns + 1.7, drum - 0.6, stone);
  }
  out.round(0, 0, drum, drum + 0.8, neck * 1.05, neck * 1.05, stone, 32).disc(0, 0, drum + 0.8, neck * 1.05, LEAD, 32);
  out.dome(0, 0, drum + 0.8, neck, dome - drum - 0.8, LEAD, { sides: 32, rings: 8, open: neck * 0.17 });
  const lantern = height * 0.945;
  out.round(0, 0, dome - 0.6, lantern, neck * 0.17, neck * 0.17, patterned(stone, MATERIAL.arcade, neck * 0.13, lantern - dome + 0.6), 8);
  out.dome(0, 0, lantern, neck * 0.2, height * 0.025, LEAD, { sides: 8, rings: 3 });
  needle(out, 0, 0, lantern + height * 0.02, height, 0.25, S.gold, 6);
}
