// How the land and streets of Amarna and the valley beside it looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1945, 1995, year);
    return {
      // Grain in the basins that the flood waters, then cotton and sugar cane.
      tilled: between([[-2000, 0.7], [-1300, 0.85], [600, 0.8], [900, 0.65], [1800, 0.8], [1910, 1]], year),
      wild: between([[-2000, 0.35], [-1300, 0.2], [900, 0.3], [1900, 0.05]], year),
      modern,
      // The Nile flooded the valley each summer until the High Dam at Aswan.
      marsh: between([[-2000, 0.35], [-1300, 0.25], [1800, 0.25], [1910, 0.15], [1964, 0.1], [1970, 0]], year),
      stone: 0,
      // Many lanes of the villages are earth to this day.
      asphalt: 0.6 * smooth(1935, 1985, year),
      quays: 0,
      fresh: smooth(1940, 1990, year),
      // Sand lay between the houses of Akhetaten, which had few paved yards.
      thin: between([[-1400, 0.35], [-1300, 0.6], [600, 0.5], [1900, 0.2]], year),
      yards: 0.2,
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.85,
  dry: 1,
  // Pale limestone in nearly level beds, and a plain of sand and stones below it.
  rock: { pale: [0.78, 0.7, 0.56], dark: [0.68, 0.59, 0.45], belt: [-20_000, 20_000, 1] },
  // Roofs of earth on beams, and of concrete today.
  roofs: [[0.67, 0.56, 0.42], [0.62, 0.55, 0.46]],
} satisfies Ground;
