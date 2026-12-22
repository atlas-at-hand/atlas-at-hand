// Solids for the buildings of Uxmal and the Puuc hills: the oval Pyramid of the Magician, long houses with a wall of stone mosaic over
// plain doors, the free-standing arch of Kabah, and the mouths of cisterns for rain. landmarks.ts calls them. Sizes are those of the recipe
// in content/uxmal/landmarks.yaml. `whole` is stucco and painted mosaic, `ruin` the bare limestone, and `grass` what stood among trees.

import { BARE_MOSAIC, lived, mask, MOSAIC, skinOf } from './chichen';
import { MATERIAL, type Surface, SURFACES as S } from './materials';
import { frustum } from './mexico';
import type { Look, Shape } from './model';
import { dice, oval, type Point, type Solids } from './solids';
import { MOUND, RED, SKINS, type Skin, stairs } from './tikal';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const DARK = S.dark;
const SIDES = 36;
/** The stones overhead in a vault, which no sun reaches. */
const SHADED: Surface = { material: MATERIAL.blocks, colour: [112, 104, 90] };

/** The sloping side of an oval tier, from its foot to its edge, and the ledge on top. */
function tier(out: Solids, [w0, d0]: Flat, low: number, [w1, d1]: Flat, high: number, side: Surface, top: Surface): void {
  const [foot, head] = [oval(d0, w0, SIDES), oval(d1, w1, SIDES)];
  let along = 0;
  foot.forEach((from, i) => {
    const j = (i + 1) % SIDES;
    const [to, up, beside] = [foot[j]!, head[j]!, head[i]!];
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const rise = Math.hypot(high - low, (d0 - d1) / 2);
    out.quad([...from, low], [...to, low], [...up, high], [...beside, high], side, [[along, 0], [along + long, 0], [along + long, rise], [along, rise]]);
    along += long;
  });
  out.lid(head, high, top);
}

/** Walls with a mosaic frieze over dark doors: a small house of one or three rooms, whose doors look to the front. */
function house(out: Solids, x: number, y: number, [w, d]: Flat, low: number, high: number, doors: number, skin: Skin, look: Look): void {
  const belt = low + high * 0.5;
  out.box(x, y, w, d, low - 0.5, belt, skin.face, null);
  out.box(x, y, w - 0.2, d - 0.2, belt, low + high, lived(look) ? MOSAIC : BARE_MOSAIC, look === 'grass' ? MOUND : skin.floor);
  for (const at of [belt, low + high - 0.5]) out.box(x, y, w + 0.6, d + 0.6, at - 0.1, at + 0.35, skin.trim);
  for (let i = 0; i < doors; i++) out.box(x + ((i + 0.5) / doors - 0.5) * w * 0.9, y + d / 2 + 0.05, Math.min(1.8, w / doors / 2), 0.14, low, low + high * 0.4, DARK, null);
}

export function adivino(out: Solids, { width, depth, height, temple, mouth = true, back = true }: Of<'adivino'>, look: Look): void {
  const skin = skinOf(look);
  const grown = look === 'grass';
  // Shares of the foot in each direction at the foot and the edge of three tiers, and how high those lie. They stay under the stairs.
  const tiers: [Flat, number, Flat, number][] = [[[1, 1], 0, [0.8, 0.72], 0.45], [[0.75, 0.64], 0.45, [0.58, 0.44], 0.78], [[0.53, 0.38], 0.78, [0.44, 0.3], 1]];
  for (const [[a, b], low, [c, d], high] of tiers) {
    tier(out, [width * a, depth * b], low ? low * height : -2, [width * c, depth * d], high * height, grown && low < 0.7 ? MOUND : skin.face, grown ? MOUND : skin.floor);
    if (!grown) tier(out, [width * c + 0.7, depth * d + 0.7], high * height - 0.7, [width * c + 0.7, depth * d + 0.7], high * height - 0.15, skin.trim, skin.floor);
  }
  const reach = depth * 0.14;
  const steps: Skin = grown ? { ...SKINS.stone, face: MOUND } : skin;
  // The broad stair behind goes straight to the top.
  if (back) stairs(out, 2, width * 0.3, depth * 0.54, reach, -0.5, height, steps);
  const [tw, td] = [width * 0.33, depth * 0.09];
  if (mouth) {
    // A block carries the lower temple, and the front stair ends before its door, between masks. Two narrow stairs go on beside it.
    const [ledge, edge] = [height * 0.66, depth * 0.4];
    const wide = width * 0.17;
    out.box(0, edge / 2, wide + 2, edge, -1, ledge, grown ? MOUND : skin.face, skin.floor);
    stairs(out, 0, wide * 0.8, edge + ledge * 0.55, edge, -0.5, ledge, steps);
    for (const s of [-1, 1]) {
      for (let i = 0; !grown && i < 6; i++) mask(out, s * (wide * 0.4 + 0.9), edge + ledge * 0.55 * (1 - (i + 0.4) / 6), 0, (ledge * (i + 0.2)) / 6, 1.7, skin.trim, lived(look) ? RED : skin.face);
      const [l, r] = [s * wide * 0.82 - 1.4, s * wide * 0.82 + 1.4];
      const slope = (x: number, y: number, z: number): Point => [x, y, z];
      out.quad(slope(r, depth * 0.46, ledge * 0.55), slope(l, depth * 0.46, ledge * 0.55), slope(l, reach, height), slope(r, reach, height), steps.steps, [[0, 0], [2.8, 0], [2.8, height * 0.7], [0, height * 0.7]]);
      out.box(s * wide * 0.82, depth * 0.36, 2.8, depth * 0.2, -1, ledge * 0.55, grown ? MOUND : skin.face, skin.floor);
    }
    const room = height * 0.27;
    const y = edge - 4.6;
    out.box(0, y, wide * 0.72, 6.4, ledge - 0.4, ledge + room, lived(look) ? MOSAIC : BARE_MOSAIC, grown ? MOUND : skin.floor);
    // The door is the mouth of a great mask: teeth above it, an eye on each side, and a frame of smaller masks.
    out.box(0, y + 3.25, wide * 0.24, 0.16, ledge, ledge + room * 0.42, DARK, null);
    out.box(0, y + 3.35, wide * 0.36, 0.5, ledge + room * 0.42, ledge + room * 0.52, skin.trim);
    for (const s of [-1, 1]) {
      out.box(s * wide * 0.2, y + 3.35, wide * 0.1, 0.4, ledge + room * 0.56, ledge + room * 0.72, lived(look) ? RED : skin.floor);
      out.box(s * wide * 0.17, y + 3.35, wide * 0.05, 0.5, ledge, ledge + room * 0.42, skin.trim);
      for (const at of [0.08, 0.38, 0.68]) mask(out, s * wide * 0.29, y + 3.2, 0, ledge + room * at, room * 0.26, skin.trim, lived(look) ? RED : skin.face);
    }
    out.box(0, y, wide * 0.76, 6.8, ledge + room - 0.5, ledge + room, skin.trim, grown ? MOUND : skin.floor);
  }
  if (temple > 0) house(out, 0, 0, [tw, Math.max(4, td)], height, temple * (grown ? 0.9 : 1), 3, skin, look);
}

/** The pattern of a frieze on the front of a wall that ends at `y`, between two heights: drawn as stones that stand out of the mosaic. */
function pattern(out: Solids, kind: 'frets' | 'drums' | 'lattice', from: number, to: number, y: number, low: number, high: number, side: 1 | -1, surface: Surface): void {
  const [long, tall] = [to - from, high - low];
  const at = y + side * 0.18;
  if (kind === 'drums') {
    const count = Math.max(2, Math.round(long / 1.3));
    for (let i = 0; i < count; i++) out.box(from + ((i + 0.5) / count) * long, at, 0.7, 0.36, low, high, surface, null);
    return;
  }
  const each = kind === 'frets' ? 6.4 : 9;
  const count = Math.max(1, Math.round(long / each));
  for (let i = 0; i < count; i++) {
    const x = from + ((i + 0.5) / count) * long;
    if (kind === 'lattice') {
      // Bars laid over each other, each shorter than the one above.
      for (let k = 0; k < 5; k++) out.box(x, at, 1.4 + k * 0.85, 0.4, low + tall * (0.1 + k * 0.17), low + tall * (0.19 + k * 0.17), surface);
      continue;
    }
    // A stepped fret: a stair of three steps and a hook beside it, turned the other way in the next one.
    const s = i % 2 ? -1 : 1;
    for (let k = 0; k < 3; k++) out.box(x + s * (-1.9 + k * 0.7), at, 0.7, 0.4, low + tall * 0.06, low + tall * (0.32 + k * 0.28), surface);
    out.box(x + s * 1.9, at, 0.5, 0.4, low + tall * 0.06, low + tall * 0.94, surface).box(x + s * 1.1, at, 1.6, 0.4, low + tall * 0.76, low + tall * 0.94, surface).box(x + s * 1.25, at, 0.9, 0.4, low + tall * 0.4, low + tall * 0.56, surface);
  }
}

/** A passage through a house under overlapping stones, `wide` at its foot: the walls lean together towards the top. */
function passage(out: Solids, x: number, y: number, deep: number, wide: number, low: number, spring: number, top: number, high: number, skin: Skin): void {
  // The stones between the walls and the gap, on both fronts, and the soffits, which are always in the shade.
  for (const s of [-1, 1] as const) {
    const [a, b] = [x + (s * wide) / 2, x + s * 0.25];
    for (const side of [1, -1] as const) {
      const f = y + (side * deep) / 2;
      const face: Point[] = [[a, f, spring], [a, f, high], [b, f, high], [b, f, top]];
      if (s * side > 0) face.reverse();
      out.quad(face[0]!, face[1]!, face[2]!, face[3]!, skin.face);
    }
    const under: Point[] = [[a, y - deep / 2, spring], [a, y + deep / 2, spring], [b, y + deep / 2, top], [b, y - deep / 2, top]];
    if (s < 0) under.reverse();
    out.quad(under[0]!, under[1]!, under[2]!, under[3]!, SHADED);
  }
  out.box(x, y, 0.6, deep, top, high, skin.face, null).box(x, y, wide, deep, high - 0.05, high, skin.floor);
  out.lid([[x - wide / 2, y - deep / 2], [x + wide / 2, y - deep / 2], [x + wide / 2, y + deep / 2], [x - wide / 2, y + deep / 2]], low + 0.04, skin.floor);
}

export function range(out: Solids, { width, depth, height, doors = 5, base = 1, terrace, stair, frieze = 'frets', masks, arch, wings, stacks, gables, columns, sides, fallen, colour = 'white' }: Of<'range'>, look: Look, seed = 0): void {
  const skin = skinOf(look, colour);
  const grown = look === 'grass';
  const random = dice(seed);
  const [tw, td] = terrace ?? [width + 3, depth + 3];
  // The house stands towards the back of a deep terrace.
  const y = terrace ? -Math.max(0, (td - depth) / 2 - 2) * 0.5 : 0;
  const lean = Math.min(1.4, base * 0.12);
  if (base > 0) {
    frustum(out, 0, 0, [tw + lean * 2, td + lean * 2], -2, [tw, td], base, grown ? MOUND : skin.face, grown ? MOUND : skin.floor);
    if (base > 1.6 && !grown) out.box(0, 0, tw + lean, td + lean, base - 0.8, base - 0.2, skin.trim, null);
    if (base > 0.7 && stair !== 0) stairs(out, 0, stair ?? Math.min(tw * 0.35, 24), td / 2 + base * 0.95, td / 2, -0.5, base, grown ? { ...SKINS.stone, face: MOUND } : skin);
  }
  const mosaic = lived(look) ? MOSAIC : BARE_MOSAIC;
  const broken = fallen && !lived(look);
  // The parts of the house from end to end, with the passages between them.
  const gap = arch ?? (wings ? 3.4 : 0);
  const parts: [from: number, to: number, doors: number][] = wings
    ? [[-width / 2, -width / 2 + width * wings, 2], [-width / 2 + width * wings + gap, width / 2 - width * wings - gap, Math.max(1, doors - 4)], [width / 2 - width * wings, width / 2, 2]]
    : arch ? [[-width / 2, -arch / 2, Math.ceil(doors / 2)], [arch / 2, width / 2, Math.ceil(doors / 2)]] : [[-width / 2, width / 2, doors]];
  const low = base;
  const belt = low + height * 0.48;
  const top = low + height * (grown ? 0.94 : 1);
  for (const [from, to, count] of parts) {
    const [long, x] = [to - from, (from + to) / 2];
    if (broken) {
      // The front has fallen with its vaults. The back wall stands, and the walls between the rooms come out of it.
      out.box(x, y - depth * 0.32, long, depth * 0.36, low - 0.4, low + height * (0.55 + random() * 0.3), skin.face, grown ? MOUND : skin.floor);
      for (let i = 0; i <= count; i++) out.box(x + (i / count - 0.5) * (long - 1), y + depth * 0.12, 1, depth * 0.6, low - 0.4, low + height * (0.15 + random() * 0.4), skin.face, skin.floor);
      frustum(out, x, y + depth * 0.3, [long, depth * 0.6], low - 0.3, [long * 0.9, 1], low + height * 0.2, grown ? MOUND : skin.floor);
      continue;
    }
    const front = y + depth / 2;
    if (columns) {
      // An open front: the lintels rest on columns, with the room behind them in the shade.
      out.box(x, y - depth * 0.12, long, depth * 0.76, low - 0.4, belt, skin.face, null);
      out.box(x, front - depth * 0.24 + 0.06, long * 0.9, 0.14, low, belt - 0.2, DARK, null);
      for (const s of [-1, 1]) out.box(x + s * (long / 2 - long * 0.04), y, long * 0.08, depth, low - 0.4, belt, skin.face, null);
      for (let i = 0; i < columns; i++) out.round(x + ((i + 1) / (columns + 1) - 0.5) * long * 0.92, front - 0.5, low - 0.2, belt - 0.3, 0.42, 0.42, skin.trim, 8);
      out.box(x, front - 0.5, long * 0.92, 1, belt - 0.4, belt, skin.trim);
    } else {
      out.box(x, y, long, depth, low - 0.4, belt, skin.face, null);
      for (const side of sides ? [1, -1] : [1]) {
        for (let i = 0; i < count; i++) out.box(x + ((i + 0.5) / count - 0.5) * long * 0.94, y + side * (depth / 2 + 0.05), Math.min(2.1, (long / count) * 0.45), 0.14, low, low + height * 0.34, DARK, null);
      }
    }
    // A row of small stone drums along the foot, and two mouldings around the mosaic.
    out.box(x, y, long + 0.3, depth + 0.3, low - 0.3, low + 0.35, skin.trim);
    out.box(x, y, long - 0.2, depth - 0.2, belt, top, mosaic, grown ? MOUND : skin.floor);
    for (const [at, over] of [[belt, 0.7], [top - 0.7, 0.9]] as const) {
      out.box(x, y, long + over * 0.6, depth + over * 0.6, at - 0.1, at + 0.2, skin.trim, null).box(x, y, long + over, depth + over, at + 0.2, at + 0.6, skin.trim, grown ? MOUND : skin.floor);
    }
    const [foot, head] = [belt + 0.6, top - 0.8];
    if (!grown) for (const side of [1, -1] as const) pattern(out, frieze, x - long * 0.47, x + long * 0.47, y + side * (depth / 2 - 0.1), foot, head, side, skin.trim);
    if (masks) {
      const size = Math.max(1, Math.min(2.4, (head - foot) * 0.9));
      const eyes = lived(look) ? RED : skin.face;
      for (const s of [-1, 1] as const) {
        mask(out, x + (s * (long - size * 1.3)) / 2, front, 0, foot, size, skin.trim, eyes);
        mask(out, x + (s * long) / 2, front - size * 0.75, s > 0 ? 1 : 3, foot, size, skin.trim, eyes);
      }
      for (let i = 0; i < count; i += 2) mask(out, x + ((i + 0.5) / count - 0.5) * long * 0.94, front, 0, foot, size, skin.trim, eyes);
    }
  }
  if (gap && !broken) {
    // The vaults of a house with wings stand back from its front, and reach nearly to its roof.
    for (const x of wings ? [-1, 1].map((s) => s * (width / 2 - width * wings - gap / 2)) : [0]) {
      passage(out, x, y, depth * (wings ? 0.72 : 1), gap, low, low + height * (wings ? 0.2 : 0.42), low + height * (wings ? 0.88 : 0.82), top - (wings ? 0.4 : 0), skin);
      // Later walls close the vaults of the wings behind a small door.
      if (wings) out.box(x, y - depth * 0.08, gap, depth * 0.4, low, low + height * 0.55, skin.face, null);
    }
  }
  if (stacks && !broken) {
    // Stacks of masks over the doors, of which some fell with time.
    for (let i = 0; i < stacks[0]; i++) {
      const x = ((i + 0.5) / stacks[0] - 0.5) * width * 0.96;
      if (!lived(look) && i >= Math.ceil(stacks[0] * 0.55)) continue;
      out.box(x, y + depth / 2 - 0.8, 3, 1.2, top - 0.2, top + stacks[1], skin.face, skin.floor);
      const size = stacks[1] / 3;
      for (const k of [0, 1, 2]) mask(out, x, y + depth / 2 - 0.2, 0, top + k * size, size * 0.92, skin.trim, lived(look) ? RED : skin.face);
    }
  }
  if (gables) {
    // The roof comb of the House of the Doves: gables in steps, side by side, with rows of openings through them.
    const [count, high] = gables;
    const each = (width * 0.98) / count;
    const foot = broken ? low + height * 0.5 : top - 0.2;
    const line = y - depth * (broken ? 0.3 : 0);
    if (broken) out.box(0, line, width * 0.98, 1.6, low, foot + 0.1, skin.face);
    for (let i = 0; i < count; i++) {
      const x = ((i + 0.5) / count - 0.5) * width * 0.98;
      out.box(x, line, each, 1.1, foot, top + high * 0.22, skin.face, skin.floor);
      for (let k = 0; k < 6; k++) {
        const wide = each * (0.92 - k * 0.15);
        const [a, b] = [top + high * (0.22 + k * 0.13), top + high * (0.35 + k * 0.13)];
        out.box(x, line, wide, 1.1, a, b, skin.face, skin.floor);
        const holes = Math.max(0, 4 - k);
        for (let h = 0; h < holes; h++) out.box(x + ((h + 0.5) / holes - 0.5) * wide * 0.86, line, each * 0.07, 1.14, a + (b - a) * 0.1, b, DARK, null);
      }
    }
  }
}

export function portal(out: Solids, { width, depth, height, span, base = 1.5 }: Of<'portal'>, look: Look): void {
  const skin = skinOf(look);
  const grown = look === 'grass';
  frustum(out, 0, 0, [width + base * 2 + 5, depth + base * 2 + 5], -2, [width + 4, depth + 4], base, grown ? MOUND : skin.face, grown ? MOUND : skin.floor);
  for (const side of [0, 2] as const) stairs(out, side, span + 1.5, depth / 2 + 2 + base * 0.95, depth / 2 + 2, -0.5, base, grown ? { ...SKINS.stone, face: MOUND } : skin);
  const thick = (width - span) / 2;
  const top = base + height;
  const spring = base + height * 0.45;
  for (const s of [-1, 1]) {
    out.box(s * (span / 2 + thick / 2), 0, thick, depth, base - 0.3, top, skin.face, skin.floor);
    out.box(s * (span / 2 + thick / 2), 0, thick + 0.4, depth + 0.4, spring - 0.4, spring, skin.trim);
  }
  // The crown had fallen when Stephens saw it, and was put up again in the 20th century.
  if (grown) return;
  passage(out, 0, 0, depth, span, base, spring, top - 0.7, top, skin);
  out.box(0, 0, width + 0.5, depth + 0.5, top - 0.35, top, skin.trim);
}

export function chultun(out: Solids, { diameter }: Of<'chultun'>, look: Look): void {
  const grown = look === 'grass';
  const skin = skinOf(look);
  const r = diameter / 2;
  // The floor slopes a little to the mouth in its middle, so that the rain runs in.
  out.round(0, 0, -0.5, 0.35, r, r, grown ? MOUND : skin.face, 20);
  out.round(0, 0, 0.35, 0.18, r, 0.8, grown ? MOUND : skin.floor, 20);
  out.round(0, 0, 0.1, 0.4, 0.8, 0.7, skin.trim, 10).disc(0, 0, 0.41, 0.62, DARK, 10);
}
