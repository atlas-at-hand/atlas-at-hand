// Solids for Cologne: the cathedral in each stage of its six centuries of building, the Romanesque churches with their trefoil
// choirs and towers, the gates of the wall of 1180, the town hall's tower, the Severin Bridge and the Kranhäuser. landmarks.ts
// calls them. Sizes are those of the recipes in content/cologne/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Shape } from './model';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];

/** The cathedral's sandstone and trachyte, dark with soot and lichen, and the grey tuff and basalt of the older churches and gates. */
const DOM: Surface = { ...S.travertine, colour: [128, 122, 112] };
const TUFF: Surface = { ...S.travertine, colour: [186, 174, 150] };
const BASALT: Surface = { ...S.tuff, colour: [142, 132, 118] };
const OAK: Surface = { ...S.wood, colour: [112, 88, 64] };
const LEAD = S.lead;
const SLATE = S.slate;
const STEEL: Surface = { ...S.travertine, colour: [120, 158, 138] };

/** The corners of a shape with flat sides, `across` from side to side, with one side to the front. */
const sided = (x: number, y: number, across: number, count = 8): Flat[] =>
  Array.from({ length: count }, (_, i) => {
    const angle = ((i + 0.5) * 2 * Math.PI) / count + Math.PI / 2;
    const r = across / 2 / Math.cos(Math.PI / count);
    return [x + r * Math.cos(angle), y + r * Math.sin(angle)] as const;
  });

/** Slopes from a ring up to a point. */
function point(out: Solids, ring: readonly Flat[], low: number, x: number, y: number, top: number, skin: Surface): void {
  ring.forEach((from, i) => out.triangle([...from, low], [...ring[(i + 1) % ring.length]!, low], [x, y, top], skin));
}

/** Teeth along the edges of a ring. */
function teeth(out: Solids, ring: readonly Flat[], z: number, skin: Surface, high = 1.6): void {
  ring.forEach(([ax, ay], i) => {
    const [bx, by] = ring[(i + 1) % ring.length]!;
    const count = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / 2.8));
    for (let k = 0; k < count; k++) {
      const t = (k + 0.5) / count;
      out.box(ax + (bx - ax) * t, ay + (by - ay) * t, 1.2, 1.2, z, z + high, skin);
    }
  });
}

/** A pinnacle: a thin shaft with a point. */
const pinnacle = (out: Solids, x: number, y: number, low: number, high: number, r: number, skin: Surface): void =>
  void out.box(x, y, r * 2, r * 2, low, low + (high - low) * 0.6, skin, null).round(x, y, low + (high - low) * 0.6, high, r * 1.3, 0.05, skin, 4);

/** The lower wall of an aisle and the roof that leans against the higher wall behind it, on one side of the middle line. */
function aisle(out: Solids, side: number, inner: number, outer: number, from: number, to: number, low: number, high: number, wall: Surface, roof: Surface): void {
  const middle = (side * (inner + outer)) / 2;
  out.box(middle, (from + to) / 2, outer - inner, to - from, -3, low, wall, null);
  const [far, near] = [side * outer, side * inner];
  const [a, b] = side > 0 ? [from, to] : [to, from];
  out.quad([far, a, low], [far, b, low], [near, b, high], [near, a, high], roof);
  for (const end of [from, to]) {
    const [p, q] = (end > from) === (side > 0) ? [far, near] : [near, far];
    out.triangle([p, end, low], [q, end, low], [near, end, high], wall);
  }
}

/**
 * Cologne Cathedral with its front to the west: `depth` long, `width` across its transept, its ridge at `height` and its towers up
 * to `tower`. `built` says how far it had come: the `choir` of 1322 behind a wall, the `crane` on the stump of the south tower over
 * low roofs, the `nave` of 1863 with both towers half high, or the `whole` of 1880.
 */
export function dom(out: Solids, { width, depth, height, tower, built = 'whole' }: Of<'dom'>): void {
  const eaves = height * 0.74;
  const body = 15.5;
  const five = 45;
  const low = 20;
  const cross = 31;
  const back = -depth / 2;
  // From the west: the towers, the nave, the transept, and the choir with its ring of chapels.
  const front = depth / 2;
  const foot = 31;
  const arm = back + 63;
  const nave = arm + cross;
  const tall = patterned(DOM, MATERIAL.recessed, 7.4, eaves);
  const small = patterned(DOM, MATERIAL.recessed, 7.4, low);
  const full = built === 'nave' || built === 'whole';

  const range = (from: number, to: number) => {
    out.box(0, (from + to) / 2, body, to - from, -3, eaves, tall, null).gable(0, (from + to) / 2, body, to - from, eaves, height - eaves, LEAD, DOM, 0.2);
  };
  const flying = (from: number, to: number) => {
    const count = Math.max(1, Math.round((to - from) / 7.4));
    for (let i = 0; i <= count; i++) {
      const y = from + ((to - from) * i) / count;
      for (const s of [-1, 1]) {
        const x = (s * five) / 2;
        out.box(x, y, 2.4, 1.5, -3, low + 6, DOM, null);
        pinnacle(out, x, y, low + 6, eaves - 3, 1.1, DOM);
        pinnacle(out, s * (body / 2 + 7.2), y, low, eaves + 1, 1, DOM);
        // The flyers, as thin leaning slabs.
        for (const k of [-0.4, 0.4]) {
          const [near, far] = [s * (body / 2), x];
          const [a, b] = s * k > 0 ? [far, near] : [near, far];
          const [za, zb] = s * k > 0 ? [low + 7, eaves - 5] : [eaves - 5, low + 7];
          out.quad([a, y + k, za - 1.6], [b, y + k, zb - 1.6], [b, y + k, zb], [a, y + k, za], DOM);
        }
      }
    }
  };

  // The choir: five aisles, half a polygon at the end, and seven chapels around it.
  const end = back + 24;
  range(end, arm);
  const apse: Flat[] = [[body / 2, end], [-body / 2, end], ...[205, 240, 270, 300, 335].map((t): Flat => [(body / 2) * 1.05 * Math.cos((t * Math.PI) / 180), end + (body / 2) * 1.35 * Math.sin((t * Math.PI) / 180)])];
  out.prism(apse, -3, eaves, tall, null);
  point(out, apse, eaves, 0, end, height, LEAD);
  for (const s of [-1, 1]) aisle(out, s, body / 2, five / 2, end, arm, low, low + 3, small, LEAD);
  out.round(0, end, -3, low, five / 2 - 3.5, five / 2 - 3.5, small, 14, [180, 360]).round(0, end, low, low + 3, five / 2 - 3.5, body / 2, LEAD, 14, [180, 360]);
  for (let i = 0; i < 7; i++) {
    const t = ((192 + i * 26) * Math.PI) / 180;
    const [px, py] = [(five / 2 - 3) * Math.cos(t), end + (five / 2 - 3) * Math.sin(t)];
    out.round(px, py, -3, low * 0.86, 4.4, 4.4, small, 10).round(px, py, low * 0.86, low * 1.12, 4.6, 0.1, LEAD, 10);
    const [bx, by] = [(five / 2 + 0.4) * Math.cos(t + 0.227), end + (five / 2 + 0.4) * Math.sin(t + 0.227)];
    pinnacle(out, bx, by, -3, eaves - 4, 1.1, DOM);
    pinnacle(out, (body / 2 + 6) * Math.cos(t + 0.227), end + (body / 2 + 6) * Math.sin(t + 0.227), low, eaves, 1, DOM);
  }
  flying(end, arm);
  if (!full) {
    // The wall that closed the choir until 1863, with a small bell turret on the roof.
    out.box(0, arm + 0.6, five, 1.6, -3, low, TUFF).box(0, arm + 0.6, body + 1, 1.6, low, eaves, TUFF);
    out.prism(sided(0, end + 6, 3), height - 3, height + 5, OAK, null);
    point(out, sided(0, end + 6, 3.6), height + 5, 0, end + 6, height + 15, LEAD);
  }

  // The towers: two square storeys with buttresses, a third, an octagon and a spire of open stone.
  const rise = (side: number, upTo: number) => {
    const [x, y] = [(side * (foot + body - 1)) / 2, front - foot / 2];
    const levels = [0, 26, 53, 74, 101];
    for (let i = 0; i < 3; i++) {
      const [from, to] = [levels[i]!, Math.min(upTo, levels[i + 1]!)];
      if (to <= from) return;
      const wide = foot - i * 2.6;
      out.box(x, y, wide, wide, i ? from : -3, to, patterned(DOM, MATERIAL.recessed, wide / 2, levels[i + 1]! - from), DOM);
      for (const [px, py] of rectangle(x, y, wide, wide)) {
        out.box(px, py, 6.4 - i * 1.2, 6.4 - i * 1.2, i ? from : -3, to, DOM);
        if (upTo > to + 1) pinnacle(out, px, py, to, to + 14, 1.6, DOM);
      }
      for (const [dx, dy] of [[0, 1], [0, -1], [1, 0], [-1, 0]] as const) out.box(x + (dx * wide) / 2, y + (dy * wide) / 2, 2.6, 2.6, i ? from : -3, to, DOM);
    }
    if (upTo <= levels[3]!) return;
    const across = 18.5;
    const top = Math.min(upTo, levels[4]!);
    out.prism(sided(x, y, across), levels[3]!, top, patterned(DOM, MATERIAL.recessed, 7.6, top - levels[3]!), DOM);
    for (const [px, py] of rectangle(x, y, 19.5, 19.5)) pinnacle(out, px, py, levels[3]!, 111, 2, DOM);
    if (upTo <= levels[4]!) return;
    point(out, sided(x, y, across * 0.94), levels[4]!, x, y, upTo - 3, patterned(DOM, MATERIAL.arcade, 3.6, 6));
    // The crockets that stand out along the edges, and the finial.
    for (let k = 1; k < 7; k++) {
      const z = levels[4]! + ((upTo - 3 - levels[4]!) * k) / 7;
      for (const [px, py] of sided(x, y, across * 0.94 * (1 - k / 7) + 0.7)) out.box(px, py, 0.8, 0.8, z - 0.5, z + 0.6, DOM);
    }
    out.box(x, y, 3.4, 3.4, upTo - 7, upTo - 6, DOM).box(x, y, 1, 1, upTo - 6, upTo, DOM);
  };

  if (built === 'crane') {
    rise(-1, 57);
    rise(1, 6);
    // Low roofs of wood over the nave and its aisles, as high as the capitals.
    out.box(0, (nave + front - foot) / 2 - cross / 2, five, front - foot - arm - 1, -3, 13, patterned(DOM, MATERIAL.recessed, 7.4, 13), null)
      .gable(0, (nave + front - foot) / 2 - cross / 2, five, front - foot - arm - 1, 13, 5, SLATE, OAK, 0.3);
    // The crane of oak: a house that turned on the tower, its beak over the south side.
    const [x, y] = [-(foot + body - 1) / 2, front - foot / 2];
    out.prism(sided(x, y, 10), 57, 66, OAK, null);
    point(out, sided(x, y, 11.5), 66, x, y, 74, SLATE);
    out.quad([x - 6, y - 0.6, 62], [x + 2, y - 0.6, 62], [x - 17, y - 0.6, 82], [x - 18, y - 0.6, 81], OAK).quad([x + 2, y + 0.6, 62], [x - 6, y + 0.6, 62], [x - 18, y + 0.6, 81], [x - 17, y + 0.6, 82], OAK);
    out.quad([x + 2, y - 0.6, 62], [x + 2, y + 0.6, 62], [x - 17, y + 0.6, 82], [x - 17, y - 0.6, 82], OAK).box(x - 17.2, y, 0.2, 0.2, 60, 81, S.dark);
    return;
  }
  if (!full) return;
  range(nave, front - foot * 0.6);
  for (const s of [-1, 1]) aisle(out, s, body / 2, five / 2, nave, front - foot, low, low + 3, small, LEAD);
  flying(nave + 3, front - foot);
  // The gable between the towers over the great portal.
  out.box(0, front - 2.4, body + 2, 4, -3, 38, patterned(DOM, MATERIAL.recessed, (body + 2) / 2, 38), DOM).box(0, front - 0.2, 7, 0.6, 0, 13, S.dark);
  out.triangle([(body + 2) / 2, front - 1, 38], [-(body + 2) / 2, front - 1, 38], [0, front - 1, 62], DOM).triangle([-(body + 2) / 2, front - 1.4, 38], [(body + 2) / 2, front - 1.4, 38], [0, front - 1.4, 62], DOM);
  // The transept with its two fronts, and the slender tower over the crossing.
  const mid = arm + cross / 2;
  out.box(0, mid, width, body, -3, eaves, tall, null).gableAcross(0, mid, width, body, eaves, height - eaves, LEAD, DOM, 0.2);
  for (const k of [-1, 1]) out.box(0, mid + (k * (body + 7.5)) / 2, width - 4, 7.5, -3, low, small, LEAD);
  for (const s of [-1, 1]) for (const k of [-1, 1]) pinnacle(out, (s * width) / 2, mid + (k * body) / 2, -3, height + 6, 1.7, DOM);
  out.prism(sided(0, mid, 9), eaves, height + 14, patterned(LEAD, MATERIAL.arcade, 3, 12), null);
  point(out, sided(0, mid, 9.6), height + 14, 0, mid, 109, LEAD);
  for (const s of [-1, 1]) rise(s, built === 'whole' ? tower : 72);
}

/** A tower of storeys with rows of round arches, square or with more sides, under a pointed roof. */
function turm(out: Solids, x: number, y: number, side: number, eaves: number, top: number, sides: number, skin: Surface, low = -3): void {
  const storeys = Math.max(2, Math.round((eaves - Math.max(low, 0)) / 9));
  const from = Math.max(low, 0);
  for (let i = 0; i < storeys; i++) {
    const [a, b] = [from + ((eaves - from) * i) / storeys, from + ((eaves - from) * (i + 1)) / storeys];
    const ring = sides === 4 ? rectangle(x, y, side, side) : sided(x, y, side, sides);
    out.prism(ring, i ? a : low, b, patterned(skin, MATERIAL.arcade, side / (sides === 4 ? 3 : 2), (b - a) * 0.98), skin);
    out.prism(sides === 4 ? rectangle(x, y, side + 0.6, side + 0.6) : sided(x, y, side + 0.6, sides), b - 0.5, b, skin);
  }
  if (top <= eaves) return;
  if (sides === 4 && top - eaves < side * 1.4) {
    // Four gables carry a folded roof, as on many towers of the Rhineland.
    const peak = eaves + side * 0.5;
    const h = side / 2;
    const corners: Flat[] = [[x - h, y - h], [x + h, y - h], [x + h, y + h], [x - h, y + h]];
    corners.forEach((c, i) => {
      const d = corners[(i + 1) % 4]!;
      const m: Flat = [(c[0] + d[0]) / 2, (c[1] + d[1]) / 2];
      out.triangle([...c, eaves], [...d, eaves], [...m, peak], skin);
      out.triangle([...m, peak], [...d, eaves], [x, y, top], SLATE).triangle([...c, eaves], [...m, peak], [x, y, top], SLATE);
    });
    return;
  }
  point(out, sides === 4 ? rectangle(x, y, side + 0.8, side + 0.8) : sided(x, y, side + 0.8, sides), eaves, x, y, top, SLATE);
}

/**
 * A Romanesque church of the Rhineland, its front to the west: a nave `width` wide with its aisles and `height` to its ridge, `depth`
 * long over all. Its `choir` ends in one apse, in three of a trefoil, or flat, each apse with a gallery of small arches under its roof.
 * `crossing` stands where the trefoil or the transept meets the nave, with four turrets at its corners where it has `corners`. A
 * `pair` of towers stands beside the choir or at the west front, and `west` is one tower or a low block before the nave. Each tower
 * has its side, its eaves, its top and its number of sides. `decagon` is the oval hall of Saint Gereon's before the choir.
 */
export function romanik(out: Solids, { width, depth, height, choir = 'apse', transept, crossing, corners, pair, at = 'choir', west, decagon, stone = 'tuff' }: Of<'romanik'>): void {
  const skin = stone === 'tuff' ? TUFF : BASALT;
  const body = width * 0.46;
  const eaves = height * 0.72;
  const low = eaves * 0.52;
  const r = body * (choir === 'trefoil' ? 0.62 : 0.5);
  const back = -depth / 2;
  const front = depth / 2 - (west ? west[0] * 0.92 : 0);
  // Where the straight walls of the choir begin, and the middle of the crossing.
  const end = back + (choir === 'flat' ? 0 : r);
  const cross = choir === 'trefoil' ? end + r * 0.9 : end + Math.max(6, depth * 0.24);
  const wall = patterned(skin, MATERIAL.windows, 6, eaves * 0.5);
  const gallery = (x: number, y: number, radius: number, top: number, arc: readonly [number, number]) => {
    out.round(x, y, -3, top - 3, radius, radius, patterned(skin, MATERIAL.windows, 5, top * 0.45), 14, arc);
    out.round(x, y, top - 3, top - 0.4, radius - 0.2, radius - 0.2, patterned(skin, MATERIAL.arcade, 1.3, 2.4), 14, arc).round(x, y, top - 0.4, top, radius + 0.4, radius + 0.4, skin, 14, arc);
    out.round(x, y, top, top + (height - eaves) * 0.85, radius + 0.4, 0.1, SLATE, 14, arc);
  };
  const hall = decagon ? front - decagon[0] : front;
  out.box(0, (end + hall) / 2, body, hall - end, -3, eaves, wall, null).gable(0, (end + hall) / 2, body, hall - end, eaves, height - eaves, SLATE, skin, 0.3);
  const aisles = choir === 'trefoil' ? cross + r : cross;
  if (!decagon && hall - aisles > 4) for (const s of [-1, 1]) aisle(out, s, body / 2, width / 2, aisles, hall, low, low + 4, patterned(skin, MATERIAL.windows, 5, low), SLATE);
  if (choir !== 'flat') gallery(0, end, r, eaves * (choir === 'trefoil' ? 1 : 0.92), [180, 360]);
  if (choir === 'trefoil') {
    for (const [s, arc] of [[1, [-90, 90]], [-1, [90, 270]]] as const) {
      out.box((s * r) / 2, cross, r, r * 2, -3, eaves, skin, null).gableAcross((s * r) / 2, cross, r, r * 2, eaves, (height - eaves) * 0.85, SLATE, skin, 0);
      gallery(s * r * 0.9, cross, r, eaves, arc);
    }
  } else if (transept) out.box(0, cross, transept, body, -3, eaves, wall, null).gableAcross(0, cross, transept, body, eaves, height - eaves, SLATE, skin, 0.3);
  if (crossing) {
    const [side, up, top, sides = 4] = crossing;
    turm(out, 0, cross, side, up, top, sides, skin, eaves * 0.8);
    if (corners) for (const [x, y] of rectangle(0, cross, side * 1.06, side * 1.06)) turm(out, x, y, side * 0.3, up * 1.03, up + (top - up) * 0.62, 8, skin);
  }
  if (pair) {
    const [side, up, top, sides = 4] = pair;
    const y = at === 'choir' ? (choir === 'trefoil' ? end + 1 : end + side * 0.4) : depth / 2 - side / 2;
    for (const s of [-1, 1]) turm(out, s * ((at === 'choir' ? body : width * 0.8) / 2 + side * (at === 'choir' ? 0.42 : -0.1)), y, side, up, top, sides, skin);
  }
  if (west) turm(out, 0, depth / 2 - west[0] / 2, west[0], west[1], west[2], west[3] ?? 4, skin);
  if (decagon) {
    // Ten sides, a storey of chapels, two rows of windows, the gallery and a roof like a tent.
    const [across, up, top] = decagon;
    const y = front - across / 2;
    const ring = (wide: number) => sided(0, y, wide, 10).map(([a, b]): Flat => [a * 0.92, y + (b - y) * 1.04]);
    out.prism(ring(across), -3, up * 0.34, patterned(skin, MATERIAL.windows, 5, up * 0.33), SLATE);
    out.prism(ring(across * 0.84), up * 0.34, up - 3.4, patterned(skin, MATERIAL.recessed, 6.4, up * 0.55), null);
    out.prism(ring(across * 0.83), up - 3.4, up - 0.4, patterned(skin, MATERIAL.arcade, 1.4, 2.8), null).prism(ring(across * 0.87), up - 0.4, up, skin);
    point(out, ring(across * 0.88), up, 0, y, top, LEAD);
  }
}

/**
 * A gate of Cologne's wall of 1180, its front to the field. `twin` has a passage between two half-round towers `tower` across, as the
 * Hahnentor and the Eigelsteintor; `keep` one tall tower with a front of five sides, as the Severinstor; `watch` is a square tower
 * with a storey of eight sides, as the Bayenturm. Teeth of stone run around their tops, under pointed `roofs` where they had them.
 */
export function torburg(out: Solids, { width, depth, height, tower = width * 0.36, form = 'twin', roofs }: Of<'torburg'>): void {
  const wall = patterned(BASALT, MATERIAL.windows, 8, height * 0.42);
  const crown = (ring: readonly Flat[], z: number, x: number, y: number, across: number) => {
    out.prism(ring, z - 1.2, z, TUFF, S.paving);
    teeth(out, ring, z, TUFF);
    if (roofs) point(out, ring, z + 0.4, x, y, z + across * 0.9, SLATE);
  };
  if (form === 'watch') {
    const foot = height * 0.5;
    out.box(0, 0, width, depth, -3, foot, wall, TUFF);
    const ring = sided(0, 0, width * 0.86);
    out.prism(ring, foot, height, wall, null);
    return crown(sided(0, 0, width * 0.95), height, 0, 0, width);
  }
  if (form === 'keep') {
    out.box(0, -depth * 0.12, width, depth * 0.62, -3, height * 0.46, wall, S.paving);
    teeth(out, rectangle(0, -depth * 0.12, width, depth * 0.62), height * 0.46, TUFF);
    const w = width * 0.31;
    const ring = (o: number): Flat[] => [[-w - o, -depth * 0.3 - o], [w + o, -depth * 0.3 - o], [w + o, depth * 0.22], [w * 0.5 + o * 0.5, depth * 0.5 + o], [-w * 0.5 - o * 0.5, depth * 0.5 + o], [-w - o, depth * 0.22]];
    out.prism(ring(0), -3, height, wall, null);
    out.box(0, depth * 0.5, 4.2, 0.3, 0, height * 0.24, S.dark).box(0, -depth * 0.43, 4.2, 0.3, 0, height * 0.24, S.dark);
    return crown(ring(0.6), height, 0, 0, width * 0.6);
  }
  const between = width - tower;
  out.box(0, 0, between, depth, -3, height * 0.86, wall, S.paving);
  teeth(out, rectangle(0, 0, between, depth), height * 0.86, TUFF);
  for (const s of [-1, 1]) out.box(0, s * (depth / 2 + 0.1), Math.min(5, between * 0.42), 0.3, 0, height * 0.34, S.dark);
  for (const s of [-1, 1]) {
    const [x, y] = [(s * between) / 2, depth * 0.24];
    out.box(x, y - depth * 0.36, tower, depth * 0.72, -3, height, wall, S.paving);
    out.round(x, y, -3, height, tower / 2, tower / 2, wall, 16);
    const ring = Array.from({ length: 12 }, (_, i): Flat => [x + (tower / 2 + 0.4) * Math.cos((i * Math.PI) / 6), y + (tower / 2 + 0.4) * Math.sin((i * Math.PI) / 6)]);
    crown(ring, height, x, y, tower);
  }
}

/** The tower of the council: three square storeys with niches full of statues, two of eight sides, and a steep roof. */
export function ratsturm(out: Solids, { side, height, top }: Of<'ratsturm'>): void {
  const square = height * 0.6;
  for (let i = 0; i < 3; i++) {
    const [a, b] = [(square * i) / 3, (square * (i + 1)) / 3];
    out.box(0, 0, side, side, i ? a : -3, b, patterned(TUFF, MATERIAL.recessed, side / 2, square / 3), TUFF).box(0, 0, side + 0.8, side + 0.8, b - 0.6, b, TUFF);
  }
  for (const [x, y] of rectangle(0, 0, side * 0.92, side * 0.92)) pinnacle(out, x, y, square, square + side * 0.8, 0.8, TUFF);
  const ring = sided(0, 0, side * 0.8);
  for (let i = 0; i < 2; i++) out.prism(ring, square + ((height - square) * i) / 2, square + ((height - square) * (i + 1)) / 2, patterned(TUFF, MATERIAL.recessed, side * 0.33, (height - square) / 2), null);
  out.prism(sided(0, 0, side * 0.88), height - 0.6, height + 1, TUFF);
  point(out, sided(0, 0, side * 0.8), height + 1, 0, 0, top, SLATE);
}

/**
 * A bridge that hangs from one tower shaped like an A, `high` metres tall and `at` metres along it from its middle, by straight cables
 * to both sides. Its front looks along it. As long as `length`, with its road `deck` metres above the ground.
 */
export function schraegseil(out: Solids, { length, width, deck, high, at, piers = [] }: Of<'schraegseil'>): void {
  out.box(0, 0, width, length, deck - 3.2, deck, STEEL, S.concrete);
  for (const y of piers) out.box(0, y, width * 0.6, 4, -8, deck - 3.2, S.concrete);
  // The legs of the A meet over the middle of the road.
  const foot = width / 2 + 5;
  for (const s of [-1, 1]) {
    const leg = (y: number, k: number) => {
      const [low, up]: [number, number] = [s * foot, s * 1.2];
      const [a, b, c, d] = [low - s * k * 2, low + s * k * 2, up + s * k * 1.2, up - s * k * 1.2];
      return [[a, y, -6], [b, y, -6], [c, y, high], [d, y, high]] as const;
    };
    for (const [y, turn] of [[at + 2, -1], [at - 2, 1]] as const) {
      const [a, b, c, d] = leg(y, turn * s);
      out.quad(a, b, c, d, STEEL);
    }
    for (const k of [-1, 1]) {
      const [low, up] = [s * foot + k * 2, s * 1.2 + k * 1.2];
      const [p, q] = k > 0 ? [at - 2, at + 2] : [at + 2, at - 2];
      out.quad([low, p, -6], [low, q, -6], [up, q, high], [up, p, high], STEEL);
    }
  }
  out.box(0, at, 4.4, 4, high - 3, high, STEEL);
  // Three cables to each side of the river on both edges of the road.
  for (const s of [-1, 1]) {
    for (const way of [-1, 1]) {
      const room = way < 0 ? at + length / 2 : length / 2 - at;
      for (const share of [0.32, 0.6, 0.88]) {
        const reach = Math.min(room, high * 2.6) * share;
        const [x, y, z] = [(s * width) / 2, at + way * reach, high - 6 - (1 - share) * 16];
        for (const k of [-1, 1]) {
          const [a, b] = [[x + k * 0.25, y, deck], [s * 1.6 + k * 0.25, at, z]] as const;
          const [p, q] = k * way > 0 ? [a, b] : [b, a];
          out.quad([p[0], p[1], p[2] - 0.3], [q[0], q[1], q[2] - 0.3], [q[0], q[1], q[2] + 0.3], [p[0], p[1], p[2] + 0.3], STEEL);
        }
      }
    }
  }
}

/** One of the houses shaped like the cranes of the harbour: a shaft of stairs behind, and floors of glass from it out over the quay, on a slim leg. */
export function kranhaus(out: Solids, { width, depth, height, arm }: Of<'kranhaus'>): void {
  const skin = patterned({ ...S.glass, colour: [150, 164, 168] }, MATERIAL.glass, 3, 3.6);
  const shaft = depth * 0.36;
  out.box(0, -depth / 2 + shaft / 2, width, shaft, -3, height, skin, S.concrete);
  out.box(0, shaft / 2, width, depth - shaft, height - arm, height, skin, S.concrete).lid([...rectangle(0, shaft / 2, width, depth - shaft)].reverse(), height - arm, S.concrete);
  out.box(0, depth / 2 - 5, 5, 7, -3, height - arm, { ...S.glass, colour: [120, 134, 138] });
}
