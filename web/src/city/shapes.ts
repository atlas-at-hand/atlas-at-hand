// Everything of a city but its houses, as triangles: landmarks, walls, bridges, aqueducts and streets.

import { addLandmark, addLine } from './landmarks';
import type { CityIndex, Way } from './model';
import { SOLID_STRIDE, Solids } from './solids';
import { MOST_CORNERS } from './tiles';

/** A run of corners that belongs together: one landmark, or one wall, bridge or aqueduct. */
export interface Run {
  first: number;
  count: number;
  from: number;
  to: number;
  /** Its middle and how far it reaches from there, in metres. */
  x: number;
  y: number;
  z: number;
  reach: number;
  landmark: string | null;
  /** A wall, a bank, a bridge or an aqueduct along a line, which `linesBelow` can hide from high up. */
  along?: boolean;
}

export interface CityShapes {
  index: CityIndex;
  solids: ArrayBuffer;
  runs: Run[];
  ways: { corners: ArrayBuffer; triangles: Uint16Array<ArrayBuffer>; parts: WayPart[] };
}

/** Streets whose corners 16-bit indices reach: their first corner, and their first triangle corner and how many. */
export interface WayPart {
  first: number;
  start: number;
  count: number;
}

export const WAY_STRIDE = 24;

/** Streets as strips with a left and a right edge, cut so that they can follow the ground. A part ends before it has more than `most` corners. */
export function strips(ways: readonly Way[], step = 30, most = MOST_CORNERS): CityShapes['ways'] {
  const SURFACES = ['stone', 'earth', 'asphalt', 'rail'];
  const rows: number[][] = [];
  const triangles: number[] = [];
  const parts: WayPart[] = [];
  const close = () => {
    const last = parts.at(-1);
    if (last) last.count = triangles.length - last.start;
  };
  for (const { from, to, width, surface, points } of ways) {
    const fine: [number, number][] = [];
    points.forEach((p, i) => {
      const next = points[i + 1];
      const pieces = next ? Math.max(1, Math.ceil(Math.hypot(next[0] - p[0], next[1] - p[1]) / step)) : 1;
      for (let j = 0; j < pieces; j++) fine.push(next ? [p[0] + ((next[0] - p[0]) * j) / pieces, p[1] + ((next[1] - p[1]) * j) / pieces] : p);
    });
    if (fine.length * 2 > most) throw new Error('a street has too many corners');
    if (!parts.length || rows.length - parts.at(-1)!.first + fine.length * 2 > most) {
      close();
      parts.push({ first: rows.length, start: triangles.length, count: 0 });
    }
    const first = parts.at(-1)!.first;
    let along = 0;
    fine.forEach((p, i) => {
      const [a, b] = [fine[i - 1] ?? p, fine[i + 1] ?? p];
      const length = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const [nx, ny] = [((b[1] - a[1]) / length) * (width / 2), (-(b[0] - a[0]) / length) * (width / 2)];
      if (i > 0) {
        along += Math.hypot(p[0] - a[0], p[1] - a[1]);
        const n = rows.length - first;
        triangles.push(n - 2, n - 1, n + 1, n - 2, n + 1, n);
      }
      for (const side of [1, -1]) rows.push([p[0] + nx * side, p[1] + ny * side, side, along, from, to, SURFACES.indexOf(surface), width]);
    });
  }
  const view = new DataView(new ArrayBuffer(rows.length * WAY_STRIDE));
  rows.forEach((row, i) => row.forEach((n, j) => (j < 4 ? view.setFloat32(i * WAY_STRIDE + j * 4, n, true) : view.setInt16(i * WAY_STRIDE + 16 + (j - 4) * 2, n, true))));
  close();
  return { corners: view.buffer as ArrayBuffer, triangles: new Uint16Array(triangles), parts };
}

export function shapes(index: CityIndex): CityShapes {
  const out = new Solids();
  const runs: Run[] = [];
  const run = (landmark: string | null, spans: { from: number; to: number }[], add: () => void, along = false) => {
    const first = out.count;
    add();
    const count = out.count - first;
    if (count === 0) return;
    const [x0, y0, x1, y1] = out.bounds(first);
    runs.push({
      first, count, landmark, x: (x0 + x1) / 2, y: (y0 + y1) / 2, z: out.middle(first), reach: Math.hypot(x1 - x0, y1 - y0) / 2,
      from: Math.min(...spans.map((s) => s.from)), to: Math.max(...spans.map((s) => s.to)), ...(along ? { along } : {}),
    });
  };
  for (const landmark of index.landmarks) run(landmark.id, landmark.phases, () => addLandmark(out, landmark));
  for (const small of index.minor ?? []) run(null, small.phases, () => addLandmark(out, small));
  for (const line of index.lines) run(null, [line], () => addLine(out, line), true);
  if (out.count * SOLID_STRIDE > 2 ** 30) throw new Error('the landmarks are too large');
  return { index, solids: out.done(), runs, ways: strips(index.ways) };
}
