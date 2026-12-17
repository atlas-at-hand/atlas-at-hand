// How Kyoto's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Rice fields filled the basin from before the city, and woods covered the hills.
      tilled: smooth(400, 800, year),
      wild: 1 - smooth(500, 900, year) * 0.7,
      modern,
      marsh: 0,
      stone: 0,
      asphalt: smooth(1912, 1965, year),
      quays: smooth(1890, 1940, year) * 0.6,
      fresh: smooth(1950, 1990, year),
      // The western capital went back to fields, and the Ōnin war left Kamigyō waste for years.
      thin: between([[900, 0], [1000, 0.3], [1200, 0.2], [1466, 0.1], [1470, 0.5], [1500, 0.3], [1590, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Boards and bark, then grey tiles.
  roofs: [[0.44, 0.4, 0.36], [0.4, 0.41, 0.42]],
} satisfies Ground;
