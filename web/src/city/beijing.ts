// Solids for the buildings of Beijing: halls on white terraces under roofs of glazed tiles, gate towers on the city
// walls, pagodas, the white dagobas, the round halls of the Temple of Heaven, and a few towers of our time. landmarks.ts
// calls them. Sizes are those of the recipe in content/beijing/landmarks.yaml, and `height` is always the top above the
// ground.

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { oval, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

export type Tiles = 'yellow' | 'green' | 'grey' | 'blue' | 'black';
const TILES: Record<Tiles, Colour> = { yellow: [214, 164, 62], green: [66, 120, 86], grey: [104, 105, 104], blue: [46, 76, 132], black: [54, 56, 60] };
const tiles = (name: Tiles): Surface => ({ material: MATERIAL.tiles, colour: TILES[name] });
const ridge = (name: Tiles): Surface => ({ material: MATERIAL.plain, colour: TILES[name].map((v) => Math.round(v * 0.8)) as unknown as Colour });
/** White marble of the terraces, red walls with their columns, grey brick, and the beams under the eaves. */
const MARBLE: Surface = { material: MATERIAL.plain, colour: [236, 232, 220] };
const RED: Surface = { material: MATERIAL.plain, colour: [154, 52, 40] };
const COLUMNS = (bay: number, high: number): Surface => ({ material: MATERIAL.colonnade, colour: [160, 56, 42], a: bay, b: high });
const BRICK: Surface = { material: MATERIAL.blocks, colour: [140, 138, 132] };
const EARTH: Surface = { material: MATERIAL.plain, colour: [184, 160, 122] };
const BEAMS: Surface = { material: MATERIAL.plain, colour: [62, 98, 96] };
const DARK: Surface = { material: MATERIAL.plain, colour: [40, 34, 32] };
const GOLD = S.gold;

/** A Chinese roof: eaves that turn up at the corners, a gentle slope below and a steep one above, and a ridge. */
function roof(out: Solids, x: number, y: number, width: number, depth: number, low: number, rise: number, form: 'hip' | 'gable' | 'pyramid', colour: Tiles, over = Math.min(3.5, depth * 0.16)): void {
  const cover = tiles(colour);
  const [w, d] = [width / 2 + over, depth / 2 + over];
  const lift = over * 0.5;
  // The eaves, with a point in the middle of each side that stays low.
  const eaves: [number, number, number][] = [[-w, -d, lift], [0, -d, 0], [w, -d, lift], [w, 0, 0], [w, d, lift], [0, d, 0], [-w, d, lift], [-w, 0, 0]];
  const knee = Math.min(width, depth) * 0.2;
  const [kw, kd] = [width / 2 - knee * 0.4, depth / 2 - knee];
  const bend = low + rise * 0.3;
  const inner: [number, number][] = [[-kw, -kd], [0, -kd], [kw, -kd], [kw, 0], [kw, kd], [0, kd], [-kw, kd], [-kw, 0]];
  const drop = low - over * 0.35;
  eaves.forEach(([ex, ey, up], i) => {
    const j = (i + 1) % eaves.length;
    const [fx, fy, fu] = eaves[j]!;
    out.quad([x + ex, y + ey, drop + up], [x + fx, y + fy, drop + fu], [x + inner[j]![0], y + inner[j]![1], bend], [x + inner[i]![0], y + inner[i]![1], bend], cover);
  });
  const top = low + rise;
  if (form === 'pyramid' || form === 'hip') {
    out.hip(x, y, 2 * kw, 2 * kd, bend, top - bend, cover, 0);
    const length = form === 'pyramid' ? 0 : Math.max(0, 2 * (kw - kd));
    if (length > 0.5) out.box(x, y, length + 1, 0.9, top - 0.2, top + 0.7, ridge(colour));
    else out.round(x, y, top - 0.3, top + 1.2, 0.6, 0.2, GOLD, 8);
    return;
  }
  // A hip below and a gable above, with its upright ends of red wood.
  const [gw, gd] = [kw - kd * 0.45, kd * 0.82];
  const middle = bend + (top - bend) * 0.38;
  const ring = rectangle(x, y, 2 * kw, 2 * kd);
  const upper = rectangle(x, y, 2 * gw, 2 * gd);
  ring.forEach((from, i) => {
    const j = (i + 1) % 4;
    out.quad([...from, bend], [...ring[j]!, bend], [...upper[j]!, middle], [...upper[i]!, middle], cover);
  });
  out.gableAcross(x, y, 2 * gw, 2 * gd, middle, top - middle, cover, RED, 0.3);
  out.box(x, y, 2 * gw + 1.2, 0.9, top - 0.2, top + 0.7, ridge(colour));
}

/** Terraces of white marble, each smaller than the one below, with steps in the middle of the front. */
function terraces(out: Solids, width: number, depth: number, high: number, tiers: number, margin: number): void {
  for (let i = 0; i < tiers; i++) {
    const out_ = margin * (tiers - i);
    const [w, d] = [width + 2 * out_, depth + 2 * out_];
    const [low, top] = [i === 0 ? -2 : (high * i) / tiers, (high * (i + 1)) / tiers];
    out.box(0, 0, w, d, low, top, MARBLE);
    // A low balustrade around its edge.
    for (const [x, y, across, deep] of [[0, d / 2 - 0.2, w, 0.4], [0, -d / 2 + 0.2, w, 0.4], [w / 2 - 0.2, 0, 0.4, d], [-w / 2 + 0.2, 0, 0.4, d]] as const) out.box(x, y, across, deep, top, top + 1, MARBLE, MARBLE);
  }
  if (high > 0.5) {
    const stair = Math.min(width * 0.3, 12);
    const run = high * 2.2;
    out.quad([-stair / 2, depth / 2 + margin * tiers + run, 0], [stair / 2, depth / 2 + margin * tiers + run, 0], [stair / 2, depth / 2, high], [-stair / 2, depth / 2, high], MARBLE);
  }
}

/** A hall under one roof, or under two, on its terraces. Without a height above them it is only the terraces of an altar. */
export function dian(out: Solids, { width, depth, height, roof: form = 'hip', eaves = 1, storeys = 1, tiles: colour = 'yellow', terrace = [0, 0], walls = 'red' }: Of<'dian'>, look: Look): void {
  const [base, tiers, margin = 5] = terrace;
  if (tiers) terraces(out, width, depth, base, tiers, margin);
  const body = height - base;
  if (body <= 0.5) return;
  if (look === 'ruin') {
    // The platform and the bases of its columns.
    out.box(0, 0, width, depth, base - 1, base + 0.8, BRICK);
    return;
  }
  const rise = body * (form === 'pyramid' ? 0.42 : 0.36);
  const wall = walls === 'grey' ? patterned(BRICK, MATERIAL.windows, 4, 3.4) : walls === 'earth' ? EARTH : COLUMNS(width / Math.max(3, Math.round(width / 5)), body);
  const levels = Math.max(1, storeys);
  const storey = (body - rise) / levels;
  for (let i = 0; i < levels; i++) {
    const shrink = i * Math.min(width, depth) * 0.08;
    const [w, d] = [width - 2 * shrink, depth - 2 * shrink];
    const [low, high] = [base + i * storey, base + (i + 1) * storey];
    if (i < levels - 1 || eaves === 2) {
      // A skirt of tiles around the hall at mid height, and a narrower hall above it.
      const skirt = i < levels - 1 ? high - storey * 0.15 : low + (high - low) * 0.5;
      out.box(0, 0, w, d, low - (i ? 0 : 2), skirt, wall, null);
      out.box(0, 0, w + 0.3, d + 0.3, skirt - 1.1, skirt, BEAMS, null);
      roof(out, 0, 0, w, d, skirt, Math.min(w, d) * 0.12, 'pyramid', colour, Math.min(3, d * 0.12));
      const [iw, id] = [w - Math.min(w, d) * 0.16, d - Math.min(w, d) * 0.16];
      out.box(0, 0, iw, id, skirt, high, i < levels - 1 ? wall : patterned(BEAMS, MATERIAL.windows, 3, 2), null);
      if (i === levels - 1) roof(out, 0, 0, iw, id, high, rise, form, colour);
    } else {
      out.box(0, 0, w, d, low - (i ? 0 : 2), high, wall, null);
      out.box(0, 0, w + 0.3, d + 0.3, high - 1.2, high, BEAMS, null);
      roof(out, 0, 0, w, d, high, rise, form, colour);
    }
  }
}

/** A gate in a city wall: a platform of brick with its passage, a tower on it, and the tower before it with the walls between. */
export function gatehouse(out: Solids, shape: Of<'gatehouse'>, look: Look): void {
  const { width, depth, height, base, style = 'hall', tiles: colour = 'grey', walls = 'grey', upper = 'red', arches = 1, eaves = 2, arrows, barbican, wings, hall } = shape;
  const platform = walls === 'red' ? { ...RED, material: MATERIAL.plain } : walls === 'earth' ? EARTH : BRICK;
  out.box(0, 0, width, depth, -2, base, platform);
  out.box(0, 0, width + 0.6, depth + 0.6, base, base + 1.2, platform);
  for (let i = 0; i < arches; i++) {
    const x = (i - (arches - 1) / 2) * Math.min(14, width / arches);
    const [wide, high] = [Math.min(6, width / arches / 2), base * 0.55];
    for (const side of [-1, 1]) out.box(x, (side * depth) / 2, wide, 0.4, 0, high, DARK);
  }
  if (look === 'ruin') return;
  const body = height - base - 1.2;
  const [w, d] = hall ?? [width * (style === 'hall' ? 0.78 : 0.95), depth * (style === 'hall' ? 0.6 : 0.8)];
  if (style === 'open') {
    // A platform with a few things standing on it: the instruments of the observatory.
    for (const [x, y] of [[-w / 4, -d / 4], [w / 4, -d / 4], [0, d / 5], [-w / 4, d / 4], [w / 4, d / 4]] as const) out.box(x, y, 1.6, 1.6, base + 1.2, base + 4, S.bronze);
  } else if (style === 'arrows') {
    // A tall box of brick with rows of small windows for archers, and a roof over it.
    out.box(0, 0, w, d, base, base + 1.2 + body * 0.62, patterned(BRICK, MATERIAL.windows, 3.2, 3.4), null);
    roof(out, 0, 0, w, d, base + 1.2 + body * 0.62, body * 0.38, 'gable', colour);
  } else if (style === 'corner') {
    // Roofs that cross, as on the corners of the palace.
    out.box(0, 0, w, d, base + 1.2, base + 1.2 + body * 0.45, COLUMNS(3, body * 0.45), null);
    roof(out, 0, 0, w * 1.2, d * 0.7, base + 1.2 + body * 0.45, body * 0.55, 'gable', colour, 2);
    roof(out, 0, 0, w * 0.7, d * 1.2, base + 1.2 + body * 0.5, body * 0.5, 'gable', colour, 2);
  } else {
    out.box(0, 0, w + 4, d + 4, base + 1.2, base + 1.5, S.paving);
    const back = out.shift(0, 0, base + 1.5);
    dian(out, { kind: 'dian', width: w, depth: d, height: height - base - 1.5, roof: 'gable', eaves, tiles: colour, walls: upper }, look);
    back();
  }
  if (wings) {
    const [ahead, wide] = wings;
    for (const side of [-1, 1]) {
      const x = side * (width / 2 - wide / 2);
      out.box(x, depth / 2 + ahead / 2, wide, ahead, -2, base, platform);
      for (const y of [depth / 2 + ahead * 0.45, depth / 2 + ahead - wide / 2]) {
        const back = out.shift(x, y, base);
        dian(out, { kind: 'dian', width: wide * 0.55, depth: wide * 0.55, height: 12, roof: 'pyramid', eaves: 2, tiles: colour }, look);
        back();
      }
    }
  }
  if (arrows) {
    const [ahead, w, d, high] = arrows;
    const wall = patterned(BRICK, MATERIAL.windows, 3.2, 3.4);
    const low = Math.min(base, high * 0.45);
    out.box(0, ahead, w, d, -2, low, BRICK);
    out.box(0, ahead, w, d * 0.8, low, low + (high - low) * 0.62, wall, null);
    roof(out, 0, ahead, w, d * 0.8, low + (high - low) * 0.62, (high - low) * 0.38, 'gable', colour);
    if (barbican) {
      // The walls of the yard between the two, square or rounded.
      const side = barbican / 2;
      const ring: Flat[] = [[-side, depth / 2 - 2], [-side, ahead - d / 2 + 4], [-w / 2, ahead], [w / 2, ahead], [side, ahead - d / 2 + 4], [side, depth / 2 - 2]];
      for (let i = 0; i + 1 < ring.length; i++) {
        const [a, b] = [ring[i]!, ring[i + 1]!];
        const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
        const [nx, ny] = [(-(b[1] - a[1]) / length) * 5, ((b[0] - a[0]) / length) * 5];
        out.quad([a[0] - nx, a[1] - ny, -2], [b[0] - nx, b[1] - ny, -2], [b[0] - nx, b[1] - ny, low], [a[0] - nx, a[1] - ny, low], BRICK);
        out.quad([b[0] + nx, b[1] + ny, -2], [a[0] + nx, a[1] + ny, -2], [a[0] + nx, a[1] + ny, low], [b[0] + nx, b[1] + ny, low], BRICK);
        out.quad([a[0] - nx, a[1] - ny, low], [b[0] - nx, b[1] - ny, low], [b[0] + nx, b[1] + ny, low], [a[0] + nx, a[1] + ny, low], BRICK);
      }
    }
  }
}

/** A pagoda of brick with many eaves close together, or one of storeys with a roof over each. */
export function pagoda(out: Solids, { diameter, height, eaves, sides = 8, style = 'dense', surface = 'grey', tiles: colour = 'grey' }: Of<'pagoda'>, look: Look): void {
  const r = diameter / 2;
  const stone = surface === 'white' ? MARBLE : surface === 'brick' ? { ...BRICK, colour: [150, 120, 98] as Colour } : BRICK;
  const turn = 180 / sides;
  if (style === 'dense') {
    const plinth = height * 0.12;
    const body = height * 0.3;
    out.round(0, 0, -2, plinth, r, r * 0.95, stone, sides, [turn, 360 + turn]);
    out.round(0, 0, plinth, plinth + body, r * 0.72, r * 0.72, stone, sides, [turn, 360 + turn]);
    const step = (height * 0.9 - plinth - body) / eaves;
    for (let i = 0; i < (look === 'ruin' ? Math.ceil(eaves / 2) : eaves); i++) {
      const z = plinth + body + i * step;
      const share = 1 - 0.3 * (i / eaves) ** 1.4;
      out.round(0, 0, z, z + step * 0.35, r * 0.76 * share + 1.2, r * 0.76 * share + 1.2, BRICK, sides, [turn, 360 + turn]);
      out.round(0, 0, z + step * 0.35, z + step, r * 0.76 * share + 1.2, r * 0.66 * share, tiles(colour), sides, [turn, 360 + turn]);
      out.round(0, 0, z + step * 0.6, z + step, r * 0.66 * share, r * 0.66 * share, stone, sides, [turn, 360 + turn]);
    }
    if (look !== 'ruin') {
      const z = plinth + body + eaves * step;
      out.round(0, 0, z, height * 0.95, r * 0.5, 0.6, tiles(colour), sides, [turn, 360 + turn]);
      out.round(0, 0, height * 0.94, height, 0.9, 0.3, GOLD, 8);
    }
    return;
  }
  // Storeys of wood on a base of stone, each under its own eaves.
  const plinth = height * 0.06;
  out.round(0, 0, -2, plinth, r + 2, r + 2, MARBLE, sides, [turn, 360 + turn]);
  const step = (height * 0.84 - plinth) / eaves;
  for (let i = 0; i < eaves; i++) {
    const z = plinth + i * step;
    const share = 1 - 0.32 * (i / eaves);
    out.round(0, 0, z, z + step * 0.62, r * share * 0.82, r * share * 0.82, COLUMNS(3, step * 0.62), sides, [turn, 360 + turn]);
    out.round(0, 0, z + step * 0.62, z + step, r * share + 2.5, r * share * 0.7, tiles(colour), sides, [turn, 360 + turn]);
    out.disc(0, 0, z + step * 0.62, r * share * 0.82, BEAMS, sides);
  }
  out.round(0, 0, plinth + eaves * step, height * 0.95, r * 0.55, 0.5, tiles(colour), sides, [turn, 360 + turn]);
  out.round(0, 0, height * 0.94, height, 0.9, 0.3, GOLD, 8);
}

/** A white dagoba in the Tibetan way: a square base in steps, a round body, and a spire of rings under a canopy. */
export function dagoba(out: Solids, { base, diameter, height }: Of<'dagoba'>): void {
  const white: Surface = { material: MATERIAL.plain, colour: [244, 242, 236] };
  const h = height;
  out.box(0, 0, base, base, -2, h * 0.1, white).box(0, 0, base * 0.84, base * 0.84, h * 0.1, h * 0.2, white);
  const r = diameter / 2;
  out.round(0, 0, h * 0.2, h * 0.24, r * 0.92, r, white, 24);
  // The body swells out and closes in again, like a vase upside down.
  const ring = [[0.24, 1], [0.3, 1.04], [0.38, 1], [0.46, 0.86], [0.52, 0.62], [0.54, 0.42]] as const;
  for (let i = 0; i + 1 < ring.length; i++) out.round(0, 0, h * ring[i]![0], h * ring[i + 1]![0], r * ring[i]![1], r * ring[i + 1]![1], white, 24);
  out.box(0, 0, r * 0.7, r * 0.7, h * 0.54, h * 0.6, white);
  out.round(0, 0, h * 0.6, h * 0.86, r * 0.34, r * 0.14, white, 16);
  out.round(0, 0, h * 0.86, h * 0.88, r * 0.38, r * 0.38, S.bronze, 16).disc(0, 0, h * 0.88, r * 0.38, S.bronze, 16);
  out.round(0, 0, h * 0.88, h, r * 0.08, 0.3, GOLD, 8);
}

/** A round hall under one or more round roofs, on round terraces of marble. Without roofs it is the open altar. */
export function roundhall(out: Solids, { diameter, height, roofs, tiles: colour = 'blue', terrace, ring }: Of<'roundhall'>): void {
  const [across, high, tiers] = terrace ?? [0, 0, 0];
  for (let i = 0; i < tiers; i++) {
    const r = (across / 2) * (1 - (i / tiers) * 0.42);
    const [low, top] = [i === 0 ? -2 : (high * i) / tiers, (high * (i + 1)) / tiers];
    out.round(0, 0, low, top, r, r, MARBLE, 40).disc(0, 0, top, r, MARBLE, 40);
    out.round(0, 0, top, top + 1, r, r, MARBLE, 40);
  }
  if (ring) {
    const [wide, tall] = ring;
    out.round(0, 0, -1, tall, wide / 2, wide / 2, RED, 48).round(0, 0, tall, tall + 0.8, wide / 2 + 0.4, wide / 2 - 0.4, tiles(colour === 'blue' ? 'blue' : 'grey'), 48);
  }
  if (!roofs) return;
  const colours = (Array.isArray(colour) ? colour : [colour]) as Tiles[];
  const r = diameter / 2;
  const body = height - high;
  const step = body / (roofs + 0.6);
  for (let i = 0; i < roofs; i++) {
    const share = 1 - i * 0.2;
    const z = high + i * step;
    const wall = i === 0 ? COLUMNS(4, step * 0.7) : patterned(BEAMS, MATERIAL.windows, 2.5, 2);
    out.round(0, 0, z - (i === 0 ? 1 : 0), z + step * 0.7, r * share * 0.82, r * share * 0.82, wall, 32);
    const cover = tiles(colours[Math.min(colours.length - 1, roofs - 1 - i)]!);
    const last = i === roofs - 1;
    out.round(0, 0, z + step * 0.7, last ? height - 2 : z + step, r * share + 1.5, last ? 0.8 : r * share * 0.66, cover, 32);
  }
  out.round(0, 0, height - 2.2, height, 1.2, 0.3, GOLD, 10);
}

/** A tall stone with a small roof, on two terraces: the Monument to the People's Heroes. */
export function stele(out: Solids, { width, depth, height, terrace }: Of<'stele'>): void {
  const [across, high] = terrace ?? [width * 3, 2];
  out.box(0, 0, across, across * 0.8, -2, high / 2, MARBLE).box(0, 0, across * 0.6, across * 0.5, high / 2, high, MARBLE);
  const granite: Surface = { material: MATERIAL.plain, colour: [214, 206, 194] };
  out.box(0, 0, width * 1.5, depth * 1.6, high, high + 5, granite);
  out.box(0, 0, width, depth, high + 5, height - 2.5, granite);
  out.hip(0, 0, width + 0.6, depth + 0.6, height - 2.5, 2.5, granite, 0.4);
}

/** Two leaning towers joined at the foot and at the top: the headquarters of China's television. */
export function loop(out: Solids, { width, depth, height }: Of<'loop'>): void {
  const glass = patterned({ ...S.glass, colour: [96, 104, 110] }, MATERIAL.lattice, 6, 6);
  const foot = height * 0.2;
  const [tw, td] = [width * 0.32, depth * 0.38];
  out.box(-width / 2 + tw / 2, 0, tw, depth, -3, foot, glass).box(0, -depth / 2 + td / 2, width, td, -3, foot, glass);
  const lean = width * 0.2;
  const tower = (x: number, y: number, dx: number, dy: number) => {
    const low = rectangle(x, y, tw, td);
    const high = rectangle(x + dx, y + dy, tw, td);
    low.forEach((from, i) => {
      const j = (i + 1) % 4;
      out.quad([...from, foot], [...low[j]!, foot], [...high[j]!, height], [...high[i]!, height], glass);
    });
    out.lid(high, height, S.concrete);
  };
  tower(-width / 2 + tw / 2, -depth / 2 + td / 2, lean, 0);
  tower(width / 2 - tw / 2, -depth / 2 + td / 2, 0, lean);
  // The bridge at the top runs from one tower to the other, round a corner in the air.
  const top = height * 0.78;
  out.box(-width / 2 + tw / 2 + lean, depth / 2 - td / 2 - depth * 0.05, tw, depth * 0.5, top, height, glass);
  out.box(width / 2 - tw / 2 - width * 0.08, -depth / 2 + td / 2 + lean, width * 0.62, td, top, height, glass);
}

/** A dome of titanium shaped like half an egg. */
export function egg(out: Solids, { width, depth, height }: Of<'egg'>): void {
  const metal: Surface = { material: MATERIAL.plain, colour: [176, 180, 182] };
  const steps = 9;
  for (let i = 0; i < steps; i++) {
    const [a, b] = [(i / steps) * (Math.PI / 2), ((i + 1) / steps) * (Math.PI / 2)];
    const [lo, hi] = [oval(depth * Math.cos(a), width * Math.cos(a), 40), oval(depth * Math.cos(b), width * Math.cos(b), 40)];
    const surface = i < 4 && i % 2 === 0 ? patterned({ ...S.glass, colour: [120, 140, 150] }, MATERIAL.glass, 3, 3) : metal;
    lo.forEach((from, k) => {
      const j = (k + 1) % lo.length;
      out.quad([...from, height * Math.sin(a) - (i ? 0 : 2)], [...lo[j]!, height * Math.sin(a) - (i ? 0 : 2)], [...hi[j]!, height * Math.sin(b)], [...hi[k]!, height * Math.sin(b)], surface);
    });
  }
}

/** A bowl of seats inside a lattice of steel that rises and falls round the oval: the National Stadium. */
export function nest(out: Solids, { length, width, height, field }: Of<'nest'>): void {
  const sides = 56;
  const [outer, opening, pitch] = [oval(length, width, sides), oval(field[0] * 1.35, field[1] * 1.6, sides), oval(field[0], field[1], sides)];
  const steel = patterned({ ...S.iron, colour: [150, 152, 150] }, MATERIAL.lattice, 5, 5);
  const crest = (i: number) => height * (0.88 + 0.12 * Math.cos((i / sides) * 4 * Math.PI));
  out.lid(pitch, 0.5, { ...S.grass, colour: [96, 138, 74] });
  for (let i = 0; i < sides; i++) {
    const j = (i + 1) % sides;
    out.quad([...outer[i]!, -2], [...outer[j]!, -2], [...outer[j]!, crest(j)], [...outer[i]!, crest(i)], steel);
    out.quad([...outer[i]!, crest(i)], [...outer[j]!, crest(j)], [...opening[j]!, crest(j) - 4], [...opening[i]!, crest(i) - 4], steel);
    out.quad([...opening[i]!, crest(i) * 0.6], [...opening[j]!, crest(j) * 0.6], [...pitch[j]!, 1.5], [...pitch[i]!, 1.5], { material: MATERIAL.seats, colour: [168, 54, 48] });
  }
}

/** A tower of concrete for radio and television, with a room for visitors near its top and a mast above. */
export function tvtower(out: Solids, { diameter, height, pod }: Of<'tvtower'>): void {
  const concrete: Surface = { material: MATERIAL.plain, colour: [214, 210, 200] };
  const [low, high, wide] = pod;
  out.box(0, 0, diameter * 2.2, diameter * 2.2, -3, 14, patterned(concrete, MATERIAL.flats, 4, 3.6), concrete);
  out.round(0, 0, 14, low, diameter / 2, diameter * 0.36, concrete, 20);
  out.round(0, 0, low, low + (high - low) * 0.2, diameter * 0.36, wide / 2, concrete, 24);
  out.round(0, 0, low + (high - low) * 0.2, high, wide / 2, wide / 2, patterned({ ...S.glass, colour: [96, 118, 132] }, MATERIAL.glass, 3, 3.4), 24);
  out.round(0, 0, high, high + 6, wide / 2, diameter * 0.3, concrete, 24);
  out.round(0, 0, high + 6, height, diameter * 0.22, 0.4, { ...concrete, colour: [190, 74, 64] }, 12);
}
