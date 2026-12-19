// How Gyeongju's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1990, year);
    return {
      // Rice and fields on the plain from the Bronze Age, most of it tilled by the Silla; woods on Namsan and the hills.
      tilled: between([[-100, 0.3], [400, 0.5], [700, 0.7], [1400, 0.75], [1900, 0.85]], year),
      wild: 1 - smooth(-100, 600, year) * 0.45 - smooth(1400, 1800, year) * 0.25,
      modern,
      // Gravel and reeds in the wide beds of the Hyeongsan and the Bukcheon, until their banks were walled.
      marsh: between([[-100, 0.5], [1900, 0.45], [1960, 0.3], [1990, 0]], year),
      // Yards and lanes of pale sand of weathered granite, and the courts of the palaces and temples.
      stone: between([[500, 0.25], [700, 0.45], [935, 0.45], [1000, 0.25], [1900, 0.25], [1950, 0.15]], year),
      asphalt: smooth(1935, 1980, year),
      quays: smooth(1960, 1995, year),
      fresh: smooth(1965, 2000, year),
      // Gardens and fields among the houses while the city grew, and once it had emptied after 935.
      thin: between([[-100, 0.7], [500, 0.5], [700, 0.25], [900, 0.15], [935, 0.2], [1000, 0.5], [1200, 0.6], [1400, 0.4], [1700, 0.3], [1900, 0.2], [1960, 0]], year),
      // Kitchen gardens and trees in the yards of the houses.
      yards: between([[-100, 0.9], [700, 0.8], [1400, 0.85], [1900, 0.8], [1950, 0.5], [1975, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  waysBelow: 7_000,
  yardsAround: [-1900, 1600, 300, 1200],
  // Grey tiles and brown thatch, and today's concrete.
  roofs: [[0.49, 0.47, 0.43], [0.56, 0.55, 0.53]],
} satisfies Ground;
