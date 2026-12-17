// How Constantinople's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth, TILED } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1990, year);
    return {
      tilled: smooth(-600, -200, year) * (1 - 0.4 * smooth(600, 700, year) * (1 - smooth(850, 1000, year))),
      wild: 1 - smooth(-500, 300, year) * 0.7,
      modern,
      marsh: 0,
      stone: between([[-400, 0], [200, 0.6], [330, 1], [600, 1], [750, 0.5], [1000, 0.75], [1200, 0.75], [1300, 0.35], [1450, 0.2], [1600, 0.45], [1850, 0.6]], year),
      asphalt: smooth(1925, 1965, year),
      quays: smooth(1890, 1960, year),
      fresh: Math.max(modern, 1 - smooth(-300, 100, year)),
      thin: between([[560, 0], [700, 0.75], [850, 0.7], [1050, 0.25], [1180, 0.15], [1230, 0.6], [1350, 0.75], [1450, 1], [1480, 0.7], [1560, 0.2], [1700, 0.1], [1900, 0]], year),
    };
  },
  // Nowhere.
  paved: [0, 0, -2, -1],
  green: 0.5,
  roofs: TILED,
} satisfies Ground;
