// Solids for Nara: the keyhole tombs of the Kofun period, faced with stones on their slopes when new, and later grown
// over with trees. landmarks.ts calls them. Sizes are those of the recipe in content/nara/landmarks.yaml, and the foot is
// the one that atlas/derivations/city/landmarks.py (`keyhole`) takes from the houses and makes level.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { dice, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** River stones laid on the slopes (fukiishi), the gravel of the terraces, and grass. */
const STONES: Surface = { material: MATERIAL.blocks, colour: [168, 160, 142] };
const TERRACE: Surface = { material: MATERIAL.terrace, colour: [186, 176, 152] };
const GRASS: Surface = { material: MATERIAL.grass, colour: [104, 114, 70] };
const SLOPE: Surface = { material: MATERIAL.grass, colour: [92, 104, 62] };
/** Dark crowns of evergreen oaks and pines. */
const CROWNS: readonly Surface[] = [
  { material: MATERIAL.plain, colour: [58, 76, 44] },
  { material: MATERIAL.plain, colour: [66, 84, 48] },
  { material: MATERIAL.plain, colour: [52, 68, 46] },
];
const RAYS = 56;

/** Whether a place lies on the tomb's foot shrunk by `by` metres: a round mound at the back and a front that widens. */
function inside([x, y]: Flat, { length, diameter, width = 0, square }: Of<'kofun'>, by: number): boolean {
  const back = -length / 2 + diameter / 2;
  const r = diameter / 2 - by;
  if (square ? Math.abs(x) <= r && Math.abs(y - back) <= r : Math.hypot(x, y - back) <= r) return true;
  if (!width) return false;
  const end = length / 2 - by;
  if (y < back || y > end) return false;
  const part = (y - back) / Math.max(1, length / 2 - back);
  const half = diameter * 0.3 + (width / 2 - diameter * 0.3) * part - by;
  return Math.abs(x) <= half;
}

/** The edge of the foot shrunk by `by`, as a distance along each ray from the middle of the round mound. */
function ring(shape: Of<'kofun'>, by: number): Flat[] {
  const back = -shape.length / 2 + shape.diameter / 2;
  const out: Flat[] = [];
  for (let i = 0; i < RAYS; i++) {
    const a = (i / RAYS) * 2 * Math.PI;
    const [dx, dy] = [Math.sin(a), Math.cos(a)];
    let [low, high] = [0, shape.length + shape.diameter];
    for (let k = 0; k < 22; k++) {
      const mid = (low + high) / 2;
      if (inside([dx * mid, back + dy * mid], shape, by)) low = mid;
      else high = mid;
    }
    out.push([dx * low, back + dy * low]);
  }
  return out;
}

/** A band of quads between two rings with as many points, from one height to another. */
function band(out: Solids, lower: readonly Flat[], z0: number, upper: readonly Flat[], z1: number, surface: Surface): void {
  lower.forEach((from, i) => {
    const j = (i + 1) % lower.length;
    out.quad([...from, z0], [...lower[j]!, z0], [...upper[j]!, z1], [...upper[i]!, z1], surface);
  });
}

/**
 * A keyhole tomb `length` long with its front towards the landmark's turn: `tiers` slopes with a terrace between each,
 * the round mound at the back up to `height` and the front up to `front`. A round tomb has no `width`. When new
 * (`whole`) its slopes are faced with stones; grown over (`grass`) it is green under the crowns of trees.
 */
export function kofun(out: Solids, shape: Of<'kofun'>, look: Look, seed: number): void {
  const { length, diameter, height, front = height * 0.85, tiers = 3 } = shape;
  const back = -length / 2 + diameter / 2;
  const grown = look !== 'whole';
  const [slope, flat] = grown ? [SLOPE, GRASS] : [STONES, TERRACE];
  // Each tier stands back from the one below by its run and a terrace.
  const run = (diameter / 2) * 0.62 / tiers;
  const step = Math.min(run * 0.35, 4);
  const low = Math.min(front, height);
  let z = -1.5;
  let below = ring(shape, -1);
  const levels: [number, number][] = [];
  for (let i = 0; i < tiers; i++) {
    const top = (low * (i + 1)) / tiers;
    const inset = run * (i + 1) - step;
    const upper = ring(shape, inset);
    band(out, below, z, upper, top, slope);
    levels.push([inset, top]);
    if (i < tiers - 1) {
      const next = ring(shape, inset + step);
      band(out, upper, top, next, top, flat);
      below = next;
    } else below = upper;
    z = top;
  }
  // The round mound rises above the front, in a cone with a flat top.
  const r = Math.max(2, diameter / 2 - run * tiers);
  if (height > low + 0.5) {
    const lid = below.map(([x, y]) => [x, y] as Flat);
    out.lid(lid, low, flat);
    out.round(0, back, low, height, r, r * 0.4, slope, 32);
    out.disc(0, back, height, r * 0.4, flat, 32);
  } else {
    out.lid(below, low, flat);
  }
  if (!grown || shape.bare) return;
  // Trees over the whole mound, standing on its slopes and terraces.
  const random = dice(seed);
  const area = (Math.PI * diameter * diameter) / 4 + length * (shape.width ?? 0) * 0.5;
  const count = Math.min(260, Math.round(area / 70));
  for (let k = 0; k < count; k++) {
    const [x, y] = [(random() - 0.5) * diameter * 1.1, -length / 2 + random() * length];
    if (!inside([x, y], shape, 2)) continue;
    // The height of the mound there: the tier whose edge lies outside the place.
    let ground = -1;
    for (const [inset, top] of levels) if (inside([x, y], shape, inset)) ground = top;
    const fromMiddle = Math.hypot(x, y - back);
    if (height > low && fromMiddle < r) ground = low + (height - low) * Math.min(1, (r - fromMiddle) / (r * 0.6));
    const size = 3 + random() * 3.5;
    out.dome(x, y, ground + 2 + random() * 3, size, size * 1.3, CROWNS[k % CROWNS.length]!, { sides: 7, rings: 2 });
  }
}
