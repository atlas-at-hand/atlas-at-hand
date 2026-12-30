// How the land of Pergamon and its streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // The plain of the Kaikos fed the kings' city, turned to pasture after it, and is all fields today.
      tilled: between([[-800, 0.25], [-400, 0.4], [-200, 0.6], [120, 0.72], [500, 0.5], [750, 0.22], [1150, 0.3], [1500, 0.35], [1850, 0.5], [1950, 0.7], [2000, 0.78]], year),
      // Oak woods and scrub on the hills, cut while the city was large.
      wild: between([[-800, 0.6], [-300, 0.45], [100, 0.22], [500, 0.28], [900, 0.5], [1500, 0.4], [1900, 0.32], [2000, 0.35]], year),
      modern,
      // Wet meadows along the Kaikos until the 20th century drained them.
      marsh: between([[-800, 0.35], [100, 0.2], [700, 0.35], [1900, 0.3], [1950, 0.12], [1980, 0.02]], year),
      // The paved streets of the Greek and Roman city, and the paths of the site.
      stone: between([[-400, 0.05], [-180, 0.5], [130, 0.75], [600, 0.5], [900, 0.2], [1400, 0.25], [1900, 0.45], [1960, 0.35]], year),
      asphalt: smooth(1945, 1985, year),
      quays: 0,
      fresh: smooth(1950, 2000, year),
      thin: between([[-800, 0.7], [-280, 0.4], [120, 0.15], [500, 0.35], [750, 0.65], [1250, 0.45], [1700, 0.55], [1950, 0.5], [2000, 0.4]], year),
      yards: 0.5,
    };
  },
  paved: [0, 0, -2, -1],
  // Hills of dark volcanic rock under grass that turns yellow in summer, above a green plain.
  green: 0.3,
  roofs: [[0.68, 0.44, 0.33], [0.7, 0.43, 0.33]],
  // The lowest part of the plain, along the Kaikos.
  wetland: [27, 33, 9_000, 13_000],
  waysBelow: 9_000,
  linesBelow: 12_000,
} satisfies Ground;
