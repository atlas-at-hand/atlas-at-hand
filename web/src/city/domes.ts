// Solids for the buildings of Constantinople: churches and mosques under domes, minarets, castles, forums and hanging
// bridges. landmarks.ts calls them. Sizes are those of the recipe in content/constantinople/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { circle, rectangle, type Solids } from './solids';
import { loft } from './london';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The grey limestone of the sultans' mosques, and the bands of brick and stone of the emperors' builders. */
const LIMESTONE: Surface = { ...S.plaster, colour: [206, 200, 184] };
const BANDED = S.banded;
/** A gilded finial. */
const finial = (out: Solids, x: number, y: number, low: number, high: number) => out.round(x, y, low, low + high, high * 0.09, high * 0.03, S.bronze, 5);

/** A slim tower with galleries, under a pointed cap of lead. */
export function minaret(out: Solids, x: number, y: number, height: number, galleries: number, stone: Surface = LIMESTONE): void {
  const r = Math.min(2.1, Math.max(1, height / 34));
  const cap = height * 0.15;
  const [foot, top] = [Math.min(height * 0.2, 12), height - cap];
  out.box(x, y, r * 2.7, r * 2.7, -3, foot * 0.8, stone);
  out.round(x, y, foot * 0.8, foot, r * 1.5, r, stone, 8);
  out.round(x, y, foot, top, r, r * 0.86, stone, 12);
  for (let i = 0; i < galleries; i++) {
    const z = foot + ((top - foot) * (i + 1.2)) / (galleries + 0.75);
    out.round(x, y, z - r * 1.1, z, r * 0.95, r * 1.75, stone, 12).round(x, y, z, z + 1.1, r * 1.75, r * 1.75, stone, 12).disc(x, y, z + 0.1, r * 1.75, stone, 12);
  }
  out.round(x, y, top, height, r * 1.02, 0.05, S.lead, 12);
  finial(out, x, y, height - 0.3, Math.max(1.4, height * 0.035));
}

/** A row of small domes over a hall of arches, from one end to the other. */
function porch(out: Solids, x: number, y: number, width: number, depth: number, height: number, stone: Surface): void {
  out.box(x, y, width, depth, -3, height, patterned(stone, MATERIAL.arcade, Math.min(width, depth) * 0.95, height), S.lead);
  const across = width > depth;
  const [long, r] = [Math.max(width, depth), Math.min(width, depth) * 0.42];
  const count = Math.max(1, Math.round(long / (r * 2.4)));
  for (let i = 0; i < count; i++) {
    const at = ((i + 0.5) / count - 0.5) * long;
    out.dome(across ? x + at : x, across ? y : y + at, height, r, r * 0.75, S.lead, { sides: 10, rings: 3 });
  }
}

/** A mosque: a hall under one great dome, half domes beside it, a court in front, and minarets. The front is where one enters. */
export function mosque(out: Solids, shape: Of<'mosque'>): void {
  const { width, depth, height, dome, top, halves = 0, court, minarets = [], colour } = shape;
  const stone = colour === 'brick' ? BANDED : colour === 'white' ? { ...S.marble } : LIMESTONE;
  const large = dome > 14;
  const sides = large ? 28 : 16;
  const [r, rise] = [dome / 2, dome * 0.4];
  const drum = dome * 0.13;
  const tip = Math.max(1.2, dome * 0.1);
  const cube = dome * 1.07;
  // Where the round part begins.
  const high = Math.max(height, top - tip - rise - drum);
  const wall = patterned(stone, MATERIAL.windows, large ? 5 : 3.6, height / (large ? 3 : 2));
  out.box(0, 0, width, depth, -4, height, wall, S.lead);
  out.box(0, 0, cube, cube, height - 0.5, high, patterned(stone, MATERIAL.windows, dome / 6, Math.max(2, (high - height) / 2)), S.lead);
  const places = [[0, -1], [0, 1], [1, 0], [-1, 0]].slice(0, halves === 4 ? 4 : halves) as [number, number][];
  for (const [dx, dy] of places) {
    const low = Math.max(height, high - dome * 0.37);
    const [x, y] = [(dx * cube) / 2, (dy * cube) / 2];
    out.round(x, y, height - 0.5, low, r * 0.97, r * 0.97, wall, sides);
    out.dome(x, y, low, r * 0.97, dome * 0.35, S.lead, { sides, rings: 5 });
  }
  // Smaller domes in the corners, and weights over the piers.
  const beside = Math.min(width, depth) / 2 - cube / 2;
  for (const dx of [-1, 1]) {
    for (const dy of [-1, 1]) {
      if (beside > 3.2) {
        const c = Math.min(beside, 14) * 0.42;
        const [x, y] = [dx * (width / 2 - beside / 2), dy * (depth / 2 - beside / 2)];
        out.round(x, y, height - 0.5, height + c * 0.5, c, c, stone, 14).dome(x, y, height + c * 0.5, c, c * 0.8, S.lead, { sides: 14, rings: 4 });
      }
      if (large) {
        const [x, y, t] = [(dx * cube) / 2, (dy * cube) / 2, dome * 0.065];
        out.round(x, y, height, high + drum * 0.8, t, t, stone, 8).round(x, y, high + drum * 0.8, high + drum * 0.8 + t * 1.8, t * 1.1, 0.1, S.lead, 8);
      }
    }
  }
  out.round(0, 0, high, high + drum, r * 1.02, r * 1.02, patterned(stone, MATERIAL.windows, (Math.PI * dome) / (large ? 24 : 12), drum * 1.15), sides);
  out.dome(0, 0, high + drum, r, rise, S.lead, { sides, rings: 7 });
  finial(out, 0, 0, high + drum + rise - 0.2, tip);

  const hall = court ? Math.min(8.5, court[0] * 0.14) : 0;
  if (court) {
    const [w, d] = court;
    const y = depth / 2 + d / 2;
    const roof = Math.min(height * 0.62, 12);
    out.lid(rectangle(0, y, w, d), 0.4, S.paving);
    porch(out, 0, depth / 2 + hall / 2, w, hall, roof * 1.15, stone);
    porch(out, 0, depth / 2 + d - hall / 2, w, hall, roof, stone);
    for (const side of [-1, 1]) porch(out, side * (w / 2 - hall / 2), y, hall, d - 2 * hall, roof, stone);
    // The gate, and the fountain in the middle.
    out.box(0, depth / 2 + d + 0.5, hall * 1.1, 4, -3, roof * 1.5, stone);
    out.round(0, y, 0, 4.5, 4, 4, patterned(stone, MATERIAL.colonnade, 3, 4), 8).round(0, y, 4.5, 6.8, 4.6, 0.2, S.lead, 8);
  } else {
    const deep = Math.max(3.5, Math.min(7, width * 0.2));
    porch(out, 0, depth / 2 + deep / 2, width, deep, Math.min(height * 0.7, 8), stone);
  }
  for (const { at: [x, y], height: tall, galleries } of minarets) minaret(out, x, y, tall, galleries ?? 1, stone);
}

/** Hagia Sophia: a wide low dome on forty windows, half domes before and behind it, and heavy buttresses beside them. */
export function sophia(out: Solids, { width, depth, height, minarets = [] }: Of<'sophia'>): void {
  const face = { ...S.plaster, colour: minarets.length > 2 ? [205, 150, 124] : [212, 178, 148] } as Surface;
  const wall = patterned(face, MATERIAL.windows, 6, 7);
  const [dome, cube] = [31.5, 37];
  const springs = height - 15;
  out.box(0, 0, width, depth, -4, 22, wall, S.lead);
  // The roof over the galleries steps up to the great arches.
  out.box(0, 0, width * 0.86, cube, 21, 27, wall, S.lead);
  out.box(0, 0, cube, cube, 21, springs, patterned(face, MATERIAL.windows, 5.2, 5), S.lead);
  for (const dy of [-1, 1]) {
    // Towards the front and the apse, each half dome stands on smaller ones.
    out.round(0, (dy * cube) / 2, 21, springs - 11, 15.6, 15.6, wall, 28).dome(0, (dy * cube) / 2, springs - 11, 15.6, 11.5, S.lead, { sides: 28, rings: 6 });
    for (const dx of [-1, 1]) {
      const [x, y] = [dx * 12.5, dy * (cube / 2 + 8.5)];
      out.round(x, y, 14, 25, 7, 7, wall, 18).dome(x, y, 25, 7, 5.5, S.lead, { sides: 18, rings: 4 });
      // The buttresses.
      out.box(dx * (cube / 2 + 9), dy * 13.5, 19, 8, -4, springs - 3, patterned(face, MATERIAL.windows, 8, 9), S.lead);
    }
  }
  out.round(0, -depth / 2, -4, 20, 8, 8, wall, 12, [180, 360]).dome(0, -depth / 2, 20, 8, 5, S.lead, { sides: 12, rings: 3, range: [180, 360] });
  out.round(0, 0, springs, springs + 5, dome / 2 + 1.8, dome / 2 + 1, patterned(face, MATERIAL.windows, (Math.PI * dome) / 40, 4.6), 40);
  out.dome(0, 0, springs + 4.6, dome / 2 + 0.6, 10.4, S.lead, { sides: 40, rings: 8 });
  finial(out, 0, 0, height - 0.5, 3.5);
  // The two porches across the front.
  out.box(0, depth / 2 + 4.5, width * 0.9, 9, -4, 15, wall, S.lead);
  for (const { at: [x, y], height: tall, galleries } of minarets) minaret(out, x, y, tall, galleries ?? 1, x < 0 && y < 0 ? { ...S.brick, colour: [184, 116, 88] } : LIMESTONE);
}

/** A church with a dome over the crossing of two vaults, as built from the 9th century on. The apses are at the back. */
export function crossed(out: Solids, { width, depth, height, dome, top, domes = 1, minaret: added }: Of<'crossed'>): void {
  const wall = patterned(BANDED, MATERIAL.bands, 3.4, height * 0.5);
  const roof = S.tiles;
  const low = height * 0.72;
  out.box(0, 0, width, depth, -3, low, wall, roof);
  const arm = Math.max(dome * 1.15, Math.min(width, depth) * 0.36);
  out.box(0, 0, arm, depth, low, height * 0.9, wall, null).gable(0, 0, arm, depth, height * 0.9, height * 0.1, roof, BANDED, 0.2);
  out.box(0, 0, width, arm, low, height * 0.9, wall, null).gableAcross(0, 0, width, arm, height * 0.9, height * 0.1, roof, BANDED, 0.2);
  for (const x of [-1, 0, 1]) {
    const r = x === 0 ? arm * 0.42 : Math.max(1.2, (width - arm) * 0.16);
    const at = x * (arm / 2 + (width - arm) / 4);
    out.round(at, -depth / 2, -3, low * (x === 0 ? 1.05 : 0.85), r, r, wall, 8, [180, 360]).round(at, -depth / 2, low * (x === 0 ? 1.05 : 0.85), low * (x === 0 ? 1.25 : 1), r * 1.05, 0.1, roof, 8, [180, 360]);
  }
  const rise = (x: number, y: number, across: number, peak: number) => {
    const r = across / 2;
    const drum = Math.max(height * 0.9, peak - r * 0.95);
    out.round(x, y, height * 0.7, drum, r * 1.04, r * 1.04, patterned(BANDED, MATERIAL.bands, (Math.PI * across) / 8, (drum - height * 0.7) * 0.9), 12);
    out.dome(x, y, drum, r * 1.12, peak - drum, roof, { sides: 16, rings: 4 });
  };
  rise(0, 0, dome, top);
  // More domes stand over the arms of the cross, or over the porch.
  const spots: [number, number][] = [[0, depth * 0.36], [0, -depth * 0.33], [width * 0.35, 0], [-width * 0.35, 0]];
  for (const [x, y] of spots.slice(0, domes - 1)) rise(x, y, dome * 0.82, top * 0.93);
  if (added) minaret(out, width / 2 + 1.6, depth / 2 - 2, added, 1, LIMESTONE);
}

/** A round square with two storeys of columns around it, or an open court of the same kind. */
export function forum(out: Solids, { diameter, height }: Of<'forum'>): void {
  const r = diameter / 2;
  const deep = 9;
  const row = patterned(S.marble, MATERIAL.colonnade, 4.4, height * 0.46);
  out.disc(0, 0, 0.4, r - deep, { ...S.paving, colour: [216, 208, 192] }, 48);
  // Streets come in at two sides.
  for (const [from, to] of [[12, 168], [192, 348]] as const) {
    out.round(0, 0, -3, height, r, r, S.plaster, 30, [from, to]).round(0, 0, 0, height, r - deep, r - deep, row, 30, [from, to]);
    out.round(0, 0, height, height, r, r - deep, S.paving, 30, [from, to]);
  }
  for (const side of [0, 180]) {
    const angle = (side * Math.PI) / 180;
    const x = Math.cos(angle) * (r - deep / 2);
    for (const y of [-1, 1]) out.box(x, y * 8.5, deep, 6, -3, height * 1.2, S.marble);
    out.box(x, 0, deep, 11.5, height * 0.8, height * 1.2, S.marble);
  }
}

/** A round tower with a pointed cap, a flat top or a small dome. */
export function spire(out: Solids, { diameter, height, cap, tiled, stone, galleries = 0, storey = 8 }: Of<'spire'>): void {
  const r = diameter / 2;
  const base = { stone: LIMESTONE, white: S.marble, concrete: S.concrete, banded: BANDED, red: { ...S.brick, colour: [176, 64, 52] } as Surface }[stone ?? 'stone'];
  const wall = patterned(base, stone === 'concrete' ? MATERIAL.flats : MATERIAL.windows, Math.max(2.5, r * 0.8), storey);
  const top = cap === 'none' ? height : height - diameter * (cap === 'cone' ? 0.85 : 0.4);
  const sides = 24;
  out.round(0, 0, -4, top, r, stone === 'concrete' ? r * 0.62 : r * 0.95, wall, sides);
  for (let i = 0; i < galleries; i++) {
    const z = top * (1 - i * 0.13);
    out.round(0, 0, z - 2.6, z - 1.2, r * 0.95, r * 1.14, base, sides).round(0, 0, z - 1.2, z, r * 1.14, r * 1.14, patterned(base, MATERIAL.arcade, r * 0.45, 2.6), sides).disc(0, 0, z, r * 1.14, S.lead, sides);
  }
  if (cap === 'cone') out.round(0, 0, top, height, r * (tiled ? 1.06 : 0.98), 0.1, tiled ? S.tiles : S.lead, sides);
  else if (cap === 'dome') out.dome(0, 0, top, r * 0.98, height - top, S.lead, { sides, rings: 5 });
  else out.disc(0, 0, top, r, S.paving, sides);
  if (cap !== 'none') finial(out, 0, 0, height - 0.3, Math.max(1.5, height * 0.05));
}

/**
 * Round towers, or square ones, with walls from each to the next. The towers stand east and north of the place, and a square
 * tower's sides run along the two walls it joins, or halfway between their directions where they meet at another angle.
 */
export function fort(out: Solids, { towers, wall, cones, light, square, brick }: Of<'fort'>): void {
  const stone = brick ? { ...S.brick, colour: [184, 122, 92] as const } : patterned(light ? S.travertine : S.tuff, MATERIAL.blocks, 0, 0);
  towers.forEach(([x, y, diameter, height], i) => {
    const [nx, ny] = towers[(i + 1) % towers.length]!;
    const length = Math.hypot(nx - x, ny - y);
    const [sx, sy] = [(-(ny - y) / length) * 2, ((nx - x) / length) * 2];
    // The ground can rise between two towers, so the walls go down far enough.
    out.prism([[x - sx, y - sy], [nx - sx, ny - sy], [nx + sx, ny + sy], [x + sx, y + sy]], -25, wall, stone);
    if (square) {
      // A square looks the same every quarter turn, so the walls' directions are averaged four times over.
      const [px, py] = towers[(i + towers.length - 1) % towers.length]!;
      const angles = [Math.atan2(y - py, x - px), Math.atan2(ny - y, nx - x)];
      const along = Math.atan2(angles.reduce((sum, a) => sum + Math.sin(4 * a), 0), angles.reduce((sum, a) => sum + Math.cos(4 * a), 0)) / 4;
      const [sin, cos] = [Math.sin(along), Math.cos(along)];
      out.prism(rectangle(0, 0, diameter, diameter).map(([a, b]) => [x + a * cos - b * sin, y + a * sin + b * cos] as const), -25, height, stone, S.paving);
    } else out.round(x, y, -25, height, diameter / 2, diameter / 2, stone, 16).disc(x, y, height, diameter / 2, brick ? stone : S.paving, 16);
    if (cones) out.round(x, y, height, height + diameter * 0.8, diameter * 0.46, 0.1, S.lead, 16);
  });
}

/** An open reservoir: thick walls around water, or around a garden once it was dry. */
export function basin(out: Solids, { width, depth, height, dry }: Of<'basin'>): void {
  const ring = rectangle(0, 0, width, depth);
  // The walls are 5 metres thick, and thinner around a fountain.
  const thick = Math.min(5, Math.min(width, depth) / 4);
  const inner = rectangle(0, 0, width - 2 * thick, depth - 2 * thick);
  ring.forEach((from, i) => {
    const j = (i + 1) % 4;
    out.wall(from, ring[j]!, -4, height, BANDED).wall(inner[j]!, inner[i]!, -1, height, BANDED);
    out.quad([...from, height], [...ring[j]!, height], [...inner[j]!, height], [...inner[i]!, height], S.travertine);
  });
  out.lid(inner, dry ? 0.5 : height * 0.75, dry ? S.grass : S.water);
}

/** A bridge that hangs from two towers. Its front looks along it, and heights count from the water. */
export function hanging(out: Solids, { length, side, width, deck, height, leaning, red, stayed, stone }: Of<'hanging'>): void {
  const steel: Surface = { ...S.concrete, material: MATERIAL.plain, colour: red ? [168, 70, 52] : stone ? [190, 182, 164] : [176, 182, 186] };
  const road = { ...S.paving, colour: [112, 112, 114] } as Surface;
  out.box(0, 0, width, length + side * 2, deck - 3, deck, steel, road);
  for (const end of [-1, 1]) {
    const y = (end * length) / 2;
    if (stone) {
      // Three piers of granite carry the top of the tower over two pointed arches.
      const granite = patterned({ ...S.granite, colour: [184, 170, 150] }, MATERIAL.blocks, 0, 0);
      const spring = deck + (height - deck) * 0.45;
      const arch = deck + (height - deck) * 0.7;
      for (const x of [-1, 0, 1]) out.box(x * (width / 2 + 1), y, x ? 8 : 6, 18, -8, arch, granite);
      for (const x of [-1, 1]) loft(out, [[spring, rectangle(x * width * 0.25, y, width / 2 - 4, 18)], [arch, rectangle(x * width * 0.25, y, 1, 18)]], granite);
      out.box(0, y, width + 10, 18, arch, height, granite, S.paving);
    } else {
      for (const x of [-1, 1]) out.box(x * (width / 2 + 2), y, 5, 6, -8, height, steel);
      for (const z of [deck - 8, deck + (height - deck) * 0.5, height - 6]) out.box(0, y, width + 4, 4.5, z, z + 5, steel);
    }
    // Piers under the ends of the road.
    for (let i = 1; i <= Math.floor(side / 55); i++) out.box(0, end * (length / 2 + i * 50), width * 0.6, 3, -8, deck - 3, steel);
  }
  const cable = (x: number, from: readonly [number, number], to: readonly [number, number], thick: number) => {
    const [a, b] = [from, to];
    const half = thick / 2;
    for (const [dx, dz] of [[half, 0], [0, half]] as const) {
      out.quad([x - dx, a[0], a[1] - dz], [x + dx, a[0], a[1] + dz], [x + dx, b[0], b[1] + dz], [x - dx, b[0], b[1] - dz], steel);
    }
  };
  if (stayed) {
    // Cable-stayed: from high on each tower, straight cables in fans down to the deck over the main span and the side span.
    const fan = 12;
    for (const end of [-1, 1]) {
      const y = (end * length) / 2;
      for (const x of [-width / 2 - 1, width / 2 + 1]) {
        for (let k = 1; k <= fan; k++) {
          const top = height - 4 - (fan - k) * 2.4;
          cable(x, [y, top], [y - end * (k / fan) * (length / 2 - 8), deck], 0.6);
          cable(x, [y, top], [y + end * (k / fan) * (side - 8), deck], 0.6);
        }
      }
    }
    return;
  }
  const sag = (y: number) => deck + 4 + (height - deck - 5) * (y / (length / 2)) ** 2;
  for (const x of [-width / 2 - 1, width / 2 + 1]) {
    const steps = 24;
    for (let i = 0; i < steps; i++) {
      const [a, b] = [i, i + 1].map((k) => (k / steps - 0.5) * length) as [number, number];
      cable(x, [a, sag(a)], [b, sag(b)], 1.3);
      // Hangers, upright or leaning in pairs.
      if (i > 0) cable(x, [a, sag(a)], [a + (leaning ? (i % 2 ? 9 : -9) : 0), deck], 0.5);
    }
    for (const end of [-1, 1]) cable(x, [(end * length) / 2, height - 1], [end * (length / 2 + side), deck], 1.3);
  }
}

/** A gate of three arches between two great square towers. The caller draws the arches. */
export function pylons(out: Solids, { width, height, tower }: Of<'gate'>): void {
  for (const side of [-1, 1]) out.box(side * (width / 2 + tower / 2), 0, tower, tower * 1.1, -3, height * 1.12, { ...S.marble, material: MATERIAL.blocks }, S.paving);
}

/** Small domes of lead in rows over a flat roof, where they fit inside its outline. */
export function domesOver(out: Solids, ring: readonly (readonly [number, number])[], low: number, step: number): void {
  const inside = (x: number, y: number) => {
    let odd = false;
    ring.forEach(([ax, ay], i) => {
      const [bx, by] = ring[(i + 1) % ring.length]!;
      if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) odd = !odd;
    });
    return odd;
  };
  // Rows run along the longest side.
  let [best, along] = [0, 0];
  ring.forEach(([ax, ay], i) => {
    const [bx, by] = ring[(i + 1) % ring.length]!;
    if (Math.hypot(bx - ax, by - ay) > best) [best, along] = [Math.hypot(bx - ax, by - ay), Math.atan2(by - ay, bx - ax)];
  });
  const [cos, sin] = [Math.cos(along), Math.sin(along)];
  const turned = ring.map(([x, y]) => [x * cos + y * sin, y * cos - x * sin] as const);
  const [x0, x1] = [Math.min(...turned.map((p) => p[0])), Math.max(...turned.map((p) => p[0]))];
  const [y0, y1] = [Math.min(...turned.map((p) => p[1])), Math.max(...turned.map((p) => p[1]))];
  const [columns, rows] = [Math.max(1, Math.round((x1 - x0) / step)), Math.max(1, Math.round((y1 - y0) / step))];
  for (let i = 0; i < columns; i++) {
    for (let j = 0; j < rows; j++) {
      const [u, v] = [x0 + ((i + 0.5) * (x1 - x0)) / columns, y0 + ((j + 0.5) * (y1 - y0)) / rows];
      const [x, y] = [u * cos - v * sin, u * sin + v * cos];
      const r = step * 0.4;
      if (circle(x, y, r * 0.9, 6).every(([px, py]) => inside(px, py))) out.dome(x, y, low, r, r * 0.7, S.lead, { sides: 8, rings: 2 });
    }
  }
}
