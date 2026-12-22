// Solids for the buildings of Herat that Isfahan's and Bukhara's do not cover: the citadel on its mound, with round towers along its
// walls, and the tall tiled minarets of the Musalla, which stand alone or as stumps since the buildings between them were blown up.
// landmarks.ts calls them. The mosques, schools and cisterns are iwan shapes of isfahan.ts. Sizes are those of the recipe in
// content/herat/landmarks.yaml.

import { LIMESTONE, STONE_ROOF } from './aleppo';
import { type Colour, MATERIAL, patterned, type Surface } from './materials';
import type { Look, Shape } from './model';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const BRICK = plain([198, 166, 120]);
const EARTH = plain([188, 162, 122]);
const MARBLE = plain([226, 220, 206]);
const BLUE = plain([66, 112, 150]);
const ROOF: Surface = { material: MATERIAL.terrace, colour: [198, 178, 142] };
/** Bare brick between lozenges of blue glaze, much of it fallen. */
const LOZENGES: Surface = { material: MATERIAL.carved, colour: [146, 152, 142], a: 1.6, b: 2.2 };

/**
 * The citadel: walls along `trace` around high ground, from `drop` metres below it to `height` above it, and round `towers` of fired
 * brick with merlons that stand out of them. As a ruin the walls and the towers are lower and broken. In `stone` the towers are square.
 */
export function arg(out: Solids, { trace, towers, drop, height, stone }: Of<'arg'>, look: Look): void {
  const [wall, face, top_] = stone ? [LIMESTONE, LIMESTONE, STONE_ROOF] : [EARTH, BRICK, ROOF];
  const ruin = look === 'ruin';
  const random = dice(trace.length * 17 + 5);
  let along = 0;
  trace.forEach((a, i) => {
    const b = trace[(i + 1) % trace.length]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 0.4) return;
    const [nx, ny] = [(b[1] - a[1]) / length, -(b[0] - a[0]) / length];
    const steps = Math.max(1, Math.round(length / 12));
    for (let k = 0; k < steps; k++) {
      const at = (t: number, off: number) => [a[0] + (b[0] - a[0]) * t + nx * off, a[1] + (b[1] - a[1]) * t + ny * off] as const;
      const [t0, t1] = [k / steps, (k + 1) / steps];
      const top = ruin ? height * (random() * 0.9 - 0.3) : height;
      const [p, q, ip, iq] = [at(t0, 0), at(t1, 0), at(t0, -2.2), at(t1, -2.2)];
      out.wall(p, q, -drop, top, patterned(wall, MATERIAL.blocks, 1, 1), along + length * t0);
      out.quad([...p, top], [...q, top], [...iq, top], [...ip, top], top_);
      out.wall(iq, ip, -2, top, wall);
      if (ruin) out.wall(ip, p, -2, top, wall).wall(q, iq, -2, top, wall);
      else {
        const teeth = Math.max(1, Math.round(length / steps / 2.6));
        for (let n = 0; n < teeth; n++) {
          const [x, y] = at(t0 + ((t1 - t0) * (n + 0.5)) / teeth, -0.4);
          out.box(x, y, 1, 1, top, top + 1.2, wall);
        }
      }
    }
    along += length;
  });
  for (const [x, y, diameter, tall] of towers) {
    const r = diameter / 2;
    const top = ruin ? tall * (0.1 + random() * 0.4) : tall;
    if (stone) {
      out.box(x, y, diameter, diameter, -drop, top, face, top_);
      if (!ruin) for (const [px, py] of rectangle(x, y, diameter - 1, diameter - 1).flatMap(([ax, ay], i, ring) => [0, 1 / 3, 2 / 3].map((t) => [ax + (ring[(i + 1) % 4]![0] - ax) * t, ay + (ring[(i + 1) % 4]![1] - ay) * t] as const))) out.box(px, py, 1, 1, top, top + 1.3, face);
      continue;
    }
    out.round(x, y, -drop, top, r * 1.1, r * 0.94, face, 18).disc(x, y, top, r * 0.94, top_, 18);
    if (ruin) continue;
    // A band of patterned brick below the merlons.
    out.round(x, y, top - 2.6, top - 1, r * 0.98, r * 0.98, patterned(face, MATERIAL.carved, 0.9, 1.1), 18);
    for (const [px, py] of circle(x, y, r * 0.84, Math.max(8, Math.round(r * 2)))) out.box(px, py, 0.9, 0.9, top, top + 1.2, face);
  }
}

/**
 * A minaret of the Timurids that stands alone: a foot of eight sides faced with marble, a shaft with lozenges of blue glaze that narrows
 * from `diameter` to `narrow`, and one or two balconies on niches. It leans `lean` metres to the west at its top. As a ruin its top is broken off.
 */
export function manar(out: Solids, { diameter, narrow, height, balconies = 1, lean = 0 }: Of<'manar'>, look: Look): void {
  const [r0, r1] = [diameter / 2, narrow / 2];
  const foot = Math.min(6, height * 0.16);
  out.prism(circle(0, 0, r0 * 1.18, 8), -3, foot, MARBLE, ROOF);
  const at = (z: number) => r0 + ((r1 - r0) * z) / height;
  const off = (z: number) => -lean * (z / height);
  const bands = Math.max(3, Math.round(height / 5));
  for (let i = 0; i < bands; i++) {
    const [z0, z1] = [foot + ((height - foot) * i) / bands, foot + ((height - foot) * (i + 1)) / bands];
    out.round(off((z0 + z1) / 2), 0, z0, z1 - 0.5, at(z0), at(z1), LOZENGES, 20);
    out.round(off((z0 + z1) / 2), 0, z1 - 0.5, z1, at(z1) * 1.03, at(z1) * 1.03, i % 2 ? BLUE : BRICK, 20);
  }
  out.disc(off(height), 0, height, at(height), BRICK, 20);
  if (look === 'ruin') {
    // Broken brick on the stump.
    circle(off(height), 0, r1 * 0.7, 5).forEach(([x, y], i) => out.box(x, y, r1 * 0.5, r1 * 0.5, height - 0.5, height + 0.5 + (i % 3) * 0.7, BRICK));
    return;
  }
  for (let i = 0; i < balconies; i++) {
    const z = height * (balconies === 1 ? 0.86 : i ? 0.9 : 0.55);
    const r = at(z);
    out.round(off(z), 0, z - r, z, r, r * 1.5, patterned(BRICK, MATERIAL.arcade, r * 0.4, r * 0.8), 20).disc(off(z), 0, z, r * 1.5, ROOF, 20);
  }
}
