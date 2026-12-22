// How Varanasi's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2005, year);
    return {
      tilled: between([[-1000, 0.5], [-300, 0.7], [600, 0.8], [1900, 0.9]], year),
      // The Forest of Bliss: groves and thickets between the villages and the lakes, most of them cleared by the 18th century.
      wild: between([[-1000, 0.65], [-300, 0.45], [600, 0.38], [1194, 0.35], [1700, 0.25], [1900, 0.12]], year),
      modern,
      marsh: 0,
      stone: between([[-600, 0], [300, 0.15], [1100, 0.3], [1200, 0.15], [1600, 0.3], [1800, 0.6], [1900, 0.7]], year),
      asphalt: smooth(1915, 1975, year),
      quays: 0,
      fresh: smooth(1950, 2000, year),
      // The years after the sack of 1194.
      thin: between([[1193, 0.05], [1194, 0.4], [1300, 0.3], [1450, 0.12], [1700, 0.05], [1800, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.8,
  // Only the bank across the river, which the picture of the land leaves out of the valley, is drawn as sand (river.py).
  dry: 1,
  banks: 0.6,
  // Mud and tiles, then concrete.
  roofs: [[0.58, 0.49, 0.40], [0.63, 0.59, 0.54]],
} satisfies Ground;
