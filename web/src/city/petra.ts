// Petra: fronts of tombs cut into cliffs, the built temples of the Nabataeans, and the street of columns.
// The height model of the ground smooths its cliffs, so each front brings a piece of its cliff along (`rockcut` in model.ts).

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const stone = (colour: Surface['colour']): Surface => ({ material: MATERIAL.plain, colour });
/** The sandstone of the cliffs in its layers, the smooth stone of a cut front, its shaded door, and the pale stone and plaster of what was built. */
const CLIFF = [stone([176, 122, 96]), stone([186, 134, 106]), stone([168, 112, 90]), stone([192, 146, 116])] as const;
export const ROSE = stone([198, 136, 108]);
const SHADE = stone([172, 114, 90]);
const DOOR = stone([62, 42, 36]);
const BUILT: Surface = { material: MATERIAL.blocks, colour: [198, 162, 128] };
const STUCCO = stone([226, 206, 176]);
const PAVED = stone([190, 168, 140]);

/** What a front is drawn with: its own stone, and the plane it lies in, `y` metres in front of the block's middle. */
interface Face {
  out: Solids;
  y: number;
  stone: Surface;
}

/** A flat pillar, or a half column, before the front. */
const pilaster = ({ out, y, stone }: Face, x: number, low: number, high: number, wide: number, round = false): void => {
  if (round) out.round(x, y, low, high - wide * 0.6, wide / 2, wide * 0.44, stone, 8, [0, 180]);
  else out.box(x, y + wide * 0.2, wide, wide * 0.4, low, high - wide * 0.6, stone);
  out.box(x, y + wide * 0.3, wide * 1.35, wide * 0.6, high - wide * 0.6, high, stone);
};
const band = ({ out, y, stone }: Face, x: number, wide: number, low: number, high: number, deep: number): void => void out.box(x, y + deep / 2, wide, deep, low, high, stone);
const door = ({ out, y }: Face, x: number, wide: number, high: number, low = 0): void => void out.box(x, y, wide, 0.3, low, low + high, DOOR);

/** A gable that stands out before the front, or one half of it where `side` is given: the middle is broken away. */
function pediment({ out, y, stone }: Face, x: number, wide: number, low: number, rise: number, deep: number, side: -1 | 0 | 1 = 0): void {
  const ring: Flat[] = side === 0 ? [[x - wide / 2, low], [x + wide / 2, low], [x, low + rise]] : side < 0 ? [[x - wide / 2, low], [x + wide / 2, low], [x + wide / 2, low + rise]] : [[x - wide / 2, low], [x + wide / 2, low], [x - wide / 2, low + rise]];
  const front = y + deep;
  out.triangle([ring[0]![0], front, ring[0]![1]], [ring[2]![0], front, ring[2]![1]], [ring[1]![0], front, ring[1]![1]], stone);
  out.triangle([ring[0]![0], front, ring[0]![1]], [ring[1]![0], front, ring[1]![1]], [ring[2]![0], front, ring[2]![1]], stone);
  ring.forEach((a, i) => {
    const b = ring[(i + 1) % 3]!;
    out.quad([a[0], front, a[1]], [b[0], front, b[1]], [b[0], y, b[1]], [a[0], y, a[1]], stone).quad([b[0], front, b[1]], [a[0], front, a[1]], [a[0], y, a[1]], [b[0], y, b[1]], stone);
  });
}

function urn({ out, y, stone }: Face, x: number, low: number, high: number): void {
  const h = high - low;
  out.round(x, y, low, low + h * 0.25, h * 0.2, h * 0.12, stone, 8).round(x, y, low + h * 0.25, low + h * 0.6, h * 0.12, h * 0.3, stone, 8);
  out.round(x, y, low + h * 0.6, low + h * 0.85, h * 0.3, h * 0.14, stone, 8).round(x, y, low + h * 0.85, high, h * 0.17, 0.05, stone, 8);
}

/** The upper storey of the Treasury and the Monastery: a round temple under a cone and an urn, between two halves of a broken gable. */
function broken(face: Face, width: number, low: number, top: number, round: boolean): void {
  const { out, y, stone } = face;
  const h = top - low;
  const [r, wing] = [width * 0.115, width * 0.25];
  const eaves = low + h * 0.52;
  out.round(0, y + r * 0.35, low, eaves, r * 0.72, r * 0.72, SHADE, 14, [0, 180]);
  for (const a of [12, 60, 120, 168]) {
    const t = (a * Math.PI) / 180;
    out.column(r * 0.95 * Math.cos(t), y + r * 0.35 + r * 0.95 * Math.sin(t), low, h * 0.46, stone, r * 0.13);
  }
  out.round(0, y + r * 0.35, low + h * 0.46, eaves, r * 1.15, r * 1.15, stone, 14, [0, 180]);
  out.round(0, y + r * 0.35, eaves, low + h * 0.8, r * 1.25, r * 0.3, stone, 14, [0, 180]);
  urn({ ...face, y: y + r * 0.35 }, 0, low + h * 0.78, top);
  for (const side of [-1, 1] as const) {
    const x = side * (width / 2 - wing / 2);
    for (const at of [-0.42, 0.42]) pilaster(face, x + at * wing, low, low + h * 0.46, width * 0.036, round);
    band(face, x, wing * 1.04, low + h * 0.46, eaves, width * 0.045);
    pediment(face, x, wing * 1.04, eaves, h * 0.2, width * 0.05, side);
    // A blind window or a figure between the pillars.
    band({ ...face, stone: SHADE }, x, wing * 0.34, low + h * 0.08, low + h * 0.34, 0.4);
  }
}

function treasury(face: Face, width: number, height: number): void {
  const { out, y } = face;
  const storey = height * 0.52;
  const eaves = storey * 0.78;
  const porch = width * 0.12;
  const radius = width * 0.034;
  // The porch is a dark hollow behind the four middle columns.
  out.box(0, y + 0.1, width * 0.52, 0.3, 0, eaves, SHADE);
  door(face, 0, width * 0.12, eaves * 0.62);
  for (const x of [-0.42, -0.25, -0.09, 0.09, 0.25, 0.42]) out.column(x * width, y + (Math.abs(x) > 0.4 ? radius * 0.4 : porch), 0.4, eaves - 0.4, face.stone, radius);
  out.box(0, y + porch / 2, width * 0.6, porch + 2, -1, 0.4, face.stone);
  band(face, 0, width * 0.96, eaves, eaves + storey * 0.08, radius * 1.6);
  band(face, 0, width * 0.6, eaves, eaves + storey * 0.08, porch + radius);
  pediment(face, 0, width * 0.6, eaves + storey * 0.08, storey * 0.14, porch + radius);
  band(face, 0, width, storey - 0.8, storey, radius * 1.8);
  for (const side of [-1, 1]) band({ ...face, stone: SHADE }, side * width * 0.34, width * 0.1, eaves * 0.2, eaves * 0.62, 0.5);
  broken(face, width * 0.94, storey, height, true);
}

function monastery(face: Face, width: number, height: number): void {
  const storey = height * 0.5;
  for (const x of [-0.47, -0.36, -0.24, -0.11, 0.11, 0.24, 0.36, 0.47]) pilaster(face, x * width, 0, storey - 2.4, width * 0.038, Math.abs(x) < 0.46);
  band(face, 0, width, storey - 2.4, storey, width * 0.035);
  door(face, 0, width * 0.08, height * 0.17);
  pediment(face, 0, width * 0.14, height * 0.2, height * 0.05, 1);
  for (const side of [-1, 1]) band({ ...face, stone: SHADE }, side * width * 0.3, width * 0.06, storey * 0.25, storey * 0.6, 0.6);
  for (const side of [-1, 1]) pilaster(face, side * width * 0.475, storey, storey + (height - storey) * 0.52, width * 0.045);
  broken(face, width * 0.86, storey, height, false);
}

/** Tall half columns under a plain attic and a gable with an urn, as on the Urn Tomb and many smaller ones. */
function classical(face: Face, width: number, height: number, columns: number, arched: boolean, crowned: boolean): void {
  const eaves = height * (arched ? 0.5 : 0.62);
  const wide = Math.min(width * 0.09, 2.6);
  for (let i = 0; i < columns; i++) pilaster(face, (i / (columns - 1) - 0.5) * (width - wide * 1.4), 0, eaves, wide, crowned);
  band(face, 0, width, eaves, eaves + height * 0.06, wide * 0.7);
  if (arched) {
    // An arch over the middle, under a second storey with a gable, as on the tomb of Sextius Florentinus.
    for (let i = 0; i < 10; i++) {
      const [a, b] = [i, i + 1].map((k) => (k / 10) * Math.PI) as [number, number];
      const [r, z] = [width * 0.24, eaves + height * 0.06];
      face.out.quad([r * Math.cos(b), face.y + 0.7, z + r * Math.sin(b)], [r * Math.cos(a), face.y + 0.7, z + r * Math.sin(a)], [0, face.y + 0.7, z], [0, face.y + 0.7, z], face.stone);
      face.out.quad([0, face.y + 0.7, z], [r * Math.cos(a), face.y + 0.7, z + r * Math.sin(a)], [r * Math.cos(b), face.y + 0.7, z + r * Math.sin(b)], [0, face.y + 0.7, z], face.stone);
    }
  } else band(face, 0, width * 0.96, eaves + height * 0.1, eaves + height * 0.16, wide * 0.5);
  const low = height * (arched ? 0.82 : 0.78);
  band(face, 0, width * 0.98, low - height * 0.03, low, wide * 0.8);
  pediment(face, 0, width * 0.98, low, height * 0.13, wide * 0.8);
  urn({ ...face, y: face.y + 0.6 }, 0, low + height * 0.12, height * 1.02);
  door(face, 0, Math.min(width * 0.2, 4), Math.min(eaves * 0.5, 7));
  if (!crowned) pediment(face, 0, Math.min(width * 0.32, 6), Math.min(eaves * 0.5, 7), height * 0.05, 0.6);
}

/** Storeys of small columns over a row of doors, as on the Palace Tomb. */
function storeys(face: Face, width: number, height: number, doors: number, upper: 'columns' | 'broken'): void {
  const base = height * 0.42;
  for (let i = 0; i < doors; i++) {
    const x = ((i + 0.5) / doors - 0.5) * width;
    const wide = width / doors;
    door(face, x, wide * 0.24, base * 0.45);
    for (const side of [-1, 1]) pilaster(face, x + side * wide * 0.2, 0, base * 0.55, wide * 0.07);
    pediment(face, x, wide * 0.52, base * 0.55, base * 0.12, 0.9);
    pilaster(face, x - wide / 2 + wide * 0.06, 0, base * 0.88, wide * 0.09, true);
    pilaster(face, x + wide / 2 - wide * 0.06, 0, base * 0.88, wide * 0.09, true);
  }
  band(face, 0, width, base * 0.88, base, 1.6);
  if (upper === 'broken') return broken(face, width * 0.94, base, height, true);
  const each = (height - base) / 2;
  for (const level of [0, 1]) {
    const low = base + level * each;
    for (let i = 0; i < 18; i++) pilaster(face, ((i + 0.5) / 18 - 0.5) * width * 0.98, low, low + each * 0.8, width * 0.018, true);
    band(face, 0, width, low + each * 0.8, low + each, 1.3);
  }
}

/** A plain front that leans back a little, with bands and two half stairs (`steps`) or rows of steps (`crows`) at its top. */
function stepped(face: Face, x: number, width: number, height: number, crows: boolean, low = 0): void {
  const { out, y, stone } = face;
  const top = low + height;
  band(face, x, width, low, top - height * 0.2, 0.7);
  band(face, x, width * 1.05, low + height * 0.62, low + height * 0.66, 1);
  band(face, x, width * 1.08, low + height * 0.76, low + height * 0.82, 1.3);
  if (crows) {
    const count = 5;
    for (let i = 0; i < count; i++) {
      const cx = x + ((i + 0.5) / count - 0.5) * width;
      for (const [share, from, to] of [[0.92, 0.82, 0.88], [0.6, 0.88, 0.94], [0.28, 0.94, 1]] as const) out.box(cx, y + 0.4, (width / count) * share, 0.8, low + height * from, low + height * to, stone);
    }
  } else {
    for (const side of [-1, 1]) for (let i = 0; i < 4; i++) {
      const wide = width * 0.5 * (1 - i * 0.24);
      out.box(x + side * (width / 2 - wide / 2), y + 0.4, wide, 0.8, low + height * (0.82 + i * 0.045), low + height * (0.865 + i * 0.045), stone);
    }
  }
  out.box(x, y + 0.5, Math.min(width * 0.24, 2.4), 0.3, low, low + Math.min(height * 0.32, 4), DOOR);
}

/** Four pointed pillars over a low hall with a front of its own. */
function obelisks(face: Face, width: number, height: number): void {
  const { out, y, stone } = face;
  const low = height * 0.42;
  for (const x of [-0.45, -0.27, -0.12, 0.12, 0.27, 0.45]) pilaster(face, x * width, 0, low * 0.75, width * 0.06, true);
  band(face, 0, width, low * 0.75, low * 0.85, 1);
  pediment(face, 0, width * 0.5, low * 0.85, low * 0.18, 1, 0);
  door(face, 0, width * 0.13, low * 0.55);
  out.box(0, y + 2, width, 4, low * 0.96, low, stone);
  for (const x of [-0.36, -0.13, 0.13, 0.36]) out.round(x * width, y + 2.2, low, height, width * 0.075, width * 0.035, stone, 4).round(x * width, y + 2.2, height, height + 0.8, width * 0.035, 0.05, stone, 4);
  door(face, 0, width * 0.11, height * 0.2, low);
}

/** The cliff behind and around a front: straight where it is cut, broken elsewhere, and rounded at the top. */
function cliff(out: Solids, { width, depth, height, facade: [wide, high] }: Of<'rockcut'>, back: number): void {
  const random = dice(Math.round(width * 31 + height * 7 + depth));
  const front = depth / 2;
  const [w, h] = [wide / 2, Math.min(high + 1.2, height)];
  // The two sides of the niche, and the rock over it.
  const ring = (z: number, shrink: number, lean = 0): Flat[] => {
    // `lean` is the share of its depth by which the front has moved back into the mountain.
    const at = (x: number, y: number, by: number): Flat => [x * (1 - shrink) + (random() - 0.5) * by, y - Math.max(0, y + front) * lean + (random() - 0.5) * by];
    const rough = z < 0 ? 0 : Math.min(width, depth) * 0.07;
    return [at(-width / 2, -front, rough), at(0, -front, rough), at(width / 2, -front, rough), at(width / 2, 0, rough), at(width / 2, front - 1, rough * 0.5),
      at(-width / 2, front - 1, rough * 0.5), at(-width / 2, 0, rough)];
  };
  const [foot, brow, crown, summit] = [ring(-1, 0), ring(h, 0.02), ring(h + (height - h) * 0.6, 0.05, 0.16), ring(height, 0.12, 0.5)];
  const skirt = foot.map(([x, y]): Flat => [x, y]);
  const join = (a: Flat[], b: Flat[], low: number, top: number, surface: Surface, open = false) => a.forEach((p, i) => {
    // Side 4 is the front, which holds the niche.
    if (open && i === 4) return;
    const j = (i + 1) % a.length;
    out.quad([...p, low], [...a[j]!, low], [...b[j]!, top], [...b[i]!, top], surface);
  });
  join(skirt, foot, -22, -1, CLIFF[2]);
  const mid = foot.map((p, i): Flat => [(p[0] + brow[i]![0]) / 2 + (random() - 0.5) * 2, (p[1] + brow[i]![1]) / 2 + (random() - 0.5) * 2]);
  join(foot, mid, -1, h * 0.5, CLIFF[0], true);
  join(mid, brow, h * 0.5, h, CLIFF[1], true);
  const [right, left] = [brow[4]!, brow[5]!];
  const plane = front;
  for (const [edge, side] of [[foot[4]!, 1], [foot[5]!, -1]] as const) {
    const upper = side > 0 ? right : left;
    const middle: Flat = [(edge[0] + upper[0]) / 2 + side * random() * 1.5, plane - 0.6];
    const jamb: Flat = [side * w, plane];
    for (const [a, b, z0, z1, surface] of [[edge, middle, -22, h * 0.5, CLIFF[0]], [middle, upper, h * 0.5, h, CLIFF[1]]] as const) {
      if (side > 0) out.quad([...a, z0], [...jamb, z0], [...jamb, z1], [...b, z1], surface);
      else out.quad([...jamb, z0], [...a, z0], [...b, z1], [...jamb, z1], surface);
    }
    // The side of the niche, and the shade it lies in.
    if (side > 0) out.quad([w, plane, -4], [w, plane - back, -4], [w, plane - back, h], [w, plane, h], SHADE);
    else out.quad([-w, plane - back, -4], [-w, plane, -4], [-w, plane, h], [-w, plane - back, h], SHADE);
  }
  out.quad([w, plane, h], [-w, plane, h], [-w, plane - back, h], [w, plane - back, h], SHADE);
  // From the edge of the niche's roof back to the brow.
  out.quad([...right, h], [w, plane, h], [-w, plane, h], [...left, h], CLIFF[3]);
  out.lid([[right[0], right[1]], [w, plane - 0.01], [-w, plane - 0.01], [left[0], left[1]]], h, CLIFF[3]);
  join(brow, crown, h, h + (height - h) * 0.6, CLIFF[3]);
  join(crown, summit, h + (height - h) * 0.6, height, CLIFF[1]);
  out.lid(summit, height, CLIFF[3]);
}

/** A front cut into its piece of cliff, or a tomb cut free from the rock on all sides (`free`). */
export function rockcut(out: Solids, shape: Of<'rockcut'>, look: Look): void {
  const { width, depth, height, facade: [wide, high], style, free, terrace, row, columns = 4 } = shape;
  if (free) {
    // A cube of rock with a flat top, bands, and steps or a pyramid's stump over it.
    out.box(0, 0, width, depth, -3, height * 0.82, ROSE).box(0, 0, width * 1.06, depth * 1.06, height * 0.74, height * 0.8, ROSE);
    out.box(0, 0, width * 0.86, depth * 0.86, height * 0.82, height * 0.92, ROSE).box(0, 0, width * 0.66, depth * 0.66, height * 0.92, height, ROSE);
    out.box(0, depth / 2, Math.min(width * 0.2, 1.6), 0.3, 0, height * 0.3, DOOR);
    return;
  }
  // The landmark's place is the foot of its front, and the cliff lies behind it.
  const restore = out.shift(0, -depth / 2, 0);
  const back = Math.min(Math.max(wide * 0.09, 1.4), 4);
  cliff(out, shape, back);
  const face: Face = { out, y: depth / 2 - back, stone: ROSE };
  out.quad([wide / 2, face.y, -4], [-wide / 2, face.y, -4], [-wide / 2, face.y, high + 1.2], [wide / 2, face.y, high + 1.2], look === 'early' ? CLIFF[0] : row ? SHADE : ROSE);
  if (look === 'early') {
    // Masons cut a front from the top down.
    band(face, 0, wide * 0.9, high * 0.7, high, 1.2);
    return restore();
  }
  if (row) {
    const [count, tiers] = row;
    const random = dice(Math.round(wide * 13 + count));
    for (let tier = 0; tier < tiers; tier++) for (let i = 0; i < count; i++) {
      const [each, storey] = [wide / count, high / tiers];
      const tall = storey * (0.7 + random() * 0.24);
      // Here and there the rock was left, or has fallen since.
      if (random() < 0.08 && count > 4) continue;
      stepped(face, ((i + 0.5) / count - 0.5) * wide + (random() - 0.5) * each * 0.1, each * (0.72 + random() * 0.14), tall, random() < 0.55, tier * storey);
    }
    return restore();
  }
  switch (style) {
    case 'treasury': treasury(face, wide, high); break;
    case 'monastery': monastery(face, wide, high); break;
    case 'storeys': storeys(face, wide, high, 4, 'columns'); break;
    case 'corinthian': storeys(face, wide, high, 3, 'broken'); break;
    case 'arched': classical(face, wide, high, columns, true, false); break;
    case 'urn': classical(face, wide, high, columns, false, true); break;
    case 'gable': classical(face, wide, high, columns, false, false); break;
    case 'steps': stepped(face, 0, wide * 0.94, high, false); break;
    case 'crows': stepped(face, 0, wide * 0.94, high, true); break;
    case 'obelisks': obelisks(face, wide * 0.96, high); break;
    case 'cave': door(face, 0, Math.min(wide * 0.3, 5), high * 0.5); break;
  }
  if (terrace) {
    // A court in front of the tomb, on storeys of vaults.
    const [deep, tall] = terrace;
    const y = depth / 2 + deep / 2;
    out.box(0, y, wide * 1.15, deep, -tall, 0, patterned(BUILT, MATERIAL.arcade, 4.5, tall / 2), PAVED);
    for (const side of [-1, 1]) {
      out.box(side * wide * 0.56, y, 1, deep, 0, 1.2, BUILT);
      for (let i = 0; i < 5; i++) out.column(side * wide * 0.5, depth / 2 + ((i + 0.5) * deep) / 5, 0, high * 0.18, ROSE, 0.5);
    }
  }
  restore();
}

/**
 * A temple built of ashlar under stucco: a high square house behind a porch of columns, on a podium with a stair. In a
 * ruin its walls stand to `stands` of their height, and of the columns only drums are left.
 */
export function nabtemple(out: Solids, shape: Of<'nabtemple'>, look: Look): void {
  const { width, depth, height, podium, columns, court, stands = 0.3, seats, colonnades } = shape;
  const ruin = look === 'ruin';
  const porch = depth * 0.26;
  const wall = ruin ? BUILT : { ...STUCCO };
  if (court) {
    const [wide, deep] = court;
    const y = depth / 2 + deep / 2;
    out.box(0, y, wide, deep, -6, 0.2, BUILT, PAVED);
    for (const side of [-1, 1]) {
      if (colonnades) for (let i = 0; i <= Math.round(deep / 4); i++) {
        const at = depth / 2 + (i * deep) / Math.round(deep / 4);
        const tall = ruin ? 0.6 + ((i * 7) % 5) * 0.5 : 6.5;
        for (const off of [2, 6, 10].slice(0, colonnades)) out.column(side * (wide / 2 - off), at, 0.2, tall, wall, 0.42);
      }
      if (ruin) ragged(out, [[side * (wide / 2 - 0.6), depth / 2 + deep], [side * (wide / 2 - 0.6), depth / 2]], 0, 2.4, BUILT, 1.1, Math.round(wide + side), false);
      else {
        out.box(side * (wide / 2 - 0.5), y, 1, deep, 0, colonnades ? 7.5 : 4, wall);
        if (colonnades) out.box(side * (wide / 2 - colonnades * 2 - 0.5), y, colonnades * 4 + 1, deep, 7, 7.6, wall);
      }
    }
  }
  out.box(0, 0, width + 4, depth + 4, -5, podium, BUILT, PAVED);
  const stair = Math.max(podium * 1.6, 2);
  for (let i = 0; i < 6; i++) out.box(0, depth / 2 + 2 + ((i + 0.5) * stair) / 6, width * 0.7, stair / 6, -3, podium * (1 - i / 6), PAVED);
  const spots = Array.from({ length: columns }, (_, i): number => (i / (columns - 1) - 0.5) * (width - 3));
  const radius = Math.min(height * 0.045, width / columns / 3);
  const [cell, middle] = [depth - porch, -porch / 2];
  if (ruin) {
    const high = podium + (height - podium) * stands;
    const ring = rectangle(0, middle, width, cell);
    if (stands > 0.7) {
      // Three walls stand to their full height, and an arch opens the front.
      out.box(0, middle - cell / 2 + 1.2, width, 2.4, 0, high, wall);
      for (const side of [-1, 1]) {
        out.box(side * (width / 2 - 1.2), middle, 2.4, cell, 0, high * 0.96, wall);
        out.box(side * (width / 2 - width * 0.14), middle + cell / 2 - 1.2, width * 0.28, 2.4, 0, high * 0.9, wall);
        out.box(side * width * 0.2, middle - cell * 0.12, width * 0.2, 2, podium, high * 0.55, wall);
      }
      out.box(0, middle + cell * 0.02, width * 0.5, 2, high * 0.62, high * 0.8, wall);
      out.lid(rectangle(0, middle, width - 4, cell - 4), podium + 0.1, PAVED);
    } else ragged(out, ring, podium, high, wall, 1.8, Math.round(width * 3));
    spots.forEach((x, i) => {
      if ((i * 5) % 3 < 2) out.column(x, depth / 2 - radius * 1.6, podium, 0.8 + ((i * 7) % 4) * 1.1, wall, radius);
    });
  } else {
    out.box(0, middle, width, cell, podium, height, wall, PAVED);
    out.box(0, middle, width + 1.2, cell + 1.2, height * 0.88, height * 0.94, wall);
    for (const side of [-1, 1]) out.box(side * (width / 2 - 1), depth / 2 - porch / 2, 2, porch, podium, height * 0.9, wall);
    for (const x of spots) out.column(x, depth / 2 - radius * 1.6, podium, height * 0.86 - podium, STUCCO, radius);
    out.box(0, depth / 2 - porch / 2, width, porch, height * 0.86, height * 0.94, wall);
    pediment({ out, y: depth / 2 - porch, stone: wall }, 0, width, height * 0.94, height * 0.14, porch);
    out.box(0, middle + cell / 2, width * 0.24, 0.4, podium, podium + (height - podium) * 0.55, DOOR);
  }
  if (seats) out.round(0, middle, podium + (ruin ? 5 : 6), podium + 0.6, seats / 2, seats / 6, patterned(PAVED, MATERIAL.seats, 1, 1), 16, [180, 360]);
}

/** A street between two rows of columns, `length` along its front, with shops behind them. In a ruin a few columns stand again. */
export function colonnades(out: Solids, { length, width, height, spacing, shops, standing = 0.2 }: Of<'colonnades'>, look: Look): void {
  const random = dice(Math.round(length));
  const count = Math.round(length / spacing);
  out.box(0, 0, length, width, -3, 0.35, PAVED);
  for (const side of [-1, 1]) {
    const y = side * (width / 2 - 0.8);
    out.box(0, side * (width / 2 + 2), length, 5.5, -3, 0.7, BUILT, PAVED);
    for (let i = 0; i <= count; i++) {
      const x = (i / count - 0.5) * length;
      if (look === 'ruin') {
        const throw_ = random();
        if (throw_ < standing) out.column(x, y, 0.7, height * (0.35 + random() * 0.65), STUCCO, 0.45);
        else if (throw_ < 0.6) out.column(x, y, 0.7, 0.8 + random() * 1.4, BUILT, 0.45);
      } else out.column(x, y, 0.7, height, STUCCO, 0.45);
    }
    if (look !== 'ruin') out.box(0, side * (width / 2 + 2), length, 6.4, height + 0.7, height + 1.7, STUCCO, S.paving);
    if (!shops) continue;
    const row = side * (width / 2 + 4.6 + shops / 2);
    if (look === 'ruin') ragged(out, rectangle(0, row, length, shops), 0.4, 2.6, BUILT, 0.9, Math.round(length + side));
    else {
      out.box(0, row, length, shops, -3, height + 1.2, patterned(BUILT, MATERIAL.arcade, 4.2, height + 1.2), PAVED);
    }
  }
}
