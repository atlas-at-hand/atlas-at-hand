// How Seoul's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1985, year);
    return {
      // Fields and rice in the valleys from the Bronze Age on, most of the low land tilled under the Joseon.
      tilled: between([[-4000, 0.05], [-1000, 0.25], [300, 0.5], [1400, 0.75], [1900, 0.85]], year),
      wild: 1 - smooth(-1500, 500, year) * 0.5 - smooth(1400, 1700, year) * 0.3,
      modern,
      // Reeds and sand on the Han's banks and islands, until the embankments of 1967 to 1986.
      marsh: between([[-4000, 0.7], [1900, 0.5], [1965, 0.4], [1986, 0]], year),
      // Yards, courts and lanes of pale sand of weathered granite, and the palace courts paved with granite. Streets
      // were of beaten earth, so less of it in the town than in the courts.
      stone: between([[1390, 0.25], [1400, 0.5], [1900, 0.55], [1940, 0.4]], year),
      asphalt: smooth(1930, 1975, year),
      quays: smooth(1967, 1986, year),
      fresh: smooth(1960, 2000, year),
      // Gardens and open ground while Hanyang was young, and after the Imjin War, when many houses had burned.
      thin: between([[1394, 0.55], [1450, 0.35], [1591, 0.25], [1592, 0.75], [1610, 0.55], [1700, 0.3], [1800, 0.2], [1900, 0.15], [1940, 0.05], [1960, 0]], year),
      // Kitchen gardens and trees in the yards of the houses, fewest along Jongno.
      yards: between([[1394, 0.9], [1900, 0.8], [1940, 0.4], [1965, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Roads across fields would show as pale lines from high up.
  waysBelow: 7_000,
  // Fewest yards around Jongno and the markets, the most from 1 km out.
  yardsAround: [-1850, 130, 250, 1000],
  // Grey tiles and brown thatch, and today's concrete.
  roofs: [[0.49, 0.47, 0.43], [0.56, 0.55, 0.53]],
  wetland: [5, 8, 11_000, 13_000],
} satisfies Ground;
