// How Rome's land and streets looked in a year (ages.ts).

import { type Ground, smooth, TILED } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1990, year);
    return {
      tilled: smooth(-600, -300, year) * (1 - 0.55 * smooth(450, 700, year) * (1 - smooth(1450, 1750, year))),
      wild: 1 - smooth(-500, -100, year) * 0.8,
      modern,
      marsh: 1 - smooth(-640, -520, year),
      stone: smooth(-350, -100, year) * (1 - 0.6 * smooth(500, 700, year) * (1 - smooth(1400, 1600, year))),
      asphalt: smooth(1900, 1950, year),
      quays: smooth(1880, 1900, year),
      fresh: Math.max(modern, 1 - smooth(-400, -100, year)),
      thin: 0,
    };
  },
  paved: [-700, 400, 900, 2200],
  green: 0,
  roofs: TILED,
} satisfies Ground;
