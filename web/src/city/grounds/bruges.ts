// How Bruges' land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1985, year);
    return {
      // Sheep on the salt marsh and small fields on the sand at first, polders behind dikes from the 11th century.
      tilled: between([[100, 0.12], [270, 0.12], [400, 0.04], [900, 0.15], [1150, 0.45], [1300, 0.65], [1590, 0.35], [1660, 0.6], [1850, 0.75], [1950, 0.65]], year),
      wild: 1 - smooth(800, 1300, year) * 0.75,
      modern,
      // Salt marsh and mud flats reached the town until dikes were built, and the Zwin kept its marshes until the 19th century.
      marsh: between([[100, 1], [900, 0.95], [1050, 0.7], [1200, 0.35], [1600, 0.2], [1870, 0.08], [1950, 0]], year),
      // Paving stones in the main streets from the 13th century.
      stone: between([[950, 0.05], [1200, 0.2], [1330, 0.6], [1600, 0.75], [1800, 0.9]], year),
      asphalt: smooth(1925, 1970, year),
      // Banks of earth and wood at first, and brick quays along the canals from the 13th century.
      quays: between([[1000, 0], [1150, 0.2], [1300, 0.75], [1450, 1]], year),
      fresh: smooth(1950, 2000, year),
      // Open ground between the houses of the young town, and again after the wars of the 16th century.
      thin: between([[900, 0.7], [1127, 0.45], [1300, 0.12], [1500, 0.08], [1590, 0.35], [1670, 0.15], [1850, 0]], year),
      yards: between([[900, 1], [1300, 0.8], [1850, 0.6], [1950, 0.35], [2000, 0.25]], year),
    };
  },
  // The old town keeps its setts.
  paved: [-250, -5700, 1500, 2100],
  green: 1,
  // Orange-red tiles.
  roofs: [[0.6, 0.4, 0.31], [0.61, 0.42, 0.34]],
  // The polders and the drained peat lie below the high tide, and the Zwin's plain a little above it.
  wetland: [0.6, 1.4, 15_000, 17_000],
  banks: 0.15,
  quaysWithin: 7_400,
  denseAround: [-250, -5700],
  canals: 1,
  yardsAround: [-250, -5700, 350, 900],
} satisfies Ground;
