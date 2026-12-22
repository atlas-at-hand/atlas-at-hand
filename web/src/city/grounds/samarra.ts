// How the land and streets of Samarra looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1940, 1990, year);
    return {
      // Fields and palms on the watered strip by the Tigris. The caliphs' canals and gardens reached furthest, and pumps brought much of it back.
      tilled: between([[-5500, 0.15], [-2900, 0.25], [-690, 0.3], [500, 0.4], [600, 0.6], [836, 0.6], [861, 0.8], [900, 0.6], [1250, 0.45], [1320, 0.3], [1900, 0.3], [1960, 0.6]], year),
      wild: 0.2,
      modern,
      // The river flooded its low islands each spring until the barrage of 1956.
      marsh: between([[-5500, 0.45], [600, 0.35], [836, 0.2], [900, 0.35], [1950, 0.4], [1960, 0.05]], year),
      stone: 0,
      asphalt: smooth(1925, 1965, year) * 0.6,
      quays: smooth(1950, 1990, year),
      fresh: smooth(1930, 1985, year),
      // Dust between the walls of the city that was left.
      thin: between([[836, 0], [870, 0], [892, 0.35], [940, 0.7], [1300, 0.6], [1900, 0.2], [1960, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.9,
  dry: 1,
  // Roofs of earth on palm beams, and of concrete today.
  roofs: [[0.68, 0.58, 0.44], [0.64, 0.58, 0.49]],
} satisfies Ground;
