// How Paris's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      tilled: smooth(-500, 50, year) * (1 - 0.45 * smooth(300, 500, year) * (1 - smooth(900, 1150, year))),
      wild: 1 - smooth(-300, 100, year) * 0.5 - smooth(950, 1250, year) * 0.35,
      modern,
      marsh: 0,
      stone: between([[-50, 0], [60, 0.7], [250, 0.8], [400, 0.35], [900, 0.15], [1185, 0.3], [1300, 0.5], [1700, 0.8], [1850, 1]], year),
      asphalt: smooth(1900, 1940, year),
      quays: smooth(1750, 1850, year),
      fresh: smooth(1780, 1890, year),
      thin: between([[290, 0], [350, 0.4], [900, 0.6], [1100, 0.2], [1200, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.55, 0.43, 0.35], [0.57, 0.57, 0.57]],
} satisfies Ground;
