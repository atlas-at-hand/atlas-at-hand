// Solids for Venice: its bell towers. landmarks.ts calls them. Sizes are those of the recipe in content/venice/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const BRICK: Surface = { ...S.brick, colour: [168, 96, 70] };
/** Istrian stone, nearly white. */
const ISTRIAN: Surface = { ...S.marble, colour: [232, 228, 216] };
const COPPER: Surface = { ...S.lead, colour: [104, 142, 122] };

/**
 * A Venetian bell tower: a square shaft `side` wide of brick, or of white stone where it is `stone`, an open belfry of arches
 * `belfry` high below `height`, a cornice, a plain cube `attic` high where it has one, and a pyramid, a cone or an onion up
 * to `top`, of copper where it is `copper`.
 */
export function campanile(out: Solids, { side, height, top, belfry = side * 0.9, attic = 0, spire = 'pyramid', stone = false, copper = false }: Of<'campanile'>): void {
  const body = stone ? ISTRIAN : BRICK;
  const shaft = height - belfry;
  // The shaft with its pilasters, a little wider at the corners.
  out.box(0, 0, side, side, -2, shaft, patterned(body, MATERIAL.plain, 0, 0), null);
  for (const [x, y] of rectangle(0, 0, side - 0.6, side - 0.6)) out.box(x, y, 1.2, 1.2, -2, shaft, body, null);
  out.box(0, 0, side * 1.06, side * 1.06, shaft, shaft + 0.7, ISTRIAN);
  out.box(0, 0, side * 0.96, side * 0.96, shaft + 0.7, height, patterned(ISTRIAN, MATERIAL.openArcade, side / 3.2, belfry * 0.8), null);
  out.box(0, 0, side * 1.08, side * 1.08, height, height + 0.9, ISTRIAN);
  let low = height + 0.9;
  if (attic > 0) {
    out.box(0, 0, side * 0.9, side * 0.9, low, low + attic, body);
    low += attic;
  }
  const cover = copper ? COPPER : spire === 'pyramid' ? BRICK : stone ? ISTRIAN : S.lead;
  const r = side * 0.45;
  if (spire === 'pyramid') {
    const ring = rectangle(0, 0, side * 0.9, side * 0.9);
    ring.forEach((from, i) => out.triangle([...from, low], [...ring[(i + 1) % 4]!, low], [0, 0, top], cover));
  } else if (spire === 'cone') {
    // An eight-sided drum, and a cone over it.
    const drum = Math.min((top - low) * 0.3, side);
    out.round(0, 0, low, low + drum, r, r, body, 8);
    out.round(0, 0, low + drum, top, r * 1.05, 0.15, cover, 8);
  } else if (spire === 'onion') {
    const drum = (top - low) * 0.25;
    out.round(0, 0, low, low + drum, r * 0.8, r * 0.8, body, 8);
    out.dome(0, 0, low + drum, r, (top - low - drum) * 0.6, cover, { sides: 16 });
    out.round(0, 0, low + drum + (top - low - drum) * 0.55, top, r * 0.25, 0.1, cover, 8);
  }
}
