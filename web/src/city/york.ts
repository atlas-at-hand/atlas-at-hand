// Solids for York (eboracan): the minster with its square central tower and the round-looking chapter house on eight sides, a mound
// with a tower of a castle, the bars in the city walls with turrets at their corners and a barbican before them, and a tower of ten
// sides on the front of the Roman fortress. landmarks.ts calls them. Sizes are those of the recipe in content/york/landmarks.yaml.

import { gothicTower, needle, rose } from './gothic';
import { battlements } from './london';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { circle, rectangle, type Solids } from './solids';

type Flat = readonly [number, number];

type Of<F extends string> = Extract<Shape, { kind: 'eboracan'; form: F }>;

/** The white limestone of Tadcaster, of which the minster, the walls and the churches are built. */
const LIMESTONE: Surface = { ...S.travertine, colour: [218, 208, 184] };
const COURSES: Surface = { ...LIMESTONE, material: MATERIAL.blocks };
const GRASS: Surface = { material: MATERIAL.grass, colour: [104, 124, 72] };
const TILES: Surface = patterned(S.brick, MATERIAL.blocks, 0, 0);
const CHARRED: Surface = { ...S.dark, colour: [62, 56, 52] };

export function eboracan(out: Solids, shape: Extract<Shape, { kind: 'eboracan' }>, look: Look, seed = 0): void {
  switch (shape.form) {
    case 'minster': return minster(out, shape);
    case 'motte': return motte(out, shape);
    case 'bar': return bar(out, shape);
    case 'multangular': return multangular(out, shape, look, seed);
  }
}

/** Windows as tall as a storey between buttresses. */
const lights = (bay: number, high: number): Surface => patterned(LIMESTONE, MATERIAL.arcade, bay, high);

/** A church on a cross with a square east end. Its front looks out of the west towers, so that the north lies on its right. */
function minster(out: Solids, { width, depth, height, transept, crossing, towers, spire, chapter, choir, burned }: Of<'minster'>): void {
  const nave = width * 0.44;
  const [front, back] = [depth / 2, -depth / 2];
  const bay = depth / 19;
  // The crossing lies in the middle of the church.
  const arm = nave * 0.98;
  const parts: [name: 'nave' | 'choir', from: number, to: number, top: number][] = [['nave', arm / 2, front, height], ['choir', back, -arm / 2, choir ?? height]];
  for (const [name, y0, y1, top] of parts) {
    const eaves = top * 0.8;
    const aisle = top * 0.42;
    const [middle, long] = [(y0 + y1) / 2, y1 - y0];
    out.box(0, middle, nave, long, aisle - 2, eaves, lights(bay, eaves - aisle), null);
    out.box(0, middle, width, long, -3, aisle, lights(bay, aisle * 0.97), null);
    if (burned === name) {
      // The walls stood with the roof fallen in between them.
      out.box(0, middle, nave - 2, long - 2, 0, 1.5, CHARRED).box(0, middle, nave, long, eaves - 0.6, eaves, CHARRED, CHARRED);
    } else {
      out.gable(0, middle, nave, long, eaves, top - eaves, S.lead, LIMESTONE, 0.3);
    }
    for (const side of [-1, 1]) {
      const [edge, wall] = [(side * width) / 2, (side * nave) / 2];
      const [a, b] = side > 0 ? [y0, y1] : [y1, y0];
      out.quad([edge, a, aisle], [edge, b, aisle], [wall, b, aisle * 1.16], [wall, a, aisle * 1.16], S.lead);
      const count = Math.round(long / bay);
      for (let i = 1; i <= count; i++) {
        const y = y0 + ((i - 0.5) * long) / count + bay / 2;
        if (y > y1 - 1 || y < y0 + 1) continue;
        out.box(edge + side * 0.9, y, 2, 1.5, -3, aisle * 1.1, LIMESTONE);
        needle(out, edge + side * 0.9, y, aisle * 1.1, aisle * 1.1 + 6, 0.95, LIMESTONE);
        out.box(wall + side * 0.5, y, 1.2, 1.1, aisle, eaves + 1.6, LIMESTONE);
      }
    }
  }
  // The east end is one wall of glass between two turrets.
  const east = choir ?? height;
  out.box(0, back + 0.6, nave * 1.05, 2.4, -3, east * 0.84, LIMESTONE);
  out.quad([-nave * 0.36, back - 0.7, 4], [nave * 0.36, back - 0.7, 4], [nave * 0.36, back - 0.7, east * 0.56], [-nave * 0.36, back - 0.7, east * 0.56], lights(nave * 0.12, east * 0.52),
    [[0, 0], [nave * 0.72, 0], [nave * 0.72, east * 0.52], [0, east * 0.52]]);
  out.triangle([-nave * 0.36, back - 0.7, east * 0.56], [nave * 0.36, back - 0.7, east * 0.56], [0, back - 0.7, east * 0.78], S.dark);
  for (const x of [-nave * 0.52, nave * 0.52, -width / 2, width / 2]) {
    const tall = Math.abs(x) < width * 0.4 ? east * 0.96 : east * 0.6;
    out.round(x, back + 0.8, -3, tall, 1.5, 1.4, LIMESTONE, 8);
    needle(out, x, back + 0.8, tall, tall + 9, 1.4, LIMESTONE);
  }

  // The transepts, whose ends have narrow windows below and a rose in the gable of the south one.
  const eaves = height * 0.76;
  for (const side of [-1, 1]) {
    const long = transept / 2 - nave / 2 + 1;
    const x = side * (nave / 2 - 1 + long / 2);
    const open = burned === 'transept' && side < 0;
    out.box(x, 0, long, arm, -3, eaves, lights(arm / 5, eaves * 0.5), null);
    out.box(side * (nave / 2 + long / 2), 0, long - 4, arm * 1.75, -3, eaves * 0.46, lights(arm / 4, eaves * 0.44), S.lead);
    if (open) out.box(x, 0, long, arm, eaves - 0.6, eaves, CHARRED, CHARRED);
    else out.gableAcross(x, 0, long, arm, eaves, height * 0.98 - eaves, S.lead, LIMESTONE, 0.3);
    if (side < 0) rose(out, [-transept / 2 - 0.45, 0], eaves + (open ? -3.6 : 1), arm * 0.24, 'left');
    for (const y of [-arm / 2, arm / 2]) {
      out.box((side * transept) / 2, y, 2.2, 2.2, -3, eaves + 2, LIMESTONE);
      needle(out, (side * transept) / 2, y, eaves + 2, eaves + 9, 1.2, LIMESTONE);
    }
  }

  if (crossing > height * 0.9) {
    const side = arm * 1.02;
    const top = crossing - 2;
    out.box(0, 0, side, side, height * 0.6, top, lights(side / 2.02, (top - height) * 0.94), S.lead);
    for (const [x, y] of rectangle(0, 0, side, side)) out.box(x, y, 2.6, 2.6, height * 0.6, top + 1.4, LIMESTONE);
    for (const z of [height + 1, top - 1.4]) out.box(0, 0, side + 0.8, side + 0.8, z, z + 0.8, LIMESTONE);
    battlements(out, 0, 0, side, side, top, LIMESTONE, 1.2);
    if (spire) needle(out, 0, 0, top, spire, side * 0.46, S.lead);
  }

  const side = width * 0.29;
  const wall = towers ? eaves * 1.12 : eaves * 1.04;
  out.box(0, front - 1.2, towers ? width - side : width * 0.98, 4, -3, towers ? wall : height * 0.44, LIMESTONE);
  if (!towers) out.box(0, front - 1.2, nave, 3, -3, eaves, LIMESTONE).gable(0, front - 1.2, nave, 3, eaves, height - eaves, S.lead, LIMESTONE, 0.2);
  if (towers) for (const x of [-1, 1]) pinnacledTower(out, x * (width / 2 - side / 2 + 1), front - side / 2 + 0.6, side, towers, height, burned === 'nave' && x < 0);
  // The great west window, of 1338, over the doors.
  const y = front + 0.95;
  const [half, sill, spring, point] = [nave * 0.3, height * 0.26, height * 0.55, height * 0.8];
  out.quad([half, y, sill], [-half, y, sill], [-half, y, spring], [half, y, spring], lights(half / 4, spring - sill), [[0, 0], [2 * half, 0], [2 * half, spring - sill], [0, spring - sill]]);
  out.triangle([half, y, spring], [-half, y, spring], [0, y, point], S.dark);
  for (const [x, wide, tall] of [[0, 3.4, height * 0.22], [-width * 0.36, 2.4, height * 0.17], [width * 0.36, 2.4, height * 0.17]] as const) {
    out.quad([x + wide, y + 0.25, -1], [x - wide, y + 0.25, -1], [x - wide, y + 0.25, tall * 0.6], [x + wide, y + 0.25, tall * 0.6], S.dark);
    out.triangle([x + wide, y + 0.25, tall * 0.6], [x - wide, y + 0.25, tall * 0.6], [x, y + 0.25, tall], S.dark);
  }

  if (chapter) {
    // The chapter house on eight sides, joined to the north transept, under a pointed roof of lead.
    const [x, y0, r] = [transept / 2 + 9, -arm * 1.75, 10.4];
    const top = height * 0.56;
    out.round(x, y0, -3, top, r, r, lights(r * 0.76, top * 0.97), 8, [22.5, 382.5]).round(x, y0, top, top + 1.2, r + 0.4, r + 0.4, LIMESTONE, 8, [22.5, 382.5]);
    out.round(x, y0, top, height * 0.98, r + 0.2, 0.2, S.lead, 8, [22.5, 382.5]);
    for (const [dx, dy] of circle(0, 0, r + 1, 8)) {
      const turned = [dx * 0.924 - dy * 0.383, dx * 0.383 + dy * 0.924] as const;
      out.box(x + turned[0], y0 + turned[1], 1.8, 1.8, -3, top * 0.96, LIMESTONE);
      needle(out, x + turned[0], y0 + turned[1], top * 0.96, top + 5, 1, LIMESTONE);
    }
    out.box(transept / 2 - 3, y0 / 2 - arm * 0.12, 8, -y0 - arm * 0.2, -3, top * 0.8, lights(4, top * 0.74), S.lead);
    out.box(transept / 2 + 1, y0, 14, 7, -3, top * 0.8, lights(4, top * 0.74), S.lead);
  }
}

/** A west tower: square, with tall openings for the bells, a parapet and eight pinnacles. */
function pinnacledTower(out: Solids, x: number, y: number, side: number, top: number, nave: number, burned: boolean): void {
  gothicTower(out, x, y, side, top - side * 0.36, nave, LIMESTONE);
  const z = top - side * 0.36;
  if (burned) return void out.box(x, y, side * 0.96, side * 0.96, z - 6, z + 0.6, CHARRED);
  battlements(out, x, y, side, side, z, LIMESTONE, 1);
  for (const [dx, dy] of [[0, 1], [0, -1], [1, 0], [-1, 0]] as const) needle(out, x + (dx * side) / 2, y + (dy * side) / 2, z, top, 0.55, LIMESTONE);
}

/** How wide the flat top of a mound is, as a share of its foot. */
const FLAT = 0.5;

/** A mound of earth with a tower on it: of timber, of stone on a plan of four half circles, or the shell of that one. Without one, grass. */
function motte(out: Solids, { width, height, keep, tall = 14 }: Of<'motte'>): void {
  const [foot, top] = [width / 2, (width / 2) * FLAT];
  out.round(0, 0, -2, height, foot * 1.05, top, GRASS, 32).disc(0, 0, height, top, GRASS, 32);
  if (!keep) return;
  // A stair of stone or logs up the side that looks to the bailey.
  const steps = 14;
  for (let i = 0; i < steps; i++) {
    const [a, b] = [foot * 1.05 - ((foot * 1.05 - top) * i) / steps, foot * 1.05 - ((foot * 1.05 - top) * (i + 1)) / steps];
    out.box(0, (a + b) / 2, 2.6, a - b + 0.4, 0, (height * (i + 1)) / steps + 0.25, keep === 'timber' ? S.wood : LIMESTONE);
  }
  const z = height;
  if (keep === 'timber') {
    const side = top * 0.95;
    const logs = patterned(S.wood, MATERIAL.windows, 4, tall / 3);
    for (const [x, y] of circle(0, 0, top * 0.94, 26)) out.box(x, y, 1.3, 1.3, z - 1, z + 2.7, S.wood);
    out.box(0, 0, side, side, z - 1, z + tall * 0.78, logs, null).hip(0, 0, side, side, z + tall * 0.78, tall * 0.22, S.wood, 0.7);
    return;
  }
  const lobe = top * 0.5;
  const reach = top * 0.42;
  const wall = patterned(COURSES, MATERIAL.windows, 6, tall / 2.1);
  // Four lobes look out between north, east, south and west of its front, with small turrets where they meet.
  for (const angle of [45, 135, 225, 315]) {
    const [cx, cy] = [Math.cos((angle * Math.PI) / 180) * reach, Math.sin((angle * Math.PI) / 180) * reach];
    out.round(cx, cy, z - 1, z + 1.4, lobe * 1.1, lobe * 1.02, COURSES, 14, [angle - 112, angle + 112]);
    out.round(cx, cy, z, z + tall, lobe, lobe, wall, 14, [angle - 112, angle + 112]);
    if (keep === 'stone') {
      out.disc(cx, cy, z + tall - 1, lobe, S.lead, 20);
    } else {
      // Inside the shell the walls show their other face, and a deck of timber lies a little below the top since 2022.
      for (let i = 0; i < 14; i++) {
        const [a, b] = [i, i + 1].map((j) => ((angle - 112 + 16 * j) * Math.PI) / 180) as [number, number];
        const at = (t: number, r: number): Flat => [cx + r * Math.cos(t), cy + r * Math.sin(t)];
        out.wall(at(b, lobe - 1.8), at(a, lobe - 1.8), z, z + tall, COURSES);
        out.quad([...at(a, lobe - 1.8), z + tall], [...at(a, lobe), z + tall], [...at(b, lobe), z + tall], [...at(b, lobe - 1.8), z + tall], LIMESTONE);
      }
      out.disc(cx, cy, z + (keep === 'deck' ? tall - 2.4 : 0.3), lobe - 1.8, keep === 'deck' ? S.wood : S.grass, 14);
    }
    if (keep === 'stone') for (let i = 0; i < 12; i++) {
      const t = ((angle - 104 + (208 * i) / 11) * Math.PI) / 180;
      out.box(cx + (lobe - 0.5) * Math.cos(t), cy + (lobe - 0.5) * Math.sin(t), 1.1, 1.1, z + tall, z + tall + 1.5, LIMESTONE);
    }
  }
  for (const [x, y] of [[top * 0.62, 0], [-top * 0.62, 0], [0, -top * 0.62]] as const) out.round(x, y, z + tall * 0.35, z + tall + 1.2, 1.7, 1.7, COURSES, 10).disc(x, y, z + tall + 1.2, 1.7, LIMESTONE, 10);
  // The porch before the door, with a chapel over it.
  out.box(0, top * 0.72, 6.4, 6, z - 1, z + tall * 0.95, wall, S.lead);
  out.quad([1.3, top * 0.72 + 3.1, z], [-1.3, top * 0.72 + 3.1, z], [-1.3, top * 0.72 + 3.1, z + 3], [1.3, top * 0.72 + 3.1, z + 3], S.dark);
}

/** A gate in the city walls: a tower over an arch, with turrets that hang from its corners. Its front looks out of the city. */
function bar(out: Solids, { width, depth, height, barbican, turrets = true, back }: Of<'bar'>): void {
  const way = Math.min(4.6, width * 0.46);
  const arch = Math.min(5.4, height * 0.42);
  const cheek = (width - way) / 2;
  for (const side of [-1, 1]) out.box(side * (way / 2 + cheek / 2), 0, cheek, depth, -3, arch, COURSES, null);
  out.box(0, 0, way, depth - 0.8, arch - 1.1, arch, LIMESTONE, null);
  // The underside of the vault, and its pointed ends.
  out.quad([-way / 2, -depth / 2, arch - 1], [way / 2, -depth / 2, arch - 1], [way / 2, depth / 2, arch - 1], [-way / 2, depth / 2, arch - 1], S.dark);
  const wall = patterned(COURSES, MATERIAL.windows, width / 2.2, (height - arch) / 2);
  out.box(0, 0, width, depth, arch, height, wall, S.lead).box(0, 0, width + 0.5, depth + 0.5, arch + 0.3, arch + 0.8, LIMESTONE);
  battlements(out, 0, 0, width, depth, height, LIMESTONE, 1);
  if (turrets) for (const x of [-1, 1]) for (const y of back ? [1] : [-1, 1]) {
    // Round turrets on corbels, with a stone figure on some of them.
    const [cx, cy] = [(x * width) / 2, (y * depth) / 2];
    out.round(cx, cy, height - 5.4, height - 4, 0.4, 1.5, LIMESTONE, 10).round(cx, cy, height - 4, height + 1.8, 1.5, 1.5, COURSES, 10).disc(cx, cy, height + 1.8, 1.5, LIMESTONE, 10);
    if (y > 0) out.box(cx, cy, 0.5, 0.5, height + 1.8, height + 3.4, LIMESTONE);
  }
  if (back) {
    // The house of timber and plaster that the keepers added on the side of the city.
    out.box(0, -depth / 2 - 1.8, width * 0.92, 3.6, arch, height * 0.86, patterned(S.plaster, MATERIAL.timber, 2.4, 3), S.lead);
    for (const x of [-1, 1]) out.column(x * width * 0.38, -depth / 2 - 3.2, -1, arch + 1, LIMESTONE, 0.32);
  }
  if (barbican) {
    // Two walls lead out to a smaller gate, open to the sky.
    const far = depth / 2 + barbican;
    for (const x of [-1, 1]) {
      out.box(x * (way / 2 + 1.7), depth / 2 + barbican / 2, 1.2, barbican, -3, 6, COURSES, LIMESTONE);
      out.box(x * (way / 2 + 1.5), far, 3, 2.2, -3, 7.4, COURSES, LIMESTONE);
      out.round(x * (way / 2 + 2.4), far + 0.8, 4, 8.6, 1.2, 1.2, COURSES, 8).disc(x * (way / 2 + 2.4), far + 0.8, 8.6, 1.2, LIMESTONE, 8);
    }
    out.box(0, far, way + 0.4, 2, 4.2, 7.4, COURSES, LIMESTONE);
  }
}

/** Ten sides of a figure of fourteen, open to the fortress at the back. The Roman wall has small stones and a band of tiles, and larger stones of the 13th century on top. */
function multangular(out: Solids, { width, height, raised }: Of<'multangular'>, look: Look, seed: number): void {
  const r = width / 2;
  const ring = (radius: number): Flat[] => circle(0, 0, radius, 14).map(([x, y]) => [x, y] as const).filter(([, y]) => y > -r * 0.55);
  // In order from the building's right around the front to its left.
  const outer = ring(r).sort((a, b) => Math.atan2(a[1], a[0]) - Math.atan2(b[1], b[0]));
  const roman = raised ? height - raised : height;
  const small: Surface = { ...S.travertine, material: MATERIAL.blocks, colour: [196, 184, 156] };
  if (look === 'ruin') return void ragged(out, [...outer], 0, height * 2.2, small, 1.6, seed);
  const inner = outer.map(([x, y]): Flat => [x * 0.8, y * 0.8]);
  for (let i = 0; i + 1 < outer.length; i++) {
    const [a, b, c, d] = [outer[i]!, outer[i + 1]!, inner[i + 1]!, inner[i]!];
    const levels: [number, number, Surface][] = [[-3, roman * 0.52, small], [roman * 0.52, roman * 0.6, TILES], [roman * 0.6, roman, small]];
    if (raised) levels.push([roman, height, patterned(COURSES, MATERIAL.windows, 3, raised)]);
    for (const [low, high, surface] of levels) out.wall(a, b, low, high, surface).wall(c, d, low, high, surface);
    out.quad([...a, height], [...b, height], [...c, height], [...d, height], LIMESTONE);
  }
  for (const i of [0, outer.length - 1]) {
    const [a, b] = i ? [outer[i]!, inner[i]!] : [inner[i]!, outer[i]!];
    out.wall(a, b, -3, height, small);
  }
  // While Rome kept it, it had floors and a roof of tiles.
  if (!raised && look === 'whole') out.round(0, 0, height, height + 4.5, r * 1.04, 0.2, S.tiles, 14);
}
