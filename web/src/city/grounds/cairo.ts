// How Cairo's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1990, year);
    return {
      tilled: between([[-2700, 0.55], [-1500, 0.8], [0, 1]], year),
      wild: 1 - smooth(-2700, 0, year) * 0.9,
      modern,
      marsh: 1 - 0.8 * smooth(-2400, -300, year) - 0.2 * smooth(600, 1300, year),
      stone: 0,
      asphalt: smooth(1900, 1955, year),
      quays: smooth(1865, 1910, year),
      fresh: smooth(1900, 1980, year),
      thin: 0,
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  dry: 1,
  roofs: [[0.66, 0.55, 0.41], [0.58, 0.51, 0.43]],
} satisfies Ground;
