// How Hattusa's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Grain on the plain and in the valleys, more while the capital fed its court and temples, and again in the villages.
      tilled: between([[-5500, 0.1], [-2500, 0.3], [-1650, 0.55], [-1300, 0.65], [-1180, 0.4], [-1000, 0.2], [-700, 0.4], [-300, 0.35], [500, 0.4], [1100, 0.25], [1700, 0.4], [1950, 0.6], [2000, 0.65]], year),
      // Open oak woods on the hills before the city, cut while it stood.
      wild: between([[-5500, 0.5], [-2500, 0.4], [-1650, 0.25], [-1300, 0.15], [-1180, 0.2], [-800, 0.3], [-300, 0.25], [1500, 0.2], [1950, 0.1]], year),
      modern,
      marsh: 0,
      // The paved streets and courts of the Hittite city, and the stone paths of the site today.
      stone: between([[-1700, 0], [-1600, 0.4], [-1300, 0.5], [-1180, 0.2], [-1100, 0], [1950, 0], [1990, 0.3]], year),
      asphalt: smooth(1960, 2000, year),
      quays: 0,
      fresh: smooth(1960, 2000, year),
      // Grass between the houses: few in the full city, many in the villages and over the ruins.
      thin: between([[-5500, 0.8], [-1700, 0.4], [-1650, 0.6], [-1400, 0.25], [-1250, 0.3], [-1180, 0.7], [-1100, 0.9], [1950, 0.8], [2000, 0.6]], year),
      yards: 0.4,
    };
  },
  paved: [0, 0, -2, -1],
  // Dry steppe that turns pale yellow in summer.
  green: 0.35,
  dry: 0.4,
  // Roofs of earth before the tiles of the village from the 1960s.
  roofs: [[0.66, 0.57, 0.45], [0.66, 0.48, 0.40]],
  waysBelow: 7_000,
  linesBelow: 9_000,
} satisfies Ground;
