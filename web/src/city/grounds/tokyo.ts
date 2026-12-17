// How Tokyo's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1975, year);
    return {
      // Rice in the low land from the Yayoi period on, and fields and woods on the plateau.
      tilled: smooth(-300, 700, year) * 0.8 + smooth(1600, 1700, year) * 0.2,
      wild: 1 - smooth(-300, 800, year) * 0.5 - smooth(1600, 1750, year) * 0.3,
      modern,
      // Reeds on the delta east of the Sumida, until it was drained for rice and later for houses.
      marsh: between([[-1000, 1], [700, 0.8], [1600, 0.55], [1700, 0.2], [1900, 0]], year),
      // Edo's streets were of beaten earth.
      stone: smooth(1870, 1925, year) * 0.6,
      asphalt: smooth(1920, 1965, year),
      quays: smooth(1600, 1700, year) * 0.6 + smooth(1900, 1935, year) * 0.4,
      fresh: smooth(1950, 2000, year),
      thin: 0,
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.40, 0.41, 0.43], [0.62, 0.61, 0.60]],
  wetland: [3, 4.5, 11_000, 13_000],
} satisfies Ground;
