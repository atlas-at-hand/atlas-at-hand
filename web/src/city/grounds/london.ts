// How London's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1860, 1960, year);
    return {
      tilled: smooth(-900, -100, year) * (1 - 0.45 * smooth(400, 600, year) * (1 - smooth(800, 1086, year))),
      wild: 1 - smooth(-500, 100, year) * 0.35 - smooth(900, 1300, year) * 0.5,
      modern,
      // Walls along the river and drains made meadows of it from the Middle Ages on.
      marsh: between([[1000, 1], [1300, 0.7], [1600, 0.4], [1800, 0.15], [1850, 0]], year),
      stone: between([[50, 0], [120, 0.6], [250, 0.6], [420, 0.2], [886, 0.05], [1100, 0.2], [1300, 0.35], [1660, 0.5], [1770, 0.85], [1850, 1]], year),
      asphalt: smooth(1900, 1940, year),
      quays: smooth(1450, 1870, year),
      fresh: smooth(1667, 1850, year),
      thin: between([[200, 0], [300, 0.3], [410, 0.6], [900, 0.7], [1000, 0.4], [1100, 0.1], [1200, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.53, 0.41, 0.34], [0.50, 0.47, 0.45]],
  wetland: [3, 5, 11_000, 13_000],
} satisfies Ground;
