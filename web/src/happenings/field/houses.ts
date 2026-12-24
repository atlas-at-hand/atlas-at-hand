// Houses in the blocks of a town or a village. The sources give the blocks and not each house, so the map lines the
// fronts of each with houses of the usual size: closed rows in a town, farms with gaps in a village. A block always gets
// the same. As World at War's battle sites do (site/town.js).

import type { Feature, Line } from './field';
import { dice, type Pen } from './pen';

type Spot = readonly [number, number];
interface House {
  walls: Line;
  ridge: Line;
}

export function housesFor(ring: Line, town: boolean): House[] {
  const corners: Spot[] = [];
  for (let i = 0; i < ring.length; i += 2) corners.push([ring[i]!, ring[i + 1]!]);
  const [first, last] = [corners[0]!, corners.at(-1)!];
  if (first[0] === last[0] && first[1] === last[1]) corners.pop();
  const roll = dice(corners.reduce((seed, [x, y]) => Math.abs(seed * 31 + Math.round(x * 7 + y * 13)) % 2_147_483_647, 1) || 1);
  const next = (i: number) => corners[(i + 1) % corners.length]!;
  const inward = corners.reduce((sum, [x, y], i) => sum + x * next(i)[1] - next(i)[0] * y, 0) > 0 ? 1 : -1;
  const ends = [0];
  corners.forEach((corner, i) => ends.push(ends[i]! + Math.hypot(next(i)[0] - corner[0], next(i)[1] - corner[1])));
  const around = ends.at(-1)!;
  const along = (way: number): Spot => {
    const at = way % around;
    const i = Math.max(1, ends.findIndex((end) => end >= at));
    const [a, b] = [corners[i - 1]!, next(i - 1)];
    const part = (at - ends[i - 1]!) / (ends[i]! - ends[i - 1]! || 1);
    return [a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part];
  };
  const houses: House[] = [];
  let way = roll() * 6;
  while (way < around - 6) {
    const [wide, deep] = town ? [7 + roll() * 6, 9 + roll() * 4] : [12 + roll() * 10, 9 + roll() * 5];
    const [a, b] = [along(way), along(way + wide)];
    const long = Math.hypot(b[0] - a[0], b[1] - a[1]);
    // Not across a sharp corner.
    if (long > wide * 0.6) {
      const [ux, uy] = [(b[0] - a[0]) / long, (b[1] - a[1]) / long];
      const back = ([x, y]: Spot, metres: number) => [x - uy * inward * metres, y + ux * inward * metres];
      houses.push({ walls: [...back(a, 0.5), ...back(b, 0.5), ...back(b, deep), ...back(a, deep)], ridge: [...back(a, deep / 2), ...back(b, deep / 2)] });
      if (!town && roll() < 0.5) {
        // A barn or a stable, back into the yard.
        const [narrow, far] = [6 + roll() * 3, deep + 14 + roll() * 8];
        const inner: Spot = [b[0] - ux * narrow, b[1] - uy * narrow];
        const middle: Spot = [b[0] - (ux * narrow) / 2, b[1] - (uy * narrow) / 2];
        houses.push({ walls: [...back(inner, deep + 2), ...back(b, deep + 2), ...back(b, far), ...back(inner, far)], ridge: [...back(middle, deep + 2), ...back(middle, far)] });
      }
    }
    way += wide + (town ? (roll() < 0.12 ? 3 : 0.4) : 10 + roll() * 18);
  }
  return houses;
}

/** Whether a house stands in a road, since the outlines of blocks are rough. */
function blocks({ walls }: House, roads: readonly Feature[]): boolean {
  return roads.some(({ width = 12, lines }) => lines!.some((line) => {
    for (let k = 2; k < line.length; k += 2) {
      const [x0, y0, x1, y1] = [line[k - 2]!, line[k - 1]!, line[k]!, line[k + 1]!];
      const [dx, dy] = [x1 - x0, y1 - y0];
      const long = dx * dx + dy * dy;
      for (let i = 0; i < walls.length; i += 2) {
        const part = long ? Math.max(0, Math.min(1, ((walls[i]! - x0) * dx + (walls[i + 1]! - y0) * dy) / long)) : 0;
        if (Math.hypot(walls[i]! - x0 - part * dx, walls[i + 1]! - y0 - part * dy) < width / 2 + 1.5) return true;
      }
    }
    return false;
  }));
}

const built = new WeakMap<Feature, House[]>();

export function drawHouses(pen: Pen, features: readonly Feature[], { yard, roof, edge }: { yard: string; roof: string; edge: string }): void {
  const roads = features.filter(({ kind, lines }) => kind === 'road' && lines);
  const counts = new Map<string | undefined, number>();
  const all = features.filter(({ kind, rings }) => kind === 'block' && rings);
  for (const { settlement } of all) counts.set(settlement, (counts.get(settlement) ?? 0) + 1);
  for (const block of all) {
    if (!pen.sees(block.rings!)) continue;
    if (!built.has(block)) {
      const town = block.settlement !== undefined && counts.get(block.settlement)! > 12;
      built.set(block, block.rings!.flatMap((ring) => housesFor(ring, town)).filter((house) => !blocks(house, roads)));
    }
    const houses = built.get(block)!;
    pen.fill(block.rings!, yard);
    pen.context.save();
    pen.context.translate(1.5, 2);
    pen.fill(houses.map(({ walls }) => walls), 'rgb(25 25 15 / 35%)');
    pen.context.restore();
    pen.fill(houses.map(({ walls }) => walls), roof);
    pen.stroke(houses.map(({ walls }) => walls), edge, 0.8, { close: true });
    if (pen.scale > 0.9) pen.stroke(houses.map(({ ridge }) => ridge), edge, 0.8);
  }
}
