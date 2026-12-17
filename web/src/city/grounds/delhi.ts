// How Delhi's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      tilled: between([[-1000, 0.4], [-300, 0.6], [1200, 0.75], [1900, 0.85]], year),
      // Thorny woods on the Ridge and along the river, cut back as the cities grew.
      wild: 1 - smooth(-1000, 1400, year) * 0.55,
      modern,
      marsh: 0,
      stone: between([[1050, 0], [1200, 0.12], [1350, 0.2], [1650, 0.35], [1900, 0.4]], year),
      asphalt: smooth(1915, 1965, year),
      quays: 0,
      fresh: smooth(1930, 1990, year),
      thin: between([[1300, 0], [1420, 0.35], [1550, 0.2], [1650, 0.05], [1760, 0.3], [1830, 0.1], [1950, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.55,
  roofs: [[0.66, 0.57, 0.47], [0.62, 0.58, 0.53]],
} satisfies Ground;
