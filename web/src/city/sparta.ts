// Solids for things of Sparta that no other city has (lakonian), by their `form`: the throne of Apollo at Amyclae with the god in
// bronze, the round altar beside it, the shrine of Menelaus and Helen on its terrace, and the round building of the acropolis.
// landmarks.ts calls them. Sizes are those of the recipe in content/sparta/landmarks.yaml, and every height counts from the ground.

import { pillar } from './greek';
import { type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, rectangle, type Solids } from './solids';

type Recipe = Extract<Shape, { kind: 'lakonian' }>;

/** The brown conglomerate of the valley, its soft limestone, and grey marble of Taygetos. */
const CONGLOMERATE: Surface = { ...S.travertine, colour: [172, 150, 122] };
const LIMESTONE: Surface = { ...S.travertine, colour: [206, 194, 166] };
const MARBLE: Surface = { ...S.marble, colour: [222, 218, 206] };
const BRONZE: Surface = { ...S.bronze, colour: [150, 112, 62] };

export function lakonian(out: Solids, shape: Recipe, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'throne': return throne(out, shape, look, seed);
    case 'altar': return altar(out, shape, look);
    case 'heroon': return heroon(out, shape, look, seed);
    case 'round': return round(out, shape, look, seed);
  }
}

/**
 * Three wings with Doric columns around a court that is open at the front. In it the god stands on an altar-like base, `statue` metres
 * high with it: a bronze shaft like a column, with a face, arms and feet, a helmet, a spear and a bow, as Pausanias describes him.
 */
function throne(out: Solids, { width, depth, height, statue = 14 }: Recipe, look: Look, seed: number): void {
  const wing = width * 0.2;
  if (look === 'floor' || look === 'ruin') {
    const low = look === 'floor' ? 0.7 : height * 0.3;
    ragged(out, rectangle(0, 0, width, depth), 0, low, CONGLOMERATE, 1.4, seed + 3);
    ragged(out, rectangle(0, 0, width * 0.34, depth * 0.34), 0, low * 0.8, LIMESTONE, 1, seed + 7);
    return;
  }
  const god = () => {
    const base = Math.min(2, statue * 0.16);
    out.box(0, 0, 6.4, 5, -1, base * 0.8, MARBLE).box(0, 0, 5.6, 4.2, base * 0.8, base, LIMESTONE);
    const tall = statue - base;
    const [neck, chin] = [base + tall * 0.8, base + tall * 0.83];
    const r = tall * 0.075;
    out.round(0, 0, base, neck, r * 1.12, r, BRONZE, 14).round(0, 0, neck, chin, r, r * 0.55, BRONZE, 12);
    out.round(0, 0, chin, chin + r * 1.5, r * 0.62, r * 0.6, BRONZE, 10).round(0, 0, chin + r * 1.1, base + tall * 0.985, r * 0.78, r * 0.1, BRONZE, 10);
    // The crest of the helmet, the feet, and the arms with the spear and the bow.
    out.box(0, -r * 0.1, r * 0.22, r * 1.9, chin + r * 1.5, base + tall, BRONZE);
    for (const x of [-1, 1]) {
      out.box(x * r * 0.5, r * 1.1, r * 0.6, r * 1.3, base, base + r * 0.5, BRONZE);
      out.box(x * r * 1.2, r * 0.7, r * 0.42, r * 1.9, base + tall * 0.6, base + tall * 0.6 + r * 0.45, BRONZE);
    }
    out.round(r * 1.2, r * 1.6, base, base + tall * 0.96, r * 0.09, r * 0.07, BRONZE, 6);
    for (let i = 0; i < 6; i++) {
      const at = (k: number) => [-r * 1.2, r * (1.5 + Math.sin((k / 6) * Math.PI) * 0.7), base + tall * (0.42 + (k / 6) * 0.38)] as const;
      const [a, b] = [at(i), at(i + 1)];
      out.box(-r * 1.2, (a[1] + b[1]) / 2, r * 0.13, Math.abs(b[1] - a[1]) + r * 0.16, a[2], b[2], BRONZE);
    }
  };
  if (look === 'early') return god();
  // Three steps, the walls at the back of the wings, their columns and a flat cornice with a low roof behind it.
  for (let i = 0; i < 3; i++) out.box(0, 0, width + 1.6 - i * 0.8, depth + 1.6 - i * 0.8, i ? 0 : -3, 0.3 * (i + 1), MARBLE);
  const [w, d, floor] = [width / 2, depth / 2, 0.9];
  const eaves = height - 0.7;
  out.box(0, -d + 0.5, width, 1, floor, eaves, LIMESTONE);
  for (const x of [-1, 1]) out.box(x * (w - 0.5), 0, 1, depth, floor, eaves, LIMESTONE);
  const beam = eaves - (eaves - floor) * 0.2;
  const inner = w - wing;
  const columns = 5;
  for (const x of [-1, 1]) for (let i = 0; i < columns; i++) pillar(out, x * inner, -d + wing + (i * (depth - wing - 0.8)) / (columns - 1), floor, beam - floor, 0.42, MARBLE, 'doric', 10);
  for (let i = 1; i < 4; i++) pillar(out, -inner + (i * inner * 2) / 4, -d + wing, floor, beam - floor, 0.42, MARBLE, 'doric', 10);
  for (const x of [-1, 1]) out.box(x * (inner + wing / 2), 0, wing + 0.6, depth + 0.3, beam, height, MARBLE, S.tiles);
  out.box(0, -d + wing / 2, inner * 2, wing + 0.6, beam, height, MARBLE, S.tiles);
  // The high back of the seat, on which Bathykles carved himself and his men dancing.
  out.box(0, -d + 0.6, width * 0.62, 1, height, height * 1.35, MARBLE);
  god();
}

/** A round altar of steps that narrow to the top, where the fire burns. */
function altar(out: Solids, { width, height }: Recipe, look: Look): void {
  const steps = look === 'whole' ? 8 : 2;
  const r = width / 2;
  for (let i = 0; i < steps; i++) out.round(0, 0, i ? (height * i) / 8 : -2, (height * (i + 1)) / 8, r * (1 - i * 0.075), r * (1 - i * 0.075), LIMESTONE, 28).disc(0, 0, (height * (i + 1)) / 8, r * (1 - i * 0.075), LIMESTONE, 28);
  if (look === 'whole') out.disc(0, 0, height + 0.05, r * 0.3, { ...S.travertine, colour: [104, 96, 90] }, 14);
}

/** A terrace with walls of large blocks and a ramp at the front, and on it a small shrine with two columns between its walls. */
function heroon(out: Solids, { width, depth, height, shrine = 4.5 }: Recipe, look: Look, seed: number): void {
  const top = look === 'whole' ? height : height * 0.62;
  // The walls lean back a little, course by course.
  const courses = look === 'whole' ? 5 : 3;
  for (let i = 0; i < courses; i++) out.box(0, 0, width - i * 0.5, depth - i * 0.5, i ? (top * i) / courses : -4, (top * (i + 1)) / courses, CONGLOMERATE, i === courses - 1 ? S.paving : CONGLOMERATE);
  const run = top * 2.4;
  const [d, half] = [depth / 2, 2.2];
  out.quad([-half, d + run, 0], [half, d + run, 0], [half, d - 1.2, top], [-half, d - 1.2, top], CONGLOMERATE);
  for (const x of [-1, 1]) {
    const [a, b, c] = [[x * half, d + run, -0.5], [x * half, d - 1.2, -0.5], [x * half, d - 1.2, top]] as const;
    out.triangle(a, b, c, CONGLOMERATE).triangle(b, a, c, CONGLOMERATE);
  }
  if (look !== 'whole') {
    ragged(out, rectangle(0, -0.5, width * 0.4, depth * 0.55), top, top + 0.9, LIMESTONE, 0.8, seed + 5, true, { foot: top - 0.5 });
    return;
  }
  const [w, long] = [width * 0.3, depth * 0.62];
  out.box(0, -0.8, w + 1, long + 1, top, top + 0.4, LIMESTONE);
  out.box(0, -0.8 - long * 0.12, w, long * 0.76, top + 0.4, top + shrine, LIMESTONE);
  for (const x of [-1, 1]) {
    out.box((x * (w - 0.6)) / 2, -0.8 + long * 0.38, 0.6, long * 0.24, top + 0.4, top + shrine, LIMESTONE);
    pillar(out, x * w * 0.17, -0.8 + long * 0.45, top + 0.4, shrine - 0.9, 0.28, LIMESTONE, 'doric', 9);
  }
  out.box(0, -0.8 + long * 0.38, w, long * 0.24, top + shrine - 0.5, top + shrine, LIMESTONE);
  out.gable(0, -0.8, w, long, top + shrine, w * 0.2, S.tiles, LIMESTONE, 0.3);
}

/** A round terrace against the slope on three steps of large blocks, with a flat paved top. Of the ruin the lower part of the front half is left. */
function round(out: Solids, { width, height }: Recipe, look: Look, seed: number): void {
  const r = width / 2;
  const down = look !== 'whole';
  const top = down ? height * 0.6 : height;
  for (let i = 0; i < 3; i++) out.round(0, 0, i ? 0 : -4, 0.35 * (i + 1), r + 0.9 - i * 0.45, r + 0.9 - i * 0.45, LIMESTONE, 40).disc(0, 0, 0.35 * (i + 1), r + 0.9 - i * 0.45, LIMESTONE, 40);
  out.round(0, 0, 1.05, top, r - 0.5, r - 0.6, CONGLOMERATE, 40).disc(0, 0, top, r - 0.6, down ? S.grass : S.paving, 40);
  if (down) return ragged(out, circle(0, 0, r - 1.4, 18), top, top + 0.8, CONGLOMERATE, 1, seed + 5, true, { foot: top - 0.5 });
  // A low kerb around the edge.
  out.round(0, 0, top, top + 0.5, r - 0.6, r - 0.6, LIMESTONE, 40).round(0, 0, top + 0.5, top, r - 0.6, r - 1.2, LIMESTONE, 40);
}
