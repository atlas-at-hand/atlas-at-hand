// How the land and streets of Palmyra looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1932, 1990, year);
    return {
      // Grain and vegetables on the watered land of the oasis, most in the days of the caravans. After 1994, when the spring
      // ran dry, and in the war many plots were left.
      tilled: between([[-2500, 0.15], [-300, 0.25], [150, 0.5], [270, 0.5], [400, 0.35], [720, 0.4], [1000, 0.2], [1300, 0.3], [1500, 0.2], [1900, 0.3], [1980, 0.45], [1996, 0.3], [2014, 0.3], [2017, 0.15], [2025, 0.2]], year),
      // Gardens of olives and pomegranates under the palms, drawn as wood.
      wild: 0.5,
      modern,
      marsh: 0,
      // The great street was never paved, only its walks and the courts of the temples.
      stone: between([[30, 0], [180, 0.25], [270, 0.3], [600, 0.12], [750, 0]], year),
      asphalt: smooth(1935, 1970, year),
      quays: 0,
      fresh: smooth(1940, 1995, year),
      // Dusty ground between the houses: when half of the city lay empty after 273, over its ruins, and in the war.
      thin: between([[-2500, 0.6], [0, 0.4], [150, 0.1], [272, 0.05], [275, 0.7], [400, 0.5], [720, 0.45], [800, 0.75], [1932, 0.6], [1970, 0.3], [2014, 0.2], [2017, 0.5]], year),
      yards: 0.5,
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.7,
  dry: 1,
  banks: 0,
  canals: 1,
  // Flat roofs of earth, and of concrete today.
  roofs: [[0.74, 0.64, 0.49], [0.68, 0.63, 0.55]],
} satisfies Ground;
