// How the land and streets around Chan Chan and Trujillo looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Maize, cotton and beans on the fields the canals watered, at their widest under Chimor, then wheat and sugar cane on the
  // haciendas, and bare desert wherever the water did not reach (`dry`, and the valley in the land picture).
  ages: (year) => {
    const modern = smooth(1940, 1995, year);
    return {
      tilled: between([[-1500, 0.25], [-400, 0.5], [150, 0.7], [900, 0.75], [1350, 0.95], [1475, 0.75], [1560, 0.55], [1700, 0.7], [1900, 0.9]], year),
      wild: between([[-1500, 0.3], [900, 0.1]], year),
      modern,
      marsh: 0,
      stone: 0.45 * smooth(1790, 1880, year),
      // Many streets of the towns in the desert are still sand.
      asphalt: 0.7 * smooth(1945, 1995, year),
      quays: 0,
      fresh: smooth(1940, 1990, year),
      // The Spanish city's blocks had orchards behind the houses, which filled in over the centuries.
      thin: between([[1534, 0.05], [1535, 0.5], [1620, 0.35], [1700, 0.28], [1800, 0.2], [1900, 0.05], [1930, 0]], year),
      yards: between([[1534, 0.04], [1535, 0.5], [1650, 0.4], [1800, 0.3], [1900, 0.2], [1960, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.45,
  dry: 1,
  // Flat roofs of mud on mats and cane, then of concrete; from far away the colour of the dust that settles on them.
  roofs: [[0.68, 0.6, 0.48], [0.61, 0.57, 0.51]],
} satisfies Ground;
