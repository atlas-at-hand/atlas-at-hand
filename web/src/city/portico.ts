// Solids for the new Greek capital's houses of columns, and for a few small or plain buildings of ancient Athens. landmarks.ts calls them.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import { frustum } from './mexico';
import type { Shape } from './model';
import { circle, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const COLOURS: Record<'marble' | 'ochre' | 'rose' | 'white', Surface> = {
  marble: { ...S.marble, colour: [236, 228, 208] }, ochre: { ...S.plaster, colour: [224, 192, 132] }, rose: { ...S.plaster, colour: [214, 158, 130] }, white: { ...S.plaster, colour: [238, 232, 220] },
};

/** A house in the style of the 19th century: a porch of columns under a gable before a plain body with tall windows. */
export function portico(out: Solids, { width, depth, height, columns, porch: [wide, deep], wings, storey, colour = 'marble', roof = 'tiles', court }: Of<'portico'>): void {
  const stone = COLOURS[colour];
  const wall = patterned(stone, MATERIAL.facade, 3.6, storey ?? height / 2.15);
  const floor = 1.4;
  const trim = COLOURS.marble;
  const body = (x: number, y: number, w: number, d: number, high: number) => {
    out.box(x, y, w, d, -4, floor, trim).box(x, y, w, d, floor, high, { ...wall, material: MATERIAL.windows }, roof === 'flat' ? S.concrete : null);
    out.box(x, y, w + 0.8, d + 0.8, high - 0.9, high, trim, roof === 'flat' ? trim : null);
    if (roof === 'tiles') out.hip(x, y, w, d, high, Math.min(w, d) * 0.15, S.tiles, 0.3);
  };
  if (court) {
    // Four wings around a yard.
    const inner = rectangle(0, 0, width - court * 2, depth - court * 2);
    for (const side of [-1, 1]) {
      body(0, side * (depth / 2 - court / 2), width, court, height);
      body(side * (width / 2 - court / 2), 0, court, depth - court * 2, height);
    }
    out.lid(inner, 0.4, S.paving);
  } else body(0, 0, width, depth, height);
  for (const side of wings ? [-1, 1] : []) body(side * (width / 2 + wings![0] / 2), 0, wings![0], wings![1], wings![2]);
  if (!columns) return;
  const y = depth / 2 + deep / 2;
  for (let i = 0; i < 4; i++) out.box(0, y + (3 - i) * 0.55, wide + (3 - i) * 0.7, deep + 0.4, i ? 0 : -4, (floor * (i + 1)) / 4, trim);
  const beam = Math.min(2.4, height * 0.16);
  const high = height - beam - floor;
  const radius = Math.min(high / 17, (wide / columns) * 0.24);
  for (let i = 0; i < columns; i++) {
    const x = (i / (columns - 1) - 0.5) * (wide - radius * 3);
    out.round(x, depth / 2 + deep - radius * 1.5, floor, height - beam, radius, radius * 0.85, trim, 10).box(x, depth / 2 + deep - radius * 1.5, radius * 2.7, radius * 2.2, height - beam - radius, height - beam, trim);
  }
  out.box(0, y, wide, deep, height - beam, height, trim);
  const rise = wide * 0.13;
  out.gable(0, y - 1, wide, deep + 2, height, rise, S.tiles, trim, 0.3);
}

/** A tower with eight sides under a low roof, and two small porches. */
export function octagon(out: Solids, { diameter, height }: Of<'octagon'>): void {
  const r = diameter / 2;
  const stone: Surface = { ...S.marble, colour: [228, 218, 196] };
  for (let i = 0; i < 3; i++) out.prism(circle(0, 0, r + 1.4 - i * 0.45, 8), -2, 0.3 * (i + 1), stone);
  out.round(0, 0, 0.9, height * 0.72, r, r, patterned(stone, MATERIAL.blocks, 0, 0), 8);
  // The band of reliefs, one wind on each side.
  out.round(0, 0, height * 0.72, height * 0.88, r * 1.03, r * 1.03, { ...stone, colour: [206, 194, 170] }, 8).round(0, 0, height * 0.88, height * 0.92, r * 1.12, r * 1.12, stone, 8);
  out.round(0, 0, height * 0.92, height, r * 1.12, 0.3, { ...S.tiles, colour: [206, 194, 168] }, 8);
  for (const a of [67.5, 157.5]) {
    const [x, y] = [Math.cos((a * Math.PI) / 180), Math.sin((a * Math.PI) / 180)];
    for (const side of [-1, 1]) out.column(x * (r + 1.5) - y * side, y * (r + 1.5) + x * side, 0.6, 3.6, stone, 0.22);
    out.box(x * (r + 0.8), y * (r + 0.8), 2.6, 2.6, 4.2, 5, stone);
  }
}

/** A prize for a chorus, or a small sanctuary: columns around a drum or a square room, on a foot. */
export function shrine(out: Solids, { side, foot, height, square, solid }: Of<'shrine'>): void {
  if (solid) return pillarTomb(out, side, foot, height);
  const stone: Surface = { ...S.marble, colour: [228, 218, 196] };
  out.box(0, 0, side, side, -2, foot, patterned(stone, MATERIAL.blocks, 0, 0));
  const r = side * 0.4;
  const high = (height - foot) * 0.72;
  const spots = square ? rectangle(0, 0, side * 0.84, side * 0.84) : circle(0, 0, r, 6);
  for (const [x, y] of spots) out.column(x, y, foot, high, stone, side * 0.05);
  if (square) out.box(0, 0, side * 0.66, side * 0.66, foot, foot + high, stone).hip(0, 0, side, side, foot + high, height - foot - high, S.tiles, 0.1);
  else out.round(0, 0, foot, foot + high, r * 0.94, r * 0.94, stone, 16).round(0, 0, foot + high, foot + high * 1.12, r * 1.12, r * 1.12, stone, 18).dome(0, 0, foot + high * 1.12, r * 1.12, height - foot - high * 1.3, stone, { sides: 18, rings: 3 });
}

/** A tomb like a tower of carved sandstone: steps and a foot, a main storey between pilasters, a low storey under gables, and a tall scaled roof with a capital on it. */
function pillarTomb(out: Solids, side: number, foot: number, height: number): void {
  const stone: Surface = { ...S.tuff, colour: [186, 142, 116] };
  const carved = patterned(stone, MATERIAL.blocks, 0, 0);
  const wide = side * 0.8;
  const [main, attic, peak] = [0.55, 0.67, 0.92].map((share) => height * share) as [number, number, number];
  for (let i = 0; i < 3; i++) out.box(0, 0, side * (1.24 - i * 0.08), side * (1.24 - i * 0.08), i ? 0 : -2, (i + 1) * 0.45, stone);
  out.box(0, 0, side, side, 0, foot, carved, stone).box(0, 0, side * 1.08, side * 1.08, foot - 0.5, foot, stone);
  out.box(0, 0, wide, wide, foot, main, carved, stone);
  for (const x of [-1, 1]) for (const y of [-1, 1]) out.box((x * wide) / 2, (y * wide) / 2, side * 0.14, side * 0.14, foot, main, stone);
  out.box(0, 0, side * 1.08, side * 1.08, main, main + 0.7, stone).box(0, 0, wide * 0.92, wide * 0.92, main + 0.7, attic, carved, stone);
  out.box(0, 0, side * 0.98, side * 0.98, attic - 0.5, attic, stone);
  out.gable(0, 0, wide, wide, attic, side * 0.3, stone, stone, 0.1).gableAcross(0, 0, wide, wide, attic, side * 0.3, stone, stone, 0.1);
  // The roof curves inwards on its way up.
  const bend = attic + (peak - attic) * 0.45;
  frustum(out, 0, 0, [wide * 0.96, wide * 0.96], attic, [wide * 0.46, wide * 0.46], bend, stone);
  frustum(out, 0, 0, [wide * 0.46, wide * 0.46], bend, [wide * 0.2, wide * 0.2], peak, stone);
  out.box(0, 0, side * 0.3, side * 0.3, peak, peak + 0.7, stone).round(0, 0, peak + 0.7, height, side * 0.13, 0.05, stone, 8);
}

/** Long roofs side by side that slope down to the water in front. */
export function sheds(out: Solids, { width, depth, height, count, roof = 'tiles' }: Of<'sheds'>): void {
  const wide = width / count;
  const stone: Surface = { ...S.travertine, colour: [206, 188, 152] };
  for (let i = 0; i < count; i++) {
    const x = (i + 0.5) * wide - width / 2;
    out.gable(x, 0, wide, depth, height, wide * 0.24, S[roof], stone, 0.1);
    for (let j = 0; j < 6; j++) out.column(x - wide / 2, depth / 2 - (j * depth) / 6, -3, height + 3, stone, 0.35);
  }
  out.box(0, -depth / 2, width, 0.9, -3, height, stone);
  for (const side of [-1, 1]) out.box((side * width) / 2, 0, 0.8, depth, -3, height, stone);
}
