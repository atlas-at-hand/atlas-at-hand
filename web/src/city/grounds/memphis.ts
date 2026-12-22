// How the land and streets of Memphis and its cemeteries looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1940, 1995, year);
    return {
      // Grain on the plain that the flood waters, more of it as the kings dug basins.
      tilled: between([[-3100, 0.45], [-2500, 0.6], [-2100, 0.5], [-1800, 0.7], [-1300, 0.9], [600, 0.8], [900, 0.65], [1800, 0.8], [1910, 1]], year),
      wild: between([[-3100, 0.7], [-1500, 0.2], [900, 0.3], [1900, 0.05]], year),
      modern,
      // The Nile flooded the plain each summer until the High Dam at Aswan.
      marsh: between([[-3100, 0.7], [-2100, 0.35], [-1400, 0.2], [1800, 0.25], [1910, 0.15], [1964, 0.1], [1970, 0]], year),
      stone: 0,
      asphalt: smooth(1915, 1960, year),
      quays: smooth(1890, 1935, year),
      fresh: smooth(1930, 1985, year),
      // Rubble between the houses once the city had shrunk into its ruins.
      thin: between([[-600, 0], [100, 0.15], [400, 0.4], [700, 0.6], [1300, 0.45], [1900, 0.1]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.9,
  dry: 1,
  // Roofs of earth on palm beams, and of concrete today.
  roofs: [[0.67, 0.56, 0.42], [0.62, 0.55, 0.46]],
} satisfies Ground;
