// How Budapest's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Fields of the Bronze Age villages and of Aquincum, fewer after Rome left, then the plain's fields and the vineyards of
      // the Buda hills from the Middle Ages, emptied under the Ottomans and filled again in the 18th century.
      tilled: between([[-1000, 0.3], [100, 0.55], [430, 0.3], [900, 0.35], [1200, 0.65], [1520, 0.7], [1560, 0.4], [1686, 0.3], [1750, 0.75], [1900, 0.85]], year),
      wild: 1 - smooth(-500, 200, year) * 0.25 - smooth(1000, 1400, year) * 0.4,
      modern,
      // Meadow woods, backwaters and reeds along the Danube until its regulation and the quays of the 1870s.
      marsh: 1 - smooth(1870, 1910, year),
      stone: between([[90, 0], [150, 0.5], [400, 0.4], [500, 0.05], [1250, 0.15], [1450, 0.45], [1541, 0.35], [1690, 0.15], [1800, 0.6], [1880, 1]], year),
      asphalt: smooth(1900, 1940, year),
      quays: smooth(1850, 1900, year),
      fresh: smooth(1700, 1900, year),
      // Grass between the houses of the towns after Rome left, and after the siege of 1686.
      thin: between([[380, 0], [450, 0.5], [900, 0.6], [1100, 0.25], [1250, 0], [1541, 0.1], [1600, 0.3], [1686, 0.5], [1720, 0.3], [1800, 0]], year),
      // Gardens and courtyards behind the houses of the suburbs, until the tenements filled the blocks.
      yards: between([[1725, 0.9], [1840, 0.8], [1890, 0.35], [1930, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.6, 0.45, 0.36], [0.56, 0.46, 0.4]],
  wetland: [100, 102.5, 11_000, 13_000],
} satisfies Ground;
