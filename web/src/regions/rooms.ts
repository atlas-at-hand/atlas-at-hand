// Where the names of states and peoples fit on screen. For each one, its largest part in
// view is found, and in it the point furthest from its edges. The worker runs this each
// time the map comes to rest. The method is World at War's (site/app.js, placeLabels).

import { basis, EARTH_RADIUS_M, focal, metresPerPixel, unproject, type View, wrapLongitude } from '../gl/view';
import { unit, type Topology } from './topology';

type Point = [x: number, y: number];

export interface Room {
  /** The number of the polity, or of the people in the list asked about. */
  of: number;
  at: [lon: number, lat: number];
  /** Of its largest part on screen, in square pixels. */
  area: number;
  /** Of everything it has on screen. */
  total: number;
  /** The most a name may take up, in pixels at this view. */
  width: number;
  height: number;
}

export interface RoomQuestion {
  /** The owner of each atom, or null when states have no names on the map. */
  owners: Int16Array | null;
  /** Places the source picked for a polity's name. */
  hints: [polity: number, places: [lon: number, lat: number][]][];
  /** Rings of each people, with no jump at 180 degrees. Those that lie on top come last, and others keep their names off them. */
  peoples: [lon: number, lat: number][][][];
  view: View;
}

/** Parts smaller than this get no name, in square pixels. */
const SMALLEST = { states: 1400, peoples: 1800 };

export function roomsOf(topology: Topology, { owners, hints, peoples, view }: RoomQuestion): { states: Room[]; peoples: Room[] } {
  const toScreen = ringProjector(view);
  const wanted = new Map(hints);
  const states: Room[] = [];
  if (owners) {
    for (const [of, rings] of outlines(topology, owners)) {
      const room = roomIn(of, rings.map((ring) => ringPoints(topology, ring, view)), toScreen, view, SMALLEST.states, wanted.get(of));
      if (room) states.push(room);
    }
  }
  return {
    states: states.sort((a, b) => b.total - a.total),
    peoples: peoples.flatMap((rings, of) => {
      const above = peoples.slice(of + 1).map((other) => other.map((ring) => ring.flat()));
      return roomIn(of, rings.map((ring) => ring.flat()), toScreen, view, SMALLEST.peoples, [], above) ?? [];
    }),
  };
}

/** Arcs one after the other, `~i` for arc i backwards. */
type Ring = number[];

let last: { topology: Topology; owners: Int16Array; outlines: Map<number, Ring[]> } | null = null;

/** The rings around everything each polity holds, without the borders inside. */
export function outlines(topology: Topology, owners: Int16Array): Map<number, Ring[]> {
  // The map asks again for the same owners each time it moves.
  if (last?.topology === topology && last.owners.length === owners.length && last.owners.every((owner, i) => owner === owners[i])) {
    return last.outlines;
  }
  const edges = new Map<number, number[]>();
  topology.atoms.forEach((atom, i) => {
    const owner = owners[i]!;
    if (owner < 0) return;
    for (const arc of atom.arcs.flat(2)) {
      const a = arc < 0 ? ~arc : arc;
      const other = topology.sides[a * 2] === i ? topology.sides[a * 2 + 1]! : topology.sides[a * 2]!;
      if (other >= 0 && owners[other] === owner) continue;
      const list = edges.get(owner);
      if (list) list.push(arc);
      else edges.set(owner, [arc]);
    }
  });
  const found = new Map([...edges].map(([owner, arcs]) => [owner, joined(topology, arcs)]));
  last = { topology, owners: owners.slice(), outlines: found };
  return found;
}

function joined({ points, start }: Topology, arcs: number[]): Ring[] {
  const key = (arc: number, end: boolean) => {
    const a = arc < 0 ? ~arc : arc;
    const i = arc < 0 === end ? start[a]! : start[a + 1]! - 1;
    return `${points[i * 2]},${points[i * 2 + 1]}`;
  };
  const from = new Map<string, number[]>();
  for (const arc of arcs) {
    const there = from.get(key(arc, false));
    if (there) there.push(arc);
    else from.set(key(arc, false), [arc]);
  }
  const rings: Ring[] = [];
  for (const first of arcs) {
    const begin = key(first, false);
    const waiting = from.get(begin)!;
    const place = waiting.indexOf(first);
    if (place < 0) continue;
    waiting.splice(place, 1);
    const ring = [first];
    for (let at = key(first, true); at !== begin; at = key(ring.at(-1)!, true)) {
      const next = from.get(at)?.pop();
      if (next === undefined) break;
      ring.push(next);
    }
    rings.push(ring);
  }
  return rings;
}

/** A ring's points, longitude and latitude in turn, without those that change it by less than about a pixel. */
function ringPoints({ points, start, weight }: Topology, ring: Ring, view: View): number[] {
  const smallest = (metresPerPixel(view) / EARTH_RADIUS_M) ** 2;
  const out: number[] = [];
  for (const arc of ring) {
    const a = arc < 0 ? ~arc : arc;
    const [first, end] = [start[a]!, start[a + 1]! - 1];
    // The last point is the first one of the next arc.
    for (let n = 0; n < end - first; n++) {
      const i = arc < 0 ? end - n : first + n;
      if (weight[i]! >= smallest) out.push(points[i * 2]!, points[i * 2 + 1]!);
    }
  }
  return out;
}

const RAD = Math.PI / 180;

/** Puts a ring on screen: once on the globe, and on the flat map once for each turn of the Earth in view. */
function ringProjector(view: View): (ring: number[]) => Point[][] {
  const { camera, projection, viewport } = view;
  const f = focal(viewport);
  const h = camera.height / EARTH_RADIUS_M;
  const [middle, centre] = [viewport.width / 2, viewport.height / 2];
  if (projection === 'flat') {
    const scale = (f * RAD) / h;
    return (ring) => [-360, 0, 360].map((turn) => {
      const out: Point[] = [];
      for (let i = 0; i < ring.length; i += 2) {
        out.push([middle + (ring[i]! + turn - wrapLongitude(camera.lon)) * scale, centre - (ring[i + 1]! - camera.lat) * scale]);
      }
      return out;
    });
  }
  const axes = basis(camera);
  const horizon = 1 / (1 + h);
  const limb = Math.sqrt(1 - horizon ** 2);
  return (ring) => {
    let seen = false;
    const out: Point[] = [];
    for (let i = 0; i < ring.length; i += 2) {
      const p = unit(ring[i]!, ring[i + 1]!);
      let [x, y, z] = axes.map((axis) => axis[0] * p[0] + axis[1] * p[1] + axis[2] * p[2]) as [number, number, number];
      if (z < horizon) {
        // Behind the horizon the ring follows it.
        const length = Math.hypot(x, y) || 1;
        [x, y, z] = [(x / length) * limb, (y / length) * limb, horizon];
      } else seen = true;
      out.push([middle + (x / (1 + h - z)) * f, centre - (y / (1 + h - z)) * f]);
    }
    return seen ? [out] : [];
  };
}

function roomIn(
  of: number, rings: number[][], toScreen: (ring: number[]) => Point[][], view: View, smallest: number, hints: [number, number][] = [], above: number[][][] = [],
): Room | null {
  const { width, height } = view.viewport;
  // The flat map ends half a turn from its middle.
  const edge = view.projection === 'flat' ? (Math.PI * EARTH_RADIUS_M) / metresPerPixel(view) : Infinity;
  const box: Box = [Math.max(0, width / 2 - edge), 0, Math.min(width, width / 2 + edge), height];
  const parts = rings.flatMap((ring) => toScreen(ring)).flatMap((ring) => {
    const part = clip(ring, box);
    return part.length < 3 ? [] : [{ ring: part, area: signedArea(part), box: boxOf(part) }];
  });
  // Holes turn the other way, so they count against the area around them.
  const total = Math.abs(parts.reduce((sum, { area }) => sum + area, 0));
  const largest = parts.reduce<(typeof parts)[number] | null>((best, part) => (best && Math.abs(best.area) >= Math.abs(part.area) ? best : part), null);
  if (!largest || Math.abs(largest.area) < smallest) return null;
  const within = largest.box;
  const near = parts.filter((part) => part !== largest && touches(part.box, within));
  const shape = [largest.ring, ...near.map(({ ring }) => ring)];
  const covers = above.map((other) => other.flatMap(toScreen)).filter((other) => other.some((ring) => touches(boxOf(ring), within)));
  /** How far a spot is from the edges of the shape and of what lies on top: above 0 in the clear. */
  const reachOf = (x: number, y: number) => covers.reduce((reach, other) => Math.min(reach, -reachAt(other, x, y)), reachAt(shape, x, y));
  let best: { x: number; y: number; reach: number } | null = null;
  for (const [lon, lat] of hints) {
    const spot = toScreen([lon, lat]).map(([at]) => at!).find(([x, y]) =>
      x > width * 0.08 && x < width * 0.92 && y > height * 0.08 && y < height * 0.92 && reachOf(x, y) > 0);
    if (spot) best = { x: spot[0], y: spot[1], reach: reachOf(...spot) };
    if (best) break;
  }
  best ??= widestSpot(reachOf, within, Math.max(1.5, Math.sqrt(Math.abs(largest.area)) / 60));
  const place = unproject(view, best.x, best.y);
  if (!place || best.reach <= 0) return null;
  return {
    of, at: [place.lon, place.lat], area: Math.abs(largest.area), total,
    width: Math.min(within[2] - within[0], 4.4 * best.reach), height: 2.6 * best.reach,
  };
}

type Box = [left: number, top: number, right: number, bottom: number];

const touches = (a: Box, b: Box) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];

function boxOf(ring: Point[]): Box {
  const box: Box = [Infinity, Infinity, -Infinity, -Infinity];
  for (const [x, y] of ring) {
    if (x < box[0]) box[0] = x;
    if (y < box[1]) box[1] = y;
    if (x > box[2]) box[2] = x;
    if (y > box[3]) box[3] = y;
  }
  return box;
}

function signedArea(ring: Point[]): number {
  let sum = 0;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) sum += ring[j]![0] * ring[i]![1] - ring[i]![0] * ring[j]![1];
  return sum / 2;
}

/** The part of a ring inside a box (Sutherland and Hodgman). */
function clip(ring: Point[], box: Box): Point[] {
  const [left, top, right, bottom] = boxOf(ring);
  if (left >= box[2] || right <= box[0] || top >= box[3] || bottom <= box[1]) return [];
  let points = ring;
  for (const [axis, limit, side] of [[0, box[0], 1], [0, box[2], -1], [1, box[1], 1], [1, box[3], -1]] as const) {
    const out: Point[] = [];
    for (let i = 0; i < points.length; i++) {
      const [a, b] = [points[i]!, points[(i + 1) % points.length]!];
      const [inA, inB] = [(a[axis] - limit) * side >= 0, (b[axis] - limit) * side >= 0];
      if (inA) out.push(a);
      if (inA === inB) continue;
      const part = (limit - a[axis]) / (b[axis] - a[axis]);
      out.push(axis === 0 ? [limit, a[1] + (b[1] - a[1]) * part] : [a[0] + (b[0] - a[0]) * part, limit]);
    }
    points = out;
  }
  return points;
}

/** How far a point is from the shape's edges: above 0 inside, below 0 outside. */
function reachAt(rings: Point[][], x: number, y: number): number {
  let inside = false;
  let nearest = Infinity;
  for (const ring of rings) {
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [ax, ay] = ring[i]!;
      const [bx, by] = ring[j]!;
      if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) inside = !inside;
      const [dx, dy] = [bx - ax, by - ay];
      const along = dx || dy ? Math.min(1, Math.max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))) : 0;
      nearest = Math.min(nearest, (x - ax - dx * along) ** 2 + (y - ay - dy * along) ** 2);
    }
  }
  return (inside ? 1 : -1) * Math.sqrt(nearest);
}

/** The point furthest from all edges, by cutting the most promising square in four (after Mapbox's polylabel, ISC). */
function widestSpot(reachOf: (x: number, y: number) => number, [left, top, right, bottom]: Box, precision: number): { x: number; y: number; reach: number } {
  const cell = (x: number, y: number, half: number) => {
    const reach = reachOf(x, y);
    return { x, y, half, reach, most: reach + half * Math.SQRT2 };
  };
  let best = cell((left + right) / 2, (top + bottom) / 2, 0);
  const size = Math.min(right - left, bottom - top);
  if (size <= 0) return best;
  const cells: (typeof best)[] = [];
  // Sorted with the most promising last.
  const add = (next: typeof best) => {
    if (next.most - best.reach <= precision) return;
    let [low, high] = [0, cells.length];
    while (low < high) {
      const middle = (low + high) >> 1;
      if (cells[middle]!.most < next.most) low = middle + 1;
      else high = middle;
    }
    cells.splice(low, 0, next);
  };
  for (let x = left; x < right; x += size) for (let y = top; y < bottom; y += size) add(cell(x + size / 2, y + size / 2, size / 2));
  for (let n = 0; n < 2000; n++) {
    const next = cells.pop();
    if (!next) break;
    if (next.reach > best.reach) best = next;
    if (next.most - best.reach <= precision) break;
    const half = next.half / 2;
    for (const [dx, dy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]] as const) add(cell(next.x + dx * half, next.y + dy * half, half));
  }
  return best;
}
