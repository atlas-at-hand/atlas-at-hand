// How Mexico City's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Maize on the shores and on the chinampas in the lake, oak and pine on the hills until they were cut, and the bed of
  // the drained lake, which `dry` draws as bare salty ground until the city covers it.
  ages: (year) => {
    const modern = smooth(1930, 1990, year);
    return {
      tilled: between([[-1200, 0.35], [1200, 0.55], [1450, 0.9], [1550, 0.75], [1700, 0.85]], year),
      wild: 1 - 0.5 * smooth(-1200, 1450, year) - 0.35 * smooth(1530, 1880, year),
      modern,
      marsh: 0,
      stone: 0.8 * smooth(1785, 1805, year),
      asphalt: smooth(1905, 1960, year),
      quays: 0,
      fresh: smooth(1900, 1980, year),
      thin: 0,
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.7,
  dry: 1,
  roofs: [[0.78, 0.74, 0.64], [0.6, 0.57, 0.53]],
} satisfies Ground;
