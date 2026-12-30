// Solids for Barcelona: the broad churches of Catalan Gothic, Gaudí's houses and his church in the steps in which it grew,
// and the towers and the hotel of 1992 and after. landmarks.ts calls them. Sizes are those of the recipes in
// content/barcelona/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Landmark, Shape } from './model';
import { ragged } from './ruins';
import { circle, rectangle, type Point, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Look = Landmark['phases'][number]['look'];
type Flat = readonly [x: number, y: number];

/** The grey-gold sandstone of Montjuïc, which most of the old city is built of. */
const MONTJUIC: Surface = { ...S.travertine, colour: [178, 160, 130] };
const SHADE: Surface = { ...S.travertine, colour: [150, 134, 108] };
const ROOF: Surface = { ...S.paving, colour: [190, 158, 126] };
const DARK = S.dark;
const NEW: Surface = { ...S.travertine, colour: [206, 194, 170] };
const WHITE: Surface = { ...S.marble, colour: [236, 236, 232] };
const STEEL: Surface = { ...S.lead, colour: [196, 200, 204] };

const GLASSY: Surface = { material: MATERIAL.glass, colour: [112, 138, 158], a: 3, b: 3.6 };

/** A bar between two points, seen from every side. */
function bar(out: Solids, a: Point, b: Point, thick: number, skin: Surface): void {
  const [dx, dy, dz] = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const long = Math.hypot(dx, dy, dz) || 1;
  const flat = Math.hypot(dx, dy);
  const [ux, uy] = flat > 0.01 ? [-dy / flat, dx / flat] : [1, 0];
  const [vx, vy, vz] = [(-uy * dz) / long, (ux * dz) / long, (uy * dx - ux * dy) / long];
  const h = thick / 2;
  const ring = ([x, y, z]: Point) => ([[1, 1], [-1, 1], [-1, -1], [1, -1]] as const).map(([p, q]) => [x + (ux * p + vx * q) * h, y + (uy * p + vy * q) * h, z + vz * q * h] as const);
  const [foot, head] = [ring(a), ring(b)];
  for (let i = 0; i < 4; i++) {
    const j = (i + 1) % 4;
    out.quad(foot[i]!, foot[j]!, head[j]!, head[i]!, skin).quad(foot[j]!, foot[i]!, head[i]!, head[j]!, skin);
  }
}

/** An upright disc that looks to the front, or to the back with `back`. */
function eye(out: Solids, x: number, y: number, z: number, r: number, skin: Surface, back = false): void {
  const ring = circle(0, 0, r, 14).map(([u, v]) => [back ? x + u : x - u, y, z + v] as const);
  for (let k = 1; k + 1 < ring.length; k++) out.triangle(ring[0]!, ring[k]!, ring[k + 1]!, skin);
}

/** A tall pointed window or door on the front at `y`. */
function lancet(out: Solids, x: number, y: number, low: number, wide: number, high: number, skin: Surface = DARK): void {
  out.box(x, y, wide, 0.3, low, low + high * 0.72, skin, null);
  out.triangle([x + wide / 2, y + 0.16, low + high * 0.72], [x - wide / 2, y + 0.16, low + high * 0.72], [x, y + 0.16, low + high], skin);
}

/** Eight sides around a middle, `r` to a corner, with a side to the front. */
const eight = (x: number, y: number, r: number): Flat[] => circle(x, y, r, 8).map(([px, py]) => {
  const [c, s] = [Math.cos(Math.PI / 8), Math.sin(Math.PI / 8)];
  return [x + (px - x) * c - (py - y) * s, y + (px - x) * s + (py - y) * c] as const;
});

/** A bell tower with eight sides and a flat top, as most Catalan towers have. */
function bellTower(out: Solids, x: number, y: number, side: number, height: number): void {
  const r = side / 2 / Math.cos(Math.PI / 8);
  const cut = height * 0.76;
  out.prism(eight(x, y, r * 1.06), -4, height * 0.3, MONTJUIC, SHADE);
  out.prism(eight(x, y, r), height * 0.3, height, MONTJUIC, ROOF);
  for (const z of [0.3, 0.55, 0.75]) out.prism(eight(x, y, r * 1.09), height * z, height * z + 0.7, SHADE, SHADE);
  out.prism(eight(x, y, r * 1.1), height - 1.4, height, SHADE, ROOF);
  // Openings for the bells on every side.
  for (let i = 0; i < 8; i++) {
    const a = (i * Math.PI) / 4;
    const [nx, ny] = [Math.cos(a), Math.sin(a)];
    const d = (side / 2) * 1.02;
    const w = side * 0.1;
    const p = (s: number, z: number): Point => [x + nx * d - ny * s, y + ny * d + nx * s, z];
    out.quad(p(-w, cut + 1), p(w, cut + 1), p(w, height - 3.4), p(-w, height - 3.4), DARK);
    out.triangle(p(-w, height - 3.4), p(w, height - 3.4), p(0, height - 2), DARK);
  }
}

/** A thin openwork spire with crockets, as neo-Gothic builders drew them. */
function needle(out: Solids, x: number, y: number, low: number, high: number, wide: number, skin: Surface): void {
  const mid = low + (high - low) * 0.32;
  out.prism(eight(x, y, wide / 2), low, mid, patterned(skin, MATERIAL.colonnade, wide * 0.3, mid - low), skin);
  for (let i = 0; i < 4; i++) {
    const a = Math.PI / 4 + (i * Math.PI) / 2;
    out.round(x + Math.cos(a) * wide * 0.55, y + Math.sin(a) * wide * 0.55, low, mid + (high - mid) * 0.2, wide * 0.09, 0.05, skin, 4);
  }
  out.round(x, y, mid, high, wide * 0.42, 0.1, skin, 8);
}

/**
 * A church of Catalan Gothic: broad, with flat roofs of tiles in steps, bare walls between buttresses that stand out little, an apse with many sides,
 * and bell towers with eight sides and flat tops.
 */
export function catalana(out: Solids, { width, depth, height, aisles = 0.8, bays = 7, bells = [], spire, front = 'plain' }: Of<'catalana'>, look: Look): void {
  if (look === 'ruin' || look === 'floor') return ragged(out, rectangle(0, 0, width, depth), 0, height * (look === 'floor' ? 0.06 : 0.5), MONTJUIC, 1.4, width * 3 + depth);
  const w = width / 2;
  const nave = aisles < 1 ? width * 0.46 : width * 0.9;
  const low = aisles < 1 ? height * aisles : height;
  const apse = w * 0.8;
  const [back, ahead] = [-depth / 2 + apse, depth / 2];
  const long = ahead - back;
  const middle = (ahead + back) / 2;
  out.box(0, middle, width, long, -4, low, MONTJUIC, ROOF);
  if (aisles < 1) out.box(0, middle, nave, long, low, height, MONTJUIC, ROOF);
  // The apse, whose chapels stand between its buttresses.
  const half = (r: number): Flat[] => Array.from({ length: 8 }, (_, i) => {
    const a = Math.PI + (i * Math.PI) / 7;
    return [Math.cos(a) * r, back + 0.2 + Math.sin(a) * r * (apse / w)] as const;
  });
  out.prism(half(w), -4, low * 0.72, MONTJUIC, ROOF).prism(half(aisles < 1 ? nave * 0.62 : w * 0.92), low * 0.72, height, MONTJUIC, ROOF);
  for (let i = 1; i < 7; i++) {
    const a = Math.PI + (i * Math.PI) / 7;
    const [c, s] = [Math.cos(a), Math.sin(a) * (apse / w)];
    out.box(c * w * 0.95, back + s * w * 0.95, 1.6, 1.6, -4, low * 0.95, SHADE);
  }
  for (const side of [-1, 1]) {
    for (let i = 0; i <= bays; i++) {
      const y = ahead - (long * i) / bays;
      out.box(side * (w + 0.5), y - (i === 0 ? 0.8 : i === bays ? -0.8 : 0), 1.4, 1.5, -4, low + 0.9, SHADE);
      if (i === bays) continue;
      const at = y - long / bays / 2;
      const [tall, wide] = [low * 0.5, Math.min(2.6, (long / bays) * 0.3)];
      const x = side * (w + 0.06);
      const [p, q] = side > 0 ? [at - wide / 2, at + wide / 2] : [at + wide / 2, at - wide / 2];
      out.quad([x, p, low * 0.38], [x, q, low * 0.38], [x, q, low * 0.38 + tall * 0.8], [x, p, low * 0.38 + tall * 0.8], DARK);
      out.triangle([x, p, low * 0.38 + tall * 0.8], [x, q, low * 0.38 + tall * 0.8], [x, at, low * 0.38 + tall], DARK);
      if (aisles < 1 && height - low > 3) {
        const r = Math.min((height - low) * 0.34, 2.4);
        const up = (low + height) / 2;
        const ring = circle(0, 0, r, 10).map(([u, v]) => [side * (nave / 2 + 0.06), at + side * u, up + v] as const);
        for (let k = 1; k + 1 < ring.length; k++) out.triangle(ring[0]!, ring[k]!, ring[k + 1]!, DARK);
      }
    }
  }
  if (front === 'gothic') {
    // The front of the cathedral as it was built from 1887 to 1913: a gable over the door between two pinnacled towers, and an openwork spire behind it.
    out.box(0, ahead + 0.8, width * 0.94, 2.4, -4, height * 0.95, NEW);
    for (const x of [-0.42, -0.2, 0.2, 0.42]) {
      out.box(x * width, ahead + 1.6, 2.4, 3, -4, height * (Math.abs(x) < 0.3 ? 1.12 : 0.98), NEW);
      out.round(x * width, ahead + 1.6, height * (Math.abs(x) < 0.3 ? 1.12 : 0.98), height * (Math.abs(x) < 0.3 ? 1.55 : 1.3), 1.5, 0.1, NEW, 6);
    }
    out.gable(0, ahead + 1.9, width * 0.36, 1.6, height * 0.62, height * 0.42, NEW, NEW, 0);
    lancet(out, 0, ahead + 2.9, 0, width * 0.15, height * 0.48);
    for (const x of [-0.31, 0.31]) lancet(out, x * width, ahead + 2.1, height * 0.3, 2.6, height * 0.42);
  } else {
    lancet(out, 0, ahead + 0.2, 0, Math.min(7, width * 0.18), height * 0.32);
    if (front === 'rose') {
      const r = Math.min(4.6, width * 0.13);
      eye(out, 0, ahead + 0.12, height * 0.62, r * 1.18, SHADE);
      eye(out, 0, ahead + 0.24, height * 0.62, r, DARK);
      for (const x of [-0.27, 0.27]) out.box(x * width, ahead + 0.5, 1.8, 2, -4, height + 1, SHADE);
    }
  }
  for (const { x, y, side, height: high } of bells) bellTower(out, x, y, side, high);
  if (spire) {
    const y = ahead - width * 0.22;
    out.prism(eight(0, y, width * 0.17), height, height + (spire - height) * 0.22, patterned(NEW, MATERIAL.colonnade, 3, 9), NEW);
    needle(out, 0, y, height + (spire - height) * 0.22, spire, width * 0.24, NEW);
  }
}

/** A bell tower of the Sagrada Família: a long parabola with slots all the way up, and a pinnacle in colour. */
function honeycomb(out: Solids, x: number, y: number, height: number, stone: Surface, topped = true): void {
  const shaft = topped ? height * 0.82 : height;
  const r = 4.6;
  const at = (t: number) => r * Math.sqrt(Math.max(0.06, 1 - t * 0.88));
  const slots: Surface = { ...stone, material: MATERIAL.windows, a: 2.4, b: 3.2 };
  const n = 7;
  for (let i = 0; i < n; i++) out.round(x, y, i ? (shaft * i) / n : -4, (shaft * (i + 1)) / n, at(i / n), at((i + 1) / n), i < 2 ? stone : slots, 12);
  if (!topped) {
    out.disc(x, y, shaft, at(1), stone, 12);
    return;
  }
  const pale: Surface = { ...S.gold, colour: [214, 196, 120] };
  out.round(x, y, shaft, height * 0.95, at(1), 0.7, stone, 8);
  out.round(x, y, height * 0.93, height * 0.97, 0.6, 1.9, pale, 8).round(x, y, height * 0.97, height, 1.9, 0.2, WHITE, 8);
}

/** The Sagrada Família in the steps in which it grew. Its front is that of the Glory, not yet built, and the Nativity stands on its left. */
export function sagrada(out: Solids, { width, depth, height, built }: Of<'sagrada'>): void {
  const steps = ['crypt', 'apse', 'nativity', 'passion', 'nave', 'evangelists', 'mary', 'whole'] as const;
  const step = steps.indexOf(built);
  const cross = -depth * 0.14;
  const w = width / 2;
  const old = MONTJUIC;
  const apseY = -depth / 2 + 19;
  const walls = patterned(NEW, MATERIAL.recessed, 7, 15);
  const wide = [180, 360] as const;
  if (step === 0) {
    // The crypt under a low roof, and the first courses of the apse.
    out.round(0, apseY, -4, 4, 19, 19, old, 14, wide).lid(circle(0, apseY, 19, 28).filter(([, y]) => y <= apseY + 0.01), 4, ROOF);
    return;
  }
  // The apse: a ring of chapels with pinnacles.
  out.round(0, apseY, -4, 24, 19, 19, patterned(old, MATERIAL.recessed, 6, 12), 14, wide).round(0, apseY, 24, step >= 4 ? 32 : 26, 19, 13, old, 14, wide);
  for (let i = 0; i <= 7; i++) {
    const a = Math.PI + (i * Math.PI) / 7;
    out.round(Math.cos(a) * 18.4, apseY + Math.sin(a) * 18.4, 0, 38, 1.5, 0.15, old, 6);
  }
  const front = (side: -1 | 1, stone: Surface, tops: readonly number[]) => {
    const x = side * (w - 5);
    out.box(x, cross, 9, 34, -4, 22, stone, stone);
    // Three doors under steep gables that grow together.
    for (const [y, wide_, high] of [[cross, 12, 46], [cross - 11, 8, 30], [cross + 11, 8, 30]] as const) {
      out.round(x + side * 3, y, 0, high, wide_ / 2, 0.4, stone, 6);
      const px = x + side * (3 + wide_ / 2);
      const [p, q] = side > 0 ? [y - wide_ * 0.2, y + wide_ * 0.2] : [y + wide_ * 0.2, y - wide_ * 0.2];
      out.quad([px, p, 0], [px, q, 0], [px, q, high * 0.24], [px, p, high * 0.24], DARK);
    }
    [-15, -5.2, 5.2, 15].forEach((y, i) => honeycomb(out, x, cross + y, tops[i]!, stone));
  };
  if (step >= 2) front(-1, old, [98.5, 107, 107, 98.5]);
  if (step >= 3) front(1, SHADE, [107, 112, 112, 107]);
  if (step < 4) return;
  // The nave with its aisles, and the transept between the two fronts.
  const [from, to] = [apseY, depth / 2 - 2];
  out.box(0, (from + to) / 2, 45, to - from, -4, 30, walls, ROOF).box(0, (from + to) / 2, 21, to - from, 30, 45, walls, ROOF);
  out.box(0, cross, width - 14, 30, -4, 30, walls, ROOF).box(0, cross, width - 16, 16, 30, 45, walls, ROOF);
  for (let y = to - 5; y > cross + 18; y -= 7.5) {
    for (const side of [-1, 1]) {
      out.gable(side * 11, y, 1.4, 6, 45, 8, NEW, NEW, 0).gable(side * 22.6, y, 1.4, 6.6, 30, 8, NEW, NEW, 0);
      out.round(side * 22.6, y, 38, 41, 1, 0.9, { ...S.tiles, material: MATERIAL.plain, colour: [198, 120, 60] }, 6);
    }
  }
  out.box(0, to + 1, 45, 2, -4, 22, { ...S.concrete, material: MATERIAL.plain, colour: [186, 180, 168] });
  if (step < 5) {
    out.round(0, cross, 45, 60, 13, 12, NEW, 12).disc(0, cross, 60, 12, ROOF, 12);
    return;
  }
  const tower = (x: number, y: number, high: number, r: number) => {
    const n = 6;
    const at = (t: number) => r * Math.sqrt(Math.max(0.05, 1 - t * 0.93));
    for (let i = 0; i < n; i++) {
      const [a, b] = [i / n, (i + 1) / n];
      out.round(x, y, 40 + (high - 40) * a, 40 + (high - 40) * b, at(a), at(b), i < 5 ? patterned(NEW, MATERIAL.windows, 3, 5) : NEW, 12);
    }
  };
  for (const x of [-1, 1]) {
    for (const y of [-1, 1]) {
      tower(x * 12.5, cross + y * 12.5, 128, 5.6);
      out.dome(x * 12.5, cross + y * 12.5, 127, 2, 3, WHITE, { sides: 8, rings: 3 });
      for (const wing of [-1, 1]) bar(out, [x * 12.5, cross + y * 12.5, 129], [x * 12.5 + wing * 4, cross + y * 12.5, 134.4], 1.1, WHITE);
    }
  }
  if (step >= 6) {
    tower(0, apseY - 3, 131, 8);
    // The star of glass over the tower of Mary.
    const star: Surface = { ...S.marble, colour: [240, 240, 226] };
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI) / 6;
      const [c, s] = [Math.cos(a) * 3.8, Math.sin(a) * 3.8];
      bar(out, [-c, apseY - 3, 134.2 - s], [c, apseY - 3, 134.2 + s], 0.9, star);
    }
  }
  if (step >= 7) {
    tower(0, cross, height - 16.5, 10.5);
    // The cross has four arms, so that it shows from every side.
    const mid = height - 7;
    out.box(0, cross, 3.4, 3.4, height - 18, height, WHITE).box(0, cross, 13.5, 3.4, mid - 1.7, mid + 1.7, WHITE).box(0, cross, 3.4, 13.5, mid - 1.7, mid + 1.7, WHITE);
  } else {
    out.round(0, cross, 45, 84, 10.5, 9, NEW, 12).disc(0, cross, 84, 9, ROOF, 12);
  }
}

/** Gaudí's buildings that no other shape draws. */
export function gaudi(out: Solids, { form, width, depth, height }: Of<'gaudi'>, { at, outline }: Pick<Landmark, 'at' | 'outline'>): void {
  if (form === 'mila') {
    const ring = outline?.[0]?.[0];
    if (ring) out.at({ x: at[0], y: at[1], z: at[2], turn: 0 });
    mila(out, ring ?? rectangle(0, 0, width, depth), height);
  } else if (form === 'batllo') batllo(out, width, depth, height);
  else if (form === 'hall') hypostyle(out, width, depth, height);
  else lodge(out, width, depth, height);
}

/** Casa Milà: floors that swell and draw back like waves, and chimneys like helmets on the roof. */
function mila(out: Solids, ring: readonly Flat[], height: number): void {
  const stone: Surface = { ...S.travertine, colour: [214, 204, 182] };
  const iron: Surface = { ...S.dark, colour: [62, 60, 58] };
  const white: Surface = { ...S.marble, colour: [232, 226, 212] };
  const long = ring.map((a, i) => Math.hypot(ring[(i + 1) % ring.length]![0] - a[0], ring[(i + 1) % ring.length]![1] - a[1]));
  const whole = long.reduce((sum, l) => sum + l, 0);
  const points: { p: Flat; n: Flat }[] = [];
  const count = Math.round(whole / 2.2);
  let [side, start] = [0, 0];
  for (let k = 0; k < count; k++) {
    const s = (k * whole) / count;
    while (s >= start + long[side]!) start += long[side++]!;
    const [a, b] = [ring[side]!, ring[(side + 1) % ring.length]!];
    const t = (s - start) / long[side]!;
    points.push({ p: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], n: [(b[1] - a[1]) / long[side]!, -(b[0] - a[0]) / long[side]!] });
  }
  const floors = 7;
  const storey = height / floors;
  const wave = (k: number, floor: number, out_: number): Flat => {
    const { p, n } = points[k % count]!;
    const swell = 0.75 * Math.sin((k / count) * 2 * Math.PI * Math.round(whole / 13) + floor * 0.7) + out_;
    return [p[0] + n[0] * swell, p[1] + n[1] * swell];
  };
  for (let f = 0; f < floors; f++) {
    const [low, high] = [f ? f * storey : -4, (f + 1) * storey];
    for (let k = 0; k < count; k++) {
      const window = k % 3 === 1;
      const [a, b] = [wave(k, f, -0.5), wave(k + 1, f, -0.5)];
      out.wall(a, b, low, high - storey * 0.3, window ? DARK : stone);
      const [c, d] = [wave(k, f, 0.35), wave(k + 1, f, 0.35)];
      out.wall(c, d, high - storey * 0.3, high, f && k % 5 < 2 ? iron : stone);
      out.quad([...a, high - storey * 0.3], [...b, high - storey * 0.3], [...d, high - storey * 0.3], [...c, high - storey * 0.3], stone);
      out.quad([...c, high], [...d, high], [...b, high], [...a, high], stone);
    }
  }
  out.lid(points.map((_, k) => wave(k, floors, -0.4)), height, ROOF);
  const [cx, cy] = [points.reduce((s, { p }) => s + p[0], 0) / count, points.reduce((s, { p }) => s + p[1], 0) / count];
  for (let k = 0; k < count; k += Math.round(count / 9)) {
    const { p } = points[k]!;
    const [x, y] = [cx + (p[0] - cx) * 0.66, cy + (p[1] - cy) * 0.66];
    if (k % 2) out.round(x, y, height, height + 4.4, 1.9, 1.3, white, 8).dome(x, y, height + 4.4, 1.7, 1.6, white, { sides: 8, rings: 3 });
    else for (const o of [-1, 0.4, 1.6]) out.round(x + o, y, height, height + 3.2, 0.4, 0.5, S.travertine, 6).dome(x + o, y, height + 3.2, 0.65, 0.9, stone, { sides: 6, rings: 2 });
  }
}

/** Casa Batlló: a front of pale colours, balconies like masks, and a humped roof of scales with a small tower. */
function batllo(out: Solids, width: number, depth: number, height: number): void {
  const wall: Surface = { ...S.plaster, colour: [172, 186, 178] };
  const bone: Surface = { ...S.travertine, colour: [222, 206, 172] };
  const body = height * 0.78;
  out.box(0, 0, width, depth, -4, body, patterned({ ...S.plaster, colour: [214, 198, 168] }, MATERIAL.windows, 3.6, 3.8), ROOF);
  const y = depth / 2;
  out.box(0, y + 0.2, width, 0.6, -4, body, wall);
  // The great windows of the first floor behind columns like bones.
  out.box(0, y + 0.7, width * 0.86, 1.2, 4.6, 5.4, bone).box(0, y + 0.55, width * 0.8, 0.5, 5.4, 9, DARK).box(0, y + 0.7, width * 0.86, 1.2, 9, 9.8, bone);
  for (let i = -3; i <= 3; i++) out.round(i * width * 0.125, y + 1, 0, 9.4, 0.42, 0.3, bone, 6);
  for (let f = 0; f < 4; f++) {
    for (const x of [-0.36, -0.13, 0.13, 0.36]) {
      const z = 11.6 + f * 3.7;
      if (z + 2.6 > body) continue;
      out.box(x * width, y + 0.55, 1.5, 0.12, z, z + 2.4, DARK);
      out.round(x * width, y + 0.7, z - 0.3, z + 0.8, 1, 0.8, bone, 8, [0, 180]);
    }
  }
  const scales: Surface = { ...S.tiles, colour: [112, 142, 128] };
  const n = 9;
  const hump = (t: number) => (height * 0.98 - body) * (0.42 + 0.58 * Math.sin(Math.PI * (0.18 + t * 0.72)));
  for (let i = 0; i < n; i++) {
    const [a, b] = [i / n, (i + 1) / n];
    const [xa, xb] = [(0.5 - a) * width, (0.5 - b) * width];
    const [za, zb] = [body + hump(a), body + hump(b)];
    const deep = 9;
    out.quad([xa, y + 0.6, body], [xb, y + 0.6, body], [xb, y - 1.4, zb], [xa, y - 1.4, za], scales);
    out.quad([xb, y - deep, body], [xa, y - deep, body], [xa, y - 1.4, za], [xb, y - 1.4, zb], scales);
  }
  const tower = width * 0.28;
  out.round(tower, y, body, height * 0.95, 1.5, 1.2, bone, 10).dome(tower, y, height * 0.95, 1.6, 2, bone, { sides: 10, rings: 3 });
  out.box(tower, y, 0.4, 0.4, height + 0.6, height + 3.4, WHITE).box(tower, y, 1.8, 0.4, height + 2, height + 2.5, WHITE);
}

/** The hall of columns in the Park Güell: thick Doric columns that lean out at the edge, and a square on their roof within a bench that winds. */
function hypostyle(out: Solids, width: number, depth: number, height: number): void {
  const stone: Surface = { ...S.travertine, colour: [204, 186, 150] };
  const tiles: Surface = { ...S.plaster, colour: [206, 196, 170] };
  const step = 4;
  for (let x = -width / 2 + 2; x <= width / 2 - 1.9; x += step) for (let y = depth / 2 - 2; y > -depth * 0.1; y -= step) out.column(x, y, 0, height - 1.6, stone, 0.62);
  out.box(0, 0, width, depth, height - 1.6, height, stone, S.sand).box(0, -depth * 0.32, width, depth * 0.36, -4, height - 1.6, SHADE);
  const n = 28;
  const edge = (i: number, by: number): Flat => {
    const t = (i / n) * 2 - 1;
    return [-t * (width / 2 - 1), depth / 2 - 1.4 + Math.sin(i * 1.4) * 0.9 + by];
  };
  for (let i = 0; i < n; i++) {
    const [a, b, c, d] = [edge(i, 0.5), edge(i + 1, 0.5), edge(i + 1, -0.5), edge(i, -0.5)];
    const skin: Surface = { ...tiles, colour: ([[196, 178, 120], [120, 160, 168], [214, 204, 180], [150, 176, 128]] as const)[i % 4]! };
    out.wall(b, a, height, height + 1.1, skin).wall(d, c, height, height + 1.1, skin);
    out.quad([...d, height + 1.1], [...c, height + 1.1], [...b, height + 1.1], [...a, height + 1.1], skin).quad([...a, height + 1.1], [...b, height + 1.1], [...c, height + 1.1], [...d, height + 1.1], skin);
  }
}

/** A gatehouse of the Park Güell: rough brown stone under a swollen roof of white tiles, with a tower. */
function lodge(out: Solids, width: number, depth: number, height: number): void {
  const rough: Surface = { ...S.tuff, colour: [168, 132, 92] };
  const wall = height > 20 ? 8 : height * 0.55;
  out.box(0, 0, width, depth, -2, wall, patterned(rough, MATERIAL.windows, 4, 4), null);
  out.dome(0, 0, wall, Math.min(width, depth) * 0.62, Math.min(5, height - wall), { ...S.marble, colour: [226, 214, 196] }, { sides: 10, rings: 4 });
  out.lid([[-width / 2, -depth / 2], [width / 2, -depth / 2], [width / 2, depth / 2], [-width / 2, depth / 2]], wall, S.marble);
  if (height < 20) return;
  const [x, y] = [width * 0.32, -depth * 0.2];
  for (let i = 0; i < 6; i++) out.round(x, y, wall + ((height - 6 - wall) * i) / 6, wall + ((height - 6 - wall) * (i + 1)) / 6, 1.9 - i * 0.16, 1.74 - i * 0.16, { ...S.marble, colour: i % 2 ? [92, 128, 166] : [228, 228, 224] }, 10);
  out.box(x, y, 0.5, 0.5, height - 6, height, WHITE).box(x, y, 3, 0.5, height - 3, height - 2.4, WHITE);
}

/** Calatrava's tower on Montjuïc: a leaning shaft, a ring open to one side, and a needle that stands upright over the middle. */
export function calatrava(out: Solids, { width, height }: Of<'calatrava'>): void {
  const r = width * 0.5;
  const ring = height * 0.6;
  out.round(0, 0, -2, 3, r, r * 0.9, WHITE, 24).disc(0, 0, 3, r * 0.9, S.paving);
  const n = 20;
  const spot = (i: number): Point => {
    const a = Math.PI * (-0.12 + (1.24 * i) / n);
    return [Math.cos(a) * r * 0.86, 0, ring - r * 0.1 + Math.sin(a) * -r * 0.86 * 0.55 + Math.abs(Math.cos(a)) * 6];
  };
  for (const [x, y] of [[-1.6, 0], [1.6, 0], [0, 1.8]] as const) bar(out, [x * 1.6, -r * 0.5 + y, 2], [x, r * 0.1 + y, ring], 2.4, WHITE);
  for (let i = 0; i < n; i++) bar(out, spot(i), spot(i + 1), 3.2 - Math.abs(i - n / 2) * 0.12, WHITE);
  out.round(0, r * 0.1, ring - 12, ring + 6, 1.2, 1.9, WHITE, 10).round(0, r * 0.1, ring + 6, height, 1.9, 0.25, WHITE, 10);
}

/** Foster's tower on the ridge: a thin shaft of concrete held by cables, a pod of many floors, and a lattice mast. */
export function collserola(out: Solids, { width, height }: Of<'collserola'>): void {
  const pod = [height * 0.29, height * 0.53] as const;
  out.round(0, 0, -6, height * 0.71, 2.25, 2.25, S.concrete, 12);
  // Thirteen floors, each a triangle with bowed sides.
  const floors = 13;
  const plan = circle(0, 0, 1, 18).map(([x, y], i) => {
    const r = 12.5 + 2.6 * Math.cos((3 * 2 * Math.PI * i) / 18);
    return [x * r, y * r] as const;
  });
  for (let i = 0; i < floors; i++) {
    const z = pod[0] + ((pod[1] - pod[0]) * i) / floors;
    out.prism(plan, z, z + 1, STEEL);
    if (i % 3 === 1) out.round(0, 0, z + 1, z + 5, 9.6, 9.6, GLASSY, 14);
  }
  for (let i = 0; i < 3; i++) {
    const a = (i * 2 * Math.PI) / 3;
    const far = width * 0.5 - 1;
    bar(out, [Math.cos(a) * far, Math.sin(a) * far, -2], [Math.cos(a) * 13, Math.sin(a) * 13, pod[0]], 0.8, STEEL);
    bar(out, [Math.cos(a) * 13, Math.sin(a) * 13, pod[1]], [0, 0, height * 0.7], 0.6, STEEL);
  }
  out.round(0, 0, height * 0.71, height * 0.88, 1.5, 1.2, STEEL, 6).round(0, 0, height * 0.88, height, 0.8, 0.2, STEEL, 6);
}

/** The hotel like a sail on the new breakwater: one side upright, the other a curve that leans back to the top, over a low base. */
export function vela(out: Solids, { width, depth, height }: Of<'vela'>): void {
  const glass = GLASSY;
  out.box(0, 0, width, depth, -3, 11, patterned(S.concrete, MATERIAL.flats, 6, 5), S.concrete);
  const [thick, n] = [depth * 0.3, 14];
  // How wide the sail is at a height: a quarter of an ellipse.
  const reach = (z: number) => width * 0.78 * Math.sqrt(Math.max(0, 1 - (z / (height * 1.04)) ** 2));
  const left = -width * 0.42;
  for (let i = 0; i < n; i++) {
    const [a, b] = [11 + ((height - 11) * i) / n, 11 + ((height - 11) * (i + 1)) / n];
    const [ra, rb] = [left + reach(a), left + reach(b)];
    const y = thick / 2;
    out.quad([ra, y, a], [left, y, a], [left, y, b], [rb, y, b], glass, [[0, a], [ra - left, a], [ra - left, b], [ra - rb, b]]);
    out.quad([left, -y, a], [ra, -y, a], [rb, -y, b], [left, -y, b], glass, [[0, a], [ra - left, a], [rb - left, b], [0, b]]);
    out.quad([ra, -y, a], [ra, y, a], [rb, y, b], [rb, -y, b], glass, [[0, a], [thick, a], [thick, b], [0, b]]);
    out.quad([left, y, a], [left, -y, a], [left, -y, b], [left, y, b], glass, [[0, a], [thick, a], [thick, b], [0, b]]);
  }
  out.box((left * 2 + reach(height)) / 2, 0, reach(height), thick, height - 1, height, S.concrete);
}
