// Solids for the buildings of Delhi: the fluted tower of the Qutb, domed tombs on their platforms, mosques of the
// sultans and the Mughals with their courts and gates, open halls of columns, gates between towers, and the Lotus
// Temple. landmarks.ts calls them. Sizes are those of the recipe in content/delhi/landmarks.yaml.

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];
export type Stone = 'red' | 'grey' | 'white' | 'buff' | 'plaster';

/** Red sandstone from the quarries of Agra and Fatehpur Sikri, the grey quartzite of the Ridge under lime plaster, marble from Makrana, and buff sandstone. */
const COLOURS: Record<Stone, Colour> = { red: [178, 100, 74], grey: [170, 160, 142], white: [236, 231, 220], buff: [214, 180, 138], plaster: [222, 208, 180] };
const stoneOf = (colour: Stone = 'red', material: number = MATERIAL.blocks): Surface => ({ material: material as Surface['material'], colour: COLOURS[colour] });
const tinted = (base: Surface, colour: Colour): Surface => ({ ...base, colour });
const MARBLE: Surface = { material: MATERIAL.plain, colour: COLOURS.white };
const TERRACE: Surface = { ...S.paving, colour: [206, 190, 166] };

/** Points of a ring with `sides` corners, the first one at the back left like `rectangle`'s. */
function ring(sides: number, r: number, x = 0, y = 0): Flat[] {
  return circle(x, y, r / Math.cos(Math.PI / sides), sides).map(([px, py]) => {
    const turn = Math.PI / sides;
    const [dx, dy] = [px - x, py - y];
    return [x + dx * Math.cos(turn) - dy * Math.sin(turn), y + dx * Math.sin(turn) + dy * Math.cos(turn)] as Flat;
  });
}

/** A square with its corners cut off, as the great Mughal tombs are. */
function chamfered(side: number, cut: number): Flat[] {
  const [h, c] = [side / 2, side / 2 - cut];
  return [[-c, -h], [c, -h], [h, -c], [h, c], [c, h], [-c, h], [-h, c], [-h, -c]];
}

/** Walls around a ring, battered inwards by `lean` at the top, with a flat roof. */
function battered(out: Solids, points: readonly Flat[], low: number, high: number, lean: number, sides: Surface, top: Surface): void {
  const [cx, cy] = [points.reduce((s, p) => s + p[0], 0) / points.length, points.reduce((s, p) => s + p[1], 0) / points.length];
  const head = points.map(([x, y]): Flat => {
    const away = Math.hypot(x - cx, y - cy);
    return [x - ((x - cx) / away) * lean, y - ((y - cy) / away) * lean];
  });
  let along = 0;
  points.forEach((from, i) => {
    const j = (i + 1) % points.length;
    const length = Math.hypot(points[j]![0] - from[0], points[j]![1] - from[1]);
    const slope = Math.hypot(high - low, lean);
    out.quad([...from, low], [...points[j]!, low], [...head[j]!, high], [...head[i]!, high], sides, [[along, 0], [along + length, 0], [along + length, slope], [along, slope]]);
    along += length;
  });
  out.lid(head, high, top);
}

/** A small finial of gilded copper on a dome. */
function finial(out: Solids, x: number, y: number, z: number, tall: number, metal: Surface = S.gold): void {
  out.round(x, y, z - 0.1, z + tall * 0.3, tall * 0.08, tall * 0.12, metal, 6).round(x, y, z + tall * 0.3, z + tall * 0.45, tall * 0.12, tall * 0.05, metal, 6);
  out.round(x, y, z + tall * 0.45, z + tall, tall * 0.04, 0.02, metal, 5);
}

/** A dome on a drum. A Mughal one swells out over its foot and draws in to a neck under the finial; an older one is a half sphere. */
export function dome(out: Solids, x: number, y: number, low: number, diameter: number, top: number, { bulb = false, skin = MARBLE, drum = skin, sides = 24 }: { bulb?: boolean; skin?: Surface; drum?: Surface; sides?: number } = {}): void {
  const r = diameter / 2;
  const tall = top - low;
  const rise = bulb ? Math.min(diameter * 0.95, tall * 0.72) : Math.min(r * 1.05, tall * 0.78);
  const springs = top - rise;
  if (springs > low + 0.2) out.round(x, y, low, springs, r * 0.98, r * 0.98, patterned(drum, MATERIAL.arcade, Math.max(2, diameter / 5), Math.max(1.5, springs - low)), sides);
  if (bulb) {
    const curve: [number, number][] = [[0, 0.92], [0.1, 1.04], [0.24, 1.1], [0.4, 1.06], [0.56, 0.9], [0.7, 0.68], [0.82, 0.44], [0.92, 0.2], [1, 0.04]];
    curve.slice(1).forEach(([z1, r1], i) => {
      const [z0, r0] = curve[i]!;
      out.round(x, y, springs + rise * z0, springs + rise * z1, r * r0, r * r1, skin, sides);
    });
  } else out.dome(x, y, springs, r, rise, skin, { sides, rings: 6 });
  finial(out, x, y, top - 0.1, Math.max(1.2, diameter * 0.22));
}

/** A kiosk on four pillars under a small dome, the chhatri that Indian builders set on roofs and towers. */
export function chhatri(out: Solids, x: number, y: number, low: number, size: number, stone: Surface, skin: Surface = stone): void {
  const post = Math.max(0.3, size * 0.11);
  for (const [px, py] of rectangle(x, y, size * 0.8, size * 0.8)) out.box(px, py, post, post, low, low + size * 0.85, stone);
  out.box(x, y, size * 1.15, size * 1.15, low + size * 0.85, low + size * 0.95, stone);
  dome(out, x, y, low + size * 0.95, size * 0.82, low + size * 1.65, { bulb: true, skin, sides: 12 });
}

/** A parapet of small merlons along a ring. */
function crest(out: Solids, points: readonly Flat[], z: number, stone: Surface, step = 2.2): void {
  points.forEach((from, i) => {
    const to = points[(i + 1) % points.length]!;
    const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const [dx, dy] = [(to[0] - from[0]) / length, (to[1] - from[1]) / length];
    for (let at = step / 2; at < length; at += step) {
      const [a, b] = [[from[0] + dx * (at - step * 0.25), from[1] + dy * (at - step * 0.25)], [from[0] + dx * (at + step * 0.25), from[1] + dy * (at + step * 0.25)]] as [Flat, Flat];
      out.wall(a, b, z, z + 0.9, stone).wall(b, a, z, z + 0.9, stone);
    }
  });
}

/** A tall arched portal that stands out of a wall and over its top, the pishtaq: `x`, `y` its middle and `turn` 0 for one that looks along y. */
function portal(out: Solids, x: number, y: number, wide: number, high: number, deep: number, stone: Surface, across = false): void {
  const face = patterned(stone, MATERIAL.arcade, wide, high * 0.82);
  if (across) out.box(x, y, deep, wide, -2, high, face, stone);
  else out.box(x, y, wide, deep, -2, high, face, stone);
}

/** The Qutb Minar and its like: storeys that narrow upwards, fluted, with a balcony on carved brackets at the top of each. */
export function minar(out: Solids, { diameter, height, top, storeys, marble = 0, cupola = 0, rubble }: Of<'minar'>, look: Look): void {
  const [r0, r1] = [diameter / 2, top / 2];
  const radius = (z: number) => r0 + ((r1 - r0) * z) / height;
  if (rubble || look === 'ruin') {
    const stone = stoneOf('grey', MATERIAL.blocks);
    out.round(0, 0, -3, height, r0, radius(height), stone, 32).disc(0, 0, height, radius(height), tinted(stone, [150, 142, 128]), 32);
    return;
  }
  const weights = Array.from({ length: storeys }, (_, i) => 0.72 ** i);
  const sum = weights.reduce((a, b) => a + b, 0);
  let z = 0;
  weights.forEach((weight, i) => {
    const z1 = z + (height * weight) / sum;
    const white = i >= storeys - marble;
    const wall = white
      ? { material: MATERIAL.striped, colour: COLOURS.white, a: 4, b: Math.max(3, (z1 - z) / 3) } as Surface
      : { material: MATERIAL.colonnade, colour: COLOURS.red, a: Math.max(0.9, (Math.PI * radius(z) * 2) / 24), b: z1 - z } as Surface;
    out.round(0, 0, i === 0 ? -3 : z, z1 - (i + 1 < storeys ? 1.6 : 0), radius(z), radius(z1), wall, 32);
    if (i + 1 < storeys) {
      // The balcony on its brackets, and its railing.
      const r = radius(z1);
      out.round(0, 0, z1 - 1.6, z1, r, r + 1.5, tinted(stoneOf('red'), [150, 84, 62]), 32).disc(0, 0, z1, r + 1.5, TERRACE, 32);
      out.round(0, 0, z1, z1 + 1, r + 1.5, r + 1.5, patterned(stoneOf(white ? 'white' : 'red'), MATERIAL.openArcade, 0.8, 1), 32);
    }
    z = z1;
  });
  out.disc(0, 0, height, r1, TERRACE, 32);
  if (cupola) chhatri(out, 0, 0, height, cupola, stoneOf('red'));
}

/** A tomb under a dome on a platform: square, octagonal or a square with its corners cut, with arched portals, kiosks and corner towers. */
export function mausoleum(out: Solids, shape: Of<'mausoleum'>, look: Look): void {
  const { side, height, plan = 'square', dome: cap, plinth, chhatris = 0, verandah, colour = 'red', towers, sloped, minarets } = shape;
  const ruin = look === 'ruin';
  const base = stoneOf(colour, MATERIAL.blocks);
  const stone = ruin ? tinted(base, [Math.min(255, base.colour[0] - 14), base.colour[1] - 10, base.colour[2] - 6]) : base;
  const niches = patterned(stone, MATERIAL.recessed, Math.max(3, side / 9), Math.max(4, height * 0.45));
  let floor = 0;
  if (plinth) {
    const [wide, high] = plinth;
    out.box(0, 0, wide, wide, -3, high, patterned(stone, MATERIAL.arcade, 3.6, high * 0.85), TERRACE);
    floor = high;
  }
  const body = plan === 'octagon' ? ring(8, side / 2) : plan === 'chamfered' ? chamfered(side, side * 0.2) : rectangle(0, 0, side, side);
  if (verandah) {
    // An arcade around the octagon, lower than its walls, with a kiosk over each corner.
    const outer = ring(8, side / 2 + 4.5);
    out.prism(outer, floor - 2, floor + height * 0.42, patterned(stone, MATERIAL.openArcade, 3.2, height * 0.36), TERRACE);
    if (!ruin) for (const [x, y] of outer) chhatri(out, x * 0.94, y * 0.94, floor + height * 0.42, 3.2, stone);
  }
  if (sloped) battered(out, body, floor - 2, floor + height, height * 0.12, niches, TERRACE);
  else out.prism(body, floor - 2, floor + height, niches, TERRACE);
  if (plan !== 'octagon' && !sloped) {
    // A tall portal in the middle of each side.
    for (const [x, y, across] of [[0, side / 2, false], [0, -side / 2, false], [side / 2, 0, true], [-side / 2, 0, true]] as const) portal(out, x, y, side * 0.36, floor + height * 1.1, 1.6, stone, across);
  }
  crest(out, body, floor + height, stone);
  if (cap) {
    const skin = { white: MARBLE, red: stoneOf('red', MATERIAL.plain), grey: stoneOf('grey', MATERIAL.plain), gold: S.gold, plaster: stoneOf('plaster', MATERIAL.plain), blue: { material: MATERIAL.plain, colour: [92, 132, 150] } as Surface }[cap.surface ?? 'white'];
    dome(out, 0, 0, floor + height, cap.diameter, cap.top, { bulb: cap.bulb, skin, drum: stone, sides: 32 });
  }
  if (!ruin && chhatris > 0) {
    const corners = plan === 'octagon' ? ring(8, side * 0.36) : rectangle(0, 0, side * 0.62, side * 0.62);
    for (const [x, y] of corners) chhatri(out, x, y, floor + height, chhatris, stone);
  }
  if (towers) {
    for (const [x, y] of rectangle(0, 0, side, side)) {
      out.round(x, y, floor - 2, towers, 2.6, 2.3, patterned(stone, MATERIAL.recessed, 2.2, 5), 8);
      if (!ruin) chhatri(out, x, y, towers, 3.6, stone);
    }
  }
  if (minarets && plinth && !ruin) {
    // Minarets that stand apart from the tomb, at the corners of its platform, as at the Taj Mahal.
    const inset = plinth[0] / 2 - 4;
    for (const [x, y] of rectangle(0, 0, inset * 2, inset * 2)) tower(out, x, y, floor, minarets, stone);
  }
}

/** A round minaret of the Mughals that narrows upwards, with galleries and a kiosk on top. */
function tower(out: Solids, x: number, y: number, low: number, high: number, stone: Surface): void {
  const r = Math.min(3.6, Math.max(1.6, (high - low) / 16));
  const tall = high - low - r * 2.2;
  const striped = { material: MATERIAL.striped, colour: stone.colour, a: 2.5, b: 3.2 } as Surface;
  out.round(x, y, low - 2, low + tall, r, r * 0.72, striped, 16);
  for (const share of [0.36, 0.68, 1]) {
    const z = low + tall * share;
    const rr = r * (1 - 0.28 * share);
    out.round(x, y, z - 1, z, rr, rr + 0.9, stone, 16).disc(x, y, z, rr + 0.9, TERRACE, 16);
  }
  chhatri(out, x, y, low + tall, r * 1.7, stone, MARBLE);
}

/** A mosque with its prayer hall at the back, towards Mecca, behind a court with cloisters and gates, on a platform. */
export function masjid(out: Solids, shape: Of<'masjid'>, look: Look): void {
  const { width, depth, height, plinth = 0, hall: [hw, hd, hh], domes = 0, dome: cap, minarets, gates, colour = 'red', court = true, screen, corners } = shape;
  const stone = stoneOf(colour, MATERIAL.blocks);
  const ruin = look === 'ruin';
  const back = -depth / 2 + hd / 2;
  if (plinth) out.box(0, 0, width, depth, -3, plinth, patterned(stone, MATERIAL.arcade, 3.4, plinth * 0.85), TERRACE);
  const z = plinth;
  if (court) {
    const wing = 6;
    const outer = rectangle(0, 0, width, depth);
    if (ruin) {
      const random = dice(width * 13 + depth);
      outer.forEach((from, i) => {
        const to = outer[(i + 1) % 4]!;
        for (let k = 0; k < 10; k++) {
          if (random() < 0.35) continue;
          const spot = (t: number): Flat => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
          const [a, b] = [spot(k / 10), spot((k + 1) / 10)];
          out.wall(a, b, z - 2, z + height * (0.3 + random() * 0.6), stone).wall(b, a, z - 2, z + height * (0.3 + random() * 0.6), stone);
        }
      });
    } else {
      // Cloisters on the three sides that are not the hall's.
      for (const [x, y, w, d] of [[0, depth / 2 - wing / 2, width, wing], [-width / 2 + wing / 2, 0, wing, depth], [width / 2 - wing / 2, 0, wing, depth]] as const) {
        out.box(x, y, w, d, z - 1, z + height, patterned(stone, MATERIAL.arcade, 3.6, height * 0.85), TERRACE);
      }
      crest(out, outer, z + height, stone);
      const middle = (hd - wing) / 2;
      out.lid(rectangle(0, middle, width - 2 * wing, depth - hd - wing), z + 0.15, TERRACE);
      // The tank for washing in the middle of the court.
      const tank = Math.min(14, width * 0.12);
      out.box(0, middle, tank, tank, z, z + 0.4, MARBLE).lid(rectangle(0, middle, tank * 0.86, tank * 0.86), z + 0.42, S.water);
      if (gates) {
        for (const [x, y, across] of [[0, depth / 2, false], [-width / 2, 0, true], [width / 2, 0, true]] as const) {
          const wide = Math.min(gates * 1.1, (across ? depth : width) * 0.3);
          portal(out, x, y, wide, z + gates, wing + 4, stone, across);
          for (const side of [-1, 1]) chhatri(out, across ? x : x + side * wide * 0.42, across ? y + side * wide * 0.42 : y, z + gates, 2.6, stone, MARBLE);
        }
      }
      for (const [x, y] of rectangle(0, 0, width - 2, depth - 2)) if (!corners && (y > 0 || !minarets)) chhatri(out, x, y, z + height, 3.4, stone, MARBLE);
      if (corners) for (const [x, y] of rectangle(0, 0, width - 1, depth - 1)) tower(out, x, y, z, corners, stone);
    }
  }
  if (screen && court) {
    // A screen of great pointed arches before the hall, all that stands of it.
    out.box(0, back + hd / 2 + 1, hw, 2.4, z - 2, z + screen, patterned(stone, MATERIAL.openArcade, hw / 5, screen * 0.85), stone);
  }
  if (ruin && !shape.keep) return;
  // The prayer hall, its arched front, and the tall portal in its middle.
  const front = patterned(stone, MATERIAL.arcade, hw / Math.max(5, Math.round(hw / 7)), hh * 0.8);
  out.box(0, back, hw, hd, z - 2, z + hh, front, TERRACE);
  portal(out, 0, back + hd / 2, Math.min(hw * 0.26, hh * 1.1), z + hh * 1.32, 2.6, stone);
  crest(out, rectangle(0, back, hw, hd), z + hh, stone);
  if (cap && domes > 0) {
    const skin = cap.striped ? { material: MATERIAL.striped, colour: COLOURS.white, a: 2, b: 1.4 } as Surface : { white: MARBLE, red: stoneOf('red', MATERIAL.plain), grey: stoneOf('grey', MATERIAL.plain), gold: S.gold, plaster: stoneOf('plaster', MATERIAL.plain), blue: MARBLE }[cap.surface ?? 'white'];
    const gap = domes > 1 ? Math.min(hw * 0.34, (hw - cap.diameter) / (domes - 1)) : 0;
    for (let i = 0; i < domes; i++) {
      const x = (i - (domes - 1) / 2) * gap;
      const small = i === (domes - 1) / 2 ? 1 : 0.76;
      dome(out, x, back - hd * 0.05, z + hh, cap.diameter * small, z + hh + (cap.top - z - hh) * small, { bulb: cap.bulb, skin, drum: stone, sides: 24 });
    }
  }
  if (minarets) for (const side of [-1, 1]) tower(out, side * (hw / 2 - 1), back + hd / 2 - 1, z, minarets, stone);
}

/** An open hall of columns or arches under a flat roof, on a low platform, with kiosks at its corners. */
export function pavilion(out: Solids, { width, depth, height, colour = 'red', chhatris, open, domes = 0 }: Of<'pavilion'>, look: Look): void {
  const stone = stoneOf(colour, MATERIAL.blocks);
  const ruin = look === 'ruin';
  const body = rectangle(0, 0, width, depth);
  out.box(0, 0, width + 3, depth + 3, -3, 1.2, stone, TERRACE);
  if (ruin) {
    const random = dice(width * 7 + depth * 3);
    body.forEach((from, i) => {
      const to = body[(i + 1) % 4]!;
      for (let k = 0; k < 6; k++) {
        if (random() < 0.3) continue;
        const spot = (t: number): Flat => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
        out.wall(spot(k / 6), spot((k + 1) / 6), 0, height * (0.35 + random() * 0.55), stone).wall(spot((k + 1) / 6), spot(k / 6), 0, height * (0.35 + random() * 0.55), stone);
      }
    });
    return;
  }
  const face = patterned(stone, open ? MATERIAL.openArcade : MATERIAL.arcade, Math.max(3, Math.min(width, depth) / 5), height * 0.8);
  out.prism(body, 1, height, face, colour === 'white' ? MARBLE : TERRACE);
  // The deep eaves, the chhajja, that shade the walls.
  out.box(0, 0, width + 2, depth + 2, height - 0.5, height, tinted(stone, [stone.colour[0] - 20, stone.colour[1] - 16, stone.colour[2] - 12]));
  crest(out, body, height, stone, 1.6);
  if (chhatris) for (const [x, y] of rectangle(0, 0, width - 2, depth - 2)) chhatri(out, x, y, height, Math.min(4.6, Math.max(2.4, width / 9)), stone, colour === 'white' ? S.gold : MARBLE);
  for (let i = 0; i < domes; i++) dome(out, (i - (domes - 1) / 2) * (width / Math.max(domes, 1)), 0, height, Math.min(width / domes, depth) * 0.6, height + Math.min(width / domes, depth) * 0.66, { bulb: true, skin: MARBLE, drum: stone, sides: 16 });
}

/** A gate between two towers of eight sides, with a tall arch on both faces and kiosks over the towers. */
export function darwaza(out: Solids, { width, depth, height, towers, colour = 'red', chhatris = true }: Of<'darwaza'>, look: Look): void {
  const stone = stoneOf(colour, MATERIAL.blocks);
  const r = width * 0.17;
  const middle = width - 4 * r;
  const ruin = look === 'ruin';
  out.box(0, 0, middle + 2 * r, depth, -3, height * (ruin ? 0.7 : 1), patterned(stone, MATERIAL.arcade, middle, height * 0.78), TERRACE);
  crest(out, rectangle(0, 0, middle + 2 * r, depth), height * (ruin ? 0.7 : 1), stone);
  const high = towers ?? height * 1.1;
  for (const side of [-1, 1]) {
    for (const y of [depth / 2 - r, -depth / 2 + r]) {
      out.round(side * (width / 2 - r), y, -3, high * (ruin ? 0.7 : 1), r, r * 0.94, patterned(stone, MATERIAL.recessed, r, high * 0.3), 8).disc(side * (width / 2 - r), y, high * (ruin ? 0.7 : 1), r * 0.94, TERRACE, 8);
      if (chhatris && !ruin && y > 0) chhatri(out, side * (width / 2 - r), y, high, Math.min(r * 1.3, 5.5), stone, MARBLE);
    }
    out.box(side * (width / 2 - r), 0, 2 * r, Math.max(0.1, depth - 2 * r), -3, high * (ruin ? 0.7 : 1), stone, TERRACE);
  }
}

/** The Lotus Temple: three rings of nine petals of white marble around a hall, on a platform among nine pools. */
export function petals(out: Solids, { diameter, height }: Of<'petals'>): void {
  const R = diameter / 2;
  const skin: Surface = { material: MATERIAL.plain, colour: [242, 240, 234] };
  out.disc(0, 0, 0.8, R * 1.05, TERRACE, 36).round(0, 0, -2, 0.8, R * 1.05, R * 1.05, skin, 36);
  for (let i = 0; i < 9; i++) {
    const a = ((i + 0.5) / 9) * 2 * Math.PI;
    const [x, y] = [Math.cos(a) * R * 1.22, Math.sin(a) * R * 1.22];
    const pool = circle(x, y, R * 0.16, 12);
    out.prism(pool, -1, 0.6, skin, null).lid(pool, 0.4, S.water);
  }
  // Each petal is a curved shell: a spine from its foot to its tip, and a width that closes to a point.
  const petal = (angle: number, foot: number, tip: number, high: number, wide: number, outwards: number) => {
    const [ux, uy] = [Math.cos(angle), Math.sin(angle)];
    const [vx, vy] = [-uy, ux];
    const rows = 8, columns = 6;
    const spot = (t: number, s: number, inner: number): [number, number, number] => {
      const r = foot + (tip - foot) * t + outwards * Math.sin(Math.PI * t) - inner;
      const w = wide * Math.sin(Math.PI * Math.min(1, 0.12 + t * 0.95)) * (1 - t * 0.35);
      const back = -(Math.abs(s) ** 2) * w * 0.35;
      return [ux * (r + back) + vx * s * w, uy * (r + back) + vy * s * w, 0.8 + high * t];
    };
    for (let i = 0; i < rows; i++) {
      for (let k = 0; k < columns; k++) {
        const [t0, t1, s0, s1] = [i / rows, (i + 1) / rows, -1 + (2 * k) / columns, -1 + (2 * (k + 1)) / columns];
        out.quad(spot(t0, s0, 0), spot(t0, s1, 0), spot(t1, s1, 0), spot(t1, s0, 0), skin);
        out.quad(spot(t0, s1, 0.5), spot(t0, s0, 0.5), spot(t1, s0, 0.5), spot(t1, s1, 0.5), skin);
      }
    }
  };
  for (let i = 0; i < 9; i++) {
    const a = (i / 9) * 2 * Math.PI;
    const b = ((i + 0.5) / 9) * 2 * Math.PI;
    // The petals that open outwards over the doors, those that arch over the hall, and the inner ones that close at the top.
    petal(b, R * 0.72, R * 0.98, height * 0.36, R * 0.28, R * 0.08);
    petal(a, R * 0.62, R * 0.4, height * 0.68, R * 0.3, R * 0.12);
    petal(b, R * 0.36, R * 0.06, height, R * 0.2, R * 0.06);
  }
}
