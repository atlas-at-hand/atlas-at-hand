// Solids for the buildings of Tyre (tyrian): a Phoenician temple in its walled court with two pillars before the door, Alexander's
// siege tower on the mole, the works that made purple out of sea snails, the tomb called Hiram's, the eight-sided water towers of Ras
// al-Ain, the old burial ground of urns under small stones, and the hall with rows of seats around a basin on the island. landmarks.ts
// calls them. Sizes are those of the recipe in content/tyre/landmarks.yaml, and heights count from the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'tyrian' }>;
type Flat = readonly [number, number];

const tone = (material: (typeof MATERIAL)[keyof typeof MATERIAL], colour: readonly [number, number, number], a = 0, b = 0): Surface => ({ material, colour, a, b });
/** The sandstone of the shore, new and worn, plaster, cedar, hides, and what the works leave: shells and dye. */
const STONE = tone(MATERIAL.blocks, [216, 196, 156]);
const WORN = tone(MATERIAL.blocks, [178, 160, 126]);
const SMOOTH = tone(MATERIAL.plain, [224, 208, 172]);
const PLASTER = tone(MATERIAL.plain, [232, 222, 198]);
const FLOOR = tone(MATERIAL.terrace, [206, 188, 154]);
const CEDAR = tone(MATERIAL.plain, [126, 82, 52]);
const HIDES = tone(MATERIAL.plain, [156, 126, 92]);
const SHADE = tone(MATERIAL.plain, [58, 48, 40]);
const GOLD = tone(MATERIAL.plain, [232, 186, 78]);
const EMERALD = tone(MATERIAL.plain, [46, 142, 98]);
const SHELLS = tone(MATERIAL.plain, [212, 200, 192]);
const PURPLE = tone(MATERIAL.plain, [104, 34, 84]);
const CLAY = tone(MATERIAL.plain, [176, 112, 78]);
const WATER = tone(MATERIAL.water, [84, 128, 126]);
const SEATS = tone(MATERIAL.seats, [214, 200, 170]);

/** A building of Tyre `width` across its front and `depth` deep. */
export function tyrian(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'temple': return temple(out, shape, look, seed);
    case 'engine': return engine(out, shape, look);
    case 'dyeworks': return dyeworks(out, shape, look, seed);
    case 'tomb': return tomb(out, shape);
    case 'cistern': return cistern(out, shape);
    case 'urnfield': return urnfield(out, shape, seed);
    case 'arena': return arena(out, shape, look, seed);
  }
}

/** Walls around an open court, with a way `gap` wide through the front. */
function enclosure(out: Solids, width: number, depth: number, height: number, thick: number, gap: number, surface: Surface): void {
  out.box(0, -depth / 2 + thick / 2, width, thick, -2, height, surface);
  for (const flank of [-1, 1]) {
    out.box(flank * (width / 2 - thick / 2), 0, thick, depth - thick * 2, -2, height, surface);
    out.box(flank * (width / 4 + gap / 4), depth / 2 - thick / 2, width / 2 - gap / 2, thick, -2, height, surface);
  }
}

/** A tall house of the god at the back of a walled court, with a hollow cornice, an altar, and a pillar of gold and one of emerald. */
function temple(out: Solids, { width, depth, height, pillars }: Recipe, look: Look, seed: number): void {
  const [wide, deep] = [width * 0.36, depth * 0.42];
  const y = -depth / 2 + deep / 2 + depth * 0.1;
  out.lid(rectangle(0, 0, width, depth), 0.25, FLOOR);
  if (look !== 'whole') {
    ragged(out, rectangle(0, 0, width, depth), 0, height * 0.16, WORN, 1.4, seed);
    ragged(out, rectangle(0, y, wide, deep), 0, height * 0.24, WORN, 1.8, seed + 5);
    return;
  }
  enclosure(out, width, depth, height * 0.36, 1.6, Math.min(7, width * 0.2), STONE);
  // The house stands on a step, a porch before the hall and the holy room at its end.
  out.box(0, y, wide + 3, deep + 3, -2, 1, SMOOTH);
  out.box(0, y - deep * 0.1, wide, deep * 0.8, 1, height * 0.86, STONE);
  for (const flank of [-1, 1]) out.box(flank * (wide / 2 - 0.7), y + deep * 0.4, 1.4, deep * 0.2, 1, height * 0.86, STONE);
  const door = y + deep * 0.3 + 0.05;
  out.wall([wide * 0.2, door], [-wide * 0.2, door], 1, height * 0.62, CEDAR);
  // The cornice leans out, as on Egypt's temples, and carries the flat roof.
  const [low, high] = [rectangle(0, y, wide, deep), rectangle(0, y, wide + 1.8, deep + 1.8)];
  low.forEach((a, i) => {
    const j = (i + 1) % low.length;
    out.quad([...a, height * 0.86], [...low[j]!, height * 0.86], [...high[j]!, height], [...high[i]!, height], SMOOTH);
  });
  out.lid(high, height, PLASTER);
  const front = y + deep / 2;
  if (pillars) {
    for (const [flank, stone] of [[-1, GOLD], [1, EMERALD]] as const) {
      out.box(flank * wide * 0.36, front + 3, 2, 2, 0, 0.8, SMOOTH);
      out.column(flank * wide * 0.36, front + 3, 0.8, height * 0.6, stone, 0.6);
    }
  }
  out.box(0, front + (depth / 2 - front) * 0.55, 3.4, 3.4, 0, 1.5, SMOOTH).box(0, front + (depth / 2 - front) * 0.55, 2.6, 2.6, 1.5, 1.7, SHADE);
}

/** A tower of wood on wheels, under raw hides against fire, that narrows storey by storey up to its drawbridge. */
function engine(out: Solids, { width, depth, height }: Recipe, look: Look): void {
  if (look !== 'whole') {
    // Burned down to the beams of its foot.
    for (const x of [-1, 0, 1]) out.box(x * width * 0.36, 0, 0.8, depth, 0, 1.2, SHADE);
    return void out.box(0, 0, width, 0.8, 0, 2.4, SHADE);
  }
  const storeys = Math.max(4, Math.round(height / 5));
  for (const x of [-1, 1]) for (const y of [-1, -0.33, 0.33, 1]) out.box(x * width * 0.46, y * depth * 0.4, 1, 2.2, 0, 2.4, CEDAR);
  for (let i = 0; i < storeys; i++) {
    const share = 1 - (0.42 * i) / storeys;
    const [low, high] = [1.4 + ((height - 1.4) * i) / storeys, 1.4 + ((height - 1.4) * (i + 1)) / storeys];
    out.box(0, 0, width * share, depth * share, low, high, i % 2 ? HIDES : CEDAR);
    out.box(0, 0, width * share + 0.6, depth * share + 0.6, high - 0.4, high, CEDAR);
    for (const x of [-0.25, 0.25]) out.box(x * width * share, (depth * share) / 2 + 0.05, 1, 0.12, low + 1.6, low + 2.9, SHADE);
  }
  // The bridge that falls on the wall.
  out.box(0, depth * 0.34 + 2, width * 0.3, 4.6, height * 0.62, height * 0.62 + 0.4, CEDAR);
}

/** Rows of vats in the ground, some with dye, sheds beside them, and hills of broken shells. */
function dyeworks(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const random = dice(seed + 17);
  const whole = look === 'whole';
  out.lid(rectangle(0, 0, width, depth), 0.15, FLOOR);
  for (let x = -width * 0.42; x < width * 0.2; x += 4.2) {
    for (let y = -depth * 0.36; y < depth * 0.42; y += 4.2) {
      out.round(x, y, -0.5, 0.8, 1.3, 1.3, whole ? PLASTER : WORN, 12);
      out.disc(x, y, 0.82, 1.05, whole && random() < 0.8 ? PURPLE : SHADE, 12);
    }
  }
  const shed: Flat = [width * 0.36, -depth * 0.12];
  if (whole) out.box(...shed, width * 0.22, depth * 0.6, -1, height, STONE, PLASTER).wall([shed[0] - width * 0.11 - 0.05, shed[1] + 1.4], [shed[0] - width * 0.11 - 0.05, shed[1] - 1.4], 0, height * 0.7, SHADE);
  else ragged(out, rectangle(...shed, width * 0.22, depth * 0.6), 0, height * 0.25, WORN, 0.7, seed);
  for (const [x, r] of [[0.3, 0.13], [0.42, 0.09]] as const) out.dome(x * width, depth * 0.36, -0.2, r * width, height * 0.75 * (r / 0.13), SHELLS, { sides: 12, rings: 4 });
}

/** Courses of great blocks, one that stands out over the rest, and a stone coffin with a roof-shaped lid on top. */
function tomb(out: Solids, { width, depth, height }: Recipe): void {
  const foot = height * 0.6;
  for (let i = 0; i < 3; i++) out.box(0, 0, width - (i % 2) * 0.12, depth - (i % 2) * 0.12, i ? (foot * 0.78 * i) / 3 : -2, (foot * 0.78 * (i + 1)) / 3, i % 2 ? WORN : STONE);
  out.box(0, 0, width + 0.5, depth + 0.5, foot * 0.78, foot, STONE);
  out.box(0, 0, width * 0.9, depth * 0.82, foot, height * 0.86, WORN);
  out.gableAcross(0, 0, width * 0.92, depth * 0.84, height * 0.86, height * 0.14, STONE, STONE, 0.1);
}

/** A spring held in by thick walls with eight sides, so that its water stands high above the fields and runs into the aqueduct. */
function cistern(out: Solids, { width, depth, height }: Recipe): void {
  const ring = (r: number): Flat[] => Array.from({ length: 8 }, (_, i) => {
    const angle = ((i + 0.5) * Math.PI) / 4;
    return [(r * width * Math.cos(angle)) / Math.cos(Math.PI / 8), (r * depth * Math.sin(angle)) / Math.cos(Math.PI / 8)];
  });
  const [outer, inner] = [ring(0.5), ring(0.5 - Math.min(0.2, 3 / width))];
  out.prism(outer, -2, height, STONE, null);
  outer.forEach((a, i) => {
    const j = (i + 1) % 8;
    out.quad([...a, height], [...outer[j]!, height], [...inner[j]!, height], [...inner[i]!, height], SMOOTH);
    out.wall(inner[j]!, inner[i]!, height - 1, height, WORN);
  });
  out.lid(inner, height - 0.7, WATER);
  // A sloping bank on one side, by which carts and people go up, and the water that falls out at the front.
  out.quad([-width * 0.75, -depth * 0.5, 0], [-width * 0.75, -depth * 0.2, 0], [-width * 0.45, -depth * 0.2, height], [-width * 0.45, -depth * 0.5, height], FLOOR);
  out.box(0, depth / 2 + 2, 1.6, 4.4, -1, height * 0.55, WORN, WATER);
}

/** Small upright stones and the mouths of jars in the sand, over the ashes of the dead. */
function urnfield(out: Solids, { width, depth, height }: Recipe, seed: number): void {
  const random = dice(seed + 41);
  const count = Math.min(160, Math.round((width * depth) / 16));
  for (let i = 0; i < count; i++) {
    const [x, y] = [(random() - 0.5) * width, (random() - 0.5) * depth];
    if (i % 3) out.box(x, y, 0.35 + random() * 0.4, 0.25, -0.5, height * (0.35 + random() * 0.65), WORN);
    else out.round(x, y, -0.2, 0.35, 0.24, 0.16, CLAY, 8);
  }
}

/** Banks of seats on four sides of a long floor, with deep basins under them. In a ruin the lowest rows are left. */
function arena(out: Solids, { width, depth, height }: Recipe, look: Look, seed: number): void {
  const whole = look === 'whole';
  const [w, d, high] = [width * 0.42, depth * 0.62, whole ? height : height * 0.42];
  const [outer, inner] = [rectangle(0, 0, width, depth), rectangle(0, 0, w, d)];
  out.lid(inner, 0.12, FLOOR);
  outer.forEach((a, i) => {
    const j = (i + 1) % 4;
    const mid = (p: Flat, q: Flat): Flat => (whole ? p : [q[0] + (p[0] - q[0]) * 0.5, q[1] + (p[1] - q[1]) * 0.5]);
    const [p, q] = [mid(a, inner[i]!), mid(outer[j]!, inner[j]!)];
    out.quad([...inner[i]!, 0.6], [...p, high], [...q, high], [...inner[j]!, 0.6], SEATS);
    out.wall(inner[j]!, inner[i]!, 0, 0.6, SMOOTH);
    if (whole) out.wall(a, outer[j]!, -2, height + 1.2, STONE).wall(outer[j]!, a, height, height + 1.2, STONE);
    else out.wall(p, q, -1, high, WORN);
  });
  if (!whole) ragged(out, outer, 0, height * 0.4, WORN, 1, seed);
  // The turning posts, or altars, at the ends of the floor.
  for (const end of [-1, 1]) out.box(0, end * d * 0.38, 0.9, 0.9, 0, 1.6, SMOOTH);
}
