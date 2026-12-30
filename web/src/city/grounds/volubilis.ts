// How the land of Volubilis and its streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1940, 2000, year);
    return {
      // Wheat on the plain of the Khoumane and the Rdom, most under Rome and in our time, and pasture between.
      tilled: between([[-299, 0.35], [40, 0.5], [200, 0.72], [285, 0.6], [450, 0.25], [700, 0.35], [900, 0.35], [1300, 0.3], [1700, 0.42], [1900, 0.55], [1960, 0.72], [2000, 0.78]], year),
      // Holm oak, lentisk and dwarf palm on the slopes that nobody ploughs.
      wild: between([[-299, 0.55], [200, 0.3], [450, 0.5], [900, 0.5], [1700, 0.4], [1900, 0.32], [2000, 0.3]], year),
      modern,
      marsh: 0,
      // The paved streets of the Roman town, and the lanes of Moulay Idriss.
      stone: between([[-299, 0.05], [44, 0.2], [170, 0.65], [420, 0.4], [600, 0.12], [1300, 0.12], [1800, 0.3], [1960, 0.35]], year),
      asphalt: smooth(1935, 1980, year),
      quays: 0,
      fresh: smooth(1950, 2000, year),
      thin: between([[-299, 0.5], [40, 0.3], [170, 0.12], [285, 0.25], [425, 0.8], [560, 0.6], [789, 0.45], [900, 0.7], [1700, 0.5], [1900, 0.3], [2000, 0.2]], year),
      yards: between([[-299, 0.5], [200, 0.3], [600, 0.6], [1900, 0.45], [2000, 0.3]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // Green after the winter rains, yellow by the summer.
  green: 0.24,
  banks: 0,
  roofs: [[0.72, 0.63, 0.5], [0.8, 0.76, 0.7]],
  waysBelow: 7_000,
  linesBelow: 9_000,
} satisfies Ground;
