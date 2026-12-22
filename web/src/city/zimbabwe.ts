// Solids for things of Great Zimbabwe that no other city has: round houses of daga under thatch, the solid conical tower of dry
// stone, standing stones with and without birds, and the granite boulders of the hill. landmarks.ts calls them. Sizes are those
// of the recipe in content/great_zimbabwe/landmarks.yaml, and every height counts from the ground.

import { MATERIAL, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { circle, dice, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** Daga is a clay from weathered granite that dries hard as a floor or a wall. */
const DAGA: Surface = { material: MATERIAL.plain, colour: [178, 134, 98] };
const THATCH: Surface = { material: MATERIAL.thatch, colour: [150, 126, 86] };
const DRYSTONE: Surface = { material: MATERIAL.blocks, colour: [160, 150, 134] };
const SOAPSTONE: Surface = { material: MATERIAL.plain, colour: [124, 128, 118] };
const GRANITE: Surface = { material: MATERIAL.plain, colour: [146, 138, 126] };
const LICHEN: Surface = { material: MATERIAL.plain, colour: [158, 146, 122] };

/** A round house `diameter` across its walls and `height` to the tip of its thatch, with a `veranda` of posts if so. `floor` and `ruin` are what the rain leaves. */
export function daga(out: Solids, { diameter, height, veranda }: Of<'daga'>, look: Look): void {
  const r = diameter / 2;
  if (look === 'floor' || look === 'ruin') {
    // The floor of polished clay with the stump of its wall.
    out.disc(0, 0, 0.12, r, DAGA, 14);
    out.round(0, 0, -0.5, look === 'ruin' ? 0.8 : 0.35, r, r * 0.97, DAGA, 14);
    return;
  }
  const wall = Math.min(2.2, height * 0.45);
  const eaves = r + (veranda ? 1.5 : 0.7);
  out.round(0, 0, -0.8, 0.25, eaves, eaves, DAGA, 14).disc(0, 0, 0.25, eaves, DAGA, 14);
  out.round(0, 0, 0.25, wall, r, r, DAGA, 14);
  out.box(0, r, 0.9, 0.3, 0.25, 1.75, S.dark);
  if (veranda) for (const [x, y] of circle(0, 0, eaves - 0.3, 10)) out.box(x, y, 0.16, 0.16, 0.25, wall - 0.2, S.wood);
  out.round(0, 0, wall - 0.35, height, eaves, 0.1, THATCH, 14);
}

/** A solid tower of dry stone, `diameter` across its foot, that narrows to `crown` metres across at `height`. */
export function stonecone(out: Solids, { diameter, height, crown }: Of<'stonecone'>): void {
  // Nearly upright at its foot and leaning in more towards the top.
  const steps = [[-1, 1], [0.35, 0.93], [0.62, 0.8], [0.84, 0.62], [1, 0]] as const;
  const radius = (share: number) => (crown + (diameter - crown) * share) / 2;
  for (let i = 0; i + 1 < steps.length; i++) {
    const [[a, ra], [b, rb]] = [steps[i]!, steps[i + 1]!];
    out.round(0, 0, i === 0 ? -1 : a * height, b * height, radius(ra), radius(rb), DRYSTONE, 20);
  }
  out.disc(0, 0, height, crown / 2, DRYSTONE, 20);
}

/** Slender stones in a row `spacing` metres apart, up to `height`. With `birds` each is of soapstone and carries a bird on its top. */
export function monoliths(out: Solids, { count, spacing, height, birds }: Of<'monoliths'>): void {
  for (let i = 0; i < count; i++) {
    const x = (i - (count - 1) / 2) * spacing;
    if (!birds) {
      out.box(x, 0, 0.34, 0.22, -0.5, height * (i % 3 === 1 ? 0.78 : 1), GRANITE);
      continue;
    }
    // The bird is about 35 centimetres high and sits upright on the end of the post, looking to the front.
    const post = height - 0.4;
    out.box(x, 0, 0.2, 0.2, -0.5, post, SOAPSTONE);
    out.box(x, 0, 0.17, 0.2, post, height - 0.12, SOAPSTONE);
    out.box(x, 0.04, 0.09, 0.2, height - 0.12, height, SOAPSTONE);
  }
}

/** Boulders of granite, rounded by the weather, that lean on one another within `width` and `depth`. The largest is `height` high. */
export function boulders(out: Solids, { width, depth, height }: Of<'boulders'>): void {
  const random = dice(Math.round(width * 31 + depth * 7 + height * 3));
  const long = Math.max(width, depth);
  const count = Math.max(3, Math.min(14, Math.round((long / height) * 2.2)));
  for (let i = 0; i < count; i++) {
    // The largest lies in the middle, and smaller ones along the longer side.
    const along = i === 0 ? 0 : (i / count - 0.5) * 0.8;
    const across = i === 0 ? 0 : (random() - 0.5) * 0.45;
    const tall = height * (i === 0 ? 1 : 0.4 + random() * 0.45);
    const r = Math.min(Math.min(width, depth) * 0.5, tall * (0.6 + random() * 0.35));
    const [x, y] = width >= depth ? [along * width, across * depth] : [across * width, along * depth];
    const stone = random() < 0.5 ? GRANITE : LICHEN;
    const waist = tall * 0.45;
    out.round(x, y, -2, waist, r * 0.86, r, stone, 9);
    out.dome(x, y, waist, r, tall - waist, stone, { sides: 9, rings: 4 });
  }
}
