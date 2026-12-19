// Solids for Gyeongju: the stone pagodas of Silla and Cheomseongdae. landmarks.ts calls them. Sizes are those of the
// recipe in content/gyeongju/landmarks.yaml, and `height` is the top above the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** Pale granite, the dark andesite cut like bricks of Bunhwangsa, and the dark of an opening. */
const GRANITE: Surface = { material: MATERIAL.blocks, colour: [178, 172, 160] };
const SLAB: Surface = { material: MATERIAL.plain, colour: [168, 162, 150] };
const ANDESITE: Surface = { material: MATERIAL.blocks, colour: [112, 108, 100] };
const ANDESITE_LEDGE: Surface = { material: MATERIAL.plain, colour: [104, 100, 94] };
const DARK: Surface = { material: MATERIAL.plain, colour: [40, 36, 32] };

/** Four sloping sides from a square to a smaller one above it, and a lid. */
function frustum(out: Solids, w0: number, low: number, w1: number, high: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(0, 0, w0, w0), rectangle(0, 0, w1, w1)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    out.quad([...from, low], [...foot[j]!, low], [...head[j]!, high], [...head[i]!, high], side);
  });
  if (top) out.lid(head, high, top);
}

/**
 * A pagoda of Silla: a base of two tiers, `storeys` bodies, each under a thin roof of stone that steps out underneath,
 * and the stump of a finial. One of `brick` is of dark stone cut like bricks, its roofs stepping out below and back in
 * above, on a low base of field stones. `standing` storeys are left of a pagoda that has lost its upper ones, and its
 * `height` is that of what stands.
 */
export function seoktap(out: Solids, { base, height, storeys, brick = false, standing }: Of<'seoktap'>, look: Look): void {
  const shown = look === 'ruin' ? Math.max(1, Math.ceil(storeys / 3)) : standing ?? storeys;
  const finial = shown === storeys ? height * 0.16 : 0;
  if (brick) {
    // A low platform of field stones, then bodies almost as wide as it, each with eaves of courses that step out and in.
    const low = height * 0.1;
    out.box(0, 0, base, base, -1.5, low, GRANITE);
    const total = height - low - finial;
    const weight = (i: number) => (i === 0 ? 1.3 : 1);
    const sum = Array.from({ length: shown }, (_, i) => weight(i)).reduce((a, b) => a + b, 0);
    let z = low;
    for (let i = 0; i < shown; i++) {
      const side = base * 0.52 * (1 - 0.1 * i);
      const h = (total * weight(i)) / sum;
      const body = z + h * 0.62;
      out.box(0, 0, side, side, z, body, ANDESITE, null);
      if (i === 0) for (const [x, y, w, d] of [[0, side / 2, 1.1, 0.2], [0, -side / 2, 1.1, 0.2], [side / 2, 0, 0.2, 1.1], [-side / 2, 0, 0.2, 1.1]] as const) out.box(x, y, w, d, z + 0.3, z + 1.7, DARK, null);
      const courses = 5;
      const reach = side * 0.22;
      for (let k = 0; k < courses; k++) out.box(0, 0, side + (reach * 2 * (k + 1)) / courses, side + (reach * 2 * (k + 1)) / courses, body + (k * h * 0.18) / courses, body + ((k + 1) * h * 0.18) / courses, ANDESITE_LEDGE);
      const eaves = body + h * 0.18;
      frustum(out, side + reach * 2, eaves, side * 0.8, z + h, ANDESITE_LEDGE);
      z += h;
    }
    if (finial) out.box(0, 0, base * 0.15, base * 0.15, z, z + finial, ANDESITE_LEDGE);
    return;
  }
  // The lower base and the upper one, each with its cap slab.
  const lower = height * 0.13;
  const upper = height * 0.15;
  out.box(0, 0, base, base, -1, lower - 0.2, GRANITE, null);
  out.box(0, 0, base * 1.02, base * 1.02, lower - 0.2, lower, SLAB);
  const w1 = base * 0.74;
  out.box(0, 0, w1, w1, lower, lower + upper - 0.25, GRANITE, null);
  out.box(0, 0, w1 * 1.04, w1 * 1.04, lower + upper - 0.25, lower + upper, SLAB);
  // The first body is the tallest, the others low; each roof is about twice as wide as its body.
  const rest = height - lower - upper - finial;
  const weights = Array.from({ length: shown }, (_, i) => (i === 0 ? 1.7 : 1));
  const sum = weights.reduce((a, b) => a + b, 0);
  let z = lower + upper;
  for (let i = 0; i < shown; i++) {
    const h = (rest * weights[i]!) / sum;
    const side = base * 0.42 * (1 - 0.1 * i);
    const roof = side * 2.05;
    const body = z + h * (i === 0 ? 0.74 : 0.58);
    out.box(0, 0, side, side, z, body, GRANITE, null);
    // The roof stone: steps underneath, a thin edge, and a low slope up to the next body.
    for (let k = 0; k < 4; k++) {
      const w = side + ((roof - side) * (k + 1)) / 5;
      out.box(0, 0, w, w, body + (k * 0.12), body + (k + 1) * 0.12, SLAB);
    }
    const edge = body + 0.48;
    out.box(0, 0, roof, roof, edge, edge + 0.22, SLAB, null);
    frustum(out, roof, edge + 0.22, side * 0.92, z + h, SLAB);
    z += h;
  }
  if (!finial) return;
  // The finial: a square block, an upturned bowl and rings on a post.
  out.box(0, 0, base * 0.14, base * 0.14, z, z + finial * 0.18, SLAB);
  out.round(0, 0, z + finial * 0.18, z + finial * 0.32, base * 0.08, base * 0.05, SLAB, 10);
  out.round(0, 0, z + finial * 0.32, z + finial, base * 0.018, base * 0.012, SLAB, 6);
  for (let k = 0; k < 4; k++) {
    const at = z + finial * (0.4 + k * 0.14);
    out.round(0, 0, at, at + finial * 0.06, base * 0.05, base * 0.05, SLAB, 10);
  }
}

/** The bottle of stone of Cheomseongdae: a square base, a round body that narrows in a curve from `diameter` to `top`,
 * a square window on the south, and a frame of beams shaped like the sign # on top. */
export function cheomseong(out: Solids, { base, diameter, top, height }: Of<'cheomseong'>): void {
  const plinth = Math.min(0.8, height * 0.08);
  out.box(0, 0, base, base, -1, plinth * 0.5, GRANITE);
  out.box(0, 0, base * 0.95, base * 0.95, plinth * 0.5, plinth, SLAB);
  const frame = height * 0.1;
  const body = height - plinth - frame;
  // The courses swell a little low down and draw in towards the top.
  const rings = 10;
  const radius = (t: number) => top / 2 + (diameter / 2 - top / 2) * (1 - t) ** 1.5 * (1 + 0.04 * Math.sin(t * Math.PI));
  for (let i = 0; i < rings; i++) {
    const [t0, t1] = [i / rings, (i + 1) / rings];
    out.round(0, 0, plinth + body * t0, plinth + body * t1, radius(t0), radius(t1), GRANITE, 24);
  }
  out.disc(0, 0, plinth + body, top / 2, SLAB, 24);
  // The window halfway up, facing south.
  const window: Flat = [0, -radius(0.5) - 0.02];
  out.box(window[0], window[1], 1, 0.12, plinth + body * 0.44, plinth + body * 0.56, DARK, null);
  // Two layers of beams, crossed.
  const side = top * 1.08;
  for (const [low, across] of [[plinth + body, true], [plinth + body + frame / 2, false]] as const) {
    for (const s of [-1, 1]) {
      if (across) out.box((s * side) / 2 - s * 0.15, 0, 0.3, side, low, low + frame / 2, SLAB);
      else out.box(0, (s * side) / 2 - s * 0.15, side, 0.3, low, low + frame / 2, SLAB);
    }
  }
}

/** Grass on the mounds, a little fresher while new, and the stones of a kerb. */
const TURF: Surface = { material: MATERIAL.grass, colour: [104, 118, 66] };
const NEW_TURF: Surface = { material: MATERIAL.grass, colour: [118, 128, 72] };
const KERB: Surface = { material: MATERIAL.blocks, colour: [160, 154, 140] };

/**
 * A round tomb of Silla: a smooth mound of earth under grass, shaped as a part of a ball, `diameter` across and `height`
 * high, on a ring of kerb stones `kerb` high where it has one. Nara's tombs have tiers and trees, these have neither.
 */
export function mound(out: Solids, { diameter, height, kerb = 0 }: Of<'kofun'>, look: Look): void {
  const r = diameter / 2;
  const turf = look === 'whole' ? NEW_TURF : TURF;
  const sides = Math.max(24, Math.min(56, Math.round(diameter)));
  if (kerb > 0) out.round(0, 0, -1.5, kerb, r, r, KERB, sides);
  // The ball through the rim at the kerb's top and the summit.
  const rise = height - kerb;
  const ball = (r * r + rise * rise) / (2 * rise);
  const rings = 9;
  let [r0, z0] = [r, kerb > 0 ? kerb : -1.5];
  for (let i = 1; i <= rings; i++) {
    const r1 = r * Math.cos((Math.PI / 2) * (i / rings)) ** 0.9;
    const z1 = i === rings ? height : kerb + Math.sqrt(Math.max(0, ball * ball - r1 * r1)) - (ball - rise);
    out.round(0, 0, z0, z1, r0, r1, turf, sides);
    [r0, z0] = [r1, z1];
  }
}
