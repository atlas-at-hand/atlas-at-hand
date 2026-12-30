// Solids for things of Olympia that no other city has (olympian), by their `form`: the altar of ash, the tracks for runners and
// horses between banks of earth, the tunnel to the stadium, the council house, the guest house with columns all around, the fountain
// house of Regilla, the temple of Zeus opened so that its statue shows, the Victory of Paionios, the pillar of Oenomaus, the houses
// with a round end of the Bronze Age, the tents of the crowd at the games, and the one column that stands again. landmarks.ts calls them. Sizes are those of the
// recipe in content/olympia/landmarks.yaml, and every height counts from the ground.

import { crepis, pillar } from './greek';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'olympian' }>;

/** The brown shell limestone of Elis, which was plastered white, and marble. */
const SHELL: Surface = { ...S.travertine, colour: [196, 180, 148] };
/** The colour that greek.ts gives the same temple with its roof on. */
const POROS: Surface = { ...S.travertine, colour: [206, 188, 152] };
const STUCCO: Surface = { ...S.travertine, colour: [226, 216, 194] };
const MARBLE: Surface = { ...S.marble, colour: [236, 230, 214] };
const RUBBLE: Surface = { ...S.travertine, colour: [182, 170, 146] };
const BRICK: Surface = { ...S.brick, colour: [176, 112, 84] };
const EARTH: Surface = { material: MATERIAL.sand, colour: [190, 170, 134] };
const ASH: Surface = { ...S.travertine, material: MATERIAL.sand, colour: [168, 162, 152] };
const MUD: Surface = { ...S.plaster, colour: [186, 156, 116] };
const THATCH: Surface = { ...S.plaster, material: MATERIAL.foliage, colour: [158, 134, 88] };
const PALE_TILES: Surface = { ...S.tiles, colour: [222, 214, 194] };
const BRONZE: Surface = { ...S.bronze, colour: [146, 112, 62] };
const IVORY: Surface = { ...S.marble, colour: [240, 224, 196] };
/** Cloth and hides of the tents. */
const CLOTHS: readonly Surface[] = [[226, 216, 194], [206, 190, 160], [176, 152, 118], [214, 204, 186], [168, 120, 92]].map((colour) => ({ ...S.plaster, colour: colour as [number, number, number] }));

export function olympian(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'ashaltar': return ashAltar(out, shape, seed);
    case 'track': return track(out, shape, look);
    case 'tunnel': return tunnel(out, shape, look);
    case 'council': return council(out, shape, look, seed);
    case 'guesthouse': return guesthouse(out, shape, look, seed);
    case 'nymphaeum': return nymphaeum(out, shape, look, seed);
    case 'zeus': return zeus(out, shape);
    case 'victory': return victory(out, shape, look);
    case 'oenomaus': return oenomaus(out, shape, look);
    case 'apsidal': return apsidal(out, shape, look, seed);
    case 'camp': return camp(out, shape);
    case 'fallen': return fallen(out, shape, seed);
    case 'drums': return void pillar(out, 0, 0, 1.5, shape.height, shape.width / 2, SHELL, 'doric', 16);
  }
}

/** A cone of ash and burnt bone, packed with water of the Alpheios, on a wide low step of stone where the victims were killed. */
function ashAltar(out: Solids, { width, height }: Recipe, seed: number): void {
  const random = dice(seed + 5);
  const [r, foot] = [width / 2, Math.min(1, height * 0.2)];
  if (height > 2) out.round(0, 0, -2, foot, r, r, SHELL, 28).disc(0, 0, foot, r, SHELL, 28);
  const rings = 7;
  const inner = height > 2 ? r * 0.72 : r;
  const at = (i: number) => ({ r: inner * (1 - (i / rings) ** 1.15 * 0.7), z: foot * (height > 2 ? 1 : 0) + (height - (height > 2 ? foot : 0)) * (i / rings) });
  for (let i = 0; i < rings; i++) {
    const [a, b] = [at(i), at(i + 1)];
    out.round(0, 0, a.z, b.z, a.r * (0.97 + random() * 0.05), b.r, ASH, 18);
  }
  out.disc(0, 0, height, inner * 0.3, { ...ASH, colour: [96, 88, 82] }, 14);
  // Steps of ash lead up to the fire.
  if (height > 2) for (let i = 0; i < 9; i++) out.box(0, inner * (1.02 - (i / 9) * 0.66), 1.5, inner * 0.16, foot, foot + ((height - foot) * (i + 0.6)) / 9, ASH);
}

/**
 * A flat field `width` by `depth` between banks of earth, `bank` metres deep and up to `height` high, on the sides named: r(ight), l(eft),
 * b(ack) and f(ront). `seat` is the stand of the judges, `gates` the stalls of the horses, shaped like the prow of a ship, and
 * `posts` the two turning posts. In a ruin grass grows on the banks and the field is bare again.
 */
function track(out: Solids, { width, depth, height, bank = 16, banks = 'rlbf', seat, gates, posts }: Recipe, look: Look): void {
  const [w, d] = [width / 2, depth / 2];
  // The field lies a little over the ground, which is only level to about half a metre here.
  const down = out.shift(0, 0, 0.45);
  out.box(0, 0, width, depth, -5, 0.12, EARTH);
  const side = S.grass;
  // Where no other bank meets its end, a bank runs out in a slope of its own.
  const tail = height * 3;
  const slope = (a: [number, number], b: [number, number], nx: number, ny: number, open: readonly [boolean, boolean] = [false, false]) => {
    const crown = Math.min(4, bank * 0.2);
    const lift = (p: [number, number], by: number, z: number) => [p[0] + nx * by, p[1] + ny * by, z] as const;
    const run = bank - crown;
    out.quad(lift(a, 0, 0.1), lift(b, 0, 0.1), lift(b, run, height), lift(a, run, height), side).quad(lift(b, 0, 0.1), lift(a, 0, 0.1), lift(a, run, height), lift(b, run, height), side);
    out.quad(lift(a, run, height), lift(b, run, height), lift(b, bank, height), lift(a, bank, height), side).quad(lift(b, run, height), lift(a, run, height), lift(a, bank, height), lift(b, bank, height), side);
    const away = bank + height * 1.5 + 5;
    out.quad(lift(a, bank, height), lift(b, bank, height), lift(b, away, -4), lift(a, away, -4), side).quad(lift(b, bank, height), lift(a, bank, height), lift(a, away, -4), lift(b, away, -4), side);
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (const [k, p] of [a, b].entries()) {
      if (!open[k]) continue;
      const by = ((k ? 1 : -1) * tail) / length;
      const end = [p[0] + (b[0] - a[0]) * by + nx * bank * 0.6, p[1] + (b[1] - a[1]) * by + ny * bank * 0.6, -0.6] as const;
      const edge = [lift(p, 0, -0.6), lift(p, run, height), lift(p, bank, height), lift(p, away, -4)];
      for (let i = 1; i < edge.length; i++) out.triangle(edge[i - 1]!, edge[i]!, end, side).triangle(edge[i]!, edge[i - 1]!, end, side);
    }
  };
  // Where two banks meet they go round the corner as one.
  const corner = (x: number, y: number, from: number) => {
    const away = bank + height * 1.5 + 5;
    const rings = [[0, 0.1], [bank - Math.min(4, bank * 0.2), height], [bank, height], [away, -4]] as const;
    const at = (step: number, [r, z]: readonly [number, number]) => [x + Math.cos(((from + step * 15) * Math.PI) / 180) * r, y + Math.sin(((from + step * 15) * Math.PI) / 180) * r, z] as const;
    for (let i = 0; i < 6; i++) for (let k = 1; k < rings.length; k++) {
      const [a, b, c, e] = [at(i, rings[k - 1]!), at(i, rings[k]!), at(i + 1, rings[k]!), at(i + 1, rings[k - 1]!)];
      out.quad(a, b, c, e, side).quad(b, a, e, c, side);
    }
  };
  for (const [x, y, from, pair] of [[w, d, 0, 'rf'], [-w, d, 90, 'lf'], [-w, -d, 180, 'lb'], [w, -d, 270, 'rb']] as const) if ([...pair].every((name) => banks.includes(name))) corner(x, y, from);
  const [noBack, noFront] = [!banks.includes('b'), !banks.includes('f')];
  // A side without a bank runs out in grass, or the field would end in a wall where the ground falls away.
  const verge = 14;
  const rim = [[w, -d], [w, d], [-w, d], [-w, -d]] as const;
  const foot = (i: number) => [rim[i]![0] + Math.sign(rim[i]![0]) * verge, rim[i]![1] + Math.sign(rim[i]![1]) * verge, -4.5] as const;
  for (const [i, name] of [...'rflb'].entries()) {
    if (banks.includes(name)) continue;
    const next = (i + 1) % 4;
    const [from, to] = [[...rim[i]!, 0.1] as const, [...rim[next]!, 0.1] as const];
    out.quad(from, to, foot(next), foot(i), side).quad(to, from, foot(i), foot(next), side);
  }
  if (banks.includes('r')) slope([w, -d], [w, d], 1, 0, [noBack, noFront]);
  if (banks.includes('l')) slope([-w, d], [-w, -d], -1, 0, [noFront, noBack]);
  if (banks.includes('b')) slope([-w, -d], [w, -d], 0, -1, [!banks.includes('l'), !banks.includes('r')]);
  if (banks.includes('f')) slope([w, d], [-w, d], 0, 1, [!banks.includes('r'), !banks.includes('l')]);
  if (seat) {
    // A paved place on the bank where the ten judges sat, on the right, nearer to the back.
    const y = -depth * 0.19;
    out.box(w + 7, y, 11, 13, -2, height * 0.42, SHELL, S.paving);
    if (look === 'whole') for (let i = 0; i < 10; i++) out.box(w + 5, y + (i - 4.5) * 1.15, 0.8, 0.8, height * 0.42, height * 0.42 + 0.9, MARBLE);
  }
  // The stone sills where the runners set their toes, and a kerb with a channel for water.
  if (!gates && look !== 'early') {
    for (const end of [-1, 1]) out.box(0, end * (d - 10.5), width - 3, 0.5, 0, 0.2, MARBLE);
    for (const flank of [-1, 1]) out.box(flank * (w - 0.5), 0, 0.4, depth, 0, 0.3, SHELL);
  }
  if (posts) for (const end of [-1, 1]) out.box(0, end * (d - depth * 0.1), 1.6, 1.6, 0, 1, SHELL).round(0, end * (d - depth * 0.1), 1, 4.4, 0.45, 0.35, STUCCO, 8);
  if (!gates) return down();
  // Stalls in two rows that meet in a point, with an altar in the middle, a bronze eagle and a dolphin on a pole at the tip.
  const tip = d - depth * 0.13;
  for (const flank of [-1, 1]) {
    for (let i = 0; i < 12; i++) {
      const [x, y] = [flank * (i + 0.6) * ((w * 0.86) / 12), tip + i * ((d - 6 - tip) / 12)];
      out.box(x, y + 3, 0.35, 6, 0, 3, S.wood).box(x + (flank * w * 0.86) / 24, y + 3, (w * 0.86) / 12, 6, 2.8, 3.1, STUCCO);
    }
  }
  out.box(0, tip + 16, 3, 3, 0, 1.4, STUCCO).box(0, tip + 16, 1.6, 0.3, 1.4, 2, BRONZE).round(0, tip - 2, 0, 4.2, 0.12, 0.1, S.wood, 6).box(0, tip - 2, 0.3, 1.3, 3.9, 4.3, BRONZE);
  down();
}

/** The covered way under the bank to the track, `depth` long. Of a ruin the walls are left, and one arch at the front. */
function tunnel(out: Solids, { width, depth, height }: Recipe, look: Look): void {
  const [inside, thick] = [width / 2 - 0.9, 0.9];
  const spring = height * 0.55;
  const down = look !== 'whole';
  for (const side of [-1, 1]) out.box(side * (width / 2 - thick / 2), 0, thick, depth, -2, down ? spring * 0.75 : spring, SHELL);
  out.box(0, 0, width, depth, -2, 0.12, EARTH);
  const vault = (y0: number, y1: number) => {
    for (let i = 0; i < 8; i++) {
      const [a, b] = [(i * Math.PI) / 8, ((i + 1) * Math.PI) / 8];
      const at = (angle: number, r: number, y: number) => [Math.cos(angle) * (inside + (r - inside)), y, spring + Math.sin(angle) * (height - spring) * (r / inside)] as const;
      const over = inside + 0.8;
      out.quad(at(a, over, y0), at(a, over, y1), at(b, over, y1), at(b, over, y0), SHELL).quad(at(a, inside, y1), at(a, inside, y0), at(b, inside, y0), at(b, inside, y1), SHELL);
      for (const y of [y0, y1]) out.quad(at(a, inside, y), at(a, over, y), at(b, over, y), at(b, inside, y), SHELL).quad(at(a, over, y), at(a, inside, y), at(b, inside, y), at(b, over, y), SHELL);
    }
  };
  if (!down) return vault(-depth / 2, depth / 2);
  // The arch that the excavators put up again.
  for (const side of [-1, 1]) out.box(side * (width / 2 - thick / 2), depth / 2 - 0.8, thick, 1.6, 0, spring, SHELL);
  vault(depth / 2 - 1.6, depth / 2);
}

/** Two long halls that end in a half circle at the back, a square room between them, and a porch of Ionic columns along the front. */
function council(out: Solids, { width, depth, height, porch = true }: Recipe, look: Look, seed: number): void {
  const wing = width * 0.31;
  const gap = width - wing * 2;
  const long = depth - (porch ? 6 : 0);
  const middle = porch ? -3 : 0;
  const ring = (x: number): [number, number][] => {
    const r = wing / 2;
    const back = middle - long / 2 + r;
    const bow = Array.from({ length: 9 }, (_, i): [number, number] => [x + r * Math.cos(Math.PI + (i * Math.PI) / 8), back + r * Math.sin(Math.PI + (i * Math.PI) / 8)]);
    return [...bow, [x + r, middle + long / 2], [x - r, middle + long / 2]];
  };
  const wings = [-(gap + wing) / 2, (gap + wing) / 2];
  if (look === 'ruin' || look === 'floor') {
    for (const [i, x] of wings.entries()) {
      out.prism(ring(x), -3, 0.3, SHELL, RUBBLE);
      if (look === 'ruin') ragged(out, ring(x), 0, 1.5, SHELL, 0.9, seed + i, true, { foot: -2, part: 3 });
    }
    out.box(0, middle + long / 2 - gap / 2, gap, gap, -3, 0.35, SHELL, S.grass);
    return;
  }
  const eaves = height * 0.74;
  for (const x of wings) {
    const walls = ring(x);
    out.prism(walls.map(([a, b]) => [x + (a - x) * 1.05, b * 1.02] as [number, number]), -3, 0.6, SHELL).prism(walls, 0.6, eaves, patterned(STUCCO, MATERIAL.blocks, 0, 0));
    const r = wing / 2 + 0.4;
    const back = middle - long / 2 + wing / 2;
    out.gable(x, (back + middle + long / 2) / 2, wing, middle + long / 2 - back, eaves, height - eaves, S.tiles, STUCCO, 0.4);
    out.round(x, back, eaves, height, r, 0.05, S.tiles, 18, [180, 360]);
    for (let i = 0; i < 3; i++) pillar(out, x + (i - 1) * wing * 0.28, middle + long / 2 + 0.6, 0.6, eaves - 1.4, 0.42, STUCCO, 'doric', 8);
    out.box(x, middle + long / 2 + 0.5, wing, 1.2, eaves - 0.9, eaves, STUCCO);
  }
  const side = gap * 0.92;
  const square = rectangle(0, middle + long / 2 - side / 2 - 0.5, side, side);
  square.forEach((a, i) => out.wall(a, square[(i + 1) % 4]!, -2, 3.4, STUCCO).wall(square[(i + 1) % 4]!, a, -2, 3.4, STUCCO));
  // In its middle, under the open sky, stood the image of Zeus of the Oaths with a thunderbolt in each hand.
  const cy = middle + long / 2 - side / 2 - 0.5;
  out.box(0, cy, 1.5, 1.5, 0, 1.2, SHELL).round(0, cy, 1.2, 3.3, 0.4, 0.22, BRONZE, 7).box(0, cy, 1.6, 0.22, 2.6, 2.85, BRONZE).round(0, cy, 3.3, 3.8, 0.2, 0.16, BRONZE, 7);
  if (!porch) return;
  const y = depth / 2 - 0.8;
  out.box(0, depth / 2 - 3, width + 1, 6, -3, 0.45, SHELL);
  for (let i = 0; i < 21; i++) pillar(out, (i / 20 - 0.5) * (width - 1), y, 0.45, 3.9, 0.27, STUCCO, 'ionic', 7);
  out.box(0, y, width, 0.8, 4.35, 4.9, STUCCO).quad([-width / 2, y + 0.6, 4.9], [width / 2, y + 0.6, 4.9], [width / 2, y - 5, 5.9], [-width / 2, y - 5, 5.9], S.tiles);
}

/** A square house with columns all around it and rooms around a court. `pool` is the garden with winding water that Romans laid out in the court. */
function guesthouse(out: Solids, { width, depth, height, pool }: Recipe, look: Look, seed: number): void {
  const walk = 5.6;
  const [w, d] = [width - walk * 2, depth - walk * 2];
  const court = Math.min(w, d) - 11.5 * 2;
  const water = (dug: Surface) => {
    out.round(0, 0, -0.5, 0.22, court * 0.4, court * 0.4, STUCCO, 32).disc(0, 0, 0.22, court * 0.4, STUCCO, 32).lid(circle(0, 0, court * 0.38, 32), 0.26, dug);
    out.round(0, 0, 0.2, 0.4, court * 0.22, court * 0.22, STUCCO, 28).disc(0, 0, 0.4, court * 0.21, S.grass, 28);
  };
  if (look === 'ruin' || look === 'floor') {
    out.box(0, 0, width, depth, -4, 0.3, RUBBLE, S.grass);
    if (look === 'floor') return;
    ragged(out, rectangle(0, 0, w, d), 0, 1.4, SHELL, 1, seed, true, { foot: -2, part: 5 });
    ragged(out, rectangle(0, 0, court + 9, court + 9), 0, 1.2, SHELL, 0.8, seed + 1, true, { foot: -2, part: 4 });
    if (pool) water(S.grass);
    // The bases of the columns that stood around it, and here and there a drum.
    const random = dice(seed);
    for (let i = 0; i < 34; i++) for (const flip of [-1, 1]) {
      const at = (i / 33 - 0.5);
      for (const [x, y] of [[at * (width - 1.6), flip * (depth / 2 - 0.8)], [flip * (width / 2 - 0.8), at * (depth - 1.6)]] as const) out.round(x, y, 0, random() < 0.12 ? 1.2 : 0.5, 0.5, 0.42, SHELL, 8);
    }
    return;
  }
  out.box(0, 0, width + 1, depth + 1, -4, 0.25, SHELL).box(0, 0, width, depth, 0, 0.5, SHELL);
  const [low, eaves] = [0.5, height * 0.76];
  const outer = rectangle(0, 0, w, d);
  const inner = rectangle(0, 0, court, court);
  const face = patterned(STUCCO, MATERIAL.windows, 4.4, eaves);
  outer.forEach((a, i) => out.wall(a, outer[(i + 1) % 4]!, low, eaves, face));
  // The Doric columns of the court, and the walls of the rooms behind them.
  const rooms = rectangle(0, 0, court + 8, court + 8);
  rooms.forEach((a, i) => out.wall(rooms[(i + 1) % 4]!, a, low, eaves, face));
  for (const flip of [-1, 1]) for (let i = 0; i < 12; i++) {
    const at = (i / 11 - 0.5) * court;
    pillar(out, at, (flip * court) / 2, low, eaves - 0.9, 0.42, STUCCO, 'doric', 8);
    if (i && i < 11) pillar(out, (flip * court) / 2, at, low, eaves - 0.9, 0.42, STUCCO, 'doric', 8);
  }
  for (const flip of [-1, 1]) {
    for (let i = 0; i < 34; i++) {
      const at = i / 33 - 0.5;
      pillar(out, at * (width - 1.2), flip * (depth / 2 - 0.6), low, eaves - 0.9, 0.34, STUCCO, 'ionic', 7);
      if (i && i < 33) pillar(out, flip * (width / 2 - 0.6), at * (depth - 1.2), low, eaves - 0.9, 0.34, STUCCO, 'ionic', 7);
    }
    out.box(0, flip * (depth / 2 - 0.6), width, 1, eaves - 0.5, eaves, STUCCO).box(flip * (width / 2 - 0.6), 0, 1, depth, eaves - 0.5, eaves, STUCCO);
    out.box(0, (flip * court) / 2, court + 1, 0.9, eaves - 0.5, eaves, STUCCO).box((flip * court) / 2, 0, 0.9, court + 1, eaves - 0.5, eaves, STUCCO);
  }
  // One roof runs around the court, with its ridge over the rooms.
  const ridge = rectangle(0, 0, (width + court) / 2, (depth + court) / 2);
  const [far, near] = [rectangle(0, 0, width + 0.8, depth + 0.8), rectangle(0, 0, court - 0.8, court - 0.8)];
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4;
    const up = (p: readonly [number, number], z: number) => [p[0], p[1], z] as const;
    out.quad(up(far[i]!, eaves), up(far[j]!, eaves), up(ridge[j]!, height), up(ridge[i]!, height), S.tiles).quad(up(near[j]!, eaves), up(near[i]!, eaves), up(ridge[i]!, height), up(ridge[j]!, height), S.tiles);
  }
  out.lid(inner, low + 0.02, pool ? S.grass : EARTH);
  if (!pool) return;
  const back = out.shift(0, 0, low);
  water(S.water);
  back();
}

/** The fountain house of Regilla: a half circle with two rows of statues above a basin, a long basin in front, and a little round temple at each end. */
function nymphaeum(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const r = width * 0.27;
  const cy = -depth / 2 + r * 0.55;
  const down = look !== 'whole';
  const back: readonly [number, number] = [180, 360];
  const top = down ? height * 0.16 : height;
  const wall = down ? BRICK : patterned(MARBLE, MATERIAL.blocks, 0, 0);
  out.round(0, cy, -4, top, r + 1.6, r + 1.6, down ? BRICK : SHELL, 24, back).round(0, cy, top, -1, r, r, wall, 24, back).round(0, cy, top, top, r + 1.6, r, down ? BRICK : MARBLE, 24, back);
  for (const side of [-1, 1]) out.box(side * (r + 0.8), cy + 0.2, 1.7, 1.2, -3, top, wall);
  // The upper basin in the half circle and the lower one before it.
  const water = down ? S.grass : S.water;
  out.disc(0, cy, down ? 0.4 : 1.9, r, water, 24);
  out.box(0, cy + 0.6, r * 2, 0.8, -2, down ? 0.8 : 2.2, down ? BRICK : MARBLE);
  const front = depth / 2 - 2.2;
  const long = width - 1;
  out.box(0, front, long, 4.4, -2, down ? 0.5 : 0.8, down ? BRICK : MARBLE).box(0, front, long - 1, 3.4, 0, down ? 0.52 : 0.82, water);
  if (down) return ragged(out, circle(0, cy, r + 1.2, 24).slice(12, 24), 0, height * 0.3, BRICK, 1.1, seed, false, { foot: -2, part: 2.5, gaps: 0.2 });
  for (let level = 0; level < 2; level++) {
    const low = 2.6 + level * (height - 3) * 0.48;
    const tall = (height - 3) * 0.4;
    for (let i = 0; i < 11; i++) {
      const a = Math.PI + ((i + 0.5) / 11) * Math.PI;
      const [x, y] = [Math.cos(a), Math.sin(a)];
      // The emperor's family below, that of Regilla and Herodes above.
      out.round(x * (r - 0.7), cy + y * (r - 0.7), low + 0.5, low + tall * 0.62, 0.42, 0.3, MARBLE, 7).round(x * (r - 0.7), cy + y * (r - 0.7), low + tall * 0.62, low + tall * 0.75, 0.2, 0.17, MARBLE, 7);
      out.box(x * (r - 0.02), cy + y * (r - 0.02), 1.2, 0.5, low + 0.3, low + tall * 0.86, { ...MARBLE, colour: [188, 176, 156] });
    }
    out.round(0, cy, low + tall, low + tall + 0.5, r - 1, r - 1, MARBLE, 24, back).round(0, cy, low + tall + 0.5, low + tall + 0.5, r, r - 1, MARBLE, 24, back);
  }
  out.round(0, cy, height, height + 0.5, r + 1.9, r + 1.9, MARBLE, 24, back).round(0, cy, height + 0.5, height + 1.6, r + 1.9, 0.1, PALE_TILES, 24, back);
  for (const side of [-1, 1]) {
    const x = side * (width / 2 - 2.4);
    out.round(x, front, 0, 1, 2.2, 2.2, MARBLE, 20).disc(x, front, 1, 2.2, MARBLE, 20);
    for (let i = 0; i < 8; i++) pillar(out, x + 1.8 * Math.cos((i * Math.PI) / 4), front + 1.8 * Math.sin((i * Math.PI) / 4), 1, 3.8, 0.2, MARBLE, 'corinthian', 7);
    out.round(x, front, 4.8, 5.5, 2.15, 2.15, MARBLE, 20).round(x, front, 5.5, 7, 2.4, 0.1, PALE_TILES, 20);
    out.round(x, front, 1, 2.8, 0.4, 0.28, MARBLE, 7).round(x, front, 2.8, 3.3, 0.2, 0.17, MARBLE, 7);
  }
  // Regilla's bull of marble stood between the two basins.
  out.box(0, cy + 1.4, 1.1, 2, 2.6, 3.5, MARBLE).box(0, cy + 2.7, 0.7, 0.9, 2.9, 3.8, MARBLE).box(0, cy + 1.6, 0.9, 1.8, 2.2, 2.6, MARBLE);
}

/** The temple of Zeus with the ceiling and the tiles over the inner room left off, so that the statue shows. */
function zeus(out: Solids, { width, depth, height }: Recipe): void {
  const step = 1.5;
  const high = 10.43;
  crepis(out, width, depth, step, POROS);
  const radius = high / 9.4;
  const [w, d] = [width - radius * 2.5, depth - radius * 2.5];
  const top = step + high;
  const beam = 3.2;
  for (let j = 0; j < 13; j++) for (let i = 0; i < 6; i++) if (j === 0 || j === 12 || i === 0 || i === 5) pillar(out, -w / 2 + (i * w) / 5, d / 2 - (j * d) / 12, step, high, radius, POROS, 'doric', 10);
  for (const end of [-1, 1]) out.box(0, (end * d) / 2, w + 2, 2.1, top, top + beam, POROS);
  for (const side of [-1, 1]) out.box((side * w) / 2, 0, 2.1, d + 2, top, top + beam, POROS);
  const [roomWide, roomDeep] = [15.5, 47];
  const room = rectangle(0, 0, roomWide, roomDeep);
  for (const [i, j] of [[1, 2], [2, 3], [3, 0]] as const) out.wall(room[i]!, room[j]!, step, top, POROS).wall(room[j]!, room[i]!, step, top, POROS);
  out.wall(room[0]!, room[1]!, step, top, POROS).wall(room[1]!, room[0]!, step, top, POROS);
  out.lid(rectangle(0, 0, roomWide, roomDeep), step + 0.05, { ...S.paving, colour: [120, 122, 128] });
  // Two storeys of columns on each side of the nave.
  for (const side of [-1, 1]) {
    for (let i = 0; i < 7; i++) {
      const y = 15 - i * 4.2;
      pillar(out, side * 3.6, y, step, 5.6, 0.62, POROS, 'doric', 8);
      pillar(out, side * 3.6, y, step + 6.1, 3.7, 0.45, POROS, 'doric', 8);
    }
    out.box(side * 3.6, 2.4, 1, 27, step + 5.6, step + 6.1, POROS);
  }
  // Zeus on his throne: gold for the robe, ivory for the skin, ebony for the throne, a Victory on his right hand and a sceptre in his left.
  const [y, foot] = [-10.5, step + 1.1];
  out.box(0, y + 0.8, 6.6, 9.9, step, foot, { ...S.marble, colour: [92, 98, 116] });
  const seat = foot + 4.6;
  const crown = foot + height;
  const EBONY: Surface = { ...S.wood, material: MATERIAL.plain, colour: [70, 52, 40] };
  for (const side of [-1, 1]) {
    for (const back of [-2.6, 1.2]) out.box(side * 2.4, y + back, 0.55, 0.55, foot, seat + (back < 0 ? 5.6 : 1.6), EBONY);
    out.box(side * 2.4, y - 0.7, 0.4, 3.8, seat + 1.3, seat + 1.7, EBONY);
    // The robe over knees and shins, and the feet on a stool.
    out.box(side * 0.95, y + 1.2, 1.55, 3.8, seat - 0.9, seat + 0.9, S.gold).round(side * 0.95, y + 2.7, foot + 0.9, seat, 0.62, 0.85, S.gold, 9).box(side * 0.95, y + 3.4, 0.8, 1.6, foot + 0.5, foot + 1, IVORY);
    // The arms, one with the sceptre and one held out.
    out.round(side * 1.75, y - 0.6, seat + 1.6, seat + 3.9, 0.42, 0.5, side > 0 ? S.gold : IVORY, 8);
    out.box(side * 2, y + 0.7, 0.75, 2.6, seat + 1.7, seat + 2.4, IVORY);
  }
  out.box(0, y - 2.7, 5, 0.4, foot, seat + 5.2, EBONY).box(0, y - 0.7, 4.8, 3.8, seat - 0.7, seat, EBONY).box(0, y + 3.4, 3.4, 2.2, foot, foot + 0.5, S.gold);
  out.round(0, y - 0.8, seat, seat + 2.4, 1.35, 1.2, IVORY, 12).round(0, y - 0.8, seat + 2.4, seat + 3.9, 1.2, 1.55, IVORY, 12).round(0, y - 0.8, seat + 3.9, seat + 4.4, 1.55, 0.5, IVORY, 12);
  out.round(0, y - 0.7, seat + 4.4, crown - 1.1, 0.55, 0.85, IVORY, 12).round(0, y - 0.7, crown - 1.1, crown, 0.95, 0.45, { ...S.gold, colour: [168, 128, 60] }, 12);
  out.round(2.7, y + 1.8, foot, crown - 0.3, 0.13, 0.13, S.gold, 7).box(2.7, y + 1.8, 0.7, 0.5, crown - 0.4, crown + 0.4, S.gold);
  out.round(-2, y + 2.1, seat + 2.4, seat + 3.7, 0.36, 0.22, S.gold, 7).round(-2, y + 2.1, seat + 3.7, seat + 4.2, 0.18, 0.14, IVORY, 7);
  for (const side of [-1, 1]) out.box(-2 + side * 0.5, y + 1.95, 0.5, 0.1, seat + 3, seat + 4.1, S.gold);
}

/**
 * A temple whose columns an earthquake threw down: the steps, low walls of the inner room, and a stump of every column, `side` of them along
 * each flank. With `posts` the drums lie in rows on the ground beside it, as they fell. `standing` columns stand on a corner.
 */
function fallen(out: Solids, { width, depth, height, side = 13, posts, standing = 0 }: Recipe, seed: number): void {
  const step = posts ? 1.5 : 1;
  crepis(out, width, depth, step, SHELL);
  const random = dice(seed + 11);
  const radius = height / (posts ? 9.4 : 8.6);
  const [w, d] = [width - radius * 2.5, depth - radius * 2.5];
  let left = standing;
  for (let j = 0; j < side; j++) for (let i = 0; i < 6; i++) {
    if (j && j < side - 1 && i && i < 5) continue;
    const [x, y] = [-w / 2 + (i * w) / 5, d / 2 - (j * d) / (side - 1)];
    if (i === 5 && left > 0) {
      left--;
      pillar(out, x, y, step, height, radius, SHELL, 'doric', 10);
      continue;
    }
    out.round(x, y, step, step + 0.5 + random() * height * 0.13, radius, radius * 0.98, SHELL, 12).disc(x, y, step + 0.5, radius * 0.98, SHELL, 12);
    if (!posts || random() < 0.25) continue;
    // The column fell outwards, and its drums lie one behind the other, each a little askew.
    const [ox, oy] = i === 0 ? [-1, 0] : i === 5 ? [1, 0] : [0, j ? -1 : 1];
    const lean = (random() - 0.5) * 0.3;
    const [dx, dy] = [ox * Math.cos(lean) - oy * Math.sin(lean), ox * Math.sin(lean) + oy * Math.cos(lean)];
    const count = 4 + Math.floor(random() * 4);
    for (let k = 0; k < count; k++) {
      const far = radius * 2.6 + k * 1.75;
      drum(out, x + dx * far, y + dy * far, Math.max(0.1, step - k * 0.6) * 0.5, dx, dy, radius * (1 - k * 0.025), 1.25, 0.25 + random() * 0.3);
    }
  }
  const room = rectangle(0, 0, w * 0.62, d * 0.78);
  ragged(out, room, step, step + (posts ? 1.4 : 1.9), SHELL, 1.2, seed, true, { foot: 0, part: 4 });
}

/** A drum of a column on its side, `long` along the direction dx, dy, sunk by `lean` towards one end. */
function drum(out: Solids, x: number, y: number, z: number, dx: number, dy: number, r: number, long: number, lean: number): void {
  const ring = (end: number) => Array.from({ length: 10 }, (_, i) => {
    const a = (i * Math.PI) / 5;
    return [x + dx * end * long * 0.5 - dy * Math.cos(a) * r, y + dy * end * long * 0.5 + dx * Math.cos(a) * r, z + r * (0.9 + Math.sin(a)) + end * lean] as const;
  });
  const [a, b] = [ring(-1), ring(1)];
  for (let i = 0; i < 10; i++) {
    const j = (i + 1) % 10;
    out.quad(a[i]!, a[j]!, b[j]!, b[i]!, SHELL).quad(b[i]!, b[j]!, a[j]!, a[i]!, SHELL);
    if (i && i < 9) for (const face of [a, b]) out.triangle(face[0]!, face[i]!, face[j]!, SHELL).triangle(face[i]!, face[0]!, face[j]!, SHELL);
  }
}

/** A winged Victory who comes down through the air with her robe blown back, on a pillar with three sides. */
function victory(out: Solids, { width, height }: Recipe, look: Look): void {
  const side = (at: number, r: number): [number, number][] => [90, 210, 330].map((a): [number, number] => [Math.cos(((a + at) * Math.PI) / 180) * r, Math.sin(((a + at) * Math.PI) / 180) * r]);
  const r = width / 2;
  out.prism(side(0, r * 1.35), -3, 0.5, SHELL);
  const under = look === 'whole' ? height - 2.9 : Math.min(1.8, height * 0.2);
  out.prism(side(0, r), 0.5, under, patterned(MARBLE, MATERIAL.blocks, 0, 0));
  if (look !== 'whole') return;
  for (const z of [under * 0.45, under - 0.35]) out.prism(side(0, r * 1.12), z, z + 0.35, MARBLE);
  out.round(0, 0, under, under + 0.7, 0.5, 0.3, MARBLE, 8).round(0, 0.12, under + 0.7, under + 1.7, 0.36, 0.3, MARBLE, 8).round(0, 0.2, under + 1.7, under + 2.25, 0.3, 0.36, MARBLE, 8);
  out.round(0, 0.24, under + 2.3, under + 2.9, 0.17, 0.14, MARBLE, 8).box(0, -0.6, 1.1, 0.7, under + 0.2, under + 1.7, MARBLE);
  for (const flank of [-1, 1]) {
    out.quad([flank * 0.2, -0.1, under + 1.6], [flank * 1.5, -0.9, under + 2.4], [flank * 1.35, -1, under + 3.3], [flank * 0.2, -0.1, under + 2.3], MARBLE);
    out.quad([flank * 1.5, -0.9, under + 2.4], [flank * 0.2, -0.1, under + 1.6], [flank * 0.2, -0.1, under + 2.3], [flank * 1.35, -1, under + 3.3], MARBLE);
  }
}

/** The one pillar that was left of the house of a king of legend, bound with iron, under a small roof on four columns. */
function oenomaus(out: Solids, { width, depth, height }: Recipe, look: Look): void {
  out.box(0, 0, width + 0.8, depth + 0.8, -2, 0.3, SHELL);
  if (look !== 'whole') return;
  for (const x of [-1, 1]) for (const y of [-1, 1]) pillar(out, (x * width) / 2, (y * depth) / 2, 0.3, height * 0.66, 0.24, STUCCO, 'doric', 8);
  out.box(0, 0, width + 0.7, depth + 0.7, height * 0.66 + 0.3, height * 0.78, STUCCO).gable(0, 0, width + 0.7, depth + 0.7, height * 0.78, height * 0.22, S.tiles, STUCCO, 0.3);
  out.round(0, 0, 0.3, height * 0.6, 0.3, 0.26, S.dark, 8);
  for (const z of [0.9, 1.8, 2.6]) out.round(0, 0, z, z + 0.12, 0.34, 0.34, { ...S.iron, material: MATERIAL.plain }, 8);
}

/** A house of mud brick on footings of field stone, with a round end at the back and a porch at the front, under thatch. */
function apsidal(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const r = width / 2;
  const back = -depth / 2 + r;
  const ring: [number, number][] = [...Array.from({ length: 9 }, (_, i): [number, number] => [r * Math.cos(Math.PI + (i * Math.PI) / 8), back + r * Math.sin(Math.PI + (i * Math.PI) / 8)]), [r, depth / 2], [-r, depth / 2]];
  if (look !== 'whole') return ragged(out, ring, 0, 0.6, RUBBLE, 0.5, seed, true, { foot: -1, part: 1.6, least: 0.4 });
  const wall = height * 0.52;
  out.prism(ring.map(([x, y]) => [x * 1.04, y * 1.02] as [number, number]), -1.5, 0.5, RUBBLE).prism(ring, 0.5, wall, MUD);
  out.box(0, depth / 2 + 0.02, 1.1, 0.1, 0.1, wall * 0.85, S.dark);
  out.gable(0, (back + depth / 2) / 2, width, depth / 2 - back, wall, height - wall, THATCH, MUD, 0.45).round(0, back, wall, height, r + 0.45, 0.05, THATCH, 14, [180, 360]);
}

/** Tents, booths and shelters of boughs, each given by the pipeline as x, y and height of its place, its size, its turn and its kind. */
function camp(out: Solids, { tents = [] }: Recipe): void {
  for (const [x, y, z, size, turn, kind] of tents) {
    const [c, s] = [Math.cos((turn * Math.PI) / 180), Math.sin((turn * Math.PI) / 180)];
    const at = (px: number, py: number, pz: number) => [x + px * c - py * s, y + px * s + py * c, z + pz] as const;
    const both = (a: ReturnType<typeof at>, b: ReturnType<typeof at>, e: ReturnType<typeof at>, d: ReturnType<typeof at>, stuff: Surface) => out.quad(a, b, e, d, stuff).quad(b, a, d, e, stuff);
    const [w, d] = [size / 2, size * (kind === 1 ? 0.4 : 0.62)];
    const cloth = CLOTHS[Math.abs(Math.round(x * 3 + y)) % CLOTHS.length]!;
    if (kind === 1) {
      // A trader's booth: a flat awning over a table.
      both(at(-w, -d, 2.1), at(w, -d, 2.1), at(w, d, 2.5), at(-w, d, 2.5), cloth);
      both(at(-w, -d, 0), at(w, -d, 0), at(w, -d, 2.1), at(-w, -d, 2.1), cloth);
      both(at(-w * 0.8, d * 0.6, 0.1), at(w * 0.8, d * 0.6, 0.1), at(w * 0.8, d * 0.6, 0.9), at(-w * 0.8, d * 0.6, 0.9), S.wood);
      continue;
    }
    // A ridge tent, or a shelter of boughs.
    const stuff = kind === 2 ? THATCH : cloth;
    const rise = size * (kind === 2 ? 0.42 : 0.55);
    for (const flank of [-1, 1]) both(at(flank * w, -d, 0), at(flank * w, d, 0), at(0, d, rise), at(0, -d, rise), stuff);
    out.triangle(at(-w, -d, 0), at(w, -d, 0), at(0, -d, rise), stuff).triangle(at(w, -d, 0), at(-w, -d, 0), at(0, -d, rise), stuff);
    out.triangle(at(-w, d, 0), at(w, d, 0), at(0, d, rise), S.dark).triangle(at(w, d, 0), at(-w, d, 0), at(0, d, rise), S.dark);
  }
}
