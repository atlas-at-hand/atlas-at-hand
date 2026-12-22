// Solids for the buildings of Bukhara that Isfahan's do not cover: the battered walls of the Ark, gates of mud brick between
// two round towers, the tomb of the Samanids, the Kalan minaret and those that copy it, the four towers of Chor Minor and
// the domes over the crossings of the bazaar. landmarks.ts calls them. The mosques and schools are iwan shapes of isfahan.ts.
// Sizes are those of the recipe in content/bukhara/landmarks.yaml.

import { persianDome } from './isfahan';
import { type Colour, MATERIAL, patterned, type Surface } from './materials';
import type { Look, Shape } from './model';
import { pushed } from './petersburg';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

const plain = (colour: Colour): Surface => ({ material: MATERIAL.plain, colour });
const BRICK = plain([200, 168, 122]);
const DARK_BRICK = plain([176, 142, 100]);
const EARTH = plain([190, 164, 124]);
const TURQUOISE = plain([70, 148, 166]);
const WOOD = plain([120, 88, 60]);
const ROOF: Surface = { material: MATERIAL.terrace, colour: [198, 178, 142] };
/** Brick laid in patterns that cast shadows. */
const WOVEN: Surface = { material: MATERIAL.carved, colour: [200, 166, 118], a: 0.9, b: 1.1 };

/**
 * The walls of the Ark, on the edge of the high ground they hold. The landmark's place lies on that ground, so the face runs from
 * `drop` metres below it, further out at its foot, to `height` above it, with half-round buttresses and a crown of merlons.
 * As a ruin the crown is gone and pieces have slid down.
 */
export function ark(out: Solids, { trace, drop, height }: Of<'ark'>, look: Look): void {
  const ruin = look === 'ruin';
  const random = dice(trace.length * 31 + 7);
  const lean = drop * 0.24;
  const [foot, inner] = [pushed(trace, lean), pushed(trace, -2.6)];
  let along = 0;
  trace.forEach((a, i) => {
    const j = (i + 1) % trace.length;
    const b = trace[j]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 0.5) return;
    const steps = Math.max(1, Math.round(length / 9));
    const mix = (p: Flat, q: Flat, t: number): Flat => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
    const [nx, ny] = [(b[1] - a[1]) / length, -(b[0] - a[0]) / length];
    for (let k = 0; k < steps; k++) {
      const [t0, t1] = [k / steps, (k + 1) / steps];
      const top = ruin ? height * (random() < 0.35 ? -1.2 : 0.2 + random() * 0.6) : height;
      const [p, q, fp, fq, ip, iq] = [mix(a, b, t0), mix(a, b, t1), mix(foot[i]!, foot[j]!, t0), mix(foot[i]!, foot[j]!, t1), mix(inner[i]!, inner[j]!, t0), mix(inner[i]!, inner[j]!, t1)];
      out.quad([fp[0], fp[1], -drop], [fq[0], fq[1], -drop], [q[0], q[1], top], [p[0], p[1], top], EARTH, [[along + length * t0, 0], [along + length * t1, 0], [along + length * t1, drop + top], [along + length * t0, drop + top]]);
      out.quad([p[0], p[1], top], [q[0], q[1], top], [iq[0], iq[1], top], [ip[0], ip[1], top], ROOF);
      out.wall(iq, ip, -3, top, EARTH);
      // The ends of a broken piece.
      if (ruin) out.wall(ip, p, -3, top, EARTH).wall(q, iq, -3, top, EARTH);
      const buttress = k % 3 === 1 || steps < 3;
      if (buttress && !(ruin && top < 0)) {
        const m = mix(p, q, 0.5);
        const [r0, r1] = [4.6, 2.6];
        cone(out, [m[0] + nx * (lean - r0 * 0.35), m[1] + ny * (lean - r0 * 0.35)], [m[0], m[1]], -drop, top + (ruin ? 0 : 0.8), r0, r1);
      }
      if (!ruin) {
        const teeth = Math.max(1, Math.round((length / steps) / 3));
        for (let n = 0; n < teeth; n++) {
          const [x, y] = mix(p, q, (n + 0.5) / teeth);
          out.box(x - nx * 0.4, y - ny * 0.4, 1.1, 1.1, top, top + 1.3, EARTH);
        }
      }
    }
    along += length;
  });
}

/** A buttress that leans: a round foot at one place and a smaller round top at another. */
function cone(out: Solids, low: Flat, high: Flat, z0: number, z1: number, r0: number, r1: number): void {
  const [a, b] = [circle(low[0], low[1], r0, 12), circle(high[0], high[1], r1, 12)];
  a.forEach((p, i) => {
    const j = (i + 1) % a.length;
    out.quad([p[0], p[1], z0], [a[j]![0], a[j]![1], z0], [b[j]![0], b[j]![1], z1], [b[i]![0], b[i]![1], z1], EARTH);
  });
  out.disc(high[0], high[1], z1, r1, ROOF, 12);
}

/** A round tower that narrows upwards, under a crown of merlons. */
function turret(out: Solids, x: number, y: number, height: number, r: number, face: Surface): void {
  out.round(x, y, -4, height, r, r * 0.74, face, 16).disc(x, y, height, r * 0.74, ROOF, 16);
  for (const [px, py] of circle(x, y, r * 0.66, 9)) out.box(px, py, r * 0.2, r * 0.2, height, height + 1.2, face);
}

/**
 * A gate of the city or the Ark: an arch between two round towers `tower` wide at their foot, of mud brick or of fired `brick`.
 * With `gallery` a lodge on wooden posts stands on top, as over the gate of the Ark, and a paved `ramp` that many metres long leads up to it.
 */
export function darvoza(out: Solids, { width, depth, height, tower, brick, gallery, ramp }: Of<'darvoza'>, look: Look): void {
  const face = brick ? BRICK : EARTH;
  const ruin = look === 'ruin';
  const top = ruin ? height * 0.55 : height;
  const r = tower / 2;
  const between = width - tower;
  out.box(0, 0, between, depth, -4, top, face, ROOF);
  const arch = patterned(face, MATERIAL.arcade, between * 0.72, top * 0.72);
  for (const side of [1, -1]) {
    const y = side * (depth / 2 + 0.06);
    out.wall([(side * between) / 2, y], [(-side * between) / 2, y], -1, top, arch);
  }
  for (const side of [-1, 1]) turret(out, (side * between) / 2, depth / 2 - r * 0.4, ruin ? top * 0.8 : height * 1.06, r, face);
  if (ruin) return;
  if (gallery) {
    out.box(0, -depth * 0.15, between * 0.95, depth * 0.6, height, height + 3.4, patterned(BRICK, MATERIAL.arcade, 2.6, 3), ROOF);
    for (let i = 0; i < 6; i++) out.box(-between * 0.42 + (between * 0.84 * i) / 5, depth * 0.38, 0.35, 0.35, height, height + 3.2, WOOD);
    out.box(0, depth * 0.3, between * 0.98, depth * 0.36, height + 3.2, height + 3.6, WOOD, ROOF);
  } else {
    for (let i = 0; i < 6; i++) out.box(-between * 0.4 + (between * 0.8 * i) / 5, depth / 2 - 0.6, 0.9, 0.9, height, height + 1.2, face);
  }
  if (ramp) {
    const [half, y0, y1, up] = [between * 0.36, depth / 2, depth / 2 + ramp, height * 0.16];
    out.quad([-half, y1, 0.1], [half, y1, 0.1], [half, y0, up], [-half, y0, up], DARK_BRICK);
    out.quad([half, y1, -1], [half, y0, -1], [half, y0, up], [half, y1, 0.1], EARTH).quad([-half, y0, -1], [-half, y1, -1], [-half, y1, 0.1], [-half, y0, up], EARTH);
  }
}

/**
 * The tomb of the Samanids: a cube of woven brick that narrows a little, `width` at its foot, with a door in each side, round columns
 * at the corners, a gallery of small arches below the cornice, a half-round dome and four little domes.
 */
export function samanid(out: Solids, { width, wall, height }: Of<'samanid'>): void {
  const [low, high] = [rectangle(0, 0, width, width), rectangle(0, 0, width * 0.93, width * 0.93)];
  low.forEach((a, i) => {
    const j = (i + 1) % 4;
    const [b, c, d] = [low[j]!, high[j]!, high[i]!];
    out.quad([a[0], a[1], -1], [b[0], b[1], -1], [c[0], c[1], wall], [d[0], d[1], wall], WOVEN, [[0, 0], [width, 0], [width, wall], [0, wall]]);
  });
  out.lid(high, wall, ROOF);
  const half = width / 2;
  const door = patterned(DARK_BRICK, MATERIAL.arcade, width * 0.3, wall * 0.58);
  const gallery = patterned(BRICK, MATERIAL.arcade, width / 11, wall * 0.13);
  for (const [nx, ny] of [[0, 1], [0, -1], [1, 0], [-1, 0]] as const) {
    // Along the side, so that the wall shows outwards.
    const [dx, dy] = [-ny, nx];
    const strip = (wide: number, at: number, z0: number, z1: number, surface: Surface) =>
      out.wall([nx * at - (dx * wide) / 2, ny * at - (dy * wide) / 2], [nx * at + (dx * wide) / 2, ny * at + (dy * wide) / 2], z0, z1, surface);
    strip(width * 0.34, half + 0.12, 0, wall * 0.62, door);
    strip(width * 0.86, half - width * 0.02, wall * 0.8, wall * 0.93, gallery);
    out.box(nx * half * 0.94, ny * half * 0.94, ny ? width * 0.97 : 0.5, ny ? 0.5 : width * 0.97, wall * 0.95, wall + 0.3, BRICK);
  }
  for (const [x, y] of low) out.round(x * 0.97, y * 0.97, -1, wall * 0.92, width * 0.055, width * 0.045, WOVEN, 10);
  const r = width * 0.34;
  out.round(0, 0, wall, wall + 0.5, r * 1.04, r, BRICK, 24).dome(0, 0, wall + 0.5, r, height - wall - 0.5, BRICK, { sides: 24, rings: 6 });
  for (const [x, y] of rectangle(0, 0, width * 0.78, width * 0.78)) {
    out.round(x, y, wall, wall + 0.7, width * 0.06, width * 0.06, BRICK, 10).dome(x, y, wall + 0.7, width * 0.06, width * 0.07, BRICK, { sides: 10, rings: 3 });
  }
}

/**
 * The Kalan minaret of the Karakhanids and those that copy it: a round shaft of brick in bands of different patterns that narrows from
 * `diameter` to `narrow`, a band of blue glaze, and a lantern of open arches on a cornice that steps out.
 */
export function kalon(out: Solids, { diameter, narrow, height }: Of<'kalon'>): void {
  const [r0, r1] = [diameter / 2, narrow / 2];
  const lantern = height * 0.8;
  const cornice = lantern - narrow * 0.42;
  const bands = Math.max(5, Math.round(height / 3.4));
  const at = (z: number) => r0 + ((r1 - r0) * z) / cornice;
  out.round(0, 0, -2, 0.9, r0 * 1.12, r0 * 1.1, BRICK, 24).disc(0, 0, 0.9, r0 * 1.1, BRICK, 24);
  for (let i = 0; i < bands; i++) {
    const [z0, z1] = [(cornice * i) / bands, (cornice * (i + 1)) / bands];
    const ring = (z1 - z0) * 0.16;
    out.round(0, 0, z0, z1 - ring, at(z0), at(z1 - ring), { ...WOVEN, colour: i % 2 ? [192, 156, 108] : [206, 172, 126], a: i % 3 ? 0.9 : 1.5, b: i % 3 ? 1.1 : 1.6 }, 24);
    out.round(0, 0, z1 - ring, z1, at(z1 - ring) * 1.025, at(z1) * 1.025, i === bands - 1 ? TURQUOISE : DARK_BRICK, 24);
  }
  // Niches carry the gallery out over the shaft, and again the roof over the gallery.
  const wide = r1 * 1.42;
  out.round(0, 0, cornice, lantern, r1, wide, patterned(BRICK, MATERIAL.arcade, narrow * 0.2, narrow * 0.2), 24).disc(0, 0, lantern, wide, ROOF, 24);
  const eaves = height * 0.915;
  out.round(0, 0, lantern, eaves, wide * 0.9, wide * 0.9, patterned(BRICK, MATERIAL.arcade, (Math.PI * 1.8 * wide) / 16, (eaves - lantern) * 0.85), 32);
  out.round(0, 0, eaves, height * 0.96, wide * 0.9, wide * 1.14, patterned(BRICK, MATERIAL.arcade, narrow * 0.18, narrow * 0.2), 24).disc(0, 0, height * 0.96, wide * 1.14, ROOF, 24);
  out.round(0, 0, height * 0.96, height, wide * 0.4, wide * 0.14, BRICK, 12).disc(0, 0, height, wide * 0.14, BRICK, 12);
}

/** Chor Minor: a square hall under a low dome, with a round tower under a blue dome at each corner, up to `height`. */
export function chorminor(out: Solids, { width, depth, wall, height }: Of<'chorminor'>): void {
  const r = Math.min(width, depth) * 0.155;
  const [bw, bd] = [width - 2 * r, depth - 2 * r];
  out.box(0, 0, bw, bd, -2, wall, BRICK, ROOF);
  for (const side of [1, -1]) {
    const y = side * (bd / 2 + 0.06);
    out.wall([(side * bw) / 2, y], [(-side * bw) / 2, y], 0, wall, patterned(BRICK, MATERIAL.arcade, bw * 0.62, wall * 0.74));
  }
  out.dome(0, 0, wall, Math.min(bw, bd) * 0.36, Math.min(bw, bd) * 0.3, BRICK, { sides: 20, rings: 5 });
  rectangle(0, 0, bw, bd).forEach(([x, y], i) => {
    const drum = height * 0.78;
    out.round(x, y, -2, drum - 1.6, r, r * 0.94, { ...WOVEN, a: 0.7 + i * 0.15 }, 16);
    out.round(x, y, drum - 1.6, drum, r * 0.94, r * 1.02, patterned(BRICK, MATERIAL.arcade, r * 0.7, 1.4), 16);
    out.round(x, y, drum, drum + 0.35, r * 1.02, r * 1.02, TURQUOISE, 16);
    out.dome(x, y, drum + 0.35, r * 1.02, height - drum - 0.35, TURQUOISE, { sides: 16, rings: 6 });
  });
}

/**
 * A trading dome over a crossing of streets: a tall dome with ribs on a drum with windows, `dome` across and up to `top`, over four arches,
 * and small domes over the shops around it.
 */
export function toqi(out: Solids, { width, depth, height, dome, top }: Of<'toqi'>, look: Look): void {
  const face = patterned(BRICK, MATERIAL.arcade, 5, height * 0.62);
  out.box(0, 0, width, depth, -2, look === 'ruin' ? height * 0.5 : height, face, ROOF);
  if (look === 'ruin') return;
  // The arches of the streets, higher than the shops beside them.
  const [wide, high] = [dome * 0.52, height * 1.3];
  for (const [x, y, w, d] of [[0, depth / 2 - 1.4, wide, 3], [0, -depth / 2 + 1.4, wide, 3], [width / 2 - 1.4, 0, 3, wide], [-width / 2 + 1.4, 0, 3, wide]] as const) {
    out.box(x, y, w, d, -2, high, patterned(BRICK, MATERIAL.arcade, wide * 0.94, high * 0.84), ROOF);
  }
  const step = Math.max(4.5, dome * 0.42);
  const [columns, rows] = [Math.max(2, Math.round(width / step)), Math.max(2, Math.round(depth / step))];
  for (let i = 0; i < columns; i++) {
    for (let j = 0; j < rows; j++) {
      const [x, y] = [-width / 2 + ((i + 0.5) * width) / columns, -depth / 2 + ((j + 0.5) * depth) / rows];
      const r = Math.min(width / columns, depth / rows) * 0.42;
      if (Math.hypot(x, y) < dome * 0.56 + r) continue;
      out.dome(x, y, height, r, r * 0.75, DARK_BRICK, { sides: 12, rings: 3, open: r * 0.22 });
    }
  }
  persianDome(out, 0, 0, height, dome, top, 'brick', 16);
}
