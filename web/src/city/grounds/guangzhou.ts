// How Guangzhou's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1955, 2005, year);
    return {
      // Wet rice, and later fish ponds, fruit and flowers, on the land that the river left, more of it with every century.
      tilled: between([[-250, 0.15], [200, 0.3], [800, 0.5], [1100, 0.65], [1600, 0.85], [1900, 0.9]], year),
      wild: between([[-250, 0.85], [200, 0.65], [800, 0.45], [1100, 0.3], [1600, 0.12], [1900, 0.06]], year),
      modern,
      // Mangroves and mud flats by the wide river of old, then creeks and wet ground between the dikes.
      marsh: between([[-250, 0.9], [500, 0.75], [1100, 0.55], [1700, 0.35], [1950, 0.2], [1990, 0]], year),
      // Streets paved with slabs of stone from the Song on, and tar from the 1920s.
      stone: between([[900, 0.1], [1100, 0.3], [1700, 0.45], [1920, 0.4], [1940, 0.2]], year),
      asphalt: smooth(1919, 1970, year),
      // The embankment of the 1890s to 1910s, and the rest of the city's banks since the 1950s.
      quays: smooth(1886, 1914, year) * 0.6 + smooth(1950, 1990, year) * 0.4,
      fresh: smooth(1980, 2010, year),
      // The Han, Huang Chao, the Mongols and the Qing left quarters empty.
      thin: between([[-112, 0.2], [-110, 0.6], [200, 0.3], [870, 0.05], [880, 0.5], [917, 0.2], [1270, 0], [1280, 0.25], [1380, 0.1], [1649, 0], [1651, 0.45], [1700, 0.1], [1800, 0]], year),
      yards: between([[-214, 1], [700, 0.8], [1200, 0.6], [1900, 0.45], [1960, 0.25], [1990, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  paddies: 1,
  lawns: 0.6,
  // Creeks and moats have banks of mud and stone, and narrow water keeps its dark colour.
  banks: 0.35,
  canals: 1,
  // Reeds only on the lowest ground by the water.
  wetland: [4, 7, 9_000, 13_000],
  // Roads across the fields with nothing beside them, and walls, would draw lines from high up.
  waysBelow: 7_000,
  linesBelow: 7_000,
  yardsAround: [1000, 300, 900, 2500],
  // Grey tiles, then concrete.
  roofs: [[0.45, 0.45, 0.44], [0.59, 0.57, 0.55]],
} satisfies Ground;
