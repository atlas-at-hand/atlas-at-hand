// How Lima's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Maize, cotton and beans on the fields the canals watered, then sugar cane and alfalfa on the haciendas, and bare
  // desert wherever the water did not reach (`dry`, and the valley in the land picture).
  ages: (year) => {
    const modern = smooth(1930, 1990, year);
    return {
      tilled: between([[-1800, 0.35], [200, 0.55], [1100, 0.7], [1470, 0.8], [1560, 0.6], [1700, 0.8], [1900, 0.85]], year),
      wild: 0.1,
      modern,
      marsh: 0,
      stone: 0.5 * smooth(1780, 1850, year),
      asphalt: smooth(1920, 1965, year),
      quays: smooth(1900, 1960, year),
      fresh: smooth(1930, 1990, year),
      // The Spanish city's blocks had orchards behind the houses, which filled in over the centuries.
      thin: between([[1535, 0.5], [1600, 0.3], [1700, 0.2], [1800, 0.12], [1900, 0]], year),
      yards: between([[1535, 0.5], [1650, 0.35], [1800, 0.25], [1900, 0.15], [1960, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.45,
  dry: 1,
  // Flat roofs of mud on mats and cane, then of concrete; from far away the colour of the dust that settles on them.
  roofs: [[0.66, 0.6, 0.5], [0.6, 0.57, 0.52]],
} satisfies Ground;
