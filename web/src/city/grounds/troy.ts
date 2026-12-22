// How the land of Troy and its streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Wheat, barley and gardens on the plain and the terraces, more while the towns were large, and nearly all of the plain today.
      tilled: between([[-4800, 0.08], [-3000, 0.2], [-2300, 0.25], [-1400, 0.45], [-1180, 0.35], [-950, 0.15], [-500, 0.35], [100, 0.6], [300, 0.5], [600, 0.25], [1400, 0.2], [1800, 0.35], [1950, 0.6], [2000, 0.75]], year),
      // Open oak woods and scrub on the hills, cut while the towns were large.
      wild: between([[-4800, 0.55], [-3000, 0.45], [-1400, 0.25], [-950, 0.4], [100, 0.2], [700, 0.4], [1800, 0.35], [2000, 0.15]], year),
      modern,
      // Reeds on the new land behind the shore, until the plain was drained in the 20th century.
      marsh: between([[-4800, 0.7], [-1200, 0.65], [500, 0.6], [1900, 0.55], [1950, 0.3], [1980, 0.08]], year),
      // The paved ways of the citadel, then the streets of the Greek and Roman city, and the paths of the site.
      stone: between([[-2600, 0], [-2500, 0.3], [-2300, 0.1], [-1700, 0.3], [-1180, 0.25], [-950, 0], [-300, 0.2], [-200, 0.6], [450, 0.55], [700, 0], [1950, 0], [1990, 0.3]], year),
      asphalt: smooth(1960, 2000, year),
      quays: 0,
      fresh: smooth(1950, 2000, year),
      // Grass between the houses: little inside the crowded citadel, much in the villages.
      thin: between([[-4800, 0.7], [-3000, 0.3], [-1700, 0.4], [-1300, 0.2], [-1180, 0.4], [-950, 0.8], [-300, 0.4], [100, 0.2], [400, 0.4], [600, 0.8], [1900, 0.8], [2000, 0.6]], year),
      yards: 0.5,
    };
  },
  paved: [0, 0, -2, -1],
  // Hills that turn dry and yellow in summer above a green plain.
  green: 0.45,
  dry: 0.45,
  // Roofs of earth and then of pale tiles, and the red tiles of today's villages.
  roofs: [[0.67, 0.57, 0.44], [0.68, 0.46, 0.37]],
  // The plain lies below 9 metres, from north of the city to the straits.
  wetland: [6, 9, 7_000, 12_000],
  waysBelow: 9_000,
  linesBelow: 12_000,
} satisfies Ground;
