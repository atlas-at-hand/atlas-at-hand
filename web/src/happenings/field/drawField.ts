// A battlefield as it was on the day: its ground, relief, waters, roads, villages and names. As World at War's battle
// sites draw it (site/map.js), in the colours of the landscape around it.

import { cover, trees } from './covers';
import { type Feature, type Field, type GroundKind, isThere, type Line } from './field';
import { drawHouses } from './houses';
import type { Pen } from './pen';

const COLOURS = {
  land: '#8f8f62', water: '#3f6377', shore: '#2f4d5e', stream: '#4d7488', ice: '#b7c8d1', reeds: '#54747a', shoal: 'rgb(214 200 160 / 55%)',
  roof: '#a8674a', roofEdge: '#6b3d2a', yard: '#a89f7d', stone: '#c9c1b0', stoneEdge: '#5b5346', square: '#b8ad8f', village: '#a08a69', burnt: '#5d5650',
  road: '#cdbf9c', roadEdge: '#7d6f50', hedge: '#3f5629', fence: '#6b5d43', earth: '#75623f', rail: '#3b3a38', contour: 'rgb(60 45 20 / 26%)',
};
const ITALIC = new Set(['hill', 'stream', 'river', 'frozen-river', 'ice', 'water', 'depth', 'shoal', 'cape', 'woods', 'marsh', 'ditch', 'beach', 'sector']);
/** What the panel tells of rather than the map. */
const NAMELESS = new Set(['burnt', 'block', 'street', 'square', 'gate', 'church', 'castle', 'moat', 'wall', 'building', 'fence']);
const LARGE = new Set(['town', 'hill', 'river', 'frozen-river', 'ice', 'beach', 'depth', 'shoal', 'cape', 'island']);

/** The colours that differ under snow: trodden roads, and roofs that show through a little. */
const WINTER: Partial<typeof COLOURS> = { roof: '#d8cfc9', yard: '#e2e2e0', square: '#dedbd5', village: '#cfc6ba', road: '#b9ad98', stream: '#8ba2ae', contour: 'rgb(60 60 70 / 20%)' };
/** How thickly snow covers the fields, through which their furrows still show, and what it does to woods and marshes. */
const SNOW = { open: 0.86, woods: 'rgb(238 241 245 / 48%)' };
/** Covers on which no snow stays. */
const WET: ReadonlySet<GroundKind> = new Set(['pond', 'flooded', 'ice']);

/** `snow` says that it lies now, which the story tells. A ground whose own cover is snow has it all the while. */
export function drawField(pen: Pen, field: Field, relief: ImageBitmap | null, minute: number, { quick = false, snow: fallen = false } = {}): void {
  const snow = fallen || field.ground === 'snow';
  const C = snow ? { ...COLOURS, ...WINTER } : COLOURS;
  const { context, scale } = pen;
  const features = field.features.filter((feature) => isThere(feature, minute));
  const grounds = field.areas.filter((area) => isThere(area, minute));
  // On a map of many kilometres roads are thin.
  const far = scale < 0.03;
  const [low, high] = field.box;
  const whole: Line = [...low, high[0], low[1], ...high, low[0], high[1]];
  const areas = (kind: string, fill: string | null, edge: string | null = null, width = 1, dash: number[] = []) => {
    for (const one of features) {
      if (one.kind !== kind || !one.rings || !pen.sees(one.rings, 0.8)) continue;
      if (fill) pen.fill(one.rings, fill);
      if (edge) pen.stroke(one.rings, edge, width, { dash, close: true });
    }
  };
  const lines = (kind: string, draw: (one: Feature & { lines: Line[] }) => void) => {
    for (const one of features) if (one.kind === kind && one.lines && pen.sees(one.lines)) draw(one as Feature & { lines: Line[] });
  };

  pen.fill([whole], field.ground ? cover(pen, field.ground) : C.land);
  const kinds = new Map<GroundKind, CanvasPattern>();
  const covers = (wet: boolean) => {
    for (const { kind, rings } of grounds) {
      if (WET.has(kind) !== wet || !pen.sees(rings, 0.8)) continue;
      if (!kinds.has(kind)) kinds.set(kind, cover(pen, kind));
      pen.fill(rings, kinds.get(kind)!);
    }
  };
  covers(false);
  areas('fields', 'rgb(160 150 100 / 50%)');
  if (fallen) {
    context.globalAlpha = SNOW.open;
    pen.fill([whole], cover(pen, 'snow'));
    context.globalAlpha = 1;
  }
  covers(true);
  areas('water', C.water, C.shore);
  for (const one of features) if (one.kind === 'ice' && one.rings && pen.sees(one.rings, 0.8)) pen.fill(one.rings, cover(pen, 'ice'));
  lines('depth', (one) => pen.stroke(one.lines, 'rgb(200 220 230 / 40%)', 0.8, { dash: [5, 4] }));
  areas('shoal', C.shoal);
  for (const one of features) if (one.kind === 'marsh' && one.rings && pen.sees(one.rings, 2)) {
    pen.fill(one.rings, cover(pen, 'marsh'));
    if (snow) pen.fill(one.rings, SNOW.woods);
  }

  if (relief) {
    const [[x0, y1], [x1, y0]] = [pen.at(...low), pen.at(...high)];
    context.imageSmoothingQuality = 'high';
    context.globalAlpha = 0.95;
    context.drawImage(relief, x0, y0, x1 - x0, y1 - y0);
    context.globalAlpha = 1;
  }
  for (const { height, lines: rings } of field.contours) {
    const main = Math.round(height / field.interval) % 5 === 0;
    if (!main && scale < 0.06) continue;
    pen.stroke(rings.filter((ring) => pen.sees([ring], 1)), C.contour, main ? 1.1 : 0.6);
  }
  for (const { kind, rings } of [...grounds, ...features]) {
    if (kind !== 'woods' || !rings || !pen.sees(rings, 4)) continue;
    trees(pen, rings, quick);
    if (snow) pen.fill(rings, SNOW.woods);
  }

  areas('town', C.village, C.roofEdge, 1.2);
  areas('village', C.village, C.roofEdge, 0.8);
  areas('burnt', C.burnt);
  lines('moat', (one) => pen.stroke(one.lines, C.water, pen.wide(one.width ?? 12, 3)));
  areas('square', C.square);
  lines('street', (one) => pen.stroke(one.lines, C.square, pen.wide(one.width ?? 7, 1.2)));

  for (const kind of ['river', 'stream', 'ditch'] as const) {
    const [wide, least] = { river: [25, 2.5], stream: [4, far ? 0.7 : 1.4], ditch: [3, 1.2] }[kind] as [number, number];
    lines(kind, (one) => pen.stroke(one.lines, kind === 'river' ? C.water : C.stream, pen.wide(one.width ?? wide, least)));
  }
  lines('frozen-river', (one) => pen.stroke(one.lines, C.ice, pen.wide(one.width ?? 25, 2.5)));
  lines('hedge', (one) => pen.stroke(one.lines, C.hedge, pen.wide(one.width ?? 3, 1.6), { dash: [2.5, 2] }));
  if (scale > 0.2) lines('fence', (one) => pen.stroke(one.lines, C.fence, pen.wide(one.width ?? 1, 0.8), { dash: [3, 2] }));
  lines('earthwork', (one) => {
    pen.stroke(one.lines, C.earth, pen.wide(one.width ?? 8, 2.5));
    pen.stroke(one.lines, C.road, pen.wide(one.width ?? 8, 2.5) * 0.35);
  });

  const wide = ({ kind, width }: Feature) => (kind === 'road' ? pen.wide(width ?? 12, far ? 1.2 : 2.2) : pen.wide(width ?? 5, far ? 0.7 : 1.2));
  // Roads of one width together, first all edges, so that they join.
  const roads = new Map<string, Line[]>();
  for (const one of features) {
    if ((one.kind !== 'road' && one.kind !== 'track') || !one.lines || !pen.sees(one.lines)) continue;
    const key = `${one.kind} ${wide(one)}`;
    if (!roads.has(key)) roads.set(key, []);
    roads.get(key)!.push(...one.lines);
  }
  const each = [...roads].map(([key, of]) => ({ road: key.startsWith('road'), width: Number(key.split(' ')[1]), of }));
  for (const { road, width, of } of each) if (road) pen.stroke(of, C.roadEdge, width + (far ? 0.8 : 1.4));
  for (const { road, width, of } of each) pen.stroke(of, C.road, width, road ? {} : { dash: [5, 3] });
  lines('runway', (one) => pen.stroke(one.lines, C.road, pen.wide(one.width ?? 45, 1.6)));
  lines('railway', (one) => {
    const width = pen.wide(one.width ?? 5, far ? 1.4 : 2.2);
    pen.stroke(one.lines, C.rail, width);
    pen.stroke(one.lines, C.road, width * 0.5, { dash: [width * 2.5, width * 2.5] });
  });

  if (scale > 0.35 && !quick) drawHouses(pen, features, { yard: C.yard, roof: C.roof, edge: C.roofEdge });
  else areas('block', C.roof, C.roofEdge, 0.6);
  areas('building', C.roof, C.roofEdge, 0.8);
  areas('castle', C.stone, C.stoneEdge, 1.2);
  areas('church', C.stone, C.stoneEdge);
  lines('wall', (one) => {
    const width = pen.wide(one.width ?? 3, 2);
    pen.stroke(one.lines, C.stoneEdge, width + 1.2);
    pen.stroke(one.lines, C.stone, width);
  });
  for (const one of features) if (one.at) mark(pen, one.kind, ...pen.at(...one.at));
}

function mark({ context: g, scale }: Pen, kind: string, x: number, y: number): void {
  g.setLineDash([]);
  g.lineWidth = 1.4;
  g.strokeStyle = '#2b2419';
  g.fillStyle = COLOURS.stone;
  const box = (half: number) => {
    g.fillRect(x - half, y - half, half * 2, half * 2);
    g.strokeRect(x - half, y - half, half * 2, half * 2);
  };
  switch (kind) {
    case 'windmill':
      g.beginPath();
      g.arc(x, y, 2.6, 0, Math.PI * 2);
      g.fill();
      g.stroke();
      for (const turn of [0.6, 2.17, 3.74, 5.31]) {
        g.moveTo(x, y);
        g.lineTo(x + 8 * Math.cos(turn), y + 8 * Math.sin(turn));
      }
      g.stroke();
      break;
    case 'church': case 'castle': case 'gate':
      box(kind === 'castle' ? 5 : 3.5);
      if (kind === 'church') {
        g.beginPath();
        g.moveTo(x, y - 9);
        g.lineTo(x, y - 3);
        g.moveTo(x - 2.5, y - 7);
        g.lineTo(x + 2.5, y - 7);
        g.stroke();
      }
      break;
    case 'strongpoint':
      if (scale > 0.012) box(3);
      break;
    case 'battery':
      if (scale <= 0.008) break;
      g.beginPath();
      g.arc(x, y, 4.5, 0, Math.PI * 2);
      g.fill();
      g.stroke();
      break;
    case 'monument':
      g.beginPath();
      g.moveTo(x - 3, y + 4);
      g.lineTo(x - 1.5, y - 6);
      g.lineTo(x + 1.5, y - 6);
      g.lineTo(x + 3, y + 4);
      g.closePath();
      g.fill();
      g.stroke();
      break;
  }
}

interface Label {
  kind: string;
  name: string;
  /** Metres. */
  at: [number, number];
}

const middle = (line: Line): [number, number] => {
  let [x, y] = [0, 0];
  for (let i = 0; i < line.length; i += 2) [x, y] = [x + line[i]!, y + line[i + 1]!];
  return [(x * 2) / line.length, (y * 2) / line.length];
};
const point = (line: Line, part: number): [number, number] => {
  const i = Math.floor((line.length / 2 - 1) * part) * 2;
  return [line[i]!, line[i + 1]!];
};

/** The names of a field, the most important first, `without` those that the story itself writes. */
export function labelsOf({ areas, features }: Field, minute: number, without: readonly string[] = []): Label[] {
  const there = features.filter((feature) => isThere(feature, minute) && !without.includes(feature.name ?? ''));
  const settlements = new Map<string, Line[]>();
  for (const { kind, settlement, rings } of there) {
    if (kind === 'block' && settlement && rings) settlements.set(settlement, [...(settlements.get(settlement) ?? []), rings[0]!]);
  }
  const named = there.filter(({ kind, name, named: shown }) => name && shown !== false && !NAMELESS.has(kind));
  const own = new Set(named.filter(({ kind }) => kind === 'town' || kind === 'village').map(({ name }) => name));
  const order = ['town', 'island', 'beach', 'village', 'hill', 'cape', 'river', 'woods'];
  const rank = ({ kind }: Label) => (order.includes(kind) ? order.indexOf(kind) : order.length);
  return [
    ...[...settlements].filter(([name]) => !own.has(name)).map(([name, rings]): Label => {
      const spots = rings.map(middle);
      return { kind: rings.length > 12 ? 'town' : 'village', name, at: [spots.reduce((sum, [x]) => sum + x, 0) / spots.length, spots.reduce((sum, [, y]) => sum + y, 0) / spots.length] };
    }),
    ...named.map(({ kind, name, at, rings, lines }): Label => ({ kind, name: name!, at: at ?? (rings ? middle(rings[0]!) : point(lines![0]!, kind === 'road' ? 0.3 : 0.5)) })),
    ...areas.filter((area) => area.label && isThere(area, minute)).map(({ kind, label, rings }): Label => ({ kind: kind === 'meadow' ? 'stream' : kind, name: label!, at: middle(rings[0]!) })),
  ].sort((a, b) => rank(a) - rank(b));
}

export function drawLabels(pen: Pen, labels: readonly Label[]): void {
  const { context: g, scale } = pen;
  const taken: [number, number, number, number][] = [];
  const done = new Set<string>();
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.lineJoin = 'round';
  for (const { kind, name, at } of labels) {
    if (done.has(name) || (kind === 'sector' && scale < 0.04) || (kind === 'village' && scale < 0.025)) continue;
    if (scale < 0.12 && !LARGE.has(kind) && kind !== 'village' && kind !== 'sector') continue;
    const [x, y] = pen.at(...at);
    if (x < 0 || y < 0 || x > pen.width || y > pen.height) continue;
    const [weight, size] = kind === 'town' || kind === 'island' ? [600, 14] : kind === 'beach' ? [600, 15] : [500, 12];
    g.font = `${ITALIC.has(kind) ? 'italic ' : ''}${weight} ${size}px system-ui, sans-serif`;
    const half = g.measureText(name).width / 2;
    const box: [number, number, number, number] = [x - half - 3, y - 9, x + half + 3, y + 9];
    if (taken.some((other) => box[0] < other[2] && box[2] > other[0] && box[1] < other[3] && box[3] > other[1])) continue;
    taken.push(box);
    done.add(name);
    g.strokeStyle = 'rgb(20 24 16 / 75%)';
    g.lineWidth = 3;
    g.strokeText(name, x, y);
    g.fillStyle = kind === 'river' || kind === 'frozen-river' || kind === 'ice' || kind === 'stream' || kind === 'depth' || kind === 'water' ? '#cfe3ec' : '#fff';
    g.fillText(name, x, y);
  }
}
