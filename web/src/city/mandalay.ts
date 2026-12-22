// Solids for the royal cities around Mandalay: halls and towers under the tiered spires of Burma (pyatthat), the pavilions along a city
// wall (turrets), fields of small white stupas (stelae), the teak bridge of U Bein (teak), the round pagodas of Kaunghmudaw and
// Hsinbyume (kaunghmu, meru), the unfinished pagoda of Mingun (pahto) and pairs of lions (chinthe). landmarks.ts calls them.
// Sizes are those of the recipe in content/mandalay/landmarks.yaml, and `height` is always the top above the ground.

import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const GOLD = S.gold;
const WHITE = plain([238, 235, 226]);
const BRICK = plain([164, 100, 74]);
const LIME = plain([214, 208, 196]);
/** Walls, roofs and the tiers of the spire: dark teak, the red paint of the palace, gilt, whitewash, or ochre plaster. */
const LOOKS: Record<string, [Surface, Surface, Surface]> = {
  teak: [plain([104, 70, 50]), { material: MATERIAL.tiles, colour: [122, 96, 78] }, plain([128, 92, 66])],
  red: [plain([150, 62, 46]), { material: MATERIAL.tiles, colour: [136, 74, 58] }, GOLD],
  gold: [plain([176, 128, 62]), { material: MATERIAL.tiles, colour: [150, 92, 60] }, GOLD],
  white: [WHITE, WHITE, WHITE],
  ochre: [plain([206, 172, 118]), plain([196, 162, 110]), plain([196, 162, 110])],
};

/** Tiers of low roofs, each smaller than the one below, with a gilt spike on top, on a square of `side` from `low` to `top`. */
function spire(out: Solids, x: number, y: number, side: number, low: number, top: number, tiers: number, roof: Surface): void {
  const high = (top - low) * 0.74;
  let z = low;
  for (let i = 0; i < tiers; i++) {
    const wide = side * (1 - (0.82 * i) / tiers);
    const step = (high / tiers) * (1.15 - (0.3 * i) / tiers);
    // A short box, and the roof over it, whose eaves reach out.
    out.box(x, y, wide * 0.72, wide * 0.72, z - 0.2, z + step * 0.5, roof, null);
    out.hip(x, y, wide * 0.8, wide * 0.8, z + step * 0.45, step * 0.72, roof, wide * 0.1);
    z += step;
  }
  out.round(x, y, z - 0.3, top, Math.max(0.25, side * 0.07), 0.05, GOLD, 8);
}

/**
 * A hall of teak or brick, `wall` metres high on a platform `base` high, under `roofs` hipped roofs one above the other, or under
 * white terraces where `flat`. Above them rises a spire of `tiers` on a square of `side`, `ahead` of the middle.
 */
export function pyatthat(out: Solids, shape: Of<'pyatthat'>, look: Look): void {
  const { width, depth, height, tiers, base = 1.5, wall = 4.5, roofs = 1, side = Math.min(width, depth) * 0.7, ahead = 0, colour = 'teak', flat = false } = shape;
  const [walls, cover, tier] = LOOKS[colour] ?? LOOKS.teak!;
  const stone = colour === 'ochre' || colour === 'white' ? walls : LIME;
  out.box(0, 0, width + 3, depth + 3, -1.5, base, stone);
  // Stairs at the front and the back.
  for (const end of [-1, 1]) out.box(0, end * (depth / 2 + 2.4), Math.min(5, width * 0.3), 2, -1.5, base * 0.55, stone);
  if (look === 'floor') return;
  if (look === 'ruin') {
    if (colour === 'ochre' || colour === 'white') ragged(out, rectangle(0, 0, width * 0.94, depth * 0.94), base, base + wall * 0.8, BRICK, 1.2, Math.round(width * 7 + depth));
    return;
  }
  let z = base;
  let [w, d] = [width * 0.94, depth * 0.94];
  const shorter = Math.min(width, depth);
  for (let i = 0; i < roofs; i++) {
    const high = i ? wall * 0.42 : wall;
    out.box(0, 0, w, d, z, z + high, patterned(walls, flat ? MATERIAL.windows : MATERIAL.colonnade, 3.4, high), flat ? stone : null);
    z += high;
    if (flat) {
      [w, d] = [w * 0.8, d * 0.8];
      continue;
    }
    const last = i === roofs - 1;
    const rise = shorter * (last ? 0.24 : 0.13) * (1 - i * 0.16);
    out.hip(0, 0, w, d, z - 0.2, last ? rise : rise * 1.6, cover, 1.6);
    z += last ? rise * 0.55 : rise * 0.7;
    [w, d] = [w - shorter * 0.24, d - shorter * 0.24];
  }
  if (tiers > 0) spire(out, 0, ahead, side, z, height, tiers, tier);
}

/** Pavilions of five roofs on a city wall `foot` metres high: how far each stands from the middle, how wide it is, and how high its top. */
export function turrets(out: Solids, { towers, foot }: Of<'turrets'>): void {
  for (const [x, y, side, top] of towers) {
    out.box(x, y, side, side, foot - 1, foot + 0.6, BRICK);
    out.box(x, y, side * 0.7, side * 0.7, foot + 0.6, foot + 3.4, patterned(LOOKS.red![0], MATERIAL.colonnade, 2, 2.8), null);
    spire(out, x, y, side * 1.05, foot + 3.2, top, 5, LOOKS.red![1]);
  }
}

/** A field of small white stupas in rows `pitch` metres apart, with ways along the axes and an open court `hole` wide in the middle. */
export function stelae(out: Solids, { width, depth, height, pitch, hole }: Of<'stelae'>): void {
  const rows = (length: number) => Array.from({ length: Math.floor(length / pitch) + 1 }, (_, i) => (i - Math.floor(length / pitch) / 2) * pitch);
  const side = Math.min(pitch * 0.55, 3);
  for (const x of rows(width)) {
    for (const y of rows(depth)) {
      if (Math.max(Math.abs(x), Math.abs(y)) < hole / 2 || Math.min(Math.abs(x), Math.abs(y)) < pitch * 0.6) continue;
      out.box(x, y, side, side, -0.5, height * 0.45, WHITE);
      out.round(x, y, height * 0.45, height * 0.7, side * 0.5, side * 0.3, WHITE, 6);
      out.round(x, y, height * 0.7, height, side * 0.2, 0.05, WHITE, 5);
    }
  }
}

/** A foot bridge of teak on pairs of posts along `path`, its deck `height` above the ground, with four open pavilions on the way. */
export function teak(out: Solids, { path, width, height }: Of<'teak'>): void {
  const wood = plain([126, 104, 84]);
  const lengths = path.slice(1).map(([x, y], i) => Math.hypot(x - path[i]![0], y - path[i]![1]));
  const whole = lengths.reduce((a, b) => a + b, 0);
  let gone = 0;
  for (let i = 0; i + 1 < path.length; i++) {
    const [[ax, ay], [bx, by]] = [path[i]!, path[i + 1]!];
    const long = lengths[i]!;
    const [ux, uy] = [(bx - ax) / long, (by - ay) / long];
    const [nx, ny] = [(-uy * width) / 2, (ux * width) / 2];
    out.quad([ax - nx, ay - ny, height], [bx - nx, by - ny, height], [bx + nx, by + ny, height], [ax + nx, ay + ny, height], wood);
    for (const side of [-1, 1]) {
      const [p, q] = [[ax + side * nx, ay + side * ny], [bx + side * nx, by + side * ny]] as const;
      const [low, high] = [height - 0.5, height + 0.05];
      out.wall([p[0]!, p[1]!], [q[0]!, q[1]!], low, high, wood).wall([q[0]!, q[1]!], [p[0]!, p[1]!], low, high, wood);
      const posts = Math.max(1, Math.round(long / 6));
      for (let k = 0; k < posts; k++) {
        const t = (k + 0.5) / posts;
        // The posts stand a little above the deck, as heads.
        out.box(p[0]! + (q[0]! - p[0]!) * t, p[1]! + (q[1]! - p[1]!) * t, 0.36, 0.36, -4, height + 0.7, wood);
      }
    }
    for (const at of [0.2, 0.4, 0.6, 0.8]) {
      const along = at * whole - gone;
      if (along < 0 || along >= long) continue;
      const [x, y] = [ax + ux * along, ay + uy * along];
      out.box(x, y, width * 2, width * 2, height + 2.2, height + 2.4, wood);
      out.hip(x, y, width * 2, width * 2, height + 2.4, 1.6, LOOKS.teak![1]);
    }
    gone += long;
  }
}

/** The round white dome of Kaunghmudaw, shaped after the stupas of Ceylon, on three round terraces, with a small gilt spire; all gilt where `gold`. */
export function kaunghmu(out: Solids, { diameter, height, gold = false }: Of<'kaunghmu'>): void {
  const skin = gold ? GOLD : WHITE;
  const r = diameter / 2;
  for (let i = 0; i < 3; i++) {
    const wide = r * (1 - i * 0.07);
    out.round(0, 0, i ? i * 2.2 : -1.5, (i + 1) * 2.2, wide, wide - 0.4, WHITE, 40).disc(0, 0, (i + 1) * 2.2, wide - 0.4, WHITE, 40);
  }
  const top = height * 0.8;
  out.round(0, 0, 6.6, height * 0.3, r * 0.78, r * 0.77, skin, 40);
  out.dome(0, 0, height * 0.3, r * 0.77, top - height * 0.3, skin, { sides: 40, rings: 10 });
  out.round(0, 0, top - 0.6, top + 1.6, r * 0.09, r * 0.07, GOLD, 12);
  out.round(0, 0, top + 1.6, height, r * 0.06, 0.05, GOLD, 10);
  // Stone lanterns stand in a ring around it.
  const posts = 90;
  for (let k = 0; k < posts; k++) {
    const a = (2 * Math.PI * k) / posts;
    out.box(Math.cos(a) * r * 1.12, Math.sin(a) * r * 1.12, 0.5, 0.5, -0.5, 1.6, WHITE);
  }
}

/** The pagoda of Hsinbyume: seven round terraces with wavy walls for the ranges around Mount Meru, and a drum with a white stupa on top. */
export function meru(out: Solids, { diameter, height }: Of<'meru'>, look: Look): void {
  const r = diameter / 2;
  const body = height * 0.52;
  const waves = 26;
  for (let i = 0; i < 7; i++) {
    const wide = r * (1 - i * 0.092);
    const [low, high] = [(body * i) / 7, (body * (i + 1)) / 7];
    out.round(0, 0, i ? low : -1.5, high, wide, wide, WHITE, 52).disc(0, 0, high, wide, WHITE, 52);
    for (let k = 0; k < waves; k++) {
      const a = (2 * Math.PI * k) / waves;
      out.round(Math.cos(a) * (wide - 0.7), Math.sin(a) * (wide - 0.7), high - 0.2, high + (look === 'ruin' ? 0.5 : 1.3), 1.4, 0.7, WHITE, 6);
    }
  }
  // The stair on the east side goes up through the terraces.
  for (let i = 0; i < 7; i++) out.box(0, r * (1 - i * 0.092) - 1, 4.4, 5, -1.5, (body * (i + 0.7)) / 7, LIME);
  if (look === 'ruin') return void out.round(0, 0, body, body + height * 0.12, r * 0.3, r * 0.2, BRICK, 16);
  out.round(0, 0, body, height * 0.72, r * 0.34, r * 0.32, WHITE, 24);
  out.round(0, 0, height * 0.72, height * 0.78, r * 0.27, r * 0.22, WHITE, 24);
  out.dome(0, 0, height * 0.78, r * 0.2, height * 0.08, WHITE, { sides: 24, rings: 4 });
  out.round(0, 0, height * 0.85, height, r * 0.06, 0.05, GOLD, 10);
}

/** The brick cube of the pagoda of Mingun on its terraces, with a white porch in each side. As a ruin it is cracked and its corners have slid down. */
export function pahto(out: Solids, { side, height }: Of<'pahto'>, look: Look): void {
  for (let i = 0; i < 4; i++) {
    const wide = side * (1.42 - i * 0.09);
    out.box(0, 0, wide, wide, i ? i * 1.6 : -1.5, (i + 1) * 1.6, BRICK);
  }
  const foot = 6.4;
  const [half, top] = [side / 2, side * 0.455];
  const rows = 6;
  // The walls lean in. After the earthquake two corners lie lower than the rest.
  const corner = (k: number, z: number): [number, number] => {
    const [sx, sy] = ([[-1, -1], [1, -1], [1, 1], [-1, 1]] as const)[k % 4]!;
    const r = half + ((top - half) * (z - foot)) / (height - foot);
    const slid = look === 'ruin' && (k % 4 === 0 || k % 4 === 2) ? Math.max(0, z / height - 0.35) * side * 0.12 : 0;
    return [sx * (r - slid), sy * (r - slid)];
  };
  for (let j = 0; j < rows; j++) {
    const [low, high] = [foot + ((height - foot) * j) / rows, foot + ((height - foot) * (j + 1)) / rows];
    for (let k = 0; k < 4; k++) {
      const [[ax, ay], [bx, by], [cx, cy], [dx, dy]] = [corner(k, low), corner(k + 1, low), corner(k + 1, high), corner(k, high)];
      out.quad([ax, ay, low], [bx, by, low], [cx, cy, high], [dx, dy, high], BRICK);
    }
  }
  const lid = [0, 1, 2, 3].map((k) => corner(k, height));
  out.lid(lid, height, BRICK);
  if (look === 'ruin') {
    const dark = plain([78, 52, 42]);
    for (let k = 0; k < 4; k++) {
      // A few cracks run down each side.
      const [a, b] = [corner(k, height), corner(k + 1, height)];
      const [c, d] = [corner(k, foot), corner(k + 1, foot)];
      const away = side * 0.004;
      const [nx, ny] = ([[0, -1], [1, 0], [0, 1], [-1, 0]] as const)[k]!;
      const on = (t: number, s: number): [number, number, number] => {
        const [px, py] = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
        const [qx, qy] = [c[0] + (d[0] - c[0]) * t, c[1] + (d[1] - c[1]) * t];
        return [px + (qx - px) * s + nx * away * 2, py + (qy - py) * s + ny * away * 2, height + (foot - height) * s];
      };
      for (const [t, deep] of [[0.16, 0.9], [0.34, 0.45], [0.71, 0.75], [0.86, 0.5]] as const) {
        const bend = t + (t < 0.5 ? 0.05 : -0.04);
        out.quad(on(bend - 0.004, deep * 0.5), on(bend + 0.004, deep * 0.5), on(t + 0.016, 0), on(t - 0.016, 0), dark);
        out.triangle(on(t, deep), on(bend + 0.004, deep * 0.5), on(bend - 0.004, deep * 0.5), dark);
      }
    }
  }
  for (const [ax, ay] of [[0, 1], [1, 0], [0, -1], [-1, 0]] as const) {
    const at = half * 0.985;
    const [wide, deep] = [side * 0.17, 5];
    out.box(ax * at, ay * at, ax ? deep : wide, ax ? wide : deep, 0, foot + height * 0.26, WHITE);
    const face = at + deep / 2 + 0.15;
    out.box(ax * face, ay * face, ax ? 0.3 : wide * 0.3, ax ? wide * 0.3 : 0.3, foot, foot + height * 0.13, plain([60, 46, 40]));
  }
}

/** Two seated lions of whitewashed brick, `gap` metres apart, facing the front. As a ruin only their haunches are left. */
export function chinthe(out: Solids, { height, gap }: Of<'chinthe'>, look: Look): void {
  const h = height;
  for (const side of [-1, 1]) {
    const x = (side * gap) / 2;
    if (look === 'ruin') {
      out.round(x, -h * 0.12, -1, h * 0.42, h * 0.34, h * 0.26, BRICK, 10).disc(x, -h * 0.12, h * 0.42, h * 0.26, BRICK, 10);
      continue;
    }
    out.box(x, 0, h * 0.56, h * 0.86, -1, h * 0.07, LIME);
    out.round(x, -h * 0.14, h * 0.07, h * 0.42, h * 0.24, h * 0.17, WHITE, 12);
    out.dome(x, -h * 0.14, h * 0.42, h * 0.17, h * 0.1, WHITE, { sides: 12, rings: 3 });
    out.round(x, h * 0.05, h * 0.2, h * 0.72, h * 0.19, h * 0.14, WHITE, 12);
    for (const leg of [-1, 1]) out.box(x + leg * h * 0.1, h * 0.25, h * 0.09, h * 0.12, h * 0.07, h * 0.46, WHITE);
    out.box(x, h * 0.13, h * 0.27, h * 0.28, h * 0.66, h * 0.88, WHITE);
    out.box(x, h * 0.29, h * 0.18, h * 0.1, h * 0.68, h * 0.79, plain([196, 70, 56]));
    // A crown of flames on its head.
    out.round(x, h * 0.1, h * 0.88, h, h * 0.13, h * 0.03, GOLD, 8);
  }
}
