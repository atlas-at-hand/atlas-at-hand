// How Berlin's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1890, 1970, year);
    return {
      // Small Slav fields, then the clearing of the woods by the German settlers of the 13th century.
      tilled: between([[-1000, 0.2], [200, 0.3], [700, 0.15], [1150, 0.25], [1300, 0.75], [1640, 0.55], [1700, 0.8], [1900, 0.9]], year),
      wild: 1 - smooth(1150, 1350, year) * 0.55 - smooth(1700, 1850, year) * 0.2,
      modern,
      // Wet meadows in the valley of the Spree, drained from the 18th century on.
      marsh: 1 - smooth(1700, 1880, year),
      stone: between([[1230, 0], [1400, 0.15], [1680, 0.3], [1800, 0.6], [1880, 1]], year),
      asphalt: smooth(1890, 1935, year),
      quays: smooth(1840, 1900, year),
      fresh: smooth(1700, 1900, year),
      // Gardens between the houses of the young towns, and after the Thirty Years' War, which left about a third of
      // the houses empty. Cleared ruins went back to grass after 1945.
      thin: between([[1230, 0.35], [1350, 0.2], [1620, 0.15], [1640, 0.45], [1690, 0.2], [1750, 0], [1944, 0], [1948, 0.35], [1960, 0.2], [1990, 0]], year),
      // Kitchen gardens, yards and trees behind the houses, until the back houses and wings filled the lots.
      yards: between([[1230, 0.9], [1650, 0.8], [1750, 0.55], [1850, 0.25], [1890, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Fewest yards around the markets of Berlin and Cölln.
  yardsAround: [780, -150, 120, 320],
  // Roads across the fields and through the Tiergarten would show as pale lines from high up.
  waysBelow: 6_000,
  // The Landwehrkanal and the other canals are narrow: dark like deep water, so that they do not read as grass.
  canals: 1,
  roofs: [[0.58, 0.42, 0.34], [0.55, 0.48, 0.44]],
  wetland: [31.6, 32.6, 11_000, 13_000],
} satisfies Ground;
