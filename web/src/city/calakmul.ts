// The great pyramid of Calakmul, Structure II: one broad platform in tiers with up to three stairs side by side on its front,
// masks of gods between them, and several temples on top, each on a small pyramid of its own that looks its own way.
// landmarks.ts calls it. The first pyramid here had three temples around a yard, as the great ones of El Mirador had. The
// tiers, the stairs and the temples are Tikal's (tikal.ts), and so are the looks.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import type { Solids } from './solids';
import { MOUND, mound, peten, RED, SKINS, stairs, tiersOf } from './tikal';

/** How large the top is as a share of the foot, if a shape does not say. landmarks.py has the same. */
const TOP = 0.66;
/** How far a stair runs for each metre it rises, as at Tikal. */
const RUN = 0.8;
/** The faces of the masks. */
const FACE: Surface = { material: MATERIAL.plain, colour: [198, 178, 140] };

export function triada(out: Solids, { width, depth, height, tiers = 5, top = TOP, stair = width * 0.2, flights = 1, masks = 0, tops, colour = 'red' }: Extract<Shape, { kind: 'triada' }>, look: Look): void {
  const grown = look === 'grass';
  const skin = SKINS[look === 'whole' || look === 'early' ? colour : 'stone'];
  if (grown) {
    mound(out, 0, 0, width, depth, height, top);
    out.box(0, 0, width * top * 0.8, depth * top * 0.8, height * 0.5, height * 0.95, MOUND);
  } else {
    tiersOf(out, 0, 0, [width, depth], top, height, tiers, skin);
    const reach = (depth / 2) * top;
    // The tiers stand out over a line from the foot to the top by a third of a ledge, and the stairs lie over them.
    const over = (depth / 2 - reach) / (3 * tiers) + 0.6;
    const from = Math.max(depth / 2 + over, reach + over + height * RUN);
    // The stairs at the sides are half as wide as the one in the middle.
    const beside = width * top * 0.36;
    for (const across of flights === 3 ? [-beside, 0, beside] : [0]) {
      const back = out.shift(across, 0, 0);
      stairs(out, 0, across ? stair / 2 : stair, from, reach + over, -0.5, height, skin);
      out.box(0, reach, across ? stair / 2 : stair, over * 2, height - 1, height, skin.face, skin.floor);
      back();
    }
    // The masks lean on the tiers in rows one above the other, on both sides of the stair in the middle.
    const side = Math.max(3, beside - stair * 0.75 - 1);
    for (let row = 0; row < masks; row++) {
      const low = (height * row) / masks;
      const high = Math.min(5.5, (height / masks) * 0.8);
      const y = depth / 2 - (depth / 2 - reach) * ((row + 0.3) / masks);
      for (const s of [-1, 1]) {
        const x = s * (stair / 2 + side / 2 + 0.5);
        out.box(x, y, side, 3, low - 1, low + high, look === 'ruin' ? skin.face : RED, skin.floor);
        out.box(x, y + 1.6, side * 0.46, 0.8, low + high * 0.12, low + high * 0.9, look === 'ruin' ? skin.floor : FACE);
        for (const ear of [-1, 1]) out.box(x + ear * side * 0.36, y + 1.5, side * 0.16, 0.5, low + high * 0.25, low + high * 0.75, look === 'ruin' ? skin.floor : FACE);
      }
    }
  }
  for (const { at: [x, y], size: [w, d, h], turn = 0, top: share = 0.6, shrine = 0, comb = 0, stair: wide } of tops) {
    const back = out.shift(x, y, grown ? height * 0.94 : height, turn);
    peten(out, { kind: 'peten', width: w, depth: d, height: h, tiers: Math.max(1, Math.round(h / 4)), top: share, shrine, comb, stair: wide ?? w * 0.34, colour }, look);
    back();
  }
}
