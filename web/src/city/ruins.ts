// Walls that time broke, for ruins of every kind.

import type { Surface } from './materials';
import { dice, type Solids } from './solids';

/** Walls that fell, higher in some places than in others, along a line. Both sides show. */
export function ragged(out: Solids, points: readonly (readonly [number, number])[], low: number, high: number, surface: Surface, thick: number, seed: number, closed = true): void {
  const random = dice(seed);
  const last = closed ? points.length : points.length - 1;
  let rest = 0.4 + random() * 0.6;
  for (let i = 0; i < last; i++) {
    const [a, b] = [points[i]!, points[(i + 1) % points.length]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const parts = Math.max(1, Math.round(length / 7));
    const [nx, ny] = [((b[1] - a[1]) / length) * thick, (-(b[0] - a[0]) / length) * thick];
    for (let j = 0; j < parts; j++) {
      rest = Math.min(1, Math.max(0.12, rest + (random() - 0.5) * 0.7));
      // Gaps where a door or a whole stretch is gone.
      if (random() < 0.16) continue;
      const at = (k: number): [number, number] => [a[0] + ((b[0] - a[0]) * k) / parts, a[1] + ((b[1] - a[1]) * k) / parts];
      const [p, q] = [at(j), at(j + 1)];
      out.prism([p, [p[0] + nx, p[1] + ny], [q[0] + nx, q[1] + ny], q], low - 2, low + (high - low) * rest, surface);
    }
  }
}
