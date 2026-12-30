// Solids for the buildings of Marseille that no other city has (marseillais): Notre-Dame de la Garde with its gilded Virgin, the cathedral
// of La Major in stripes of pale and green stone, the transporter bridge of 1905, the Unité d'habitation on its stilts, the Mucem behind
// its lace of concrete, the Villa Méditerranée that reaches out over its basin, the mirror roof by the harbour, and Palais Longchamp. landmarks.ts calls
// them. Sizes are those of the recipe in content/marseille/landmarks.yaml, and heights count from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import type { Point, Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'marseillais' }>;

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** Pale limestone in turn with green stone from near Florence. The shader makes the darker courses itself. */
const STRIPES = tone(MATERIAL.striped, [214, 206, 186], 5, 6);
const PALE = tone(MATERIAL.plain, [222, 214, 196]);
const ROCK = tone(MATERIAL.blocks, [206, 196, 174]);
const OPEN = tone(MATERIAL.arcade, [216, 206, 184], 3.4, 9);
const LEAD = tone(MATERIAL.plain, [150, 158, 158]);
const GOLD = tone(MATERIAL.plain, [224, 178, 72]);
const SHADE = tone(MATERIAL.plain, [58, 54, 50]);
const IRON = tone(MATERIAL.lattice, [96, 100, 104], 3, 3);
const CABLE = tone(MATERIAL.plain, [92, 94, 98]);
const CONCRETE = tone(MATERIAL.plain, [196, 188, 174]);
const FLATS = tone(MATERIAL.balconies, [198, 190, 176], 4, 2.8);
const LACE = tone(MATERIAL.lattice, [70, 68, 70], 2.2, 2.2);
const DARK = tone(MATERIAL.plain, [84, 82, 84]);
const GLASS = tone(MATERIAL.glass, [70, 88, 98]);
const WHITE = tone(MATERIAL.plain, [232, 230, 224]);
const WATER = tone(MATERIAL.water, [79, 127, 134]);
const MIRROR = tone(MATERIAL.glass, [178, 190, 198]);

/** A building of Marseille `width` across its front and `depth` deep. */
export function marseillais(out: Solids, shape: Recipe, look: Look): void {
  switch (shape.form) {
    case 'garde': return garde(out, shape);
    case 'major': return major(out, shape);
    case 'transporter': return transporter(out, shape, look);
    case 'unite': return unite(out, shape);
    case 'mucem': return mucem(out, shape);
    case 'villa': return villa(out, shape);
    case 'ombriere': return ombriere(out, shape);
    case 'longchamp': return longchamp(out, shape);
  }
}

/** A straight bar between two points, `thick` metres across. */
function bar(out: Solids, a: Point, b: Point, thick: number, surface: Surface): void {
  const h = thick / 2;
  // Its corners lie along the two axes it runs across the most.
  const flat = Math.abs(b[2] - a[2]) < Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1]));
  const along = Math.abs(b[0] - a[0]) > Math.abs(b[1] - a[1]);
  const offsets: Point[] = !flat ? [[-h, -h, 0], [h, -h, 0], [h, h, 0], [-h, h, 0]] : along ? [[0, -h, -h], [0, h, -h], [0, h, h], [0, -h, h]] : [[-h, 0, -h], [h, 0, -h], [h, 0, h], [-h, 0, h]];
  const at = (p: Point, o: Point): Point => [p[0] + o[0], p[1] + o[1], p[2] + o[2]];
  offsets.forEach((o, i) => {
    const next = offsets[(i + 1) % 4]!;
    // Both sides, so that no bar shows its hollow back.
    out.quad(at(a, o), at(a, next), at(b, next), at(b, o), surface).quad(at(a, next), at(a, o), at(b, o), at(b, next), surface);
  });
}

/** The palace of water: a pavilion like an arch of triumph over a cascade, and two curved colonnades that reach forward to the museums. */
function longchamp(out: Solids, { width, depth, height }: Recipe): void {
  const [floor, wide, deep] = [height * 0.16, width * 0.17, depth * 0.36];
  const back = -depth / 2 + deep / 2;
  const [eaves, top] = [height * 0.5, height * 0.78];
  const row = tone(MATERIAL.colonnade, [222, 214, 196], 3.2, eaves - floor);
  // The pavilion with its high arch, where the water comes out.
  out.box(0, back, wide * 1.2, deep * 1.1, -6, floor, ROCK, PALE).box(0, back, wide, deep, floor, top, PALE).box(0, back, wide * 1.12, deep * 1.1, top - 1.4, top, PALE);
  out.box(0, back + deep / 2, wide * 0.46, 0.5, floor, top * 0.8, SHADE).box(0, back, wide * 0.8, deep * 0.8, top, top + height * 0.05, PALE);
  out.dome(0, back, top + height * 0.05, wide * 0.44, height * 0.17, LEAD, { sides: 4, rings: 5 });
  // The colonnades, seen from both sides.
  for (const way of [-1, 1]) {
    const spot = (i: number, inner: number): readonly [number, number] => {
      const angle = (i / 10) * (Math.PI / 2);
      return [way * (wide * 0.5 + (width / 2 - wide * 0.5 - inner) * Math.sin(angle)), back + (depth * 0.8 - inner) * (1 - Math.cos(angle))];
    };
    for (let i = 0; i < 10; i++) {
      const ring = [spot(i, 0), spot(i + 1, 0), spot(i + 1, 5), spot(i, 5)] as const;
      const [a, b, c, d] = way > 0 ? ring : [ring[1], ring[0], ring[3], ring[2]];
      out.wall(a, b, -6, floor, ROCK).wall(c, d, -6, floor, ROCK).wall(a, b, floor, eaves, row, i * 5).wall(c, d, floor, eaves, row, i * 5);
      out.quad([...a, eaves], [...b, eaves], [...c, eaves], [...d, eaves], PALE);
      out.quad([...d, eaves], [...c, eaves], [...b, eaves], [...a, eaves], PALE);
    }
  }
  // Water falls from basin to basin.
  for (let i = 0; i < 4; i++) {
    const [at, high] = [back + deep / 2 + 4 + i * depth * 0.13, floor * (0.85 - i * 0.2)];
    out.box(0, at, wide * (0.8 + i * 0.35), depth * 0.13, -6, high, ROCK, null).lid([[-wide * (0.4 + i * 0.175), at - depth * 0.065], [wide * (0.4 + i * 0.175), at - depth * 0.065], [wide * (0.4 + i * 0.175), at + depth * 0.065], [-wide * (0.4 + i * 0.175), at + depth * 0.065]], high, WATER);
  }
}

/** The church on the bastions of the old fort: a nave over a lower church, a dome over the choir, and the bell tower over the door with the Virgin. */
function garde(out: Solids, { width, depth, height }: Recipe): void {
  const foot = height * 0.16;
  // The terrace on the walls of the fort, a point toward the choir.
  out.prism([[-width * 1.25, depth * 0.62], [-width * 1.35, -depth * 0.3], [0, -depth * 0.85], [width * 1.35, -depth * 0.3], [width * 1.25, depth * 0.62]], -14, foot * 0.55, ROCK, PALE);
  const [back, front] = [-depth / 2, depth / 2];
  const tower = width * 0.74;
  const nave = depth - tower;
  const top = height * 0.42;
  out.box(0, back + nave / 2, width, nave, -4, foot, ROCK, PALE);
  out.box(0, back + nave / 2 + 3, width * 0.86, nave - 6, foot, top, STRIPES, null);
  out.gable(0, back + nave / 2 + 3, width * 0.86, nave - 6, top, 2.6, LEAD, STRIPES, 0.3);
  // The arms and the choir under the dome.
  const choir = back + nave * 0.26;
  out.box(0, choir, width * 1.3, width * 0.6, foot * 0.55, top * 0.94, STRIPES, LEAD);
  out.round(0, back + 1.5, foot * 0.55, top * 0.8, width * 0.34, width * 0.34, STRIPES, 16).dome(0, back + 1.5, top * 0.8, width * 0.34, 2.6, LEAD, { sides: 16, rings: 4 });
  out.round(0, choir, top * 0.9, top + 6, width * 0.31, width * 0.31, OPEN, 20).dome(0, choir, top + 6, width * 0.32, width * 0.27, LEAD, { sides: 20, rings: 6 });
  // The tower: two storeys of arches, the belfry, the round pedestal and the statue.
  const y = front - tower / 2;
  const [square, belfry] = [height * 0.56, height * 0.74];
  out.box(0, y, tower, tower, -4, square, STRIPES).box(0, y, tower + 1, tower + 1, square - 0.8, square, PALE);
  out.box(0, y, tower * 0.86, tower * 0.86, square, belfry, { ...OPEN, a: tower * 0.27, b: belfry - square }, PALE).box(0, y, tower * 0.98, tower * 0.98, belfry - 0.8, belfry + 0.6, PALE);
  for (const [dx, dy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) out.box(dx * tower * 0.42, y + dy * tower * 0.42, 1.2, 1.2, belfry, belfry + 4.2, PALE);
  out.round(0, y, belfry, height * 0.86, tower * 0.27, tower * 0.24, { ...OPEN, a: 2, b: 7 }, 16).round(0, y, height * 0.855, height * 0.87, tower * 0.29, tower * 0.29, PALE, 16).disc(0, y, height * 0.87, tower * 0.29, PALE, 16);
  const [low, tall] = [height * 0.87, height * 0.13];
  out.round(0, y, low, low + tall * 0.55, tall * 0.17, tall * 0.12, GOLD, 10).round(0, y, low + tall * 0.5, low + tall * 0.78, tall * 0.15, tall * 0.11, GOLD, 10);
  out.dome(0, y, low + tall * 0.78, tall * 0.1, tall * 0.22, GOLD, { sides: 10, rings: 4 }).box(tall * 0.14, y + tall * 0.05, tall * 0.1, tall * 0.1, low + tall * 0.5, low + tall * 0.82, GOLD);
  // The door under the tower, and the stairs up to it.
  out.box(0, front + 0.05, tower * 0.4, 0.3, foot, foot + 7, SHADE).box(0, front + 5, tower * 0.9, 10, -2, foot * 0.8, ROCK, PALE);
}

/** The cathedral: a porch between two towers, a nave of three bays, a great dome over the crossing and smaller ones on its arms and around the choir. */
function major(out: Solids, { width, depth, height }: Recipe): void {
  const [back, front] = [-depth / 2, depth / 2];
  const nave = height * 0.4;
  const side = width * 0.2;
  // The porch and its towers under small cupolas.
  for (const x of [-1, 1]) {
    out.box(x * width * 0.26, front - side / 2, side, side, -5, height * 0.66, STRIPES).box(x * width * 0.26, front - side / 2, side + 1, side + 1, height * 0.4, height * 0.42, PALE);
    out.round(x * width * 0.26, front - side / 2, height * 0.66, height * 0.76, side * 0.42, side * 0.42, OPEN, 16).dome(x * width * 0.26, front - side / 2, height * 0.76, side * 0.44, height * 0.1, LEAD, { sides: 16, rings: 5 });
  }
  out.box(0, front - side / 2, width * 0.34, side * 0.8, -5, height * 0.5, STRIPES).box(0, front - side * 0.12, width * 0.2, 0.4, 0, height * 0.36, SHADE);
  // The nave between lower aisles.
  const crossing = -depth * 0.12;
  const long = front - side - crossing;
  out.box(0, crossing + long / 2, width * 0.62, long, -5, nave * 0.62, STRIPES, LEAD).box(0, crossing + long / 2, width * 0.3, long, nave * 0.6, nave, STRIPES, null);
  out.gable(0, crossing + long / 2, width * 0.3, long, nave, 4, LEAD, STRIPES, 0.3);
  // The arms, the choir and the chapels around it.
  out.box(0, crossing, width, width * 0.34, -5, nave * 0.96, STRIPES, LEAD);
  out.box(0, (crossing + back) / 2, width * 0.42, crossing - back - 6, -5, nave * 0.9, STRIPES, LEAD);
  const chancel = back + width * 0.27;
  out.round(0, chancel, -5, nave * 0.5, width * 0.27, width * 0.27, STRIPES, 24).disc(0, chancel, nave * 0.5, width * 0.27, LEAD, 24);
  const domed = (x: number, y: number, r: number, low: number, high: number): void => {
    out.round(x, y, low, low + (high - low) * 0.5, r, r, OPEN, 16).dome(x, y, low + (high - low) * 0.5, r * 1.04, (high - low) * 0.5, LEAD, { sides: 18, rings: 5 });
  };
  for (const x of [-1, 1]) domed(x * width * 0.36, crossing, width * 0.115, nave * 0.9, height * 0.68);
  domed(0, chancel + 2, width * 0.13, nave * 0.8, height * 0.7);
  for (const angle of [-70, -25, 25, 70]) {
    const a = ((angle - 90) * Math.PI) / 180;
    domed(Math.cos(a) * width * 0.27, chancel + Math.sin(a) * width * 0.27, width * 0.055, nave * 0.3, nave * 0.86);
  }
  // The great dome on its drum of eight sides.
  out.round(0, crossing, nave * 0.9, height * 0.6, width * 0.16, width * 0.16, STRIPES, 8);
  domed(0, crossing, width * 0.125, height * 0.58, height * 0.98);
  out.round(0, crossing, height * 0.96, height, 0.7, 0.2, GOLD, 8);
}

/** Two pairs of iron pylons at the ends of a high beam `depth` long, with cables to its tips and a platform that hangs just over the water. */
function transporter(out: Solids, { width, depth, height }: Recipe, look: Look): void {
  const [deck, half] = [height * 0.6, width * 0.35];
  // The span lies between the pylons. What reaches out behind them holds the balance.
  const pylons = [depth * 0.345, -depth * 0.345];
  const standing = look === 'whole' ? pylons : pylons.slice(1);
  for (const y of standing) {
    for (const x of [-1, 1]) {
      // Each leg swells in the middle and comes to a point at its foot and its top.
      out.round(x * half, y, 0, deck * 0.5, 0.6, 1.9, IRON, 4).round(x * half, y, deck * 0.5, deck, 1.9, 1.5, IRON, 4).round(x * half, y, deck, height, 1.5, 0.4, IRON, 4);
      out.box(x * half, y, 3.4, 3.4, -4, 1, ROCK);
    }
    bar(out, [-half, y, height * 0.86], [half, y, height * 0.86], 1, IRON);
    out.box(0, y, width * 0.9, 1.6, deck - 2, deck + 0.4, IRON);
  }
  if (look !== 'whole') return;
  for (const x of [-1, 1]) {
    out.box(x * half * 0.86, 0, 1, depth, deck - 1.4, deck + 1.6, IRON);
    for (const y of pylons) {
      for (const reach of [0.16, 0.33, 0.5]) for (const way of [-1, 1]) {
        const to = y + way * depth * 0.345 * (way * y > 0 ? 0.45 : 1) * reach * 2;
        bar(out, [x * half, y, height - 1], [x * half * 0.86, to, deck + 1], 0.35, CABLE);
      }
    }
  }
  out.box(0, 0, width * 0.7, depth, deck - 0.4, deck, IRON);
  // The platform on its ropes.
  const car = depth * 0.12;
  for (const x of [-1, 1]) for (const y of [-5, 5]) bar(out, [x * half * 0.8, car + y, deck], [x * 4.4, car + y * 1.1, 5], 0.22, CABLE);
  out.box(0, car, 10, 12, 1.4, 2.2, CONCRETE).box(-3.4, car, 2.6, 10, 2.2, 5, WHITE).box(3.4, car, 2.6, 10, 2.2, 5, WHITE);
}

/** A ship of flats for 1,600 people on stilts, with a running track, a pool and a gymnasium on its roof. */
function unite(out: Solids, { width, depth, height }: Recipe): void {
  const lift = height * 0.125;
  for (let i = 0; i < 17; i++) {
    const y = -depth / 2 + (depth * (i + 0.5)) / 17;
    for (const x of [-1, 1]) out.round(x * width * 0.22, y, -2, lift, 1, 1.7, CONCRETE, 8);
  }
  out.box(0, 0, width, depth, lift, height, FLATS, CONCRETE);
  // The street of shops half way up, behind upright blades.
  out.box(0, 0, width + 0.5, depth * 0.62, height * 0.5, height * 0.57, { ...CONCRETE, material: MATERIAL.recessed, a: 1.4 });
  out.box(0, 0, width + 0.3, 7, lift, height, CONCRETE);
  // The gymnasium's shell, two funnels, the lift tower and the school.
  out.box(0, 0, width, depth, height, height + 1.6, CONCRETE, null);
  out.box(width * 0.2, depth * 0.3, 8, 18, height, height + 6, CONCRETE).box(-width * 0.18, depth * 0.05, 8, 9, height, height + 8, CONCRETE);
  for (const y of [-0.08, 0.2]) out.round(-width * 0.2, y * depth, height, height + 7.5, 2.2, 1.3, CONCRETE, 10).round(-width * 0.2, y * depth, height + 7.5, height + 10, 1.3, 2.6, CONCRETE, 10);
  out.box(0, -depth * 0.36, 11, 20, height + 2, height + 5.5, CONCRETE);
}

/** A square of glass behind a net of dark concrete, which also covers half its roof. */
function mucem(out: Solids, { width, depth, height }: Recipe): void {
  out.box(0, 0, width * 0.8, depth * 0.8, -3, height - 1.4, GLASS, CONCRETE);
  // Two of its sides and most of the roof wear the net.
  out.box(0, 0, width, depth, 0, height, LACE, null).box(0, 0, width, depth, height - 0.8, height, DARK, null).box(0, 0, width, depth, -3, 0.8, DARK, null);
  out.lid([[-width / 2, -depth / 2], [width / 2, -depth / 2], [width / 2, depth / 2], [-width / 2, depth / 2]], height, { ...LACE, a: 3, b: 3 });
  out.box(0, 0, width * 0.44, depth * 0.44, height - 1, height + 0.3, CONCRETE);
}

/** A white house like a bracket: its low hall under the water of a basin, and an upper floor that reaches out over it. */
function villa(out: Solids, { width, depth, height }: Recipe): void {
  const stem = depth * 0.34;
  out.box(0, -depth / 2 + stem / 2, width, stem, -3, height * 0.74, { ...WHITE, material: MATERIAL.windows, a: 5, b: 4.6 }, WHITE);
  out.box(0, 0, width, depth, height * 0.72, height, WHITE);
  for (const x of [-1, 1]) out.box(x * (width / 2 + 0.05), 0, 0.2, depth * 0.94, height * 0.78, height * 0.93, GLASS);
  out.box(0, depth / 2 + 0.05, width * 0.9, 0.2, height * 0.78, height * 0.93, GLASS);
  // The basin under it.
  out.lid([[-width / 2, -depth / 2 + stem], [width / 2, -depth / 2 + stem], [width / 2, depth / 2], [-width / 2, depth / 2]], 0.25, tone(MATERIAL.water, [84, 128, 136]));
}

/** A roof of polished steel on eight thin columns, in which the people under it see themselves. */
function ombriere(out: Solids, { width, depth, height }: Recipe): void {
  for (const x of [-0.375, -0.125, 0.125, 0.375]) for (const y of [-1, 1]) out.column(x * width, y * depth * 0.4, 0, height - 0.4, WHITE, 0.18);
  out.box(0, 0, width, depth, height - 0.35, height, MIRROR);
}
