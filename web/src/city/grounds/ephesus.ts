// How the land of Ephesus and its streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Small fields by the lagoon, then the farms of a great city, and nearly all of the silted plain today.
      tilled: between([[-6700, 0.08], [-2900, 0.15], [-1000, 0.2], [-500, 0.35], [100, 0.65], [500, 0.55], [700, 0.25], [1350, 0.35], [1600, 0.2], [1900, 0.4], [1950, 0.65], [2000, 0.75]], year),
      // Oak woods and scrub on the hills, cut for the city's stoves and ships.
      wild: between([[-6700, 0.6], [-2900, 0.5], [-1000, 0.45], [100, 0.2], [500, 0.25], [900, 0.45], [1900, 0.35], [2000, 0.3]], year),
      modern,
      // Reeds on the new land behind the shore, until the plain was drained in the 20th century.
      marsh: between([[-6700, 0.6], [-300, 0.6], [100, 0.5], [600, 0.65], [1900, 0.6], [1940, 0.35], [1980, 0.08]], year),
      // The marble streets of the Greek and Roman city, and the paths of the site.
      stone: between([[-600, 0], [-280, 0.4], [50, 0.75], [600, 0.7], [900, 0.3], [1400, 0.2], [1900, 0.15], [1960, 0.4]], year),
      asphalt: smooth(1950, 1990, year),
      quays: between([[-290, 0], [-200, 0.7], [600, 0.6], [900, 0]], year),
      fresh: smooth(1950, 2000, year),
      thin: between([[-6700, 0.7], [-1000, 0.6], [-280, 0.4], [100, 0.15], [500, 0.3], [700, 0.6], [1350, 0.45], [1700, 0.8], [1950, 0.6], [2000, 0.45]], year),
      yards: 0.5,
    };
  },
  paved: [0, 0, -2, -1],
  // Hills that turn dry and yellow in summer above a green plain.
  green: 0.5,
  dry: 0.4,
  // Roofs of earth in the villages and red tiles in the city.
  roofs: [[0.68, 0.44, 0.33], [0.7, 0.43, 0.33]],
  // The plain lies below 6 metres, from the city to the coast.
  wetland: [5, 9, 8_000, 13_000],
  waysBelow: 9_000,
  linesBelow: 12_000,
} satisfies Ground;
