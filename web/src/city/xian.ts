// Solids for the buildings of Xi'an: platforms of rammed earth with a hall on top (tai), as the palaces of the Han and
// the Tang stood on, and the square brick pagodas of the Tang (ta). landmarks.ts calls them. Sizes are those of the
// recipe in content/xian/landmarks.yaml, and `height` is always the top above the ground.

import { dian } from './beijing';
import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** Rammed earth in its layers, the grey brick that faced the platforms of the Tang, and the yellowish brick of the pagodas. */
const EARTH: Surface = { material: MATERIAL.bands, colour: [184, 158, 118] };
const WORN: Surface = { material: MATERIAL.plain, colour: [170, 150, 112] };
const FACED: Surface = { material: MATERIAL.blocks, colour: [150, 146, 138] };
const PAGODA: Surface = { material: MATERIAL.blocks, colour: [178, 156, 122] };
const LEDGE: Surface = { material: MATERIAL.plain, colour: [160, 140, 110] };
const DARK: Surface = { material: MATERIAL.plain, colour: [44, 38, 34] };
const GRASS: Surface = { material: MATERIAL.grass, colour: [118, 124, 82] };

/** Four sloping sides from a rectangle to a smaller one above it, and a lid. */
function frustum(out: Solids, [w0, d0]: Flat, low: number, [w1, d1]: Flat, high: number, side: Surface, top: Surface | null = side): void {
  const [foot, head] = [rectangle(0, 0, w0, d0), rectangle(0, 0, w1, d1)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    const [to, up, beside] = [foot[j]!, head[j]!, head[i]!];
    const long = Math.hypot(to[0] - from[0], to[1] - from[1]);
    const rise = Math.hypot(high - low, Math.max(w0 - w1, d0 - d1) / 2);
    out.quad([...from, low], [...to, low], [...up, high], [...beside, high], side, [[0, 0], [long, 0], [long, rise], [0, rise]]);
  });
  if (top) out.lid(head, high, top);
}

/**
 * A platform of rammed earth in `tiers` steps, faced with brick where it is `faced`, and a hall on it. As a ruin it is a
 * mound worn round at its edges, about half as high, as the platforms of the Weiyang Palace and the Daming Palace are today.
 * A tomb is a mound that narrows to `top` of its foot, under grass.
 */
export function tai(out: Solids, { width, depth, height, tiers = 1, faced = false, hall, roof = 'hip', eaves = 1, tiles = 'grey', top }: Of<'tai'>, look: Look): void {
  if (top !== undefined) {
    frustum(out, [width, depth], -2, [width * top, depth * top], height, GRASS);
    return;
  }
  if (look === 'ruin') {
    const high = height * 0.55;
    frustum(out, [width, depth], -2, [width * 0.9, depth * 0.88], high * 0.7, WORN, null);
    frustum(out, [width * 0.9, depth * 0.88], high * 0.7, [width * 0.72, depth * 0.66], high, WORN);
    return;
  }
  const side = faced ? FACED : EARTH;
  const step = height / tiers;
  for (let i = 0; i < tiers; i++) {
    // Each step stands back from the one below, and slopes a little, as walls of earth do.
    const share = 1 - (0.18 * i) / Math.max(1, tiers - 1);
    const [w, d] = [width * share, depth * share];
    frustum(out, [w, d], i === 0 ? -2 : i * step, [w - 1.2, d - 1.2], (i + 1) * step, side, i === tiers - 1 || !faced ? EARTH : FACED);
  }
  if (!hall) return;
  const [w, d, high] = hall;
  dian(out, { kind: 'dian', width: w, depth: d, height: height + high, terrace: [height, 0], roof, eaves, tiles, walls: 'red' }, 'whole');
}

/**
 * A square pagoda of brick: on a platform `base` high and `width` wide, a first storey `body` wide, then `storeys` storeys
 * that grow smaller, each under eaves of brick laid out in steps. One of `dense` eaves has a tall first storey and the
 * eaves close together above it, swelling a little before it narrows. A `broken` one has lost its top.
 */
export function ta(out: Solids, { width, height, body, storeys, base = 0, style = 'storeys', broken = false }: Of<'ta'>, look: Look): void {
  if (base) out.box(0, 0, width, width, -2, base, PAGODA);
  const cap = broken ? 0 : Math.min(6, height * 0.08);
  const shown = look === 'ruin' ? Math.ceil(storeys / 2) : storeys;
  const rest = height - base - cap;
  // The height of each storey, and its side.
  const rows: [number, number][] = [];
  if (style === 'dense') {
    const first = rest * 0.2;
    rows.push([first, body]);
    const each = (rest - first) / (storeys - 1);
    for (let i = 1; i < storeys; i++) {
      const t = i / (storeys - 1);
      // A swelling at about a third of the way up, and a curve inwards to the top.
      rows.push([each * (1.15 - 0.3 * t), body * (1 + 0.06 * Math.sin(Math.min(1, t * 2.5) * Math.PI) - 0.42 * t ** 1.6)]);
    }
  } else {
    const weights = Array.from({ length: storeys }, (_, i) => 1.25 - (0.45 * i) / Math.max(1, storeys - 1));
    const sum = weights.reduce((a, b) => a + b, 0);
    weights.forEach((w, i) => rows.push([(rest * w) / sum, body * (1 - (0.42 * i) / Math.max(1, storeys - 1))]));
  }
  // Rows of storeys can be uneven, so they are scaled to fill the height.
  const scale = rest / rows.reduce((a, [h]) => a + h, 0);
  let z = base;
  rows.slice(0, shown).forEach(([h0, side], i) => {
    const h = h0 * scale;
    out.box(0, 0, side, side, i === 0 ? z - 0.5 : z, z + h - 0.9, PAGODA, null);
    // An arched opening in the middle of each face.
    if (style === 'storeys' || i === 0) {
      const [wide, tall] = [Math.min(2.4, side * 0.12), Math.min(3.4, h * 0.42)];
      for (const [x, y, w, d] of [[0, side / 2, wide, 0.3], [0, -side / 2, wide, 0.3], [side / 2, 0, 0.3, wide], [-side / 2, 0, 0.3, wide]] as const) {
        out.box(x, y, w, d, z + h * 0.25, z + h * 0.25 + tall, DARK, null);
      }
    }
    // The eaves step out in courses of brick, and back in above.
    out.box(0, 0, side + 1.4, side + 1.4, z + h - 0.9, z + h - 0.45, LEDGE);
    out.box(0, 0, side + 0.7, side + 0.7, z + h - 0.45, z + h, LEDGE);
    z += h;
  });
  if (look === 'ruin' || broken) return;
  // A low roof of brick, and the finial on it.
  const last = rows[rows.length - 1]![1];
  frustum(out, [last, last], z, [last * 0.35, last * 0.35], z + cap * 0.6, LEDGE);
  out.round(0, 0, z + cap * 0.6, height, 0.9, 0.25, LEDGE, 8);
}
