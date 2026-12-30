// Solids for the buildings of ancient Athens: temples on steps, the Erechtheion, the Propylaia and stoas. landmarks.ts
// calls them. Sizes are those of the recipe in content/athens/landmarks.yaml, or of the published plans where a building has a drawing of its own.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Order = 'doric' | 'ionic' | 'corinthian';

/** Marble of Pentelikon, which turns to honey, and the brown limestone called poros. */
const MARBLE: Surface = { ...S.marble, colour: [236, 226, 204] };
const POROS: Surface = { ...S.travertine, colour: [206, 188, 152] };
/** Traces of blue and red are left on the beams of several temples. */
const BLUE: Surface = { ...S.marble, colour: [74, 98, 130] };
const RED: Surface = { ...S.marble, colour: [150, 74, 58] };
const RUBBLE: Surface = { ...S.travertine, colour: [196, 178, 146] };

/** One column with its capital: a wide cushion under a slab, scrolls, or a tall basket of leaves. */
export function pillar(out: Solids, x: number, y: number, low: number, high: number, radius: number, stone: Surface, order: Order, sides = 9): void {
  if (order === 'doric') {
    const [neck, cap] = [radius * 0.77, radius * 0.95];
    out.round(x, y, low, low + high - cap, radius, neck, stone, sides);
    out.round(x, y, low + high - cap, low + high - cap * 0.5, neck, radius * 1.22, stone, sides);
    out.box(x, y, radius * 2.5, radius * 2.5, low + high - cap * 0.5, low + high, stone);
    return;
  }
  const cap = radius * (order === 'ionic' ? 1 : 2.3);
  out.round(x, y, low, low + radius * 0.5, radius * 1.4, radius * 1.1, stone, sides);
  out.round(x, y, low + radius * 0.5, low + high - cap, radius, radius * 0.86, stone, sides);
  if (order === 'corinthian') out.round(x, y, low + high - cap, low + high - cap * 0.15, radius * 0.86, radius * 1.35, stone, sides);
  out.box(x, y, radius * 2.7, radius * (order === 'ionic' ? 2 : 2.7), low + high - cap * (order === 'ionic' ? 0.9 : 0.15), low + high, stone);
}

/** Three steps that go around a building. */
export function crepis(out: Solids, width: number, depth: number, high: number, stone: Surface, x = 0, y = 0): void {
  for (let i = 0; i < 3; i++) out.box(x, y, width + (2 - i) * high * 0.85, depth + (2 - i) * high * 0.85, i === 0 ? -9 : 0, (high * (i + 1)) / 3, stone);
}

export function greekTemple(out: Solids, shape: Of<'greek'>, look: Look): void {
  const { width, depth, step, column: high, front, side, order = 'doric', rows = 1, around = true, painted, open, gap, standing, minaret: added, inside } = shape;
  const stone = shape.stone === 'poros' ? POROS : MARBLE;
  const broken = look === 'ruin';
  crepis(out, width, depth, step, stone);
  const thin = order === 'doric' ? 11 : order === 'ionic' ? 18 : 20;
  const radius = high / thin;
  const [w, d] = [width - radius * 2.5, depth - radius * 2.5];
  const [across, along] = [w / (front - 1), d / (side - 1)];
  const beam = high * (order === 'doric' ? 0.31 : 0.22);
  const top = step + high;
  const fell = (share: number) => broken && gap !== undefined && share > gap[0] && share < gap[1];

  // Around the building, or only before its front and behind it.
  const spots: [x: number, y: number, share: number][] = [];
  const ring = (inset: number) => {
    for (let j = inset; j < side - inset; j++) {
      for (let i = inset; i < front - inset; i++) {
        const end = j === inset || j === side - 1 - inset;
        if (end || (around && (i === inset || i === front - 1 - inset))) spots.push([-w / 2 + i * across, d / 2 - j * along, j / (side - 1)]);
      }
    }
  };
  for (let i = 0; i < rows; i++) ring(i);
  // What is left of a ruin is the corner at the front on the right, and the rest has gone into other buildings.
  const left = broken && standing !== undefined ? [...spots].sort((a, b) => b[0] + b[1] - (a[0] + a[1])).slice(0, standing) : spots.filter(([, , share]) => !fell(share));
  for (const [x, y] of left) pillar(out, x, y, step, high, radius, stone, order, high > 8 ? 10 : 8);
  if (broken && standing !== undefined) {
    for (const [x, y] of left) {
      // A stretch of beam lies wherever the next column stands too.
      if (left.some(([a, b]) => Math.abs(a - x - across) < 0.1 && Math.abs(b - y) < 0.1)) out.box(x + across / 2, y, across + radius * 2, radius * 2, top, top + beam * 0.6, stone);
      if (left.some(([a, b]) => Math.abs(b - y - along) < 0.1 && Math.abs(a - x) < 0.1)) out.box(x, y + along / 2, radius * 2, along + radius * 2, top, top + beam * 0.6, stone);
    }
    return;
  }

  const [roomWide, roomDeep] = around ? [w - across * (rows === 2 ? 3.6 : 2.1) + radius, d - along * (rows === 2 ? 5 : 2.6)] : [w + radius, d - along * 2 + radius];
  const wall = broken ? RUBBLE : stone;
  const porch = around ? Math.min(roomDeep * 0.1, across * 1.3) : 0;
  if (broken) ragged(out, rectangle(0, 0, roomWide, roomDeep), step, top, wall, 1.1, Math.round(width * 10));
  else {
    out.box(0, 0, roomWide, roomDeep - porch * 2, step, top, wall);
    for (const end of [-1, 1]) {
      const y = (end * (roomDeep - porch * 2)) / 2;
      for (const flank of porch ? [-1, 1] : []) out.box((flank * (roomWide - 1.1)) / 2, y + (end * porch) / 2, 1.1, porch, step, top, wall);
      if (porch) for (let i = 0; i < front - 4; i++) pillar(out, (i - (front - 5) / 2) * across * 0.92, y + end * (porch - radius), step, high, radius * 0.88, stone, order);
      out.box(0, y + end * 0.05, roomWide * 0.24, 0.4, step, step + high * 0.68, S.bronze);
    }
  }

  const [outerWide, outerDeep] = [w + radius * 1.9, d + radius * 1.9];
  const frieze = (low: number, rise: number) => {
    // Blocks of three bars between panels, two to each gap between columns.
    const [a, b] = [(front - 1) * 2, (side - 1) * 2];
    const plain = painted && !broken ? BLUE : stone;
    const wide = across * 0.2;
    for (let i = 0; i <= a; i++) for (const end of [-1, 1]) out.box((i / a - 0.5) * (outerWide - wide), (end * outerDeep) / 2, wide, 0.24, low, low + rise, plain);
    for (let i = 0; i <= b; i++) for (const flank of [-1, 1]) if (!fell(i / b)) out.box((flank * outerWide) / 2, (0.5 - i / b) * (outerDeep - wide), 0.24, wide, low, low + rise, plain);
  };
  if (!broken && !open) {
    out.box(0, 0, outerWide, outerDeep, top, top + beam, stone);
  } else {
    for (const end of [-1, 1]) out.box(0, (end * (outerDeep - radius * 1.9)) / 2, outerWide, radius * 1.9, top, top + beam, stone);
    for (const flank of around ? [-1, 1] : []) {
      const parts: [number, number][] = broken && gap ? [[0, gap[0]], [gap[1], 1]] : [[0, 1]];
      for (const [from, to] of parts) out.box((flank * (outerWide - radius * 1.9)) / 2, (0.5 - (from + to) / 2) * outerDeep, radius * 1.9, (to - from) * outerDeep, top, top + beam, stone);
    }
  }
  if (order === 'doric') frieze(top + beam * 0.42, beam * 0.44);
  if (inside) {
    // A smaller building that was put inside the walls.
    const [a, b, c] = inside;
    out.box(0, 0, a, b, step, step + c, patterned(S.plaster, MATERIAL.windows, 4, 4), null).dome(0, 0, step + c, Math.min(a, b) * 0.42, Math.min(a, b) * 0.34, S.tiles, { sides: 16, rings: 4 });
  }
  const rise = (outerWide / 2) * 0.27;
  if (broken) {
    // Only the corners of the gables are left.
    for (const end of [-1, 1]) {
      for (const flank of [-1, 1]) {
        const [x, y, inner] = [(flank * outerWide) / 2, (end * outerDeep) / 2 - end * 0.6, (flank * outerWide) / 4];
        out.triangle([x, y, top + beam], [inner, y, top + beam], [inner, y, top + beam + rise / 2], stone).triangle([inner, y, top + beam], [x, y, top + beam], [inner, y, top + beam + rise / 2], stone);
      }
    }
  } else if (!open) {
    out.box(0, 0, outerWide + radius * 0.9, outerDeep + radius * 0.9, top + beam, top + beam * 1.1, stone);
    const tiles = (shape.stone === 'poros' && !shape.tiles) || look === 'castle' ? S.tiles : { ...S.tiles, colour: [222, 212, 190] as const };
    out.gable(0, 0, outerWide, outerDeep, top + beam * 1.1, rise, tiles, painted ? RED : stone, radius * 0.5);
    for (const end of [-1, 1]) {
      const y = end * (outerDeep / 2 + radius * 0.3);
      // The slanting edges of the gable, and an ornament on its peak and its corners.
      for (const flank of [-1, 1]) {
        const x = flank * (outerWide / 2 + radius * 0.4);
        out.quad([0, y, top + beam * 1.1 + rise + 0.5], [x, y, top + beam * 1.1 + 0.35], [x, y, top + beam * 1.1 - 0.25], [0, y, top + beam * 1.1 + rise - 0.25], stone);
        out.quad([x, y, top + beam * 1.1 + 0.35], [0, y, top + beam * 1.1 + rise + 0.5], [0, y, top + beam * 1.1 + rise - 0.25], [x, y, top + beam * 1.1 - 0.25], stone);
        out.box(x * 0.97, y * 0.995, radius * 0.5, radius * 0.5, top + beam * 1.1, top + beam * 1.1 + radius * 1.5, stone);
      }
      out.box(0, y * 0.995, radius * 0.6, radius * 0.5, top + beam * 1.1 + rise, top + beam * 1.1 + rise + radius * 2.4, stone);
    }
  }
  if (added) {
    const x = roomWide / 2 - 1.6;
    const y = -roomDeep / 2 + 2;
    out.round(x, y, step, added * 0.78, 1.7, 1.45, S.plaster, 12).round(x, y, added * 0.74, added * 0.78, 1.45, 2.3, S.plaster, 12).round(x, y, added * 0.78, added * 0.87, 1.2, 1.1, S.plaster, 12).round(x, y, added * 0.87, added, 1.25, 0.05, S.lead, 12);
  }
}

/** The Erechtheion faces east. Its north side and its west end stand three metres lower, so it has porches at three heights. */
export function erechtheion(out: Solids, look: Look): void {
  const whole = look !== 'ruin';
  const [wide, deep, floor, high] = [11.6, 22.8, 0.8, 6.6];
  const top = floor + high;
  const beam = 1.5;
  crepis(out, wide + 1, deep + 0.6, floor, MARBLE);
  // Walls around the rooms, from behind the eastern porch.
  const ring = rectangle(0, -1.2, wide, deep - 2.4);
  ring.forEach((from, i) => {
    const to = ring[(i + 1) % 4]!;
    // The western end has half columns over a blank wall, with windows between them.
    const surface = i === 0 ? patterned(MARBLE, MATERIAL.windows, wide / 5, high) : patterned(MARBLE, MATERIAL.blocks, 0, 0);
    out.wall(from, to, -4, top, surface).wall(to, from, -4, top, MARBLE);
  });
  if (whole) out.lid(ring, top, MARBLE);
  for (let i = 0; i < 4; i++) pillar(out, (i - 1.5) * (wide / 5), -deep / 2 - 0.1, floor, high, 0.36, MARBLE, 'ionic');
  for (let i = 0; i < 6; i++) pillar(out, (i - 2.5) * 2.1, deep / 2 - 0.4, floor, high, 0.38, MARBLE, 'ionic', 10);
  out.box(0, deep / 2 - 0.4, wide + 0.4, 0.9, top, top + beam, MARBLE);
  for (const side of [-1, 1]) out.box((side * wide) / 2 - side * 0.35, 0, 0.8, deep, top, top + beam, MARBLE);
  out.box(0, -deep / 2 + 0.2, wide, 0.8, top, top + beam, MARBLE);
  if (whole) out.gable(0, 0, wide + 0.4, deep + 0.2, top + beam, 1.7, { ...S.tiles, colour: [222, 212, 190] }, MARBLE, 0.3);
  // The northern porch, taller and lower down. It lies on the left of one who looks out from the front.
  const [px, py] = [-wide / 2 - 3.6, -deep / 2 + 4];
  crepis(out, 7.2, 11.4, 0.7, MARBLE, px, py);
  for (let i = 0; i < 4; i++) pillar(out, px - 2.9, py + (i - 1.5) * 3.1, -2.4, 7.6, 0.42, MARBLE, 'ionic', 10);
  for (const end of [-1, 1]) pillar(out, px + 0.2, py + end * 4.65, -2.4, 7.6, 0.42, MARBLE, 'ionic', 10);
  out.box(px + 0.2, py, 7, 10.6, 5.2, 6.5, MARBLE).gableAcross(px + 0.2, py, 7, 10.6, 6.5, 1.3, { ...S.tiles, colour: [222, 212, 190] }, MARBLE, 0.2);
  maidens(out, wide / 2 + 1.7, -deep / 2 + 4.1);
}

/** The porch with six statues of women who carry its roof on their heads: four in front and one behind each corner. */
function maidens(out: Solids, x: number, y: number): void {
  const [deep, long, foot, tall] = [3.2, 5.6, 1.9, 2.3];
  out.box(x, y, deep + 0.5, long + 0.5, -4, 0.2, MARBLE).box(x, y, deep, long, 0.2, foot, MARBLE);
  const spots: [number, number][] = [0, 1, 2, 3].map((i): [number, number] => [x + deep / 2 - 0.4, y + (i - 1.5) * 1.6]);
  for (const end of [-1, 1]) spots.push([x - deep / 2 + 1, y + end * 2.4]);
  for (const [a, b] of spots) {
    // A long dress, the hips, the shoulders, a head, and the basket on it.
    out.round(a, b, foot, foot + tall * 0.34, 0.31, 0.25, MARBLE, 8).round(a, b, foot + tall * 0.34, foot + tall * 0.5, 0.25, 0.29, MARBLE, 8);
    out.round(a, b, foot + tall * 0.5, foot + tall * 0.6, 0.29, 0.21, MARBLE, 8).round(a, b, foot + tall * 0.6, foot + tall * 0.76, 0.21, 0.32, MARBLE, 8);
    out.round(a, b, foot + tall * 0.76, foot + tall * 0.81, 0.32, 0.1, MARBLE, 8).round(a, b, foot + tall * 0.81, foot + tall * 0.87, 0.12, 0.17, MARBLE, 7);
    out.round(a, b, foot + tall * 0.87, foot + tall * 0.95, 0.17, 0.13, MARBLE, 7).round(a, b, foot + tall * 0.95, foot + tall, 0.15, 0.36, MARBLE, 8);
  }
  out.box(x, y, deep + 0.3, long + 0.3, foot + tall, foot + tall + 0.75, MARBLE).box(x, y, deep + 0.7, long + 0.7, foot + tall + 0.75, foot + tall + 0.95, MARBLE);
}

/** The gateway of the Acropolis. It faces west, so its large wing lies on the right and the small one on the left. */
export function propylaia(out: Solids, look: Look): void {
  const whole = look === 'whole';
  const [wide, deep] = [21.2, 25];
  const tiles = { ...S.tiles, colour: [222, 212, 190] as const };
  const hall = (y: number, long: number, floor: number, high: number) => {
    const beam = high * 0.28;
    for (const side of [-1, 1]) out.box(side * (wide / 2 - 0.6), y, 1.2, long, -8, floor + high, MARBLE);
    if (!whole) return void out.box(0, y + (y > 0 ? long / 2 - 1 : 1 - long / 2), wide, 1.9, floor + high, floor + high + beam, MARBLE);
    out.box(0, y, wide + 0.4, long + 0.4, floor + high, floor + high + beam, MARBLE);
    out.gable(0, y, wide + 0.6, long + 0.6, floor + high + beam, wide * 0.135, tiles, MARBLE, 0.4);
  };
  // The road climbs through the middle, between two blocks of steps.
  for (const side of [-1, 1]) {
    for (let i = 0; i < 4; i++) out.box(side * 6.7, deep / 2 - 8 + (3 - i) * 0.45, 8, 17, i === 0 ? -8 : 0, (i + 1) * 0.35, MARBLE);
    out.box(side * 6.7, -deep / 2 + 4.6, 8, 9.4, -8, 3, MARBLE);
  }
  out.box(0, 0, 5.4, deep, -8, 0.4, S.paving);
  for (let i = 0; i < 6; i++) {
    // The gap for the road is wider than the others.
    const x = (i - 2.5) * 3.63 + Math.sign(i - 2.5) * 0.9;
    pillar(out, x, deep / 2 - 1, 1.4, 8.8, 0.78, MARBLE, 'doric', 10);
    pillar(out, x, -deep / 2 + 1, 3, 8.5, 0.76, MARBLE, 'doric', 10);
  }
  for (const side of [-1, 1]) for (let j = 1; j < 4; j++) pillar(out, side * 2.7, deep / 2 - 1 - j * 3.6, 1.4, whole ? 10.2 : 7.2, 0.52, MARBLE, 'ionic');
  // The wall with its five doors.
  for (const [x, w] of [[0, 4.2], [4.9, 2.9], [-4.9, 2.9], [8.3, 1.5], [-8.3, 1.5]] as const) out.box(x, -deep / 2 + 8.6, w, 0.3, 1.5, 1.5 + w * 1.75, S.dark);
  for (const [from, to] of [[2.1, 3.45], [6.35, 7.55], [9.05, 10.4]] as const) for (const side of [-1, 1]) out.box((side * (from + to)) / 2, -deep / 2 + 8.6, to - from, 1.2, 0, 10.5, MARBLE);
  out.box(0, -deep / 2 + 8.6, wide - 1, 1.2, 8.6, 11, MARBLE);
  hall(deep / 2 - 8, 16.4, 1.4, 8.8);
  hall(-deep / 2 + 4.6, 8.6, 3, 8.5);
  const wing = (side: number, x: number, across: number, long: number, columns: number) => {
    const front = deep / 2 - 1.6;
    out.box(x, front + long / 2, across, long, -9, 1.4, MARBLE);
    const ring = rectangle(x, front + long / 2, across, long);
    // Its columns look at those of the other wing.
    const inner = side > 0 ? 3 : 1;
    ring.forEach((a, i) => {
      if (i !== inner) out.wall(a, ring[(i + 1) % 4]!, 1.4, 7.4, patterned(MARBLE, MATERIAL.blocks, 0, 0)).wall(ring[(i + 1) % 4]!, a, 1.4, 7.4, MARBLE);
    });
    const edge = x - (side * across) / 2;
    for (let i = 0; i < columns; i++) pillar(out, edge + side * 0.6, front + (long * (i + 1)) / (columns + 1), 1.4, 5.9, 0.5, MARBLE, 'doric');
    out.box(edge + side * 0.6, front + long / 2, 1.1, long, 7.3, 8.9, MARBLE);
    if (whole) out.box(x, front + long / 2, across + 0.3, long + 0.3, 7.4, 8.9, MARBLE).hip(x, front + long / 2, across + 0.3, long + 0.3, 8.9, 1.9, tiles, 0.2);
    else out.box(x, front + long - 0.5, across, 1, 7.3, 8.9, MARBLE);
  };
  wing(1, wide / 2 + 5.6, 13.4, 10.7, 3);
  wing(-1, -wide / 2 - 2.6, 7.4, 8.4, 3);
}

export function stoa(out: Solids, { width, depth, height, storeys = 1, wings, ionic, stone: from }: Of<'stoa'>, look: Look): void {
  const stone = from === 'poros' ? POROS : MARBLE;
  const floor = 0.7;
  if (look === 'ruin') {
    out.box(0, 0, width, depth, -7, 0.35, RUBBLE);
    return ragged(out, rectangle(0, 0, width, depth), 0, height * 0.3, RUBBLE, 1, Math.round(width * 3 + depth));
  }
  out.box(0, 0, width + 1.2, depth + 1.2, -7, floor / 2, stone).box(0, 0, width, depth, 0, floor, stone);
  const storey = (height - floor) / storeys;
  const ring = rectangle(0, 0, width, depth);
  const inner = rectangle(0, -depth * 0.12, width - 1, depth * 0.5);
  const back = patterned({ ...stone, colour: [222, 206, 174] }, MATERIAL.windows, 4.2, storey);
  ring.forEach((a, i) => i !== 2 && out.wall(a, ring[(i + 1) % 4]!, floor, height, patterned(stone, MATERIAL.blocks, 0, 0)).wall(ring[(i + 1) % 4]!, a, floor, height, stone));
  // Shops or rooms behind the walk.
  out.wall(inner[2]!, inner[3]!, floor, height, back);
  const order = ionic ? 'ionic' : 'doric';
  for (let level = 0; level < storeys; level++) {
    const [low, high] = [floor + level * storey, storey * 0.8];
    const radius = Math.min(high / (level || ionic ? 16 : 12), 0.62);
    const count = Math.max(4, Math.round(width / Math.max(high * 0.52, 2.4)));
    for (let i = 0; i <= count; i++) pillar(out, (i / count - 0.5) * (width - radius * 3), depth / 2 - radius * 1.3, low, high, radius, stone, level ? 'ionic' : order, 7);
    out.box(0, depth / 2 - radius * 1.3, width, radius * 2.2, low + high, low + storey, stone);
    if (level + 1 < storeys) out.box(0, 0, width - 0.4, depth - 0.6, low + storey - 0.35, low + storey, stone);
  }
  out.gableAcross(0, 0, width, depth, height, depth * 0.17, S.tiles, stone, 0.5);
  if (!wings) return;
  const wide = Math.min(width * 0.26, 13);
  for (const side of [-1, 1]) {
    const [x, y, high] = [side * (width / 2 - wide / 2), depth / 2 + wings / 2, height * 0.76];
    out.box(x, y, wide, wings, -7, floor, stone);
    for (let i = 0; i < 6; i++) pillar(out, x + (i - 2.5) * (wide / 5.6), y + wings / 2 - 0.7, floor, high - floor, 0.42, stone, 'doric', 8);
    for (const flank of [-1, 1]) pillar(out, x + flank * 2.5 * (wide / 5.6), y - wings * 0.1, floor, high - floor, 0.42, stone, 'doric', 8);
    out.box(x, y - 1, wide, wings + 2, high, height, stone).gable(x, y - 2, wide, wings + 4, height, wide * 0.14, S.tiles, stone, 0.4);
  }
}
