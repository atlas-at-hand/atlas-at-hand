// Solids for two buildings of Pergamon that are like no others (pergamene): the Great Altar, a podium with a frieze of giants around
// it, a wide stair cut into its front and halls of Ionic columns on top, and the Red Hall, a temple of brick as high as a house of six
// floors, which later held a church. landmarks.ts calls them. Sizes are those of the recipe in content/pergamon/landmarks.yaml.

import { pillar } from './greek';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'pergamene' }>;

const MARBLE: Surface = { ...S.marble, colour: [234, 228, 212] };
/** The ground of the frieze, which was painted, so that its figures stood out. */
const GROUND: Surface = { ...S.marble, colour: [92, 112, 138] };
const TUFA: Surface = { ...S.tuff, colour: [172, 158, 134] };
const BRICK: Surface = { ...S.brick, colour: [170, 98, 74] };
const COURSES: Surface = patterned(BRICK, MATERIAL.blocks, 0, 0);

export function pergamene(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  if (shape.form === 'altar') altar(out, shape, look, seed);
  else hall(out, shape, look, seed);
}

/** What the podium takes of the height, how high its frieze is, and how wide the stair and deep the halls are, as shares. */
const PODIUM = 0.55;
const FRIEZE = 0.23;
const STAIR = 0.56;
const HALL = 0.17;

function altar(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const random = dice(seed + 3);
  if (look === 'floor' || look === 'ruin') {
    // The core of the podium: walls of tufa that cross, with earth between them, and the steps around it.
    out.box(0, 0, width, depth, -3, 0.45, TUFA, S.grass);
    const tall = look === 'ruin' ? height * 0.26 : 1.1;
    for (let i = 0; i < 9; i++) {
      const at = (i / 8 - 0.5) * 0.9;
      out.box(at * width, 0, 1, depth * 0.9, 0, tall * (0.5 + random() * 0.5), TUFA);
      out.box(0, at * depth, width * 0.9, 1, 0, tall * (0.5 + random() * 0.5), TUFA);
    }
    return;
  }
  for (let i = 0; i < 4; i++) out.box(0, 0, width + (3 - i) * 0.7, depth + (3 - i) * 0.7, i === 0 ? -5 : 0, (i + 1) * 0.24, MARBLE);
  const podium = height * PODIUM;
  const [w, d] = [width - 1.2, depth - 1.2];
  const stair = width * STAIR;
  const cheek = (w - stair) / 2;
  // How far the stair cuts into the podium.
  const deep = podium * 1.35;
  const blocks: [number, number, number, number][] = [
    [0, -deep / 2, w, d - deep], [-(stair + cheek) / 2, d / 2 - deep / 2, cheek, deep], [(stair + cheek) / 2, d / 2 - deep / 2, cheek, deep],
  ];
  const [low, high] = [podium - height * FRIEZE - 0.5, podium - 0.5];
  for (const [x, y, across, along] of blocks) {
    out.box(x, y, across, along, 0.9, low, MARBLE).box(x, y, across - 0.3, along - 0.3, low, high, GROUND).box(x, y, across + 0.5, along + 0.5, high, podium, MARBLE);
  }
  // Gods and giants, larger than people, all around and up the sides of the stair.
  const figures = (x0: number, y0: number, x1: number, y1: number) => {
    const long = Math.hypot(x1 - x0, y1 - y0);
    const count = Math.max(1, Math.round(long / 1.15));
    for (let i = 0; i < count; i++) {
      const at = (i + 0.5 + (random() - 0.5) * 0.4) / count;
      const tall = (high - low) * (0.6 + random() * 0.36);
      const [x, y, across] = [x0 + (x1 - x0) * at, y0 + (y1 - y0) * at, 0.34 + random() * 0.4];
      const flat = Math.abs(x1 - x0) > Math.abs(y1 - y0);
      out.box(x, y, flat ? across : 0.44, flat ? 0.44 : across, low, low + tall, MARBLE);
    }
  };
  figures(-w / 2, -d / 2, w / 2, -d / 2);
  for (const side of [-1, 1]) {
    figures((side * w) / 2, -d / 2, (side * w) / 2, d / 2);
    figures((side * w) / 2, d / 2, (side * stair) / 2, d / 2);
    figures((side * stair) / 2, d / 2, (side * stair) / 2, d / 2 - deep * 0.55);
  }
  const treads = 24;
  for (let i = 0; i < treads; i++) {
    const y0 = d / 2 - (deep * i) / treads;
    out.box(0, (y0 + d / 2 - deep) / 2, stair, y0 - (d / 2 - deep), 0.4, 0.96 + ((podium - 0.96) * (i + 1)) / treads, MARBLE);
  }
  // Halls of Ionic columns look outwards on three sides, and the ends of the wings frame the stair. The court behind them is open.
  const column = (height - podium) * 0.68;
  const roof = podium + column;
  const walk = width * HALL;
  const radius = column / 17;
  const inner = [w - walk * 2, d - walk - deep] as const;
  const middle = (-d / 2 + walk + d / 2 - deep) / 2;
  const wall = patterned(MARBLE, MATERIAL.blocks, 0, 0);
  for (const side of [-1, 1]) {
    out.box((side * (inner[0] + 0.5)) / 2, middle, 0.5, inner[1], podium, roof, wall);
    out.box(side * (w / 2 - walk / 2), 0, walk + 0.3, d + 0.3, roof, height, MARBLE);
    for (let i = 0; i <= 13; i++) pillar(out, side * (w / 2 - radius * 2), (i / 13 - 0.5) * (d - radius * 4), podium, column, radius, MARBLE, 'ionic', 7);
    for (let i = 1; i < 3; i++) pillar(out, side * (w / 2 - radius * 2 - (i / 2) * (walk - radius * 4)), d / 2 - radius * 2, podium, column, radius, MARBLE, 'ionic', 7);
    for (let i = 1; i < 5; i++) pillar(out, side * (w / 2 - walk + radius * 2), d / 2 - radius * 2 - (i * deep) / 4.4, podium, column, radius, MARBLE, 'ionic', 7);
  }
  out.box(0, middle - inner[1] / 2, inner[0], 0.5, podium, roof, wall).box(0, -d / 2 + walk / 2, w, walk + 0.3, roof, height, MARBLE);
  for (let i = 1; i < 14; i++) pillar(out, (i / 14 - 0.5) * (w - radius * 4), -d / 2 + radius * 2, podium, column, radius, MARBLE, 'ionic', 7);
  // The row of columns at the top of the stair, and the altar itself in the court.
  for (let i = 0; i < 8; i++) pillar(out, ((i + 0.5) / 8 - 0.5) * stair, d / 2 - deep - 0.8, podium, column, radius, MARBLE, 'ionic', 7);
  out.box(0, d / 2 - deep - 0.8, stair, 1, roof, height, MARBLE);
  out.box(0, middle, inner[0] * 0.46, inner[1] * 0.34, podium, podium + 1.5, MARBLE);
  // Teams of horses, griffins and gods stood along the edge of the roof.
  for (let i = 0; i < 9; i++) out.box((i / 8 - 0.5) * (w - 1), -d / 2 + 0.7, 0.5, 0.6, height, height + 1, MARBLE);
  for (const side of [-1, 1]) for (let i = 1; i < 9; i++) out.box(side * (w / 2 - 0.7), -d / 2 + 0.7 + (i / 8) * (d - 1.4), 0.6, 0.5, height, height + 1, MARBLE);
}

function hall(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const thick = 2.6;
  const door = { wide: width * 0.27, high: height * 0.74 };
  if (look === 'ruin') {
    // Its walls still stand almost as high as they were, without a roof. The door has lost its lintel.
    out.box(0, 0, width, depth, -3, 0.5, COURSES, S.paving);
    const [a, b, e, f] = rectangle(0, 0, width, depth);
    ragged(out, [f!, a!, b!, e!], 0, height, COURSES, -thick, seed + 1, false, { least: 0.78, gaps: 0, part: 6 });
    ragged(out, [e!, [door.wide / 2, depth / 2]], 0, height, COURSES, -thick, seed + 2, false, { least: 0.7, gaps: 0, part: 5 });
    ragged(out, [[-door.wide / 2, depth / 2], f!], 0, height, COURSES, -thick, seed + 3, false, { least: 0.7, gaps: 0, part: 5 });
    windows(out, width, depth, height);
    out.box(0, -depth * 0.22, 4.6, 4.6, 0.5, 2, MARBLE);
    return;
  }
  const ring = rectangle(0, 0, width, depth);
  // The brick was clad in marble while the temple stood, and bare when it held a church.
  const face = look === 'whole' ? patterned({ ...BRICK, colour: [184, 112, 86] }, MATERIAL.bands, 5, height * 0.5) : COURSES;
  ring.forEach((from, i) => out.wall(from, ring[(i + 1) % 4]!, -3, height, face));
  out.box(0, 0, width + 0.8, depth + 0.8, height * 0.94, height, MARBLE).box(0, 0, width + 0.6, depth + 0.6, -3, 1.2, MARBLE);
  out.gable(0, 0, width, depth, height, width * 0.17, S.tiles, MARBLE, 0.8);
  windows(out, width, depth, height);
  out.box(0, depth / 2 + 0.1, door.wide + 1.6, 0.4, 0, door.high + 0.8, MARBLE).box(0, depth / 2 + 0.25, door.wide, 0.4, 0, door.high, S.bronze);
  if (look === 'early') {
    out.round(0, -depth / 2, -2, height * 0.62, width * 0.3, width * 0.3, COURSES, 16, [180, 360]).round(0, -depth / 2, height * 0.62, height * 0.74, width * 0.32, 0.2, S.tiles, 16, [180, 360]);
    return;
  }
  // A porch of tall columns before the door.
  const tall = height * 0.72;
  out.box(0, depth / 2 + 4, width, 8, -3, 0.9, MARBLE, S.paving);
  for (let i = 0; i < 4; i++) pillar(out, (i / 3 - 0.5) * (width - 3), depth / 2 + 6.6, 0.9, tall, tall / 19, MARBLE, 'corinthian', 10);
  out.box(0, depth / 2 + 4, width, 8, 0.9 + tall, 0.9 + tall + 2, MARBLE);
}

/** Five arched windows high up in each long wall, over niches. */
function windows(out: Solids, width: number, depth: number, height: number): void {
  for (const side of [-1, 1]) {
    for (let i = 0; i < 5; i++) {
      const y = depth / 2 - depth * (0.14 + i * 0.13);
      for (const [low, high, wide] of [[0.52, 0.78, 3.4], [0.12, 0.34, 2.6]] as const) {
        out.box((side * width) / 2, y, 0.3, wide, height * low, height * (high - 0.05), S.dark).box((side * width) / 2, y, 0.3, wide * 0.6, height * (high - 0.05), height * high, S.dark);
      }
    }
  }
}
