// What grew on a battlefield: a pattern for each kind of ground, and single trees in the woods. The colours are those of
// the landscape around it, from above. As World at War's battle sites draw them (site/ground.js).

import { boxOf, type GroundKind, type Line } from './field';
import { dice, type Pen } from './pen';

/** Each kind's colour, and that of its marks. */
export const COVERS: Record<GroundKind, readonly [fill: string, mark: string]> = {
  ploughland: ['#8f7c5a', '#6d5b3e'],
  stubble: ['#b3a06c', '#8c7a4a'],
  'winter-grain': ['#9da05f', '#74793c'],
  fallow: ['#98935f', '#7a7545'],
  meadow: ['#7f9455', '#5f763a'],
  pasture: ['#8a9a5e', '#6b7c42'],
  gardens: ['#7d8c4c', '#56652f'],
  marsh: ['#74846a', '#4f6f78'],
  heath: ['#968a63', '#736745'],
  woods: ['#55703f', '#3e562c'],
  vineyard: ['#9a8a5c', '#5f6b34'],
  pond: ['#4e7284', '#7d9dab'],
  sand: ['#d3c39a', '#b3a077'],
  camp: ['#9b8a63', '#e8dfc8'],
  bocage: ['#829656', '#4a6130'],
  paddy: ['#97965f', '#6d6c3f'],
  flooded: ['#5f7f85', '#87a3a3'],
  snow: ['#d3d6d4', '#8f8c7c'],
  ice: ['#b7c8d1', '#e6edf0'],
};

const SIZE = 48;
const sizeOf = (kind: GroundKind) => (kind === 'bocage' ? SIZE * 3 : SIZE);
const tiles = new Map<GroundKind, HTMLCanvasElement>();

function tile(kind: GroundKind): HTMLCanvasElement {
  const kept = tiles.get(kind);
  if (kept) return kept;
  const canvas = document.createElement('canvas');
  tiles.set(kind, canvas);
  const size = (canvas.width = canvas.height = sizeOf(kind));
  const g = canvas.getContext('2d')!;
  const [fill, mark] = COVERS[kind];
  g.fillStyle = fill;
  g.fillRect(0, 0, size, size);
  g.strokeStyle = g.fillStyle = mark;
  g.lineCap = 'round';
  const roll = dice(7);
  const line = (x0: number, y0: number, x1: number, y1: number) => {
    g.beginPath();
    g.moveTo(x0, y0);
    g.lineTo(x1, y1);
    g.stroke();
  };
  const dot = (x: number, y: number, radius: number) => {
    g.beginPath();
    g.arc(x, y, radius, 0, Math.PI * 2);
    g.fill();
  };
  const ripples = () => {
    for (let y = 6; y < SIZE; y += 12) {
      for (let x = y % 24 ? 8 : 0; x < SIZE; x += 16) {
        g.beginPath();
        g.moveTo(x, y);
        g.quadraticCurveTo(x + 3, y - 2, x + 6, y);
        g.stroke();
      }
    }
  };
  const strips = (least: number, more: number) => {
    // The strips of an open field, each a little different in tone.
    for (let x = 0; x < SIZE; x += 12) {
      g.globalAlpha = least + roll() * more;
      g.fillRect(x, 0, 12, SIZE);
    }
  };
  switch (kind) {
    case 'ploughland': case 'winter-grain': case 'fallow':
      strips(0.05, 0.22);
      g.globalAlpha = kind === 'fallow' ? 0.18 : 0.3;
      for (let x = 1; x < SIZE; x += kind === 'ploughland' ? 3 : 4) if (kind !== 'fallow' || roll() > 0.5) line(x + 0.5, 0, x + 0.5, SIZE);
      break;
    case 'stubble':
      strips(0.04, 0.18);
      g.globalAlpha = 0.35;
      for (let x = 2; x < SIZE; x += 4) for (let y = 1 + (x % 8) / 2; y < SIZE; y += 4) line(x, y, x + 0.6, y - 1.8);
      break;
    case 'meadow': case 'pasture': case 'heath':
      g.globalAlpha = 0.45;
      for (let k = 0; k < (kind === 'meadow' ? 26 : 18); k++) {
        const [x, y] = [roll() * SIZE, roll() * SIZE];
        if (kind === 'heath') dot(x, y, 1.6);
        else for (const [from, to] of [[-1.5, -2.5], [0, 0], [1.5, 2.5]] as const) line(x + from, y, x + to, y - 2.7);
      }
      break;
    case 'marsh':
      g.globalAlpha = 0.6;
      for (let y = 4; y < SIZE; y += 8) {
        for (let x = y % 16 ? 6 : 0; x < SIZE; x += 12) {
          line(x, y, x + 6, y);
          line(x + 3, y, x + 3, y - 3);
        }
      }
      break;
    case 'gardens':
      g.globalAlpha = 0.5;
      for (let x = 0; x < SIZE; x += 16) line(x + 0.5, 0, x + 0.5, SIZE);
      for (let y = 0; y < SIZE; y += 12) line(0, y + 0.5, SIZE, y + 0.5);
      for (let k = 0; k < 10; k++) dot(roll() * SIZE, roll() * SIZE, 1.8);
      break;
    case 'woods':
      g.globalAlpha = 0.6;
      for (const [x, y] of [[8, 8], [32, 14], [20, 30], [42, 38], [6, 40]] as const) dot(x, y, 4);
      break;
    case 'pond':
      g.globalAlpha = 0.45;
      ripples();
      break;
    case 'flooded':
      // Water over a meadow, with the straight ditches below it.
      g.globalAlpha = 0.5;
      ripples();
      line(0, 23.5, SIZE, 23.5);
      line(23.5, 0, 23.5, 23.5);
      break;
    case 'sand':
      g.globalAlpha = 0.5;
      for (let k = 0; k < 70; k++) g.fillRect(roll() * SIZE, roll() * SIZE, 1, 1);
      break;
    case 'camp':
      // Tents in rows, seen from above.
      for (let y = 6; y < SIZE; y += 12) {
        for (let x = y % 24 === 6 ? 4 : 10; x < SIZE; x += 12) {
          g.beginPath();
          g.moveTo(x, y + 3);
          g.lineTo(x + 3, y - 2);
          g.lineTo(x + 6, y + 3);
          g.closePath();
          g.globalAlpha = 0.75;
          g.fill();
        }
      }
      break;
    case 'bocage': hedges(g, size, roll, line, dot); break;
    case 'paddy':
      // Small plots between banks, and rows of rice in them.
      g.globalAlpha = 0.6;
      for (let y = 0; y < SIZE; y += 16) {
        line(0, y + 0.5, SIZE, y + 0.5);
        for (let x = y % 32 ? 12 : 0; x < SIZE; x += 24) line(x + 0.5, y, x + 0.5, y + 16);
      }
      g.globalAlpha = 0.3;
      for (let y = 4; y < SIZE; y += 4) if (y % 16) for (let x = 3; x < SIZE; x += 4) line(x, y, x + 0.5, y - 1.5);
      break;
    case 'snow':
      // Stubble and grass that show through a thin cover.
      g.globalAlpha = 0.4;
      for (let k = 0; k < 40; k++) {
        const [x, y] = [roll() * SIZE, roll() * SIZE];
        line(x, y, x + 0.8, y - 2);
      }
      break;
    case 'ice':
      // Patches of blown snow, and a few cracks.
      g.globalAlpha = 0.35;
      for (let k = 0; k < 7; k++) {
        g.beginPath();
        g.ellipse(8 + roll() * (SIZE - 16), 6 + roll() * (SIZE - 12), 3 + roll() * 5, 2 + roll() * 3, -0.5, 0, 2 * Math.PI);
        g.fill();
      }
      g.globalAlpha = 0.7;
      g.strokeStyle = '#6f8794';
      g.lineWidth = 0.7;
      line(6, 30, 17, 24);
      line(17, 24, 22, 13);
      line(17, 24, 29, 27);
      break;
    case 'vineyard':
      g.globalAlpha = 0.65;
      for (let x = 3; x < SIZE; x += 6) for (let y = 3; y < SIZE; y += 6) dot(x, y, 0.9);
      break;
  }
  return canvas;
}

/** Small fields behind hedges with trees in them. The mesh is bent and has gaps, and meets itself at the tile's edges. */
function hedges(g: CanvasRenderingContext2D, size: number, roll: () => number, line: (...at: [number, number, number, number]) => void, dot: (x: number, y: number, radius: number) => void): void {
  const many = 12;
  const cell = size / many;
  const wrap = (i: number) => ((i % many) + many) % many;
  const bent = Array.from({ length: many * many }, () => [(roll() - 0.5) * cell * 0.7, (roll() - 0.5) * cell * 0.7] as const);
  const node = (i: number, j: number) => {
    const [x, y] = bent[wrap(j) * many + wrap(i)]!;
    return [i * cell + cell / 2 + x, j * cell + cell / 2 + y] as const;
  };
  const gaps = Array.from({ length: many * many * 2 }, () => roll() < 0.3);
  for (let j = -1; j <= many; j++) {
    for (let i = -1; i <= many; i++) {
      const [x, y] = node(i, j);
      [node(i + 1, j), node(i, j + 1)].forEach(([x1, y1], k) => {
        if (gaps[(wrap(j) * many + wrap(i)) * 2 + k]) return;
        g.globalAlpha = 0.5;
        line(x, y, x1, y1);
        g.globalAlpha = 0.7;
        for (let part = 0.15; part < 1; part += 0.3) dot(x + (x1 - x) * part, y + (y1 - y) * part, 1.3);
      });
    }
  }
}

/** A kind's pattern, which stays in its place on the ground when the map moves. */
export function cover({ context, affine }: Pen, kind: GroundKind): CanvasPattern {
  const pattern = context.createPattern(tile(kind), 'repeat')!;
  const size = sizeOf(kind);
  const from = (value: number) => ((value % size) + size) % size;
  pattern.setTransform(new DOMMatrix([1, 0, 0, 1, from(affine[4]), from(affine[5])]));
  return pattern;
}

/** Metres between two trees of a wood. */
const APART = 9;
const GREENS = ['#4f6b3a', '#5a7843', '#486335', '#66834b', '#42592f'];
const BAND = 40;

/** The edges of an outline by their height, so that a tree is held against those beside it alone. */
const bands = new WeakMap<object, Map<number, number[]>>();
function within(rings: readonly Line[], x: number, y: number): boolean {
  let rows = bands.get(rings);
  if (!rows) {
    bands.set(rings, (rows = new Map()));
    for (const ring of rings) {
      for (let a = 0, b = ring.length - 2; a < ring.length; b = a, a += 2) {
        const [xa, ya, xb, yb] = [ring[a]!, ring[a + 1]!, ring[b]!, ring[b + 1]!];
        if (ya === yb) continue;
        for (let row = Math.floor(Math.min(ya, yb) / BAND); row <= Math.floor(Math.max(ya, yb) / BAND); row++) {
          if (!rows.has(row)) rows.set(row, []);
          rows.get(row)!.push(xa, ya, xb, yb);
        }
      }
    }
  }
  const edges = rows.get(Math.floor(y / BAND)) ?? [];
  let inside = false;
  for (let i = 0; i < edges.length; i += 4) {
    const [xa, ya, xb, yb] = [edges[i]!, edges[i + 1]!, edges[i + 2]!, edges[i + 3]!];
    if (ya > y !== yb > y && x < ((xb - xa) * (y - ya)) / (yb - ya) + xa) inside = !inside;
  }
  return inside;
}

/** A number from 0 to 1 for a place in a grid, the same each time. */
function rollAt(i: number, j: number, k: number): number {
  let hash = (i * 374_761_393 + j * 668_265_263 + k * 1_442_695_041) | 0;
  hash = Math.imul(hash ^ (hash >>> 13), 1_274_126_177);
  return ((hash ^ (hash >>> 16)) >>> 0) / 4_294_967_296;
}

/** From this many pixels between two trees each is drawn, which without a graphics card takes long. Seen from further off, a wood is a pattern. */
const SINGLE = 6;
const CANOPY = 192;
let canopy: HTMLCanvasElement | null = null;

type Crown = [x: number, y: number, radius: number, green: string];

/** A pattern of crowns that meets itself at its edges. */
function canopyTile(): HTMLCanvasElement {
  if (canopy) return canopy;
  canopy = document.createElement('canvas');
  canopy.width = canopy.height = CANOPY;
  const context = canopy.getContext('2d')!;
  context.fillStyle = COVERS.woods[1];
  context.fillRect(0, 0, CANOPY, CANOPY);
  const crowns: Crown[] = [];
  const step = 4;
  const many = CANOPY / step;
  for (let j = -1; j <= many; j++) {
    for (let i = -1; i <= many; i++) {
      const [u, v] = [(i + many) % many, (j + many) % many];
      crowns.push([(i + rollAt(u, v, 1) * 0.8) * step, (j + rollAt(u, v, 2) * 0.8) * step, step * 0.62 * (0.9 + rollAt(u, v, 3) * 0.35), GREENS[Math.floor(rollAt(u, v, 4) * GREENS.length)]!]);
    }
  }
  paint(context, crowns, step * 0.62);
  return canopy;
}

/** A wood as crowns, lit from the north-west, or while the map flies as a pattern. */
export function trees(pen: Pen, rings: readonly Line[], quick: boolean): void {
  const { context } = pen;
  if (quick || APART * pen.scale < SINGLE) {
    const pattern = context.createPattern(canopyTile(), 'repeat')!;
    pattern.setTransform(new DOMMatrix([1, 0, 0, 1, pen.affine[4] % CANOPY, pen.affine[5] % CANOPY]));
    return pen.fill(rings, pattern);
  }
  const step = APART;
  const box = boxOf(rings);
  const corners = [pen.under(0, 0), pen.under(pen.width, pen.height)];
  const [west, east] = [Math.max(box[0], Math.min(corners[0]![0], corners[1]![0]) - step), Math.min(box[2], Math.max(corners[0]![0], corners[1]![0]) + step)];
  const [south, north] = [Math.max(box[1], Math.min(corners[0]![1], corners[1]![1]) - step), Math.min(box[3], Math.max(corners[0]![1], corners[1]![1]) + step)];
  const crowns: Crown[] = [];
  const size = step * pen.scale * 0.62;
  for (let j = Math.ceil(north / step); j >= Math.floor(south / step); j--) {
    for (let i = Math.floor(west / step); i <= Math.ceil(east / step); i++) {
      const [x, y] = [(i + rollAt(i, j, 1) * 0.8) * step, (j + rollAt(i, j, 2) * 0.8) * step];
      if (within(rings, x, y)) crowns.push([...pen.at(x, y), size * (0.9 + rollAt(i, j, 3) * 0.35), GREENS[Math.floor(rollAt(i, j, 4) * GREENS.length)]!]);
    }
  }
  paint(context, crowns, size);
}

function paint(context: CanvasRenderingContext2D, crowns: readonly Crown[], size: number): void {
  const round = (x: number, y: number, radius: number) => {
    context.moveTo(x + radius, y);
    context.arc(x, y, radius, 0, Math.PI * 2);
  };
  context.fillStyle = 'rgb(25 32 18 / 40%)';
  context.beginPath();
  for (const [x, y, radius] of crowns) round(x + size * 0.35, y + size * 0.4, radius);
  context.fill();
  for (const green of GREENS) {
    context.fillStyle = green;
    context.beginPath();
    for (const crown of crowns) if (crown[3] === green) round(crown[0], crown[1], crown[2]);
    context.fill();
  }
  if (size > 3.5) {
    context.fillStyle = 'rgb(205 220 150 / 28%)';
    context.beginPath();
    for (const [x, y, radius] of crowns) round(x - size * 0.25, y - size * 0.28, radius * 0.5);
    context.fill();
  }
}
