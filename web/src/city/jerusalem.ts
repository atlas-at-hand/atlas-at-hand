// Solids for the buildings of Jerusalem: the Dome of the Rock, the Church of the Holy Sepulchre, and the Temple as
// the Bible, Josephus and the Mishnah describe it. landmarks.ts calls them. Sizes are those of the recipe in
// content/jerusalem/landmarks.yaml.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { circle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

/** The pale limestone of Jerusalem, the grey marble of the Dome of the Rock's lower walls, and the blue and green of its tiles. */
const STONE: Surface = { material: MATERIAL.blocks, colour: [222, 208, 178] };
const MARBLE: Surface = { material: MATERIAL.plain, colour: [226, 222, 212] };
const TILES: Surface = { material: MATERIAL.arcade, colour: [62, 104, 150], a: 3.2, b: 4 };
const DRUM: Surface = { material: MATERIAL.arcade, colour: [58, 98, 142], a: 2.6, b: 3.4 };
const WHITE: Surface = { material: MATERIAL.blocks, colour: [244, 240, 228] };
const ROOF: Surface = { material: MATERIAL.blocks, colour: [184, 172, 150] };
const DOOR: Surface = { material: MATERIAL.plain, colour: [72, 58, 42] };

/** A ring of eight corners whose flat sides face the four directions, `across` from one side to the other. */
function eight(across: number): [number, number][] {
  const r = across / 2 / Math.cos(Math.PI / 8);
  return circle(0, 0, r, 8).map(([x, y]) => {
    const [c, s] = [Math.cos(Math.PI / 8), Math.sin(Math.PI / 8)];
    return [x * c - y * s, x * s + y * c];
  });
}

/**
 * The Dome of the Rock: an octagon `width` across, its lower walls of marble and its upper ones of blue tiles under a
 * parapet, a low sloping roof up to a drum with windows, and the dome on it, of gold or of lead.
 */
export function qubba(out: Solids, shape: Of<'qubba'>, look: Look): void {
  const { width, height, drum: [across, high], dome } = shape;
  const ring = eight(width);
  out.prism(ring, -2, height * 0.48, MARBLE, null);
  out.prism(ring, height * 0.48, height, TILES, null);
  out.prism(eight(width + 0.6), height, height + 1, MARBLE, null);
  if (look === 'ruin') return;
  const r = across / 2;
  // The lead roof between the outer walls and the drum, over the ambulatory.
  out.lid(eight(width - 1), height + 0.6, S.lead);
  out.round(0, 0, height + 0.6, height + 3, (width / 2) * 0.96, r * 1.02, S.lead, 8, [22.5, 382.5]);
  out.round(0, 0, height + 2, high, r, r, DRUM, 32);
  out.round(0, 0, high - 0.6, high + 0.4, r * 1.04, r * 1.04, MARBLE, 32);
  const metal = dome.surface === 'lead' ? S.lead : S.gold;
  out.dome(0, 0, high + 0.4, dome.diameter / 2, Math.max(2, dome.top - high - 2.4), metal, { sides: 32, rings: 8 });
  out.round(0, 0, dome.top - 2.1, dome.top + 1.5, 0.35, 0.12, S.gold, 6);
}

/**
 * The Church of the Holy Sepulchre. Its front looks west: the round Anastasis over the tomb, `rotunda` across and up to
 * `top`, stands at the landmark's place, and behind it either Constantine's open court, basilica and atrium
 * (`basilica`), or the crusaders' church with a dome over its crossing, `depth` long from the rotunda's front. The bell
 * tower's place is from the rotunda's middle.
 */
export function sepulchre(out: Solids, shape: Of<'sepulchre'>, look: Look): void {
  const { width, depth, height, rotunda, top, dome, tower, basilica } = shape;
  const R = rotunda / 2;
  const ry = 0;
  const wall = patterned(STONE, MATERIAL.windows, 6, 7);
  out.round(0, ry, -2, height, R, R, wall, 28);
  out.round(0, ry, height, height + 1, R + 0.4, R + 0.4, STONE, 28);
  if (look === 'ruin') return;
  out.dome(0, ry, height + 0.5, R * 0.94, Math.max(2, top - height - 0.5), S.lead, { sides: 28, rings: 6, open: R * 0.14 });
  if (basilica) {
    // Constantine's court between the tomb and the basilica, the basilica under a roof of tiles, and its atrium.
    const [bw, bd, bh] = basilica;
    const court = 28;
    const by = ry - R - court - bd / 2;
    out.box(0, by, bw, bd, -2, bh, wall, null);
    out.gable(0, by, bw, bd, bh, bw * 0.18, S.tiles, STONE);
    out.round(0, by + bd / 2, -2, bh * 0.8, bw * 0.2, bw * 0.2, STONE, 12, [0, 180]);
    const ay = by - bd / 2 - (shape.atrium ?? 0) / 2;
    if (shape.atrium) {
      for (const side of [-1, 1]) out.box((side * bw) / 2, ay, 2, shape.atrium, -1, 7, STONE);
      out.box(0, ay - shape.atrium / 2, bw, 3, -1, 9, STONE);
    }
    for (const side of [-1, 1]) out.box((side * bw) / 2, ry - R - court / 2, 2, court, -1, 6, STONE);
    return;
  }
  const body = depth - rotunda;
  const cy = ry - R - body / 2 + 1;
  // The crusaders' church is lower than the rotunda, of plain stone with few windows: a nave under vaults of stone,
  // and lower chapels and aisles on both sides under flat roofs, grey with age.
  const plain = patterned(STONE, MATERIAL.windows, 14, 10);
  out.box(0, cy, width * 0.42, body, -2, height * 0.7, plain, ROOF);
  for (const side of [-1, 1]) out.box(side * width * 0.355, cy, width * 0.29, body * 0.92, -2, height * 0.45, plain, ROOF);
  // The two doors of the south front onto the court, one of them walled up since 1187.
  const south = -width / 2 - 0.05;
  for (const [y, surface] of [[cy + body * 0.46 - 5, DOOR], [cy + body * 0.46 - 11, ROOF]] as const) {
    out.wall([south, y + 2], [south, y - 2], 0, 7, surface);
  }
  // The apse at the east end, and the dome over the crossing on its drum.
  out.round(0, R - depth + 6, -2, height * 0.8, 10, 10, STONE, 12, [180, 360]);
  if (dome) {
    const dy = ry - R - dome.diameter / 2 - 2;
    const drum = height * 0.7 + 6;
    out.round(0, dy, height * 0.7, drum, dome.diameter / 2 + 0.5, dome.diameter / 2 + 0.5, patterned(STONE, MATERIAL.arcade, 2.4, 3), 16);
    out.dome(0, dy, drum, dome.diameter / 2, Math.max(2, dome.top - drum), S.lead, { sides: 20 });
  }
  if (tower) {
    const [tx, ty] = tower.at;
    out.box(tx, ty, tower.side, tower.side, -2, tower.height, patterned(STONE, MATERIAL.arcade, tower.side / 2, 6), STONE);
  }
}

/**
 * The Temple: a tall porch `width` wide and `height` high in front, the house behind it narrower and lower (`body`),
 * of white stone on a platform. Josephus says gold plates covered the front, around an opening 70 cubits high, and a
 * gilded edge ran along the tops.
 */
export function hekhal(out: Solids, shape: Of<'hekhal'>, look: Look): void {
  const { width, depth, height, body: [bw, bh] } = shape;
  out.box(0, 0, width + 8, depth + 8, -2, 3, STONE);
  if (look === 'ruin') return;
  const porch = Math.max(5, depth * 0.2);
  const py = depth / 2 - porch / 2;
  const by = py - porch / 2 - (depth - porch) / 2;
  out.box(0, py, width, porch, 3, 3 + height, WHITE);
  out.box(0, by, bw, depth - porch, 3, 3 + bh, WHITE);
  // The gold of the front, and the opening in it.
  const front = depth / 2 + 0.05;
  const face = (half: number, top: number, surface: Surface, lift: number): void => {
    out.quad([-half, front + lift, 3], [half, front + lift, 3], [half, front + lift, 3 + top], [-half, front + lift, 3 + top], surface);
  };
  face(width * 0.3, height * 0.85, S.gold, 0);
  face(width * 0.1, height * 0.7, DOOR, 0.1);
  // The gilded edge along the tops, under roofs of white stone.
  out.box(0, py, width + 0.3, porch + 0.3, 3 + height - 0.8, 3 + height + 0.6, S.gold, WHITE);
  out.box(0, by, bw + 0.3, depth - porch + 0.3, 3 + bh - 0.6, 3 + bh + 0.5, S.gold, WHITE);
}
