// How Baghdad's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1940, 1990, year);
    return {
      // Canals watered the plain under the caliphs. After 1258 many silted up, and the palm groves by the river were most of what was left.
      tilled: between([[700, 0.75], [900, 0.95], [1250, 0.85], [1300, 0.55], [1850, 0.5], [1960, 0.7]], year),
      wild: 0.15,
      modern,
      // The river flooded the low land each spring until the dykes and the Tharthar channel of the 1950s.
      marsh: between([[700, 0.35], [1260, 0.5], [1900, 0.5], [1960, 0.05]], year),
      stone: 0,
      asphalt: smooth(1915, 1960, year),
      quays: smooth(1935, 1975, year),
      fresh: smooth(1930, 1985, year),
      thin: between([[1250, 0], [1262, 0.5], [1450, 0.35], [1650, 0.25], [1850, 0.1], [1920, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  dry: 1,
  roofs: [[0.64, 0.54, 0.41], [0.6, 0.55, 0.48]],
} satisfies Ground;
