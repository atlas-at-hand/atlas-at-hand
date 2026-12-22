// Solids for places with seats on a slope: the theatres of Athens, the Pnyx and the stadium. landmarks.ts calls them.

import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Look, Shape } from './model';
import { ragged } from './ruins';
import { rectangle, type Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const WORN: Surface = { ...S.marble, colour: [204, 192, 164] };
const EARTH: Surface = { ...S.sand, colour: [186, 166, 124] };
const WALL: Surface = { ...S.tuff, colour: [196, 176, 138] };

/** Rows of seats around a round floor. The back of the building lies up the slope, and its front down it. */
export function cavea(out: Solids, { diameter, height, orchestra, angle = 200, stage, arches, roof, rose }: Of<'cavea'>, look: Look): void {
  const [r, inner] = [diameter / 2, orchestra / 2];
  const range = [270 - angle / 2, 270 + angle / 2] as const;
  const sides = 36;
  const rows = patterned(rose ? { ...S.marble, colour: [196, 138, 112] } : look === 'ruin' ? WORN : S.marble, MATERIAL.seats, 1, 1);
  // A theatre cut from red rock has walls of the same rock.
  const wall = rose ? { ...WALL, colour: [176, 126, 100] } satisfies Surface : WALL;
  out.disc(0, 0, 0.3, inner, look === 'whole' || look === 'ruin' ? S.paving : EARTH, 28);
  if (look === 'early' || look === 'grass') {
    // Benches of wood, or nothing but the ground.
    const bank = look === 'early' ? patterned(EARTH, MATERIAL.seats, 1, 1) : S.grass;
    out.round(0, 0, height, 0.3, r, inner, bank, sides, range).round(0, 0, -6, height, r + 1, r, look === 'early' ? EARTH : S.grass, sides, range);
  } else if (look === 'ruin') {
    // The lower rows are left, and grass grows where the upper ones were.
    const [part, mid] = [height * 0.45, inner + (r - inner) * 0.45];
    out.round(0, 0, part, 0.6, mid, inner, rows, sides, range).round(0, 0, height, part, r, mid, rose ? patterned({ ...S.marble, colour: [182, 128, 104] }, MATERIAL.seats, 1, 1.6) : patterned({ ...S.grass, colour: [150, 142, 98] }, MATERIAL.grass, 0, 0), sides, range);
    out.round(0, 0, -6, height, r + 0.5, r, wall, sides, range);
  } else {
    const [walk, z] = [inner + (r - inner) * 0.56, height * 0.54];
    out.round(0, 0, z, 0.8, walk - 1.5, inner, rows, sides, range).round(0, 0, z, z, walk, walk - 1.5, S.paving, sides, range);
    out.round(0, 0, height, z + 0.8, r - 0.8, walk, rows, sides, range).round(0, 0, z, z + 0.8, walk, walk, S.marble, sides, range);
    out.round(0, 0, height + 0.8, height + 0.8, r, r - 0.8, wall, sides, range).round(0, 0, -8, height + 0.8, r, r, patterned(wall, MATERIAL.blocks, 0, 0), sides, range);
  }
  // Walls hold the two ends of the bank.
  for (const at of range) {
    const a = (at * Math.PI) / 180;
    const [p, q] = [[inner * Math.cos(a), inner * Math.sin(a)], [r * Math.cos(a), r * Math.sin(a)]] as const;
    const face = look === 'early' || look === 'grass' ? EARTH : patterned(wall, MATERIAL.blocks, 0, 0);
    out.quad([...p, -6], [...q, -6], [...q, height], [...p, 0.8], face).quad([...q, -6], [...p, -6], [...p, 0.8], [...q, height], face);
  }
  if (!stage) return;
  const [wide, deep, high] = stage;
  const y = inner + deep / 2;
  const front: Surface = arches ? patterned(WALL, MATERIAL.arcade, wide / 14, high / 3) : patterned(S.marble, MATERIAL.colonnade, 3.2, high * 0.8);
  if (look === 'ruin' && !arches) return ragged(out, rectangle(0, y, wide, deep), 0, high * 0.3, WALL, 1.2, Math.round(wide));
  if (look === 'ruin') {
    // Its wall of arches still stands, highest in the middle.
    for (const [x, w, part] of [[0, 0.52, 0.94], [-0.36, 0.2, 0.62], [0.36, 0.2, 0.62]] as const) out.box(x * wide, y, w * wide, 2.4, -3, high * part, front);
    return;
  }
  if (look === 'early') return void out.box(0, y, wide, deep * 0.5, -3, high * 0.6, S.wood);
  out.box(0, y, wide, deep, -3, high, front, null).gableAcross(0, y, wide, deep, high, deep * 0.18, S.tiles, S.marble, 0.4);
  out.box(0, inner - 1.2, wide * 0.62, 2.6, 0, 1.4, S.marble);
  if (roof) {
    // A roof of cedar over the seats, as ancient writers say. Its shape is a guess.
    out.round(0, 0, height + 0.8, height + 5, r, r, patterned(WALL, MATERIAL.arcade, 4, 4.2), sides, range);
    out.round(0, 0, height + 5, height + 11, r + 0.8, inner * 0.5, S.tiles, sides, range);
    const edge = rectangle(0, y * 0.5, diameter * 0.99, y + deep * 0.5);
    out.lid(edge, height + 5.2, S.tiles);
  }
}

/** A running track between two long banks that meet in a round end at the back. */
export function stade(out: Solids, { length, width, height, track: [wide, long] }: Of<'stade'>, look: Look): void {
  const r = width / 2;
  const line = (half: number, back: number): [number, number][] => {
    const points: [number, number][] = [[-half, length / 2]];
    const end = -length / 2 + back;
    for (let i = 0; i <= 20; i++) {
      const a = Math.PI + (i / 20) * Math.PI;
      points.push([half * Math.cos(a), end + half * Math.sin(a) * (back / half)]);
    }
    return [...points, [half, length / 2]];
  };
  const bank = (width - wide) / 2;
  const [outer, edge, inner] = [line(r, r), line(r - bank * 0.28, r - bank * 0.28), line(wide / 2, wide / 2)].map((points, i) => points.map(([x, y]): [number, number] => [x, y + [0, bank * 0.28, bank][i]!]));
  const grass = look === 'early' || look === 'ruin' || look === 'grass';
  const seats = grass ? S.grass : patterned({ ...S.marble, colour: [238, 234, 224] }, MATERIAL.seats, 1, 1);
  const start = look === 'whole' ? 1.6 : 0.3;
  out.lid(inner!, 0.25, look === 'ruin' ? S.grass : look === 'whole' ? { ...S.sand, colour: [120, 106, 98] } : S.sand);
  for (let i = 0; i + 1 < inner!.length; i++) {
    const [a, b, c, d, e, f] = [inner![i]!, inner![i + 1]!, edge![i + 1]!, edge![i]!, outer![i + 1]!, outer![i]!];
    out.wall(a, b, 0.2, start, S.marble).wall(b, a, 0.2, start, S.marble);
    out.quad([...b, start], [...a, start], [...d, height], [...c, height], seats).quad([...a, start], [...b, start], [...c, height], [...d, height], seats);
    // Behind the seats the bank falls back to the hill.
    out.quad([...c, height], [...d, height], [...f, -3], [...e, -3], S.grass).quad([...d, height], [...c, height], [...e, -3], [...f, -3], S.grass);
  }
  for (const side of [-1, 1]) {
    // The ends of the banks at the entrance.
    const y = length / 2;
    const corners = [[(side * wide) / 2, y, 0], [side * (r - bank * 0.28), y, height], [side * r, y, -3]] as const;
    const face = grass ? S.grass : S.marble;
    out.triangle(corners[0], corners[1], corners[2], face).triangle(corners[0], corners[2], corners[1], face);
    out.triangle(corners[0], corners[2], [(side * wide) / 2, y, -3], face).triangle(corners[2], corners[0], [(side * wide) / 2, y, -3], face);
  }
  if (look !== 'whole') return;
  // The pillars of the turns stand at the ends of the track.
  for (const y of [long / 2, -long / 2]) out.box(0, y, 0.8, 0.8, 0, 2.2, S.marble);
}
