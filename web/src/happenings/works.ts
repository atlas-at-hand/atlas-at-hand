// Walls and trenches that people built in a story, as lines over the ground in the ink of whoever built them.

import { type Field, isThere, type Line, toLonLat } from './field/field';
import { away, type Happening, type Work } from './happenings';

type Spot = { x: number; y: number };
type LonLat = [lon: number, lat: number];

/** A line has a corner at least every so many metres, so that it follows the hills of a 3D city, but no more than so many corners in all. */
const STEP = { metres: 40, most: 300 };

/** The corners of each line, which stay the same while the story plays. */
const kept = new WeakMap<object, LonLat[]>();
function once(line: object, corners: () => LonLat[]): LonLat[] {
  if (!kept.has(line)) kept.set(line, cornersOf(corners()));
  return kept.get(line)!;
}

/** The corners of a line, close enough to each other to follow the ground. */
export function cornersOf(line: readonly LonLat[]): LonLat[] {
  const lengths = line.slice(1).map((to, i) => Math.hypot(...away(line[i]!, to)));
  const step = Math.max(STEP.metres, lengths.reduce((sum, length) => sum + length, 0) / STEP.most);
  return line.flatMap((from, i): LonLat[] => {
    const to = line[i + 1];
    if (!to) return [from];
    const parts = Math.max(1, Math.ceil(lengths[i]! / step));
    return Array.from({ length: parts }, (_, k) => [from[0] + ((to[0] - from[0]) * k) / parts, from[1] + ((to[1] - from[1]) * k) / parts]);
  });
}

const lonLats = (field: Field, line: Line): LonLat[] => Array.from({ length: line.length / 2 }, (_, i) => {
  const { lon, lat } = toLonLat(field.center, line[2 * i]!, line[2 * i + 1]!);
  return [lon, lat];
});

/** The works that stand at a minute, and where. Those that lie in the battle's own ground are there once that has loaded. */
export function worksAt({ lines = [] }: Pick<Happening, 'lines'>, field: Field | null, minute: number): { work: Work; lines: LonLat[][] }[] {
  return lines.filter((work) => isThere(work, minute)).map((work) => ({
    work,
    lines: work.at ? [once(work.at, () => work.at!)] : (field?.features ?? []).filter((one) => one.name !== undefined && work.ground!.includes(one.name) && isThere(one, minute)).flatMap((one) => (one.lines ?? []).map((line) => once(line, () => lonLats(field!, line)))),
  })).filter(({ lines }) => lines.length > 0);
}

/** A wall is a thick line with battlements, and a trench is hollow. */
export function drawWork(context: CanvasRenderingContext2D, kind: Work['kind'], lines: readonly (readonly (Spot | null)[])[], ink: string, paper: string): void {
  const path = new Path2D();
  for (const spots of lines) {
    let last: Spot | null = null;
    for (const spot of spots) {
      if (spot) path[last ? 'lineTo' : 'moveTo'](spot.x, spot.y);
      last = spot;
    }
  }
  const stroke = (colour: string, width: number, dash: number[] = []) => {
    context.strokeStyle = colour;
    context.lineWidth = width;
    context.setLineDash(dash);
    context.stroke(path);
  };
  context.save();
  context.lineCap = 'butt';
  if (kind === 'wall') {
    stroke(paper, 6);
    stroke(paper, 10, [7, 5]);
    stroke(ink, 3.4);
    // Each a little shorter than its light edge, and in its middle.
    context.lineDashOffset = -1;
    stroke(ink, 7.4, [5, 7]);
  } else {
    stroke(paper, 8);
    stroke(ink, 5.4);
    stroke(paper, 2);
  }
  context.restore();
}
