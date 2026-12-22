// How the land of Knossos and Heraklion looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Grain, olives and vines on the valley floor and the low hills. Crete has been farmed since 7000 BCE, and most
      // of the plain around the city is olive groves and vineyards today.
      tilled: between([[-7000, 0.05], [-5000, 0.15], [-2600, 0.3], [-1900, 0.45], [-1450, 0.55], [-1200, 0.4], [-700, 0.4], [100, 0.55], [700, 0.35], [1300, 0.4], [1669, 0.3], [1900, 0.5], [2000, 0.6]], year),
      // Scrub and open pine and oak on the hills, cut back as the towns grew and grazed by goats ever since.
      wild: between([[-7000, 0.6], [-2600, 0.45], [-1450, 0.3], [-1200, 0.4], [100, 0.25], [700, 0.4], [1500, 0.3], [2000, 0.18]], year),
      modern,
      marsh: 0,
      // The paved courts, roads and streets: of the palace, then of the Greek and Roman city, then of Candia.
      stone: between([[-2000, 0], [-1900, 0.3], [-1700, 0.5], [-1350, 0.35], [-1200, 0.1], [-400, 0.25], [150, 0.5], [600, 0.3], [900, 0.3], [1500, 0.45], [1700, 0.4], [1900, 0.5]], year),
      asphalt: smooth(1925, 1975, year),
      // The harbour's quays and moles, from the Venetian mole to the port of 1928.
      quays: between([[1500, 0], [1540, 0.25], [1900, 0.3], [1930, 0.7], [1975, 0.9]], year),
      fresh: Math.max(modern, 1 - smooth(-1800, -1200, year)),
      // Grass between the houses: little in the crowded old town, much in the ruins and the villages.
      thin: between([[-7000, 0.8], [-2600, 0.5], [-1700, 0.3], [-1350, 0.6], [-1100, 0.85], [-400, 0.6], [150, 0.4], [600, 0.8], [900, 0.5], [1300, 0.25], [1670, 0.6], [1750, 0.35], [1900, 0.25], [2000, 0.15]], year),
      yards: 0.45,
    };
  },
  // The old town within the walls keeps its paving.
  paved: [-2000, 3100, 900, 1800],
  // Hills that turn dry and yellow in the long summer.
  green: 0.3,
  dry: 0.25,
  // Roofs of earth and pale plaster, and the red tiles and concrete of today.
  roofs: [[0.66, 0.56, 0.44], [0.67, 0.47, 0.4]],
  waysBelow: 9_000,
  linesBelow: 12_000,
} satisfies Ground;
