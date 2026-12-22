// Solids for Teotihuacan: its pyramids and platforms, plain or with the talud and tablero, the apartment compounds with
// their patios, and the balloons over the ruins today. landmarks.ts calls them. Sizes are those of the recipe in
// content/teotihuacan/landmarks.yaml.

import { MATERIAL, type Colour, type Surface, SURFACES as S } from './materials';
import { frustum, stair } from './mexico';
import type { Look, Shape } from './model';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
/** Lime plaster, painted white or in the dark red of which spots are left on many walls. */
const WHITE = plain([234, 227, 210]);
const RED = plain([152, 58, 46]);
const FLOOR = plain([214, 203, 180]);
const PINK = plain([196, 126, 104]);
const GREEN = plain([92, 132, 104]);
/** The volcanic stone that shows where the plaster is gone, and the concrete and stone chips of the restorers. */
const STONE: Surface = { material: MATERIAL.blocks, colour: [134, 118, 102] };
const STONE_FLOOR = plain([158, 144, 122]);
const PANEL = plain([116, 98, 84]);
const STEPS: Surface = { material: MATERIAL.seats, colour: [208, 196, 174], a: 0, b: 0 };
const WORN_STEPS: Surface = { ...STEPS, colour: [150, 136, 118] };
const SCRUB: Surface = { material: MATERIAL.grass, colour: [124, 122, 78] };

/** How far each terrace of a platform stands back from the edge below it, at most. */
const LEDGE = 3.2;

/** The widths, depths and heights of the bodies of a platform, from the lowest one up. */
export function bodies({ width, depth, height, tiers = 1, top }: Pick<Of<'talud'>, 'width' | 'depth' | 'height' | 'tiers' | 'top'>) {
  const [w, d] = top ?? [Math.max(width * 0.3, width - height * 1.6), Math.max(depth * 0.3, depth - height * 1.6)];
  const rise = height / tiers;
  const [inW, inD] = [(width - w) / 2, (depth - d) / 2];
  // Plain slopes use most of the way in for themselves, and leave the rest to the terraces between them.
  const ledge = tiers > 1 ? Math.min(LEDGE, (Math.min(inW, inD) * 0.35) / (tiers - 1)) : 0;
  const [leanW, leanD] = [(inW - ledge * (tiers - 1)) / tiers, (inD - ledge * (tiers - 1)) / tiers];
  return Array.from({ length: tiers }, (_, i) => {
    const [a, b] = [width - 2 * i * (leanW + ledge), depth - 2 * i * (leanD + ledge)];
    return { low: rise * i, high: rise * (i + 1), foot: [a, b] as Flat, head: [a - 2 * leanW, b - 2 * leanD] as Flat };
  });
}

/** One body of a platform with a talud, a slope at its foot, and over it a tablero, an upright panel in a frame that stands out. */
function tablero(out: Solids, y: number, [w, d]: Flat, low: number, high: number, foot: Surface, frame: Surface, panel: Surface, floor: Surface): void {
  const rise = high - low;
  const bend = low + rise * 0.36;
  const lean = Math.min(rise * 0.3, w * 0.05, d * 0.05);
  frustum(out, 0, y, [w, d], low - (low === 0 ? 2 : 0), [w - 2 * lean, d - 2 * lean], bend, foot, null);
  const [fw, fd] = [w - lean, d - lean];
  out.prism(rectangle(0, y, fw, fd), bend, high, frame, floor);
  const edge = Math.min(0.6, rise * 0.14);
  rectangle(0, y, fw + 0.12, fd + 0.12).forEach((from, i, ring) => {
    const to = ring[(i + 1) % 4]!;
    const share = Math.min(0.2, 0.9 / Math.hypot(to[0] - from[0], to[1] - from[1]));
    const at = (t: number): Flat => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
    out.wall(at(share), at(1 - share), bend + edge, high - edge, panel);
  });
}

/** Stone heads of serpents in rows along the panels of a facade: a snout and a collar of feathers. */
function heads(out: Solids, y: number, [w, d]: Flat, z: number, size: number, front: boolean, painted: boolean): void {
  const [snout, collar] = painted ? [WHITE, GREEN] : [STONE_FLOOR, STONE_FLOOR];
  const row = (from: Flat, to: Flat, out_: Flat) => {
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const count = Math.max(1, Math.floor(long / (size * 3.2)));
    for (let k = 0; k < count; k++) {
      const t = (k + 0.5) / count;
      const [px, py] = [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
      // On the front the middle belongs to the stair.
      if (out_[1] > 0 && Math.abs(px) < w * 0.14) continue;
      out.box(px + out_[0] * 0.15, py + out_[1] * 0.15, out_[0] ? 0.3 : size * 1.5, out_[0] ? size * 1.5 : 0.3, z - size * 0.7, z + size * 0.85, collar);
      out.box(px + out_[0] * size * 0.5, py + out_[1] * size * 0.5, size * 0.8, size * 0.8, z - size * 0.3, z + size * 0.4, snout);
    }
  };
  const [x1, y0, y1] = [w / 2, y - d / 2, y + d / 2];
  row([-x1, y1], [x1, y1], [0, 1]);
  if (front) return;
  row([-x1, y0], [-x1, y1], [-1, 0]);
  row([x1, y0], [x1, y1], [1, 0]);
}

/** A temple on a platform: a room of plastered walls under a flat roof edged with merlons, open to the front between pillars. */
function temple(out: Solids, y: number, [w, d]: Flat, low: number, high: number, painted: Surface): void {
  const body = low + high * 0.82;
  out.box(0, y, w, d, low, body, WHITE, FLOOR);
  out.box(0, y, w + 0.3, d + 0.3, low, low + high * 0.2, painted, null);
  out.box(0, y, w + 0.3, d + 0.3, body - high * 0.12, body, painted, null);
  out.box(0, y + d / 2 + 0.2, w * 0.46, 0.12, low, low + high * 0.6, S.dark, null);
  for (const x of [-w * 0.12, w * 0.12]) out.box(x, y + d / 2 + 0.3, Math.min(1, w * 0.07), 0.5, low, low + high * 0.62, painted);
  const count = Math.min(9, Math.max(3, Math.round(w / 2.6)));
  for (let i = 0; i < count; i++) out.box(((i + 0.5) / count - 0.5) * w, y + d / 2 - 0.2, (w / count) * 0.45, 0.4, body, low + high, painted);
}

/** The stair on the front of a platform with its sides closed under it, from the ground to a height at `reach`. */
function climb(out: Solids, wide: number, start: number, reach: number, high: number, face: Surface, steps: Surface, x = 0): void {
  stair(out, x, wide, start, reach, high, face, steps);
  for (const side of [-1, 1]) {
    const edge = x + side * (wide / 2 + 0.9);
    if (side < 0) out.triangle([edge, start, 0], [edge, reach, 0], [edge, reach, high], face);
    else out.triangle([edge, reach, 0], [edge, start, 0], [edge, reach, high], face);
  }
}

/** A mound of earth and scrub with its corners worn round, as the pyramids were for a thousand years. */
function mound(out: Solids, width: number, depth: number, height: number): void {
  const ring = (share: number, z: number) => rectangle(0, 0, width * share, depth * share).flatMap(([x, y], i): (readonly [number, number, number])[] => {
    const cut = 0.24;
    // Two corners in place of each of the four, in the order of the ring.
    const [a, b] = i % 2 === 0 ? [[x, y * (1 - 2 * cut)], [x * (1 - 2 * cut), y]] : [[x * (1 - 2 * cut), y], [x, y * (1 - 2 * cut)]];
    return [[a![0]!, a![1]!, z], [b![0]!, b![1]!, z]];
  });
  const levels = ([[1.04, -2], [0.98, 0.04], [0.66, 0.46], [0.36, 0.86], [0.16, 1]] as const).map(([share, z]) => ring(share, z < 0 ? z : z * height));
  for (let i = 1; i < levels.length; i++) {
    const [low, up] = [levels[i - 1]!, levels[i]!];
    low.forEach((from, k) => {
      const j = (k + 1) % low.length;
      out.quad(from, low[j]!, up[j]!, up[k]!, SCRUB);
    });
  }
  out.lid(levels.at(-1)!.map(([x, y]): Flat => [x, y]), height, SCRUB);
}

/**
 * A platform of Teotihuacan: bodies of plain slopes, or with a tablero each, a stair on its front, a lower platform before it, and a
 * temple on top. As a ruin it shows its bare stone, and under `grass` it is a hill.
 */
export function talud(out: Solids, shape: Of<'talud'>, look: Look): void {
  const { width, depth, height, tablero: panels, stair: wide = Math.min(width * 0.4, Math.max(3, width * 0.24)), front, shrine = 0, colour = 'red', heads: serpents, sides } = shape;
  if (look === 'grass') return mound(out, width, depth, height);
  const ruin = look === 'ruin';
  const face = ruin ? STONE : colour === 'red' ? RED : WHITE;
  const floor = ruin ? STONE_FLOOR : FLOOR;
  const [frame, panel] = ruin ? [STONE, PANEL] : [WHITE, colour === 'red' ? RED : PINK];
  const steps = ruin ? WORN_STEPS : STEPS;
  const pile = (y: number, of: Pick<Of<'talud'>, 'width' | 'depth' | 'height' | 'tiers' | 'top'>, framed: boolean) => {
    const found = bodies(of);
    for (const { low, high, foot, head } of found) {
      if (framed) tablero(out, y, foot, low, high, face, frame, panel, floor);
      else frustum(out, 0, y, foot, low - (low === 0 ? 2 : 0), head, high, face, floor);
      if (serpents && framed) heads(out, y, foot, low + (high - low) * 0.68, Math.min(1.1, (high - low) * 0.28), serpents === 'front', !ruin);
    }
    return found.at(-1)!;
  };
  const top = pile(0, shape, !!panels);
  const last = panels ? top.foot : top.head;
  climb(out, wide, depth / 2 + LEDGE + 1, last[1] / 2 + 0.5, height, face, steps);
  if (sides) {
    // Stairs up the other three sides too, as on the altars in the middle of a plaza.
    for (const x of [-1, 1]) {
      const [from, to] = [x * (width / 2 + height), x * (last[0] / 2)];
      const [a, b] = x > 0 ? [-wide / 2, wide / 2] : [wide / 2, -wide / 2];
      out.quad([from, a, 0], [from, b, 0], [to, b, height + 0.05], [to, a, height + 0.05], steps);
    }
  }
  if (front) {
    // The adosada, a platform built against the front of a pyramid, with a stair of its own.
    const [w, d, h] = front;
    const y = depth / 2 + d / 2 - 1;
    const upper = pile(y, { width: w, depth: d, height: h, tiers: Math.max(1, Math.round(h / 4)), top: [w * 0.82, d * 0.8] }, true);
    climb(out, wide * 0.8, y + d / 2 + LEDGE + 1, y + upper.foot[1] / 2, h, face, steps);
  }
  if (shrine > 0 && !ruin) temple(out, -last[1] * 0.06, [Math.min(last[0] * 0.62, 26), Math.min(last[1] * 0.5, 18)], height, shrine, colour === 'red' ? RED : PINK);
}

/**
 * An apartment compound: a block of rooms under flat roofs behind a blind wall, around `patios` in columns and rows, each with a small altar, the
 * largest with a shrine. As a ruin its walls stand a metre or two high, some under the sheet roofs that shelter the murals (`cover`), and under `grass` it is a low rise.
 */
export function compound(out: Solids, { width, depth, height, patios: [columns, rows], paint = 'white', cover }: Of<'compound'>, look: Look): void {
  // Under grass only a low rise in the field is left of it.
  if (look === 'grass') return mound(out, width, depth, 1.4);
  const ruin = look === 'ruin';
  const throws = dice(Math.round(width * 7 + depth * 13 + columns * 31 + rows));
  const [cw, cd] = [width / columns, depth / rows];
  const wall = ruin || paint === 'stone' ? STONE : paint === 'red' ? RED : WHITE;
  const roof = paint === 'stone' ? STONE_FLOOR : FLOOR;
  if (ruin) out.lid(rectangle(0, 0, width, depth), 0.25, STONE_FLOOR);
  for (let i = 0; i < columns; i++) {
    for (let j = 0; j < rows; j++) {
      const [x, y] = [-width / 2 + cw * (i + 0.5), -depth / 2 + cd * (j + 0.5)];
      const main = i === Math.floor(columns / 2) && j === Math.floor(rows / 2);
      const share = main ? 0.5 : 0.3 + throws() * 0.12;
      const [pw, pd] = [cw * share, cd * share];
      const [ox, oy] = [(throws() - 0.5) * cw * 0.12, (throws() - 0.5) * cd * 0.12];
      const [px, py] = [x + ox, y + oy];
      if (ruin) {
        // Walls of rooms, broken off at different heights.
        const [x0, x1, y0, y1] = [x - cw / 2, x + cw / 2, y - cd / 2, y + cd / 2];
        const bit = (ax: number, ay: number, w: number, d: number) => out.box(ax, ay, w, d, -1, 0.7 + throws() * 1.5, STONE);
        bit(x, y0 + 0.4, cw, 0.8);
        bit(x0 + 0.4, y, 0.8, cd);
        if (i === columns - 1) bit(x1 - 0.4, y, 0.8, cd);
        if (j === rows - 1) bit(x, y1 - 0.4, cw, 0.8);
        for (const s of [-1, 1]) {
          bit(px + (s * pw) / 2, py, 0.7, pd);
          bit(px, py + (s * pd) / 2, pw, 0.7);
          bit(px + s * (pw / 2 + cw * 0.12), y + s * cd * 0.3, 0.6, cd * 0.36);
        }
        out.box(px, py, Math.min(2.4, pw * 0.3), Math.min(2.4, pd * 0.3), 0, 0.9, STONE_FLOOR);
        if (cover && throws() < 0.6) {
          const sheet = plain([176, 172, 162]);
          for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) out.box(x + sx * cw * 0.42, y + sy * cd * 0.42, 0.25, 0.25, 0, 3.6, S.iron);
          out.gable(x, y, cw * 0.92, cd * 0.92, 3.6, 1, sheet, sheet, 0.3);
        }
        continue;
      }
      const high = height * (main ? 1.12 : 0.88 + throws() * 0.2);
      const [x0, x1, y0, y1] = [x - cw / 2, x + cw / 2, y - cd / 2, y + cd / 2];
      const [a0, a1, b0, b1] = [px - pw / 2, px + pw / 2, py - pd / 2, py + pd / 2];
      const part = (l: number, r: number, b: number, t: number) => out.box((l + r) / 2, (b + t) / 2, r - l, t - b, -1.5, high, wall, roof);
      part(x0, x1, y0, b0);
      part(x0, x1, b1, y1);
      part(x0, a0, b0, b1);
      part(a1, x1, b0, b1);
      out.lid(rectangle(px, py, pw, pd), 0.2, FLOOR);
      // Porches with red pillars around the patio.
      const band = paint === 'stone' ? STONE_FLOOR : paint === 'red' ? WHITE : RED;
      for (const s of [-1, 1]) {
        for (const t of [-0.3, 0.3]) {
          out.box(px + pw * t, py + s * (pd / 2 - 0.4), 0.7, 0.7, 0.2, high * 0.92, band);
          out.box(px + s * (pw / 2 - 0.4), py + pd * t, 0.7, 0.7, 0.2, high * 0.92, band);
        }
      }
      if (main && pw > 7 && pd > 7) {
        out.box(px, py, pw * 0.24, pd * 0.24, 0.2, 1.5, band, FLOOR);
        // The compound's own shrine stands higher than its rooms, on the side away from the front.
        const back = (y0 + b0) / 2;
        out.box(px, back, pw * 0.8, Math.max(3, b0 - y0) * 0.8, high, high + height * 0.34, WHITE, roof);
        out.box(px, back, pw * 0.8 + 0.2, Math.max(3, b0 - y0) * 0.8 + 0.2, high, high + height * 0.1, band, null);
      }
    }
  }
  if (!ruin && paint !== 'stone') {
    // A band of red along the foot of the outer wall.
    out.box(0, 0, width + 0.16, depth + 0.16, -1, 1.1, paint === 'red' ? WHITE : RED, null);
  }
}

const GORES: readonly Colour[] = [[204, 62, 52], [238, 188, 62], [54, 116, 178], [240, 238, 228], [66, 146, 98], [226, 122, 48]];

/** Balloons in the morning over the ruins, each at its place in metres to the right, in front and up, with its width. */
export function balloons(out: Solids, { at }: Of<'balloons'>): void {
  at.forEach(([x, y, z, wide], i) => {
    const r = wide / 2;
    const [one, two] = [plain(GORES[i % GORES.length]!), plain(GORES[(i + 3) % GORES.length]!)];
    const middle = z + wide * 0.75;
    out.round(x, y, z + wide * 0.2, middle - r * 0.45, r * 0.24, r * 0.88, one, 16);
    out.round(x, y, middle - r * 0.45, middle, r * 0.88, r, two, 16);
    out.dome(x, y, middle, r, r, one, { sides: 16, rings: 4 });
    out.box(x, y, 1.6, 1.6, z, z + 1.3, S.wood);
    for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) {
      out.quad([x + sx * 0.7, y + sy * 0.7, z + 1.3], [x + sx * 0.7 + 0.1, y + sy * 0.7, z + 1.3], [x + sx * r * 0.18 + 0.1, y + sy * r * 0.18, z + wide * 0.2], [x + sx * r * 0.18, y + sy * r * 0.18, z + wide * 0.2], S.dark);
    }
  });
}
