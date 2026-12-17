// How Damascus's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1925, 1990, year);
    return {
      // The Barada's canals water the Ghouta, fields among orchards, more of it tilled as the canals grew.
      tilled: between([[-1000, 0.35], [0, 0.45], [700, 0.5], [1401, 0.4], [1500, 0.5]], year),
      // Orchards, drawn as wood: the Ghouta was famous for them.
      wild: 0.75,
      modern,
      marsh: 0,
      // Paved streets under Rome, earth again after, and stone in the old city from the 1880s.
      stone: between([[-60, 0], [100, 0.5], [700, 0.3], [1300, 0.2], [1880, 0.5]], year),
      asphalt: smooth(1925, 1965, year),
      quays: smooth(1950, 1980, year),
      fresh: smooth(1930, 1990, year),
      thin: between([[700, 0], [760, 0.35], [900, 0.2], [1150, 0], [1395, 0], [1405, 0.4], [1500, 0.1], [1600, 0]], year),
      yards: 0.5,
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.9,
  dry: 1,
  banks: 0,
  canals: 1,
  roofs: [[0.66, 0.58, 0.47], [0.62, 0.6, 0.55]],
} satisfies Ground;
