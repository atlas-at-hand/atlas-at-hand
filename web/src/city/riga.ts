// Riga's own landmarks: churches whose towers end in galleries one over another, the TV tower on three legs and the National Library.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Spot = readonly [number, number, number];

const BRICK: Surface = { ...S.brick, colour: [150, 88, 68] };
const PLASTER: Surface = { ...S.marble, colour: [214, 204, 184] };
const COPPER: Surface = { ...S.lead, colour: [104, 126, 112] };
const TIN: Surface = { ...S.lead, colour: [92, 96, 98] };
const CONCRETE: Surface = { ...S.travertine, colour: [164, 158, 148] };
const STEEL: Surface = { ...S.lead, colour: [132, 126, 120] };
const GLASS: Surface = { ...S.glass, colour: [150, 166, 172] };

/** An open gallery of eight sides from `low`, and over it a swelling cap of copper up to `high`, where the next one stands. */
function gallery(out: Solids, x: number, y: number, low: number, high: number, r: number, metal: Surface): void {
  const at = (share: number) => low + (high - low) * share;
  out.round(x, y, low, low + 0.5, r * 1.12, r * 1.12, metal, 8).disc(x, y, low + 0.5, r * 1.12, metal, 8);
  out.round(x, y, at(0), at(0.44), r * 0.9, r * 0.9, patterned(metal, MATERIAL.arcade, r * 0.7, (high - low) * 0.4), 8);
  out.round(x, y, at(0.44), at(0.49), r * 1.14, r * 1.14, metal, 8).disc(x, y, at(0.49), r * 1.14, metal, 8);
  const cap: [number, number][] = [[0.49, 1.04], [0.6, 1.02], [0.72, 0.86], [0.84, 0.66], [1, 0.6]];
  for (let i = 0; i + 1 < cap.length; i++) out.round(x, y, at(cap[i]![0]), at(cap[i + 1]![0]), r * cap[i]![1], r * cap[i + 1]![1], metal, 8);
}

/** A brick church with a round choir at its back, and at its front a square tower that carries `tiers` galleries, each narrower than the one below, and a needle. */
export function riga(out: Solids, { width, depth, height, side, square, top, tiers, low, tin, plaster }: Of<'riga'>): void {
  const stone = plaster ? PLASTER : BRICK;
  const metal = tin ? TIN : COPPER;
  const roof = tin ? S.tiles : COPPER;
  const nave = low ? width * 0.46 : width;
  const choir = nave / 2;
  const long = depth - choir - side * 0.7;
  const middle = depth / 2 - side * 0.7 - long / 2;
  const back = middle - long / 2;
  const eaves = height * 0.66;
  const wall = (high: number) => patterned(stone, MATERIAL.windows, 6, high * 0.8);
  if (low) {
    // The aisles, and the ring of chapels that carries them on around the choir.
    out.box(0, middle, width, long, -3, low, wall(low), null);
    for (const x of [-1, 1]) {
      const [inner, outer] = [(x * nave) / 2, (x * width) / 2];
      const [front, rear] = [middle + long / 2, back];
      const top0 = Math.min(eaves, low * 1.3);
      const slope = [[outer, rear, low], [outer, front, low], [inner, front, top0], [inner, rear, top0]] as const;
      if (x < 0) out.quad(slope[1], slope[0], slope[3], slope[2], roof);
      else out.quad(slope[0], slope[1], slope[2], slope[3], roof);
      out.triangle([outer, front, low], [inner, front, low], [inner, front, top0], stone).triangle([inner, rear, low], [outer, rear, low], [inner, rear, top0], stone);
      out.triangle([inner, front, low], [outer, front, low], [inner, front, top0], stone).triangle([outer, rear, low], [inner, rear, low], [inner, rear, top0], stone);
    }
    out.round(0, back, -3, low, width * 0.47, width * 0.47, wall(low), 12, [90, 270]).round(0, back, low, low * 1.3, width * 0.47, choir, roof, 12, [90, 270]);
  }
  out.box(0, middle, nave, long, -3, eaves, wall(eaves), null).gable(0, middle, nave, long, eaves, height - eaves, roof, stone, 0.4);
  out.round(0, back, -3, eaves, choir, choir, wall(eaves), 10, [90, 270]).round(0, back, eaves, height, choir, 0.2, roof, 10, [90, 270]);
  const y = depth / 2 - side / 2;
  out.box(0, y, side, side, -3, square, patterned(stone, MATERIAL.windows, side / 2, square / 5), stone);
  for (const share of [0.3, 0.55, 0.78, 1]) out.box(0, y, side * 1.06, side * 1.06, square * share - 0.6, square * share, stone);
  // The galleries shrink by the same share each time, and the needle takes the last quarter.
  const body = (top - square) * (tiers === 1 ? 0.62 : 0.78);
  const parts = Array.from({ length: tiers }, (_, i) => 0.72 ** i);
  const sum = parts.reduce((a, b) => a + b, 0);
  let [z, r] = [square, side * 0.47];
  for (const part of parts) {
    const high = (body * part) / sum;
    gallery(out, 0, y, z, z + high, r, metal);
    z += high;
    r *= 0.64;
  }
  out.round(0, y, z, top - 1.4, r, 0.12, metal, 8);
  // The weathercock.
  out.box(0, y, 0.25, 1.5, top - 1.6, top, S.gold, S.gold);
}

/** A leaning leg from the ring `a` metres wide around `foot` to one `b` wide around `head`. */
function leg(out: Solids, foot: Spot, head: Spot, a: number, b: number, surface: Surface): void {
  const ring = ([x, y, z]: Spot, r: number) => Array.from({ length: 6 }, (_, i) => [x + Math.sin((i * Math.PI) / 3) * r, y + Math.cos((i * Math.PI) / 3) * r, z] as const);
  const [low, high] = [ring(foot, a / 2), ring(head, b / 2)];
  for (let i = 0; i < 6; i++) {
    const j = (i + 1) % 6;
    out.quad(low[j]!, low[i]!, high[i]!, high[j]!, surface);
  }
}

/** The TV tower: three legs that lean together at 88 of its 368 metres, a shaft with its platforms above them, and the aerials. */
export function tripod(out: Solids, { diameter, height }: Of<'tripod'>): void {
  const at = (metres: number) => (metres / 368.5) * height;
  const r = diameter / 2;
  out.round(0, 0, -2, at(14), r * 0.42, r * 0.42, patterned(CONCRETE, MATERIAL.windows, 5, at(4)), 6).disc(0, 0, at(14), r * 0.42, CONCRETE, 6);
  out.round(0, 0, at(14), at(88), r * 0.08, r * 0.08, STEEL, 8);
  for (let i = 0; i < 3; i++) {
    const a = (i * 2 * Math.PI) / 3;
    const spot = (far: number, z: number): Spot => [Math.sin(a) * far, Math.cos(a) * far, z];
    leg(out, spot(r * 0.94, -2), spot(r * 0.52, at(38)), r * 0.24, r * 0.21, CONCRETE);
    leg(out, spot(r * 0.52, at(38)), spot(r * 0.16, at(88)), r * 0.21, r * 0.18, CONCRETE);
    leg(out, spot(r * 0.16, at(88)), spot(r * 0.12, at(222)), r * 0.16, r * 0.12, STEEL);
  }
  out.round(0, 0, at(84), at(222), r * 0.2, r * 0.15, STEEL, 9);
  // The restaurant and the platform for visitors, then the rooms of the transmitters.
  for (const [low, high, wide] of [[90, 100, 0.4], [198, 206, 0.27], [216, 224, 0.24]] as const) {
    out.round(0, 0, at(low - 3), at(low), r * 0.2, r * wide, STEEL, 18).round(0, 0, at(low), at(high), r * wide, r * wide, patterned(GLASS, MATERIAL.glass, 3, 3), 18).disc(0, 0, at(high), r * wide, STEEL, 18);
  }
  out.round(0, 0, at(222), at(308), r * 0.11, r * 0.1, STEEL, 10).round(0, 0, at(308), at(345), r * 0.055, r * 0.05, { ...S.brick, colour: [176, 76, 62] }, 8);
  out.round(0, 0, at(345), height, r * 0.025, 0.1, S.lead, 6);
}

/** The National Library: a hill of glass and steel, steep on one end, with a slit below the crown at its top. */
export function gaisma(out: Solids, { width, depth, height }: Of<'gaisma'>): void {
  const [w, d] = [width / 2, depth / 2];
  // Its outline from the side: how far along, and how high.
  const hill = ([[-1, 0.16], [-0.42, 0.66], [-0.2, 1], [0.02, 1], [0.16, 0.74], [1, 0.2]] as const).map(([along, up]) => [along * d, up * height] as const);
  const wall = patterned(GLASS, MATERIAL.glass, 3.4, 4.2);
  const roof = patterned({ ...S.lead, colour: [158, 166, 170] }, MATERIAL.glass, 5, 5);
  for (let i = 0; i + 1 < hill.length; i++) {
    const [[a, low], [b, high]] = [hill[i]!, hill[i + 1]!];
    out.quad([w, a, -2], [w, b, -2], [w, b, high], [w, a, low], wall).quad([-w, b, -2], [-w, a, -2], [-w, a, low], [-w, b, high], wall);
    out.quad([-w, a, low], [w, a, low], [w, b, high], [-w, b, high], roof);
  }
  out.quad([-w, -d, -2], [w, -d, -2], [w, -d, hill[0]![1]], [-w, -d, hill[0]![1]], wall);
  out.quad([w, d, -2], [-w, d, -2], [-w, d, hill.at(-1)![1]], [w, d, hill.at(-1)![1]], wall);
  // The hall over the entrance, lower than the hill and wider.
  out.box(0, 0, width * 1.25, depth * 0.62, -2, height * 0.13, wall, STEEL);
  out.box(0, -d * 0.09, width * 1.02, depth * 0.17, height * 0.845, height * 0.87, STEEL, STEEL);
}
