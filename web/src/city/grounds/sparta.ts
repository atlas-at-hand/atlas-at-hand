// How the valley of Sparta and its streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1935, 1990, year);
    return {
      // Grain and olives under the palaces, the wide fields that helots worked, pasture in the Middle Ages, and orange and olive groves today.
      tilled: between([[-2000, 0.15], [-1350, 0.38], [-1150, 0.12], [-750, 0.3], [-500, 0.6], [150, 0.6], [400, 0.42], [700, 0.15], [1000, 0.38], [1350, 0.42], [1700, 0.5], [1830, 0.45], [1900, 0.6], [1985, 0.8]], year),
      // Oak woods and scrub on the hills. The forests of Taygetos are trees of their own.
      wild: between([[-2000, 0.62], [-1300, 0.42], [-1000, 0.55], [-450, 0.3], [150, 0.3], [700, 0.5], [1300, 0.36], [1800, 0.28], [2000, 0.24]], year),
      modern,
      // Limnai, one of the villages, means lakes: wet ground by the Eurotas, drained before Strabo wrote.
      marsh: between([[-2000, 0.5], [-600, 0.45], [-200, 0.2], [100, 0.1], [700, 0.35], [1800, 0.3], [1960, 0.08]], year),
      // Lanes of earth in the villages, some stone in the Roman town and in Mystras.
      stone: between([[-300, 0], [-20, 0.12], [150, 0.34], [420, 0.25], [650, 0.08], [1000, 0.2], [1300, 0.4], [1825, 0.4], [1840, 0.12], [1935, 0.35]], year),
      asphalt: smooth(1932, 1970, year),
      quays: 0,
      fresh: Math.max(modern, 1 - smooth(-250, 100, year)),
      // Gardens and fields between the houses of the five villages.
      thin: between([[-2000, 0.75], [-1300, 0.55], [-900, 0.85], [-300, 0.8], [0, 0.6], [150, 0.5], [450, 0.65], [700, 0.85], [1000, 0.6], [1350, 0.45], [1825, 0.5], [1840, 0.75], [1930, 0.55], [1975, 0.35]], year),
      yards: 0.6,
    };
  },
  paved: [0, 0, -2, -1],
  // South of the town, so that gardens show between its blocks of flats.
  denseAround: [0, -1200],
  // A green valley between dry hills.
  green: 0.55,
  roofs: [[0.68, 0.46, 0.34], [0.7, 0.47, 0.36]],
  // The bare ridge of Taygetos above its firs.
  crags: [1350, 1950],
  waysBelow: 9_000,
  linesBelow: 14_000,
} satisfies Ground;
