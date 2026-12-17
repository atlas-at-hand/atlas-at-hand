// Solids for the buildings of Samarkand that Isfahan's do not cover: Ulugh Beg's observatory. landmarks.ts calls it.
// The Timurid mosques, schools and tombs are iwan shapes of isfahan.ts, many with ribbed domes. Sizes are those of the
// recipe in content/samarkand/landmarks.yaml.

import { MATERIAL, patterned, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const BRICK: Surface = { material: MATERIAL.plain, colour: [196, 162, 116] };
const TILES: Surface = { material: MATERIAL.plain, colour: [62, 104, 146] };
const ROOF: Surface = { material: MATERIAL.terrace, colour: [196, 176, 140] };
const STONE: Surface = { material: MATERIAL.blocks, colour: [206, 196, 176] };

/**
 * Ulugh Beg's observatory: a round building of three storeys faced with tiles, with the great meridian arc of marble in
 * a trench that runs through it from south to north (+y). After it was pulled down only the ring of its foundations
 * (`floor`) and the part of the arc below the ground were left, and since 1908 a vault with an arched door covers the arc (`ruin`).
 */
export function observatory(out: Solids, { diameter, height, arc = diameter * 0.9 }: Of<'observatory'>, look: Look): void {
  const r = diameter / 2;
  if (look === 'ruin' || look === 'floor') {
    ragged(out, Array.from({ length: 24 }, (_, i) => [r * Math.cos((i * Math.PI) / 12), r * Math.sin((i * Math.PI) / 12)] as const), 0, 1.4, BRICK, 1.6, Math.round(diameter));
    if (look === 'floor') return;
    // The vault over the trench, its door looking south.
    out.box(0, -r * 0.35, 9, 12, -2, 6, patterned(BRICK, MATERIAL.arcade, 5, 5), ROOF);
    out.box(0, -r * 0.35 - 6.5, 7, 1.5, -2, 8.5, patterned(TILES, MATERIAL.arcade, 4.4, 6.8), ROOF);
    // The two marble rails of the arc, open to the sky north of the vault.
    for (const side of [-1, 1]) out.box(side * 1.1, -r * 0.35 + 6 + arc * 0.12, 0.5, arc * 0.24, -1, 0.4, STONE, STONE);
    return;
  }
  const storey = height / 3;
  for (let i = 0; i < 3; i++) {
    const face = patterned(i === 1 ? TILES : BRICK, MATERIAL.arcade, (Math.PI * diameter) / 28, storey * 0.75);
    out.round(0, 0, i === 0 ? -2 : storey * i, storey * (i + 1), r * (1 - i * 0.015), r * (1 - (i + 1) * 0.015), face, 32);
  }
  out.disc(0, 0, height, r * 0.955, ROOF, 32);
  // The top of the arc rises above the roof on the north side, between two walls.
  for (const side of [-1, 1]) out.wall([side * 1.6, -r * 0.2], [side * 1.6, r * 0.9], height, height + 3.5, BRICK).wall([side * 1.6, r * 0.9], [side * 1.6, -r * 0.2], height, height + 3.5, BRICK);
}
