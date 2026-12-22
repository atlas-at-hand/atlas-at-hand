// Solids for St Petersburg: plastered palaces in their colours with white trim on today's outlines, towers with gilded
// spires, and the domed cathedrals of the 18th and 19th centuries. landmarks.ts calls them. Sizes are those of the recipe
// in content/st_petersburg/landmarks.yaml, and the front of a building looks along +y.

import earcut from 'earcut';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Landmark, Look, Phase, Pitched, Shape } from './model';
import { pitchedRoof, roofSurface } from './roofs';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;
type Flat = readonly [number, number];
type Colour = Of<'facade'>['colour'];
type Skin = NonNullable<NonNullable<Of<'domed'>['dome']['surface']>>;

/** Plaster in the colours of the city's palaces: the Winter Palace's green, the Admiralty's yellow, Smolny's blue, and the rest. */
const PLASTER: Record<Colour, Surface> = {
  green: { ...S.plaster, colour: [128, 170, 142] },
  yellow: { ...S.plaster, colour: [228, 196, 112] },
  ochre: { ...S.plaster, colour: [206, 160, 94] },
  pink: { ...S.plaster, colour: [222, 172, 160] },
  red: { ...S.plaster, colour: [180, 82, 66] },
  blue: { ...S.plaster, colour: [136, 172, 206] },
  white: { ...S.plaster, colour: [236, 232, 222] },
  grey: { ...S.plaster, colour: [176, 174, 168] },
  sand: { ...S.plaster, colour: [214, 196, 160] },
  brick: { ...S.brick, colour: [164, 84, 62] },
  wood: S.wood,
  granite: { ...S.granite, colour: [150, 116, 104] },
};
const TRIM: Surface = { ...S.marble, colour: [240, 238, 230] };
/** Domes and spires of gold leaf, of iron painted grey, green or blue. */
const SKINS: Record<Skin, Surface> = {
  gold: { ...S.gold, colour: [214, 172, 72] },
  lead: { ...S.lead, colour: [128, 138, 144] },
  green: { ...S.lead, colour: [74, 118, 92] },
  blue: { ...S.lead, colour: [56, 92, 156] },
};
/** Roofs of iron sheets painted grey, green or red, or flat, or of thatch, as on the halls of the Iron Age in Uppsala. */
const ROOFS: Record<Exclude<NonNullable<Of<'facade'>['roof']>, Pitched>, Surface> = {
  iron: { ...S.lead, colour: [122, 124, 122] },
  green: { ...S.lead, colour: [88, 124, 102] },
  red: { ...S.lead, colour: [146, 82, 66] },
  flat: S.concrete,
  gable: { ...S.lead, colour: [122, 124, 122] },
  thatch: { material: MATERIAL.thatch, colour: [128, 108, 74] },
};

/** A wall's face: windows in rows, `storey` metres apart. */
const face = (colour: Colour, storey: number): Surface =>
  colour === 'wood' ? patterned(S.wood, MATERIAL.windows, 3, storey) : patterned(PLASTER[colour], MATERIAL.windows, 3.6, storey);

/** Walls around rings that run anticlockwise, a white cornice on them, and a roof over all: flat, with a pitched one over it where it has one. */
function rings(out: Solids, parts: readonly (readonly Flat[])[], height: number, wall: Surface, roof: Surface, pitched?: { roof: Pitched; plain: Surface }): void {
  for (const ring of parts) {
    let along = 0;
    ring.forEach((from, i) => {
      const to = ring[(i + 1) % ring.length]!;
      out.wall(from, to, -4, height, wall, along).wall(from, to, height, height + 0.7, TRIM, along);
      along += Math.hypot(to[0] - from[0], to[1] - from[1]);
    });
  }
  const flat = parts.flat();
  const starts = parts.slice(1).map((_, i) => parts.slice(0, i + 1).reduce((sum, ring) => sum + ring.length, 0));
  const corners = earcut(flat.flat(), starts);
  const top = height + 0.7;
  for (let i = 0; i < corners.length; i += 3) {
    const [a, b, c] = [flat[corners[i]!]!, flat[corners[i + 1]!]!, flat[corners[i + 2]!]!];
    const up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0;
    out.triangle([a[0], a[1], top], [...(up ? b : c), top], [...(up ? c : b), top], roof);
  }
  if (pitched) pitchedRoof(out, parts, top, pitched.roof, roof, wall, pitched.plain);
}

/** A tower that ends in a needle, gilded unless `skin` is another: a square body up to `height`, a small dome, and the needle up to `top`. */
function needle(out: Solids, x: number, y: number, low: number, side: number, height: number, top: number, wall: Surface, skin = SKINS.gold): void {
  out.box(x, y, side, side, low, height, patterned(wall, MATERIAL.windows, side / 3, 4.5), null);
  out.box(x, y, side + 0.8, side + 0.8, height, height + 0.8, TRIM);
  // An octagonal stage with columns, a gilded dome on it, and the needle.
  const stage = Math.min(side * 0.9, (top - height) * 0.18);
  out.round(x, y, height + 0.8, height + 0.8 + stage, side * 0.4, side * 0.38, patterned(wall, MATERIAL.colonnade, 1.6, stage), 8);
  const base = height + 0.8 + stage;
  out.dome(x, y, base, side * 0.4, side * 0.35, skin, { sides: 8, rings: 3 });
  out.round(x, y, base + side * 0.3, top, side * 0.16, 0.05, skin, 8);
}

/** A drum with windows, a dome, a lantern and a cross, up to `top`. Columns stand around the drum where it has them. */
function dome(out: Solids, x: number, y: number, low: number, diameter: number, top: number, skin: Surface, wall: Surface, columns = false): void {
  const r = diameter / 2;
  const lantern = Math.max(2, diameter * 0.22);
  const rise = Math.min(diameter * 0.5, (top - low - lantern) * 0.5);
  const drumTop = top - lantern - rise;
  out.round(x, y, low - 1, drumTop, r, r, patterned(wall, MATERIAL.windows, Math.max(1.5, r * 0.5), Math.max(3, drumTop - low)), 24);
  if (columns) {
    const count = Math.max(8, Math.round((Math.PI * 2 * r * 1.18) / 3.2));
    for (let i = 0; i < count; i++) {
      const angle = (i / count) * Math.PI * 2;
      out.column(x + Math.cos(angle) * r * 1.18, y + Math.sin(angle) * r * 1.18, low, (drumTop - low) * 0.8, TRIM, Math.max(0.35, r * 0.045));
    }
    out.round(x, y, low + (drumTop - low) * 0.8, low + (drumTop - low) * 0.8 + 1, r * 1.25, r * 1.25, TRIM, 24).disc(x, y, low + (drumTop - low) * 0.8 + 1, r * 1.25, TRIM, 24);
  }
  out.round(x, y, drumTop, drumTop + 0.6, r * 1.06, r * 1.06, TRIM, 24);
  out.dome(x, y, drumTop + 0.6, r, rise, skin, { open: r * 0.14 });
  out.round(x, y, drumTop + rise * 0.95, top - lantern * 0.3, r * 0.15, r * 0.13, TRIM, 10);
  out.round(x, y, top - lantern * 0.3, top, r * 0.16, 0.05, skin, 10);
}

/** A porch of columns under a pediment across a front `wide` metres, at `y` on the local axes, as high as the building. */
function porch(out: Solids, wide: number, columns: number, y: number, height: number): void {
  const deep = Math.max(4, wide * 0.22);
  for (let i = 0; i < 4; i++) out.box(0, y + deep / 2 + (3 - i) * 0.6, wide + (3 - i) * 0.8, deep + 0.5, i ? 0 : -4, ((i + 1) / 4) * 1.6, TRIM);
  const beam = Math.min(3, height * 0.12);
  const radius = Math.min((height - beam) / 18, (wide / columns) * 0.26);
  for (let i = 0; i < columns; i++) {
    const x = (i / Math.max(1, columns - 1) - 0.5) * (wide - radius * 3);
    out.column(x, y + deep - radius * 1.5, 1.6, height - beam - 1.6, TRIM, radius);
  }
  out.box(0, y + deep / 2, wide, deep, height - beam, height, TRIM);
  out.gableAcross(0, y + deep / 2, wide, deep, height, Math.min(wide * 0.16, 7), TRIM, TRIM, 0.3);
}

/** A building of the city on its outline of today, or on a rectangle where it is gone. */
export function facade(out: Solids, shape: Of<'facade'>, look: Look, { at, turn, outline }: Pick<Landmark, 'at' | 'turn' | 'outline'>): void {
  const wall = face(shape.colour, shape.storey ?? 4.8);
  const pitched = typeof shape.roof === 'object' ? { roof: shape.roof, plain: PLASTER[shape.colour] } : undefined;
  // Under a pitched roof the flat top is of the same sheets, where it shows beside the wings.
  const roof = pitched ? roofSurface(pitched.roof, ROOFS.iron) : ROOFS[typeof shape.roof === 'object' ? 'iron' : shape.roof ?? 'iron'];
  const height = look === 'ruin' ? shape.height * 0.45 : shape.height;
  if (outline && outline.length && shape.width === undefined) {
    out.at({ x: at[0], y: at[1], z: at[2], turn: 0 });
    for (const [outer, ...holes] of outline) {
      if (!outer) continue;
      if (look === 'ruin') ragged(out, outer, 0, height, PLASTER[shape.colour], 1.2, Math.round(outer[0]![0] * 10));
      else rings(out, [outer, ...holes], height, wall, roof, pitched);
    }
  } else {
    const [w, d] = [shape.width ?? 30, shape.depth ?? 20];
    if (look === 'ruin') ragged(out, rectangle(0, 0, w, d), 0, height, PLASTER[shape.colour], 1.2, Math.round(w * 10));
    else if (pitched) {
      out.box(0, 0, w, d, -4, height, wall, null).box(0, 0, w + 0.8, d + 0.8, height, height + 0.7, TRIM, roof);
      pitchedRoof(out, [rectangle(0, 0, w + 0.8, d + 0.8)], height + 0.7, pitched.roof, roof, wall, pitched.plain);
    } else {
      out.box(0, 0, w, d, -4, height, wall, null).box(0, 0, w + 0.8, d + 0.8, height, height + 0.7, TRIM, shape.roof === 'flat' ? roof : null);
      if (shape.roof === 'gable') out.gable(0, 0, w, d, height + 0.7, Math.min(w, d) * 0.3, roof, wall, 0.4);
      // Thatch lies steep, at about 45 degrees.
      else if (shape.roof === 'thatch') out.gable(0, 0, w, d, height + 0.7, Math.min(w, d) * 0.5, roof, wall, 0.6);
      else if (shape.roof !== 'flat') out.hip(0, 0, w, d, height + 0.7, Math.min(w, d) * 0.18, roof, 0.4);
    }
    out.at({ x: at[0], y: at[1], z: at[2], turn: 0 });
  }
  if (look === 'ruin') return;
  // Spires, domes and the porch are in metres east and north of the landmark's place.
  for (const { at: [x, y], side, height: high, top, skin } of shape.spires ?? []) needle(out, x, y, height - 2, side, high, top, PLASTER[shape.colour], SKINS[skin ?? 'gold']);
  for (const { at: [x, y], diameter, top, surface } of shape.domes ?? []) dome(out, x, y, height + 0.7, diameter, top, SKINS[surface ?? 'gold'], PLASTER[shape.colour]);
  if (shape.portico) {
    const { at: [x, y], width, columns, turn: facing } = shape.portico;
    out.at({ x: at[0] + x, y: at[1] + y, z: at[2], turn: facing });
    porch(out, width, columns, 0, Math.min(height, 22));
  }
  out.at({ x: at[0], y: at[1], z: at[2], turn });
}

/** A domed church or hall: its body, porches, a great dome, smaller domes on the corners, a curved colonnade in front and a bell tower. */
export function domed(out: Solids, shape: Of<'domed'>, look: Look, { at, turn }: Pick<Landmark, 'at' | 'turn'>): void {
  const { width, depth, height } = shape;
  const colour = PLASTER[shape.colour ?? 'grey'];
  const wall = patterned(colour, MATERIAL.windows, 4.5, Math.max(6, height / 2.5));
  const roof = SKINS.lead;
  const high = look === 'ruin' ? height * 0.5 : height;
  const bodies: [number, number][] = shape.cross ? [[width * 0.62, depth], [width, depth * 0.62]] : [[width, depth]];
  for (const [w, d] of bodies) {
    out.box(0, 0, w, d, -4, high, wall, null).box(0, 0, w + 1, d + 1, high, high + 1.2, TRIM, roof);
  }
  if (look === 'ruin') return;
  const sides = shape.porticos ?? 0;
  // The fronts with porches, in the order front, back, left and right.
  const fronts: [number, number][] = [[0, depth / 2], [180, depth / 2], [270, width / 2], [90, width / 2]];
  for (const [facing, reach] of fronts.slice(0, sides === 2 ? 2 : sides)) {
    out.at({ x: at[0], y: at[1], z: at[2], turn: turn + facing });
    const across = facing % 180 === 0 ? width : depth;
    porch(out, across * (shape.cross ? 0.5 : 0.62), across > 60 ? 8 : 6, reach, high * 0.92);
  }
  out.at({ x: at[0], y: at[1], z: at[2], turn });
  const skin = SKINS[shape.dome.surface ?? 'gold'];
  dome(out, 0, 0, high + 1.2, shape.dome.diameter, shape.dome.top, skin, colour, shape.dome.columns);
  if (shape.corners) {
    const small = SKINS[shape.corners.surface ?? shape.dome.surface ?? 'gold'];
    for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) {
      dome(out, sx * width * 0.3, sy * depth * 0.3, high + 1.2, shape.corners.diameter, shape.corners.top, small, colour);
    }
  }
  if (shape.curve) {
    // An arc of four rows of columns, its middle at the front and its ends reaching forward, under a flat roof.
    const r = shape.curve;
    const [cx, cy] = [0, depth / 2 + r];
    const reach = Math.PI / 3;
    const rows = [r - 2, r + 2, r + 6, r + 10];
    const tall = high * 0.75;
    for (const radius of rows) {
      const count = Math.round((radius * reach * 2) / 3.6);
      for (let i = 0; i <= count; i++) {
        const angle = -Math.PI / 2 - reach + (i / count) * reach * 2;
        out.column(cx + Math.cos(angle) * radius, cy + Math.sin(angle) * radius, 0, tall, colour, 0.75);
      }
    }
    const steps = 24;
    for (let i = 0; i < steps; i++) {
      const [a, b] = [-Math.PI / 2 - reach + (i / steps) * reach * 2, -Math.PI / 2 - reach + ((i + 1) / steps) * reach * 2];
      const corner = (angle: number, radius: number): Flat => [cx + Math.cos(angle) * radius, cy + Math.sin(angle) * radius];
      out.prism([corner(a, r - 3.5), corner(a, r + 11.5), corner(b, r + 11.5), corner(b, r - 3.5)], tall, tall + 2.4, colour, roof);
    }
  }
  if (shape.tower) {
    const { at: [x, y], side, top } = shape.tower;
    needle(out, x, y, -4, side, top * 0.62, top, colour);
  }
}

/** Grass on the tops and slopes of ramparts, and the brick and granite their faces were given. */
const TURF: Surface = { material: MATERIAL.grass, colour: [110, 120, 72] };
const SLOPE: Surface = { material: MATERIAL.grass, colour: [98, 108, 64] };
const FACED = {
  brick: { material: MATERIAL.blocks, colour: [156, 86, 64] },
  granite: { material: MATERIAL.blocks, colour: [160, 132, 122] },
  // The grey coral limestone of Havana's forts.
  limestone: { material: MATERIAL.blocks, colour: [166, 156, 138] },
} satisfies Record<string, Surface>;

/** The side of a ring that runs anticlockwise looks out to its right. */
function outward(a: Flat, b: Flat): Flat {
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
  return [(b[1] - a[1]) / length, -(b[0] - a[0]) / length];
}

/** A ring that runs anticlockwise, moved out by `by` metres (in where less than nothing), its corners mitred up to three times as far. */
export function pushed(ring: readonly Flat[], by: number): Flat[] {
  return ring.map((at, i) => {
    const [n1, n2] = [outward(ring[(i + ring.length - 1) % ring.length]!, at), outward(at, ring[(i + 1) % ring.length]!)];
    const length = Math.hypot(n1[0] + n2[0], n1[1] + n2[1]);
    const [mx, my] = length < 1e-6 ? n1 : [(n1[0] + n2[0]) / length, (n1[1] + n2[1]) / length];
    const reach = by / Math.max(mx * n1[0] + my * n1[1], 1 / 3);
    return [at[0] + mx * reach, at[1] + my * reach];
  });
}

/** A flat top at `z` over the first ring, with holes where the others are. */
function lid(out: Solids, parts: readonly (readonly Flat[])[], z: number, surface: Surface): void {
  const flat = parts.flat();
  const starts = parts.slice(1).map((_, i) => parts.slice(0, i + 1).reduce((sum, ring) => sum + ring.length, 0));
  const corners = earcut(flat.flat(), starts);
  for (let i = 0; i < corners.length; i += 3) {
    const [a, b, c] = [flat[corners[i]!]!, flat[corners[i + 1]!]!, flat[corners[i + 2]!]!];
    const up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0;
    out.triangle([a[0], a[1], z], [...(up ? b : c), z], [...(up ? c : b), z], surface);
  }
}

/**
 * Ramparts along the trace of a fort: a grassed top, slopes down into the yards, and on the outside a face up to a parapet with
 * a walk behind it. A face is a slope of earth under grass until its bastion was rebuilt in stone, then nearly upright brick,
 * then granite where it looks towards the river.
 */
export function bastions(out: Solids, shape: Of<'bastions'>, { from, to }: Phase): void {
  const { height, trace, core, faces } = shape;
  const top = height + (shape.parapet ?? 2);
  const walk = Math.min(4, shape.rampart * 0.3);
  out.shown(from, to);
  lid(out, [trace, ...core], height, TURF);
  for (const yard of core) {
    const foot = pushed(yard, -height * 1.3);
    yard.forEach((a, i) => {
      const j = (i + 1) % yard.length;
      const b = yard[j]!;
      out.quad([foot[j]![0], foot[j]![1], -0.5], [foot[i]![0], foot[i]![1], -0.5], [a[0], a[1], height], [b[0], b[1], height], SLOPE);
    });
  }
  const [earth, upright, inner, back] = [pushed(trace, height * 0.9), pushed(trace, height * 0.12), pushed(trace, -walk), pushed(trace, -walk - 0.6)];
  let along = 0;
  trace.forEach((a, i) => {
    const j = (i + 1) % trace.length;
    const b = trace[j]!;
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const middle: Flat = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    const face = faces.reduce<(typeof faces)[number] | undefined>((best, f) =>
      !best || Math.hypot(f.at[0] - middle[0], f.at[1] - middle[1]) < Math.hypot(best.at[0] - middle[0], best.at[1] - middle[1]) ? f : best, undefined);
    const [nx, ny] = outward(a, b);
    const toward = ((face?.toward ?? 180) * Math.PI) / 180;
    const stone = face?.stone ?? Infinity;
    const granite = face?.granite !== undefined && (shape.facing !== undefined || nx * Math.sin(toward) + ny * Math.cos(toward) > 0.17) ? face.granite : Infinity;
    const spans: [number, number, Surface | null][] = [[from, stone, null], [stone, granite, FACED.brick], [granite, to, shape.facing ? FACED[shape.facing] : FACED.granite]];
    for (const [start, end, skin] of spans) {
      const [shown, until] = [Math.max(start, from), Math.min(end, to)];
      if (shown >= until) continue;
      out.shown(shown, until);
      const foot = skin ? upright : earth;
      const wall: [Flat, Flat, Flat, Flat] = [[along, 0], [along + length, 0], [along + length, top + 2], [along, top + 2]];
      out.quad([foot[i]![0], foot[i]![1], -2], [foot[j]![0], foot[j]![1], -2], [b[0], b[1], top], [a[0], a[1], top], skin ?? SLOPE, skin ? wall : undefined);
      // The parapet's top, and its inner face down to the walk.
      const cap = skin ?? TURF;
      out.quad([a[0], a[1], top], [b[0], b[1], top], [inner[j]![0], inner[j]![1], top - 0.3], [inner[i]![0], inner[i]![1], top - 0.3], cap);
      out.quad([back[j]![0], back[j]![1], height], [back[i]![0], back[i]![1], height], [inner[i]![0], inner[i]![1], top - 0.3], [inner[j]![0], inner[j]![1], top - 0.3], cap,
        [[along + length, 0], [along, 0], [along, top - height], [along + length, top - height]]);
    }
    along += length;
  });
  out.shown(from, to);
}
