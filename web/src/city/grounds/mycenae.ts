// How the plain of Argos and its streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1985, year);
    return {
      // Grain, olives and vines, most under the palaces and in the Greek and Roman centuries, and orange groves over the whole plain today.
      tilled: between([[-6000, 0.1], [-2500, 0.35], [-2100, 0.25], [-1350, 0.6], [-1200, 0.55], [-1050, 0.25], [-600, 0.55], [150, 0.65], [500, 0.4], [700, 0.25], [1300, 0.4], [1800, 0.45], [1900, 0.6], [1985, 0.85]], year),
      // Oak woods and scrub on the hills, cut under the palaces and again later.
      wild: between([[-6000, 0.65], [-2500, 0.5], [-1300, 0.25], [-1000, 0.4], [-400, 0.22], [700, 0.35], [1800, 0.25], [2000, 0.2]], year),
      modern,
      // Reeds behind the shore, where Lerna's Hydra lived, until the marsh was drained in the 20th century.
      marsh: between([[-6000, 0.6], [-1000, 0.7], [1900, 0.65], [1930, 0.4], [1965, 0.1]], year),
      stone: between([[-1400, 0], [-1300, 0.15], [-1190, 0.1], [-1050, 0], [-500, 0.1], [130, 0.5], [450, 0.3], [650, 0.05], [1470, 0.1], [1500, 0.4], [1850, 0.45], [1950, 0.5]], year),
      asphalt: smooth(1930, 1970, year),
      quays: smooth(1860, 1900, year),
      fresh: Math.max(modern, 1 - smooth(-300, 100, year)),
      // Grass between the houses of villages, little inside the crowded towns.
      thin: between([[-6000, 0.7], [-2500, 0.5], [-1300, 0.35], [-1100, 0.7], [-500, 0.45], [150, 0.35], [450, 0.6], [700, 0.85], [1300, 0.6], [1500, 0.5], [1830, 0.6], [1950, 0.4]], year),
      yards: 0.6,
    };
  },
  paved: [0, 0, -2, -1],
  // Hills that turn dry and yellow in summer above a green plain.
  green: 0.4,
  roofs: [[0.66, 0.5, 0.38], [0.68, 0.47, 0.37]],
  // The low ground along the gulf.
  wetland: [3.5, 6, 12_000, 14_500],
  quaysWithin: 0,
  waysBelow: 9_000,
  linesBelow: 12_000,
} satisfies Ground;
