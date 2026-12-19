// How Quito's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Maize, beans and potatoes on the valley floor and up the slopes, páramo grass on the mountain, few trees until
  // eucalyptus was planted on the hills from the 1870s (the trees in the tiles).
  ages: (year) => {
    const modern = smooth(1940, 1990, year);
    return {
      tilled: between([[-1500, 0.5], [1000, 0.6], [1490, 0.75], [1540, 0.6], [1700, 0.7], [1900, 0.7]], year),
      wild: 0.2,
      modern,
      marsh: 0,
      // The Spanish town's streets were cobbled, and the old town keeps its stones.
      stone: between([[1480, 0.05], [1500, 0.5], [1534, 0.4], [1560, 0.3], [1700, 0.6], [1900, 0.7]], year),
      asphalt: smooth(1940, 1985, year),
      quays: 0,
      fresh: smooth(1950, 1990, year),
      // Farms with fields between them before the Inca, and gardens between the compounds of the Inca town. The fire of
      // 1534 left the town empty until the Spanish built over it.
      thin: between([[-1500, 0.7], [1480, 0.6], [1500, 0.35], [1533, 0.35], [1536, 0.6], [1580, 0.25], [1650, 0.05]], year),
      // Gardens inside the compounds and behind the houses of the outer quarters.
      yards: between([[1300, 0.4], [1490, 0.5], [1534, 0.5], [1600, 0.3], [1900, 0.25], [1970, 0]], year),
    };
  },
  paved: [0, 0, 700, 1300],
  green: 0.15,
  slopes: 1,
  // Thatch, then red tiles.
  roofs: [[0.56, 0.48, 0.37], [0.53, 0.45, 0.39]],
} satisfies Ground;
