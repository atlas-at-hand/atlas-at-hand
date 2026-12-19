// Solids for the Kathmandu valley: the Newar temples under tiered roofs, the stupas with their painted eyes, and the
// stone towers of the shikhara temples. landmarks.ts calls them. Sizes are those of the recipe in
// content/kathmandu/landmarks.yaml, and `height` is the top above the ground.

import { type Colour, MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { circle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const tone = (material: number, colour: Colour, a?: number, b?: number): Surface => ({ material: material as Surface['material'], colour, a, b });
/** The red brick of the Newars with small dark windows, its plinths of brick and stone, plastered white, and grey stone. */
const BRICK = tone(MATERIAL.windows, [150, 76, 54], 2.4, 3);
const PLINTH = tone(MATERIAL.blocks, [154, 92, 70]);
const STONE = tone(MATERIAL.blocks, [168, 160, 146]);
const WHITE = tone(MATERIAL.windows, [232, 226, 212], 2.4, 3);
const STEP = tone(MATERIAL.plain, [176, 166, 150]);
/** The carved struts and beams under the eaves, gone dark, and the shade under the eaves. */
const WOOD = tone(MATERIAL.plain, [74, 50, 38]);
const SHADE = tone(MATERIAL.plain, [44, 32, 26]);
/** Fired clay tiles gone dark brown, and gilded copper. */
const TILES = tone(MATERIAL.tiles, [104, 72, 58]);
const GILT = S.gold;
/** Whitewash on the domes of the stupas, a dome of earth under grass, and the paint of the eyes. */
const LIME = tone(MATERIAL.plain, [240, 238, 230]);
const TURF = tone(MATERIAL.grass, [108, 120, 70]);
const PAINT = tone(MATERIAL.plain, [34, 30, 40]);

/** A ring of a square (or an oblong) or of eight sides, `width` by `depth`, anticlockwise. */
function ring(width: number, depth: number, sides: number): Flat[] {
  if (sides === 4) return [[-width / 2, -depth / 2], [width / 2, -depth / 2], [width / 2, depth / 2], [-width / 2, depth / 2]];
  const r = 1 / Math.cos(Math.PI / sides) / 2;
  return circle(0, 0, 1, sides).map(([x, y]): Flat => {
    const turned = Math.PI / sides;
    const [c, s] = [Math.cos(turned), Math.sin(turned)];
    return [(x * c - y * s) * width * r, (x * s + y * c) * depth * r];
  });
}

/** Sloping sides from one ring to another of as many corners above it. */
function skirt(out: Solids, low: readonly Flat[], zLow: number, high: readonly Flat[], zHigh: number, surface: Surface): void {
  low.forEach((from, i) => {
    const j = (i + 1) % low.length;
    out.quad([...from, zLow], [...low[j]!, zLow], [...high[j]!, zHigh], [...high[i]!, zHigh], surface);
  });
}

/**
 * A Newar temple: a plinth of `plinth` tiers up to its height, then a body of brick, or of white plaster, with a roof over
 * each storey that hangs far out on its carved struts, each storey narrower than the one below, and a gilded finial on
 * top. The top `gilt` roofs are of gilded copper. An `open` temple stands on posts at the ground, as a rest house does.
 */
export function degah(out: Solids, { width, depth, height, roofs, plinth = [0.6, 1], body, gilt = 0, open = false, sides = 4, walls = 'brick' }: Of<'degah'>, look: Look): void {
  const [base, tiers] = plinth;
  const scale = depth / width;
  // The plinth's tiers, from the full size to a little wider than the body.
  const inner = body ?? (base > 1.5 ? width * 0.5 : width * 0.78);
  for (let t = 0; t < tiers; t++) {
    const side = width - ((width - inner - 1.6) * t) / Math.max(1, tiers - 1);
    const shape = ring(tiers > 1 ? side : width, (tiers > 1 ? side : width) * scale, sides);
    out.prism(shape, t === 0 ? -1.5 : (base * t) / tiers, (base * (t + 1)) / tiers, tiers > 2 ? PLINTH : STONE, STEP);
  }
  if (look === 'ruin') {
    // What an earthquake leaves: the plinth, and a low heap of brick and timber on it.
    out.prism(ring(inner * 0.9, inner * 0.9 * scale, sides), base, base + Math.min(3, (height - base) * 0.12), tone(MATERIAL.blocks, [132, 84, 64]));
    return;
  }
  const finial = Math.max(1.2, (height - base) * 0.13);
  const weights = Array.from({ length: roofs }, (_, i) => (i === 0 ? 1.5 : 1 - 0.08 * i));
  const sum = weights.reduce((a, b) => a + b, 0);
  const wall = walls === 'white' ? WHITE : BRICK;
  let z = base;
  for (let i = 0; i < roofs; i++) {
    const h = ((height - base - finial) * weights[i]!) / sum;
    const s = inner * (1 - (0.42 * i) / Math.max(1, roofs));
    const next = i < roofs - 1 ? inner * (1 - (0.42 * (i + 1)) / Math.max(1, roofs)) : 0.4;
    const shape = ring(s, s * scale, sides);
    const top = z + h * (i === 0 ? 0.56 : 0.46);
    if (i === 0 && open) {
      // Posts around an open floor, with the dark inside behind them.
      out.prism(ring(s * 0.55, s * 0.55 * scale, sides), z, top, SHADE, null);
      for (const [x, y] of shape) out.box(x * 0.94, y * 0.94, 0.5, 0.5, z, top, WOOD, null);
    } else out.prism(shape, z, top, wall, null);
    // The carved struts lean out from the wall to hold the eaves.
    const over = Math.max(1.2, s * 0.32);
    out.prism(ring(s + 0.5, s * scale + 0.5, sides), top - 0.9, top, WOOD, null);
    const eaves = top - over * 0.22;
    const edge = ring(s + 2 * over, (s + 2 * over) * scale, sides);
    const roof = i >= roofs - gilt ? GILT : TILES;
    const peak = z + h;
    skirt(out, edge, eaves, ring(next, next * scale, sides), peak, roof);
    out.lid([...edge].reverse(), eaves - 0.05, SHADE);
    z = peak;
  }
  // The finial: a gilded bell and spire.
  out.round(0, 0, z - 0.2, z + finial * 0.45, inner * 0.06 + 0.3, inner * 0.03 + 0.15, GILT, 10);
  out.round(0, 0, z + finial * 0.45, height, inner * 0.03 + 0.15, 0.05, GILT, 8);
}

/**
 * A stupa: square terraces `base` wide and high in `tiers` steps (round ones where it is `round`), a white dome
 * `diameter` across, the gilded cube above it with the Buddha's eyes painted on its four sides, and a spire of thirteen
 * gilded rings under a parasol, up to `height`. One of `grass` is a mound of earth grown over, with a small top.
 */
export function stupa(out: Solids, { diameter, height, base, round = false, grass = false }: Of<'stupa'>, look: Look): void {
  const r = diameter / 2;
  let z = 0;
  if (base) {
    const [side, high, tiers] = base;
    for (let t = 0; t < tiers; t++) {
      const w = side - ((side - diameter * 1.08) * t) / Math.max(1, tiers - 1 || 1);
      const [low, up] = [t === 0 ? -1.5 : (high * t) / tiers, (high * (t + 1)) / tiers];
      if (round) out.round(0, 0, low, up, w / 2, w / 2, LIME, 40).disc(0, 0, up, w / 2, STEP, 40);
      else out.box(0, 0, w, w, low, up, LIME, STEP);
    }
    z = high;
  }
  // A low drum, then the dome.
  const skin = grass ? TURF : LIME;
  out.round(0, 0, z - (base ? 0 : 1.5), z + diameter * 0.04, r * 1.02, r * 1.02, skin, 40);
  z += diameter * 0.04;
  // A mound of grass is low, and keeps room under its height for a small top.
  const rise = grass ? Math.min(r * 0.7, (height - z) * 0.75) : r * 0.82;
  out.dome(0, 0, z, r, rise, skin, { sides: 40, rings: 8 });
  z += rise * 0.98;
  if (look === 'ruin') return;
  const cube = grass ? Math.min(diameter * 0.1, Math.max(0.3, (height - z) * 0.45)) : diameter * 0.17;
  const cubeTop = z + cube * 0.9;
  out.box(0, 0, cube, cube, z - 0.3, cubeTop, grass ? LIME : GILT);
  if (!grass) {
    // The eyes on each face, a little above its middle.
    const eye = cube * 0.18;
    for (const [nx, ny] of [[0, 1], [0, -1], [1, 0], [-1, 0]] as const) {
      for (const side of [-1, 1]) {
        const [x, y] = [nx * (cube / 2 + 0.02) + ny * side * cube * 0.2, ny * (cube / 2 + 0.02) + nx * side * cube * 0.2];
        out.box(x, y, nx ? 0.05 : eye, ny ? 0.05 : eye, z + cube * 0.45, z + cube * 0.45 + eye * 0.45, PAINT, null);
      }
    }
  }
  // Thirteen rings, each a little narrower, and the parasol.
  const spire = height - cubeTop;
  const rings = 13;
  const climb = spire * 0.72;
  for (let k = 0; k < rings; k++) {
    const w = (cube * 0.85 * (1 - (0.65 * k) / rings)) / 2;
    const at = cubeTop + (climb * k) / rings;
    out.round(0, 0, at, at + (climb / rings) * 0.9, w, w * 0.96, grass ? STEP : GILT, 16);
  }
  const parasol = cubeTop + climb;
  out.round(0, 0, parasol, parasol + spire * 0.06, cube * 0.38, cube * 0.08, GILT, 16);
  out.round(0, 0, parasol + spire * 0.06, height, cube * 0.06, 0.05, GILT, 8);
}

/**
 * A temple under a tower of stone that curves in to its top, the Indian shikhara, on a plinth, with `storeys` floors of
 * open pavilions around its foot under small towers of their own, as Krishna Mandir in Patan has. A `brick` one is of
 * terracotta, as Mahabouddha is. A `ruin` is its plinth under a heap of stones.
 */
export function shikhara(out: Solids, { width, depth, height, storeys = 0, brick = false, white = false }: Of<'shikhara'>, look: Look): void {
  const face = white ? tone(MATERIAL.blocks, [232, 226, 212]) : brick ? tone(MATERIAL.blocks, [170, 92, 66]) : STONE;
  const plinth = Math.min(2, height * 0.06);
  out.box(0, 0, width, depth, -1.5, plinth, face, STEP);
  if (look === 'ruin') {
    // The plinth, and a low heap of the fallen stones on it.
    out.box(0, 0, width * 0.7, depth * 0.7, plinth, plinth + Math.min(2.5, height * 0.1), face);
    return;
  }
  let z = plinth;
  let [w, d] = [width * 0.86, depth * 0.86];
  for (let k = 0; k < storeys; k++) {
    // A floor of pillars, with the cell inside, and small towers on its corners.
    const h = Math.max(2.4, height * 0.08);
    out.box(0, 0, w * 0.6, d * 0.6, z, z + h, SHADE, null);
    for (let i = 0; i <= 4; i++) {
      for (const [sx, sy] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) {
        const t = -0.5 + i / 4;
        out.box(sx ? (sx * w) / 2 : t * w, sy ? (sy * d) / 2 : t * d, 0.45, 0.45, z, z + h, face, null);
      }
    }
    out.box(0, 0, w + 0.4, d + 0.4, z + h, z + h + 0.5, face);
    z += h + 0.5;
    for (const [sx, sy] of [[1, 1], [1, -1], [-1, 1], [-1, -1]] as const) curved(out, (sx * w) / 2.6, (sy * d) / 2.6, w * 0.16, z, z + h * 0.9, face);
    w *= 0.86;
    d *= 0.86;
  }
  curved(out, 0, 0, Math.min(w, d) * 0.7, z, height, face);
}

/** A tower of four sides that swells and then curves in towards a ribbed cap, with a gilded pot on top. */
function curved(out: Solids, x: number, y: number, wide: number, low: number, high: number, surface: Surface): void {
  const curve: [number, number][] = [[0, 1], [0.3, 0.97], [0.55, 0.86], [0.75, 0.68], [0.88, 0.46], [0.94, 0.3]];
  curve.slice(1).forEach(([z1, r1], i) => {
    const [z0, r0] = curve[i]!;
    const [a, b] = [ring(wide * r0, wide * r0, 4).map(([px, py]): Flat => [x + px, y + py]), ring(wide * r1, wide * r1, 4).map(([px, py]): Flat => [x + px, y + py])];
    skirt(out, a, low + (high - low) * z0, b, low + (high - low) * z1, surface);
  });
  const cap = low + (high - low) * 0.94;
  out.round(x, y, cap, cap + (high - low) * 0.03, wide * 0.2, wide * 0.17, surface, 12);
  out.round(x, y, cap + (high - low) * 0.03, high, wide * 0.08, 0.04, GILT, 8);
}
