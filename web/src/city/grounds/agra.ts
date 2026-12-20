// How Agra's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      tilled: between([[-1000, 0.45], [-300, 0.6], [1200, 0.75], [1900, 0.85]], year),
      // Thorny scrub and sand on the bluffs along the river, cleared for fields and gardens.
      wild: 1 - smooth(-1000, 1600, year) * 0.5,
      modern,
      marsh: 0,
      stone: between([[1500, 0], [1570, 0.2], [1650, 0.35], [1760, 0.25], [1900, 0.35]], year),
      asphalt: smooth(1915, 1970, year),
      quays: 0,
      fresh: smooth(1930, 1990, year),
      // The years after the court left and the wars of the 18th century.
      thin: between([[1500, 0], [1640, 0], [1700, 0.2], [1780, 0.35], [1830, 0.15], [1950, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.5,
  roofs: [[0.66, 0.57, 0.47], [0.62, 0.58, 0.53]],
} satisfies Ground;
