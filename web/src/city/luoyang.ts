// Solids for the buildings of Luoyang: the cave temples cut into the limestone cliffs of Longmen (niche), and Empress
// Wu's Axis of Heaven, a bronze pillar on a mountain of iron (tianshu). landmarks.ts calls them. Sizes are those of the
// recipe in content/luoyang/landmarks.yaml, and `height` is always the top above the ground.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import type { Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The grey limestone of Longmen's hills, the stone of its figures a little paler, and the shade at the back of a cave. */
const CLIFF: Surface = { material: MATERIAL.blocks, colour: [150, 144, 132] };
const CARVED: Surface = { material: MATERIAL.plain, colour: [176, 168, 152] };
const SHADE: Surface = { material: MATERIAL.plain, colour: [92, 86, 78] };
/** Cast iron gone dark, and bronze. */
const IRON: Surface = { material: MATERIAL.plain, colour: [66, 60, 56] };
const BRONZE: Surface = { material: MATERIAL.plain, colour: [146, 110, 60] };

/**
 * A cave or niche cut into a cliff that faces the front: an opening `width` wide and `height` high, `depth` deep, in a
 * block of the cliff around it. A seated Buddha `figure` high sits at its back, none where it is 0. The cliff of the
 * hill itself is the ground's, so the block only frames the opening, and stands on the lowest ground under it. That
 * ground is a smooth slope at 30 metres, which would bury a cave cut `depth` deep, so the opening is cut at most a
 * third of its height into the block, with its front where the cave's mouth is.
 */
export function niche(out: Solids, { width, depth, height, figure = 0 }: Of<'niche'>, _look: Look): void {
  const side = Math.max(3, width * 0.15);
  const high = height + 2.5;
  const cut = Math.min(depth, Math.max(4, height * 0.35));
  const front = (depth + 4) / 2;
  const back = front - cut;
  const rear = back - 4;
  const [middle, long] = [(front + rear) / 2, front - rear];
  // Rock to the left and right of the opening, over it, and behind its back wall.
  out.box(-(width + side) / 2, middle, side, long, -3, high, CLIFF);
  out.box((width + side) / 2, middle, side, long, -3, high, CLIFF);
  out.box(0, middle, width, long, height, high, CLIFF);
  out.box(0, (back + rear) / 2, width, 4, -3, height, CLIFF);
  // The floor and the shaded back wall of the opening.
  out.box(0, (front + back) / 2, width, cut, -3, 0.3, CLIFF);
  out.box(0, back + 0.15, width * 0.96, 0.3, 0.3, height * 0.96, SHADE, null);
  if (figure <= 0) return;
  // The Buddha on his throne, his body narrowing to the shoulders, and his head with its halo behind.
  const y = back + figure * 0.3;
  out.box(0, y, figure * 0.62, figure * 0.5, 0.3, figure * 0.2, CARVED);
  out.round(0, y, figure * 0.2, figure * 0.4, figure * 0.3, figure * 0.26, CARVED, 16);
  out.round(0, y, figure * 0.4, figure * 0.76, figure * 0.24, figure * 0.15, CARVED, 16);
  out.round(0, y, figure * 0.76, figure * 0.8, figure * 0.07, figure * 0.07, CARVED, 12);
  out.dome(0, y, figure * 0.8, figure * 0.11, figure * 0.2, CARVED, { sides: 16, rings: 4 });
  out.round(0, back + 0.5, figure * 0.62, figure * 0.98, figure * 0.2, figure * 0.2, CARVED, 20);
}

/**
 * The Axis of Heaven: a mountain of iron `width` by `depth` and `base` high, an octagonal pillar of bronze `diameter`
 * thick, and a canopy of clouds at its top on which dragons held up a pearl, up to `height`.
 */
export function tianshu(out: Solids, { width, depth, base, diameter, height }: Of<'tianshu'>): void {
  // The mountain in three rough steps.
  for (const [share, low, top] of [[1, -1, 0.45], [0.72, 0.45, 0.8], [0.45, 0.8, 1]] as const) {
    out.box(0, 0, width * share, depth * share, low * base, top * base, IRON);
  }
  const canopy = height - Math.max(2.5, diameter);
  out.round(0, 0, base, canopy, diameter / 2, diameter / 2, BRONZE, 8);
  // The canopy, wider than the pillar, and the pearl above it.
  out.round(0, 0, canopy, canopy + 0.8, diameter * 1.5, diameter * 1.7, BRONZE, 16);
  out.dome(0, 0, canopy + 0.8, diameter * 0.35, height - canopy - 0.8, BRONZE, { sides: 12, rings: 4 });
}
