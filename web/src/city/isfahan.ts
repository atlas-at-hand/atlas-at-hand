// Solids for the buildings of Isfahan: mosques and schools around a court with four great arches and a tiled dome,
// palaces with a porch of tall wooden columns, brick minarets of the Seljuks, the covered bazaar and the towers of the
// pigeons in the fields. landmarks.ts calls them. Sizes are those of the recipe in content/isfahan/landmarks.yaml.

import { LIMESTONE, STONE_ROOF } from './aleppo';
import { type Colour, MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Glaze, Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** Yellow fired brick, mud plaster, and the glazed tiles of the Safavids: turquoise on domes, deep blue in courts. */
const BRICK: Surface = { material: MATERIAL.plain, colour: [196, 162, 116] };
const MUD: Surface = { material: MATERIAL.plain, colour: [184, 160, 124] };
const PLASTER: Surface = { material: MATERIAL.plain, colour: [226, 214, 190] };
const GLAZES: Record<Glaze, Colour> = { turquoise: [70, 148, 166], blue: [52, 96, 148], cream: [214, 192, 150], brick: [190, 152, 104], green: [88, 140, 112] };
const glazed = (glaze: Glaze): Surface => (glaze === 'brick' ? { ...BRICK, colour: GLAZES.brick } : { material: MATERIAL.carved, colour: GLAZES[glaze], a: 1.5, b: 1.8 });
const TILES: Surface = { material: MATERIAL.plain, colour: [62, 104, 146] };
const ROOF: Surface = { material: MATERIAL.terrace, colour: [196, 176, 140] };
const COURT: Surface = { ...S.paving, colour: [206, 196, 176] };
const DEBRIS: Surface = { material: MATERIAL.sand, colour: [176, 164, 142] };
const WOOD: Surface = { material: MATERIAL.plain, colour: [120, 88, 60] };

/** A tall arched portal that stands out of a wall and over it, the pishtaq. Its arch looks to +y, or to -y where `back`. */
function pishtaq(out: Solids, x: number, y: number, wide: number, high: number, deep: number, face: Surface, back = false): void {
  out.box(x, y, wide, deep, -3, high, face, ROOF);
  const arch = patterned(face, MATERIAL.arcade, wide * 0.62, high * 0.8);
  // A wall shows to the right of the way it runs.
  const at = back ? y - deep / 2 - 0.05 : y + deep / 2 + 0.05;
  if (back) out.wall([x - wide / 2, at], [x + wide / 2, at], -3, high, arch);
  else out.wall([x + wide / 2, at], [x - wide / 2, at], -3, high, arch);
}

/** The same arch on a side of the court, looking to +x, or to -x where `back`. */
function sideArch(out: Solids, x: number, y: number, wide: number, high: number, deep: number, face: Surface, back: boolean): void {
  out.box(x, y, deep, wide, -3, high, face, ROOF);
  const arch = patterned(face, MATERIAL.arcade, wide * 0.62, high * 0.8);
  const at = back ? x - deep / 2 - 0.05 : x + deep / 2 + 0.05;
  if (back) out.wall([at, y + wide / 2], [at, y - wide / 2], -3, high, arch);
  else out.wall([at, y - wide / 2], [at, y + wide / 2], -3, high, arch);
}

/** A dome on a tall drum, slightly swollen and drawn to a point, as the Safavids built them, or a lower one of brick. With `ribs` it swells more, as a melon of the Timurids. */
export function persianDome(out: Solids, x: number, y: number, low: number, diameter: number, top: number, glaze: Glaze = 'turquoise', ribs = 0): void {
  const r = diameter / 2;
  const shell = glazed(glaze);
  const tall = top - low;
  const swollen = glaze !== 'brick';
  const rise = swollen ? Math.min(diameter * 0.78, tall * 0.62) : Math.min(r * 1.15, tall * 0.7);
  const springs = top - rise;
  // The square room turns into an octagon and then into the drum, which carries a band of writing.
  const zone = Math.max(low, low + (springs - low) * 0.25);
  if (zone > low + 0.2) out.box(x, y, diameter * 1.06, diameter * 1.06, low - 1, zone, BRICK, ROOF);
  if (springs > zone + 0.2) {
    out.round(x, y, zone, springs - 1.6, r * 1.0, r * 1.0, patterned(swollen ? TILES : BRICK, MATERIAL.arcade, (Math.PI * diameter) / 16, Math.max(2, (springs - zone) * 0.6)), 24);
    out.round(x, y, springs - 1.6, springs, r, r, swollen ? { material: MATERIAL.plain, colour: [236, 232, 220] } : BRICK, 24);
  }
  const curve: [number, number][] = ribs
    ? [[0, 1], [0.14, 1.1], [0.3, 1.13], [0.46, 1.05], [0.6, 0.9], [0.73, 0.68], [0.85, 0.42], [0.94, 0.17], [1, 0.02]]
    : swollen
      ? [[0, 1], [0.12, 1.05], [0.28, 1.06], [0.45, 0.97], [0.6, 0.82], [0.74, 0.62], [0.86, 0.38], [0.95, 0.15], [1, 0.02]]
      : [[0, 1], [0.2, 0.98], [0.4, 0.9], [0.6, 0.74], [0.78, 0.5], [0.92, 0.22], [1, 0.02]];
  curve.slice(1).forEach(([z1, r1], i) => {
    const [z0, r0] = curve[i]!;
    if (ribs) melon(out, x, y, springs + rise * z0, springs + rise * z1, r * r0, r * r1, shell, ribs);
    else out.round(x, y, springs + rise * z0, springs + rise * z1, r * r0, r * r1, shell, 24);
  });
  out.round(x, y, top - 0.2, top + Math.max(1, diameter * 0.1), 0.2, 0.06, S.gold, 6);
}

/** A band of a ribbed dome: each rib a ridge between two grooves that lie a little further in. */
function melon(out: Solids, x: number, y: number, z0: number, z1: number, r0: number, r1: number, shell: Surface, ribs: number): void {
  const spot = (k: number, r: number, z: number) => {
    const angle = (k * Math.PI) / ribs;
    const deep = k % 2 === 0 ? 0.93 : 1;
    return [x + r * deep * Math.cos(angle), y + r * deep * Math.sin(angle), z] as const;
  };
  for (let k = 0; k < 2 * ribs; k++) out.quad(spot(k, r0, z0), spot(k + 1, r0, z0), spot(k + 1, r1, z1), spot(k, r1, z1), shell);
}

/** A slender minaret: of brick under bands of tiles with a balcony on niches and a little wooden lantern, or of bare brick as the Seljuks built them. */
export function slender(out: Solids, x: number, y: number, low: number, height: number, glaze: Glaze = 'turquoise'): void {
  const r = Math.min(3, Math.max(1.1, height / 18));
  const bare = glaze === 'brick';
  const shaft = bare ? patterned(BRICK, MATERIAL.carved, 0.9, 1.1) : glazed(glaze);
  const balcony = low + height * (bare ? 0.86 : 0.82);
  out.round(x, y, low - 2, balcony - r, r * 1.08, r * 0.92, shaft, 16);
  out.round(x, y, balcony - r, balcony, r * 0.92, r * 1.45, bare ? BRICK : TILES, 16).disc(x, y, balcony, r * 1.45, BRICK, 16);
  if (bare) {
    out.round(x, y, balcony, low + height, r * 0.75, r * 0.6, shaft, 12).disc(x, y, low + height, r * 0.6, BRICK, 12);
    return;
  }
  // The lantern of the muezzin: posts under a small roof.
  const lantern = low + height * 0.93;
  for (const [px, py] of circle(x, y, r * 0.85, 6)) out.box(px, py, 0.3, 0.3, balcony, lantern, WOOD);
  out.round(x, y, lantern, lantern + 0.8, r * 1.15, r * 1.15, WOOD, 12).disc(x, y, lantern + 0.8, r * 1.15, WOOD, 12);
  out.round(x, y, lantern + 0.8, low + height, r * 0.7, 0.05, glazed(glaze), 10);
}

/**
 * A mosque, a school or a shrine of Iran: walls of brick around a court, a great arch in the middle of each side of the court, and
 * a dome behind the one towards Mecca, at the back. A front portal leads in. Without a court it is a hall under its dome.
 */
export function iwan(out: Solids, shape: Of<'iwan'>, look: Look): void {
  const { width, depth, height, court, iwans = court ? 4 : 0, iwan: high = height * 1.6, dome, domes = [], minarets = [], portal, vaults, colour = 'brick', bare = false } = shape;
  const wall = colour === 'plaster' ? PLASTER : colour === 'mud' ? MUD : BRICK;
  const ring = rectangle(0, 0, width, depth);
  if (look === 'ruin') {
    const random = dice(Math.round(width * 13 + depth));
    ring.forEach((from, i) => {
      const to = ring[(i + 1) % 4]!;
      for (let k = 0; k < 7; k++) {
        if (random() < 0.35) continue;
        const spot = (t: number): Flat => [from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t];
        const [a, b] = [spot(k / 7), spot((k + 1) / 7)];
        const top = height * (0.2 + random() * 0.6);
        out.wall(a, b, -2, top, MUD).wall(b, a, -2, top, MUD);
      }
    });
    return;
  }
  const face = patterned(wall, MATERIAL.arcade, 5.5, Math.min(height, 9));
  let along = 0;
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    out.wall(from, to, -4, height, colour === 'mud' ? wall : face, along);
    along += Math.hypot(to[0] - from[0], to[1] - from[1]);
  });
  // Where its middle lies: nearer the front, so that the hall towards Mecca is deeper.
  const [w, d] = court ?? [0, 0];
  const cy = court ? Math.min(depth / 2 - d / 2 - 4, (depth - d) * 0.12) : 0;
  if (court) {
    const [left, right, low, high_] = [-w / 2, w / 2, cy - d / 2, cy + d / 2];
    const sides: Flat[][] = [
      [[-width / 2, -depth / 2], [width / 2, -depth / 2], [width / 2, low], [-width / 2, low]],
      [[-width / 2, high_], [width / 2, high_], [width / 2, depth / 2], [-width / 2, depth / 2]],
      [[-width / 2, low], [left, low], [left, high_], [-width / 2, high_]],
      [[right, low], [width / 2, low], [width / 2, high_], [right, high_]],
    ];
    for (const part of sides) {
      out.lid(part, height, ROOF);
      if (vaults) roofDomes(out, part, height, vaults);
    }
    // Two storeys of arches around the court, tiled where the recipe says so.
    const arcade = patterned(colour === 'tiled' ? TILES : wall, MATERIAL.arcade, 4.2, Math.min(height / 2, 6));
    const inner = rectangle(0, cy, w, d);
    inner.forEach((from, k) => {
      const to = inner[(k + 1) % 4]!;
      out.wall(to, from, 0, height, arcade);
    });
    out.lid(inner, 0.3, COURT);
    // The pool for washing in the middle of the court.
    const pool = Math.min(w, d) * 0.2;
    out.box(0, cy, pool * 1.2, pool, 0, 0.6, S.marble, null).lid(rectangle(0, cy, pool * 1.1, pool * 0.9), 0.45, S.water);
    // The great arches in the middle of the sides, the one towards Mecca the highest.
    const arch = !bare && (colour === 'tiled' || colour === 'brick') ? TILES : wall;
    const spots: [number, number, number, boolean, boolean][] = [[0, low, high, true, false], [0, high_, high * 0.82, true, true], [left, cy, high * 0.82, false, false], [right, cy, high * 0.82, false, true]];
    for (const [x, y, tall, alongX, back] of spots.slice(0, iwans === 2 ? 2 : iwans)) {
      const wide = Math.min((alongX ? w : d) * 0.34, tall * 0.62);
      const deep = Math.max(6, wide * 0.55);
      // Each stands outside the court, with its arch on the court's edge.
      if (alongX) pishtaq(out, x, back ? y + deep / 2 : y - deep / 2, wide, tall, deep, arch, back);
      else sideArch(out, back ? x + deep / 2 : x - deep / 2, y, wide, tall, deep, arch, back);
    }
  } else {
    out.lid(ring, height, ROOF);
    if (vaults) roofDomes(out, ring, height, vaults);
  }
  if (portal) {
    const [wide, tall] = portal;
    pishtaq(out, 0, depth / 2 + 3, wide, tall, 8, bare || colour === 'mud' ? wall : TILES);
  }
  if (dome) {
    const [x, y] = dome.at ?? [0, court ? (-depth / 2 + (cy - d / 2)) / 2 : 0];
    persianDome(out, x, y, height, dome.diameter, dome.top, dome.glaze, dome.ribs);
  }
  for (const { at: [x, y], diameter, top, glaze, ribs } of domes) {
    if (Math.abs(x) > width / 2 || Math.abs(y) > depth / 2) out.box(x, y, diameter * 1.1, diameter * 1.1, -3, height, face, ROOF);
    persianDome(out, x, y, height, diameter, top, glaze, ribs);
  }
  for (const { at: [x, y], height: tall, glaze, low = 0 } of minarets) slender(out, x, y, low, tall, glaze);
}

/** Small domes in rows on a flat roof, as over halls of pillars and the lanes of the bazaar, with an opening for light in each. */
function roofDomes(out: Solids, ring: readonly Flat[], low: number, step: number): void {
  const [x0, x1] = [Math.min(...ring.map((p) => p[0])), Math.max(...ring.map((p) => p[0]))];
  const [y0, y1] = [Math.min(...ring.map((p) => p[1])), Math.max(...ring.map((p) => p[1]))];
  const [columns, rows] = [Math.max(1, Math.round((x1 - x0) / step)), Math.max(1, Math.round((y1 - y0) / step))];
  const r = Math.min((x1 - x0) / columns, (y1 - y0) / rows) * 0.42;
  if (r < 0.8) return;
  for (let i = 0; i < columns; i++) {
    for (let j = 0; j < rows; j++) out.dome(x0 + ((i + 0.5) * (x1 - x0)) / columns, y0 + ((j + 0.5) * (y1 - y0)) / rows, low, r, r * 0.6, MUD, { sides: 8, rings: 2, open: r * 0.18 });
  }
}

/**
 * A palace pavilion: a hall behind a porch of tall wooden columns under a flat roof, the talar. Where `base` is set the porch stands
 * on a gatehouse that high, as at Ali Qapu. An octagon is a garden pavilion open on all sides.
 */
export function talar(out: Solids, { width, depth, height, porch, base = 0, plan = 'square', colour = 'plaster', lantern }: Of<'talar'>): void {
  const wall = colour === 'brick' ? BRICK : PLASTER;
  const [ahead, columns] = porch ?? [0, 0];
  if (plan === 'octagon') {
    const r = Math.min(width, depth) / 2;
    const points = circle(0, 0, r / Math.cos(Math.PI / 8), 8);
    out.prism(points, -2, height, patterned(wall, MATERIAL.arcade, r * 0.7, height * 0.8), ROOF);
    if (lantern) persianDome(out, 0, 0, height, lantern, height + lantern * 0.9, 'cream');
  } else {
    const back = -depth / 2;
    const body = depth - ahead;
    if (base > 0) out.box(0, back + body + ahead / 2, width, ahead, -2, base, patterned(wall, MATERIAL.arcade, width / 3, base * 0.8), ROOF);
    out.box(0, back + body / 2, width, body, -2, height, patterned(wall, MATERIAL.windows, 3.6, Math.min(5, height / 3)), ROOF);
    if (ahead > 0 && columns > 0) {
      // The porch's roof of painted wood on its columns, as high as the hall.
      const [front, low] = [back + body, base];
      const rows = Math.max(1, Math.round(ahead / (width / columns)));
      for (let i = 0; i < columns; i++) {
        for (let j = 0; j < rows; j++) {
          const x = -width / 2 + (width * (i + 0.5)) / columns;
          out.column(x, front + (ahead * (j + 0.7)) / (rows + 0.2), low, height - low - 1, WOOD, Math.min(0.45, height / 40));
        }
      }
      out.box(0, front + ahead / 2, width + 1, ahead + 1, height - 1, height, WOOD, ROOF);
    }
    if (lantern) persianDome(out, 0, back + body / 2, height, lantern, height + lantern * 0.8, 'cream');
  }
}

/** A tower for pigeons, whose droppings fed the melon fields: round, of mud brick with bands of white plaster, crowned by turrets. */
export function dovecote(out: Solids, { diameter, height, turrets = 8 }: Of<'dovecote'>): void {
  const r = diameter / 2;
  const body = height * 0.8;
  out.round(0, 0, -2, body * 0.55, r, r * 0.95, MUD, 20);
  out.round(0, 0, body * 0.55, body * 0.62, r * 0.95, r * 0.95, PLASTER, 20);
  out.round(0, 0, body * 0.62, body, r * 0.95, r * 0.92, MUD, 20).disc(0, 0, body, r * 0.92, ROOF, 20);
  out.round(0, 0, body - 0.6, body, r * 0.93, r * 0.93, PLASTER, 20);
  const small = Math.max(0.8, r * 0.22);
  for (const [x, y] of circle(0, 0, r * 0.72, turrets)) {
    out.round(x, y, body, height - small * 0.6, small, small * 0.9, MUD, 8).round(x, y, height - small * 0.6, height - small * 0.4, small * 0.9, small * 0.9, PLASTER, 8);
    out.dome(x, y, height - small * 0.4, small * 0.9, small * 0.5, MUD, { sides: 8, rings: 2 });
  }
  out.round(0, 0, body, height + small, small * 1.3, small * 1.2, MUD, 10).dome(0, 0, height + small, small * 1.2, small * 0.7, PLASTER, { sides: 10, rings: 2 });
}

/** A minaret that stands alone, of bare brick laid in patterns, with a balcony near its top. */
export function menar(out: Solids, { diameter, height, glaze = 'brick' }: Of<'menar'>, look: Look): void {
  if (look === 'ruin') {
    out.round(0, 0, -2, height, diameter / 2, diameter * 0.42, patterned(BRICK, MATERIAL.carved, 0.9, 1.1), 16).disc(0, 0, height, diameter * 0.42, BRICK, 16);
    return;
  }
  const r = diameter / 2;
  const shaft = patterned(BRICK, MATERIAL.carved, 0.9, 1.1);
  const balcony = height * 0.84;
  out.round(0, 0, -2, balcony - r * 0.6, r, r * 0.66, shaft, 16);
  out.round(0, 0, balcony - r * 0.6, balcony, r * 0.66, r * 0.95, glaze === 'brick' ? BRICK : glazed(glaze), 16).disc(0, 0, balcony, r * 0.95, BRICK, 16);
  out.round(0, 0, balcony, height, r * 0.5, r * 0.44, glaze === 'brick' ? shaft : glazed(glaze), 12).disc(0, 0, height, r * 0.44, BRICK, 12);
}

/**
 * The covered bazaar: a lane under a row of small brick domes with openings for light, between shops. `path` runs along it in
 * metres from the landmark's place, and the domes over a crossing are larger.
 */
export function bazaar(out: Solids, { width, height, path, stone }: Of<'bazaar'>, look: Look = 'whole'): void {
  const [wall, roof] = stone ? [LIMESTONE, STONE_ROOF] : [MUD, ROOF];
  const fallen = stone && look === 'ruin';
  for (let i = 0; i + 1 < path.length; i++) {
    const [a, b] = [path[i]!, path[i + 1]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 1) continue;
    const [dx, dy] = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    const [nx, ny] = [-dy * (width / 2), dx * (width / 2)];
    const ring: Flat[] = [[a[0] - nx, a[1] - ny], [b[0] - nx, b[1] - ny], [b[0] + nx, b[1] + ny], [a[0] + nx, a[1] + ny]];
    if (fallen) {
      // Walls without their vaults, and rubble in the lane.
      ragged(out, ring, 0, height * 0.8, wall, 1.1, 17 + i);
      out.lid(ring, 0.5, DEBRIS);
      continue;
    }
    out.prism(ring, -2, height, wall, roof);
    const bays = Math.max(1, Math.round(length / (width * 0.9)));
    for (let k = 0; k < bays; k++) {
      const t = (k + 0.5) / bays;
      out.dome(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, height, width * 0.38, width * 0.28, stone ? roof : wall, { sides: 8, rings: 2, open: width * 0.06 });
    }
    if (i > 0) out.dome(a[0], a[1], height, width * 0.6, width * 0.45, stone ? roof : wall, { sides: 10, rings: 3, open: width * 0.1 });
  }
}

