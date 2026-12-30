// A wave of the sea that runs towards a coast, as those of an earthquake or a volcano. Drawn to scale over the map.

import type { Ground } from './fireAndFloats';

type Spot = Ground['spot'];

/** The crest, and the lower waves behind it: pixels back, width in pixels and strength. */
const CRESTS = [[0, 4.5, 1], [9, 2.6, 0.6], [18, 1.6, 0.35]] as const;
const POINTS = 24;

/** The line of a crest from its left end to its right. Its middle runs ahead of its ends by the depth of the ground. */
export function crestOf({ spot, right, ahead, half }: Ground, back = 0): Spot[] {
  const long = Math.hypot(ahead.x, ahead.y);
  return Array.from({ length: POINTS + 1 }, (_, i) => {
    const across = (i / POINTS) * 2 - 1;
    const along = (1 - 2 * across * across) * half[1] - (long > 0 ? back / long : 0);
    return { x: spot.x + right.x * across * half[0] + ahead.x * along, y: spot.y + right.y * across * half[0] + ahead.y * along };
  });
}

/** White crests over a dark edge, so that they show on the sea and on the land. `strength` is less than 1 once the wave has broken. */
export function drawWave(context: CanvasRenderingContext2D, ground: Ground, strength: number): void {
  context.save();
  context.lineCap = context.lineJoin = 'round';
  for (const [back, width, part] of [...CRESTS].reverse()) {
    const crest = crestOf(ground, back);
    for (const [colour, more] of [['#0b3a5c', 3], ['#f4fbff', 0]] as const) {
      context.globalAlpha = strength * part;
      context.strokeStyle = colour;
      context.lineWidth = width + more;
      context.beginPath();
      crest.forEach(({ x, y }, i) => (i ? context.lineTo(x, y) : context.moveTo(x, y)));
      context.stroke();
    }
  }
  context.restore();
}
