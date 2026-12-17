// Solids for the buildings of Inca Cusco: walled compounds of fitted stone with long rooms under thatch, the great halls
// on the squares, round towers, and carved outcrops of rock. landmarks.ts calls them. Sizes are those of the recipe in
// content/cusco/landmarks.yaml.

import { MATERIAL, type Surface } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { dice, rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** Andesite and limestone cut to fit, grey with a warm tinge; field stone set in clay; thatch of ichu grass. */
const ASHLAR: Surface = { material: MATERIAL.blocks, colour: [132, 124, 112] };
const FIELDSTONE: Surface = { material: MATERIAL.blocks, colour: [150, 130, 104] };
const THATCH: Surface = { material: MATERIAL.thatch, colour: [170, 144, 94] };
const DOOR: Surface = { material: MATERIAL.plain, colour: [56, 48, 42] };
const LIMESTONE: Surface = { material: MATERIAL.plain, colour: [178, 170, 154] };
/** Metres of rise for each metre in from the eaves, as on the houses (pipeline/src/atlas/derivations/cusco/fabric.py). */
const STEEP = 1.25;

/** A long room under a steep gable of thatch, with doors on the side that looks into the yard. */
function room(out: Solids, x: number, y: number, long: number, deep: number, high: number, along: 'x' | 'y', stone: Surface, roofed: boolean, doors: 1 | -1): void {
  const [w, d] = along === 'x' ? [long, deep] : [deep, long];
  out.box(x, y, w, d, -1.5, high, stone, null);
  // Trapezoid doors read as dark gaps from afar, one every five metres or so.
  const count = Math.max(1, Math.floor(long / 5.5));
  for (let i = 0; i < count; i++) {
    const at = -long / 2 + ((i + 0.5) * long) / count;
    if (along === 'x') out.box(x + at, y + doors * (deep / 2 + 0.02), 1.0, 0.1, 0, high * 0.62, DOOR, null);
    else out.box(x + doors * (deep / 2 + 0.02), y + at, 0.1, 1.0, 0, high * 0.62, DOOR, null);
  }
  if (!roofed) return;
  if (along === 'x') out.gableAcross(x, y, w, d, high, (deep / 2) * STEEP, THATCH, stone, 0.5);
  else out.gable(x, y, w, d, high, (deep / 2) * STEEP, THATCH, stone, 0.5);
}

/**
 * A walled compound of the Inca: a wall around it with one gate on its front, and long rooms along its sides facing the
 * yard. `hall` is a great hall on a square instead, with doors along its front, and `curve` closes the back with a round
 * wall, as at the Coricancha.
 */
export function kancha(out: Solids, { width, depth, height, rooms = 1, hall, curve, fine = true }: Of<'kancha'>, look: Look): void {
  const stone = fine ? ASHLAR : FIELDSTONE;
  const ruin = look === 'ruin';
  const random = dice(Math.round(width * 31 + depth * 7));
  if (hall) {
    if (ruin) {
      ragged(out, rectangle(0, 0, width, depth), 0, height * 0.6, stone, 1.2, Math.round(width));
      return;
    }
    out.box(0, 0, width, depth, -1.5, height, stone, null);
    const count = Math.max(2, Math.round(width / 8));
    for (let i = 0; i < count; i++) out.box(-width / 2 + ((i + 0.5) * width) / count, depth / 2 + 0.02, 1.6, 0.1, 0, height * 0.7, DOOR, null);
    out.gableAcross(0, 0, width, depth, height, (depth / 2) * STEEP * 0.9, THATCH, stone, 0.8);
    return;
  }
  const thick = 1.1;
  const [w, d] = [width / 2, depth / 2];
  // The wall around it, with a gate in the middle of the front.
  const gate = 2.4;
  const ring: Flat[] = [[-w, -d], [w, -d], [w, d], [gate / 2, d], [-gate / 2, d], [-w, d]];
  const low = ruin ? height * 0.55 : height;
  if (ruin) {
    ragged(out, [[-w, -d], [w, -d], [w, d], [-w, d]], 0, low, stone, thick, Math.round(width * 3));
  } else {
    ring.forEach((from, i) => {
      const to = ring[(i + 1) % ring.length]!;
      if (i === 3) return;
      if (curve && i === 0) return;
      const [nx, ny] = [-(to[1] - from[1]), to[0] - from[0]];
      const n = Math.hypot(nx, ny);
      const [ox, oy] = [(nx / n) * thick, (ny / n) * thick];
      out.prism([from, [from[0] + ox, from[1] + oy], [to[0] + ox, to[1] + oy], to].reverse() as Flat[], -1.5, low, stone);
    });
    if (curve) {
      // The curved wall stands out of the back, and its ends meet the side walls.
      out.round(0, -d, -1.5, low + 0.6, w, w, stone, 20, [180, 360]);
      out.round(0, -d, -1.5, low + 0.6, w - thick, w - thick, stone, 20, [360, 180]);
    }
  }
  // Rooms along the sides, the back first, as deep as a little more than a third of the yard allows.
  const deep = Math.min(7, Math.max(4.5, Math.min(width, depth) * 0.22));
  const high = Math.max(2.6, height * 0.95);
  const inside = 0.3;
  const sides: [number, number, number, 'x' | 'y', 1 | -1][] = [
    [0, -d + thick + deep / 2 + inside, width - 2 * (thick + inside), 'x', 1],
    [w - thick - deep / 2 - inside, 0, depth - 2 * (thick + deep + inside * 2), 'y', -1],
    [-w + thick + deep / 2 + inside, 0, depth - 2 * (thick + deep + inside * 2), 'y', 1],
    [0, d - thick - deep / 2 - inside, width - 2 * (thick + inside), 'x', -1],
  ];
  sides.forEach(([x, y, span, along, doors], i) => {
    // The curve is the temple's own wall, and the front is the gate.
    if ((curve && i === 0) || span < 8) return;
    const count = Math.max(1, rooms);
    const gap = 2.2;
    const long = (span - gap * (count - 1)) / count;
    if (i === 3) {
      // Two rooms on the front, either side of the gate.
      const half = (span - gate - 2 * gap) / 2;
      if (half < 5) return;
      for (const s of [-1, 1]) {
        if (ruin) ragged(out, rectangle(s * (gate / 2 + gap + half / 2), y, half, deep), 0, high * 0.6, stone, 0.8, Math.round(half * 11 + s));
        else room(out, s * (gate / 2 + gap + half / 2), y, half, deep, high, along, stone, true, doors);
      }
      return;
    }
    for (let k = 0; k < count; k++) {
      if (random() < (ruin ? 0.3 : 0.05)) continue;
      const at = -span / 2 + long / 2 + k * (long + gap);
      const [rx, ry] = along === 'x' ? [x + at, y] : [x, y + at];
      if (ruin) ragged(out, rectangle(rx, ry, along === 'x' ? long : deep, along === 'x' ? deep : long), 0, high * 0.6, stone, 0.8, Math.round(rx * 13 + ry * 7));
      else room(out, rx, ry, long, deep, high, along, stone, true, doors);
    }
  });
  if (curve && !ruin) {
    // The shrine inside the round wall, under a tall roof of thatch.
    out.box(0, -d - w * 0.15, width * 0.6, w * 0.6, -1.5, high, stone, null);
    out.gableAcross(0, -d - w * 0.15, width * 0.6, w * 0.6, high, w * 0.3 * STEEP, THATCH, stone, 0.6);
  }
}

/** A round tower within rings of walls, under a cone of thatch. Only the foot of its walls is left of a ruin. */
export function torreon(out: Solids, { diameter, height, rings = 3 }: Of<'torreon'>, look: Look): void {
  const r = diameter / 2;
  const gap = r / (rings + 0.6);
  for (let i = 0; i < rings; i++) {
    const outer = r - i * gap;
    const high = look === 'ruin' ? 0.9 + 0.3 * i : i === rings - 1 ? height : 3 + (height - 3) * (i / Math.max(1, rings - 1)) * 0.4;
    out.round(0, 0, -1.5, high, outer, outer, ASHLAR, 32).round(0, 0, -1.5, high, outer - 0.9, outer - 0.9, ASHLAR, 32);
    out.round(0, 0, high, high, outer, outer - 0.9, ASHLAR, 32);
    if (look !== 'ruin' && i === rings - 1) out.round(0, 0, high, high + outer * 1.6, outer + 0.6, 0.2, THATCH, 24);
  }
  if (look === 'ruin') out.disc(0, 0, 0.15, r - gap * (rings - 1) - 0.9, LIMESTONE, 24);
}

/** An outcrop of limestone that was carved with steps, seats and channels, lumpy and pale. */
export function rock(out: Solids, { width, depth, height }: Of<'rock'>): void {
  const random = dice(Math.round(width * 17 + depth * 3 + height));
  const layers = Math.max(2, Math.round(height / 1.6));
  for (let k = 0; k < layers; k++) {
    const share = 1 - (k / layers) * 0.65;
    const sides = 11;
    const ring: Flat[] = [];
    for (let i = 0; i < sides; i++) {
      const angle = (i / sides) * Math.PI * 2;
      const wobble = 0.78 + random() * 0.32;
      ring.push([Math.cos(angle) * (width / 2) * share * wobble, Math.sin(angle) * (depth / 2) * share * wobble]);
    }
    const [low, high] = [k === 0 ? -1.5 : (height * k) / layers, (height * (k + 1)) / layers];
    out.prism(ring, low, high, LIMESTONE);
  }
}
