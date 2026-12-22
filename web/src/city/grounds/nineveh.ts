// How the land and streets of Nineveh and Mosul looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1935, 1990, year);
    return {
      // Wheat and barley on the winter rain, and most of it under the kings of Assyria, who settled the plain. Then herds took much of it.
      tilled: between([[-6000, 0.1], [-4000, 0.35], [-2500, 0.45], [-1300, 0.6], [-880, 0.8], [-690, 0.95], [-612, 0.9], [-590, 0.4], [100, 0.6], [600, 0.6], [900, 0.7], [1200, 0.7], [1300, 0.4], [1870, 0.45], [1950, 0.7], [1970, 0.75]], year),
      wild: between([[-6000, 0.45], [-690, 0.12], [600, 0.2], [1800, 0.2]], year),
      modern,
      // The Tigris flooded its low islands each spring until the dam of 1986.
      marsh: between([[-6000, 0.35], [300, 0.35], [1980, 0.25], [1990, 0.05]], year),
      // Slabs on the royal road.
      stone: between([[-705, 0], [-690, 0.35], [-612, 0.3], [-600, 0]], year),
      asphalt: smooth(1920, 1965, year),
      quays: between([[-705, 0], [-690, 0.6], [-612, 0.5], [-590, 0], [1950, 0], [1985, 0.6]], year),
      fresh: smooth(1930, 1985, year),
      // Dusty ground between the houses while the city lay half empty, and in the ruins of 2017.
      thin: between([[-6000, 0.6], [-3300, 0.3], [-2500, 0.45], [-1300, 0.35], [-690, 0.1], [-612, 0.2], [-600, 0.8], [-300, 0.7], [100, 0.4], [600, 0.6], [900, 0.25], [1200, 0.15], [1265, 0.6], [1700, 0.3], [1900, 0.2], [1960, 0.1], [2015, 0.1], [2018, 0.35], [2026, 0.2]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.95,
  dry: 0.62,
  // Roofs of earth on poplar beams, and of concrete today.
  roofs: [[0.67, 0.6, 0.48], [0.63, 0.6, 0.53]],
} satisfies Ground;
