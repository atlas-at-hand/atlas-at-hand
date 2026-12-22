// How the land and streets around Pompeii looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1985, year);
    return {
      // Vines, olives and grain up the slopes of the quiet mountain until 79, bare ash after it, fields again within a century or two,
      // then the vineyards and orchards of the villages until the towns of our time grew over many of them.
      tilled: between([[-900, 0.25], [-600, 0.4], [-300, 0.65], [-80, 0.85], [78, 0.9], [79, 0.02], [95, 0.1], [200, 0.5], [470, 0.5], [473, 0.15], [600, 0.35], [1000, 0.5], [1500, 0.7], [1630, 0.8], [1632, 0.45], [1750, 0.85], [1950, 0.9]], year),
      wild: between([[-900, 0.95], [-300, 0.6], [0, 0.4], [78, 0.35], [79, 0], [110, 0.2], [300, 0.5], [1000, 0.7], [1500, 0.5], [1800, 0.4]], year),
      modern,
      // The wet plain of the Sarno, drained from the 19th century on.
      marsh: between([[-900, 1], [-100, 0.7], [78, 0.65], [500, 0.95], [1590, 0.9], [1850, 0.5], [1900, 0.15], [1950, 0]], year),
      // The slabs of Vesuvian lava came with the Romans, and lie bare again since the town was dug out.
      stone: between([[-200, 0], [-80, 0.45], [40, 0.95], [78, 0.95], [79, 0], [1600, 0.2], [1850, 0.6], [1950, 0.7]], year),
      asphalt: smooth(1925, 1965, year),
      quays: smooth(1850, 1930, year),
      fresh: smooth(1850, 1960, year),
      thin: between([[-600, 0.6], [-300, 0.35], [-120, 0.05], [61, 0], [63, 0.15], [78, 0.05], [79, 0], [1943, 0]], year),
      yards: between([[1000, 0.8], [1750, 0.7], [1900, 0.5], [1970, 0]], year),
    };
  },
  // The ancient town keeps its lava slabs, 0.6 km east and 1.6 km south of the middle.
  paved: [600, -1650, 800, 1100],
  green: 0.6,
  roofs: [[0.6, 0.45, 0.35], [0.6, 0.54, 0.46]],
  wetland: [4, 9, 1_500, 13_000],
  denseAround: [600, -1650],
  yardsAround: [600, -1650, 700, 1300],
  quaysWithin: 13_000,
} satisfies Ground;
