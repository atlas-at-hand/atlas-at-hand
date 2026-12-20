// How Edinburgh's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      // Fields of the Bronze and Iron Age farms on the slopes, the ferm touns of Lothian from the Middle Ages, and the
      // enclosed and improved fields of the 18th century.
      tilled: between([[-1000, 0.3], [100, 0.4], [400, 0.35], [1100, 0.45], [1300, 0.6], [1700, 0.65], [1780, 0.85]], year),
      wild: 1 - smooth(-800, 200, year) * 0.3 - smooth(1100, 1500, year) * 0.45,
      modern,
      // Wet ground in the hollows and along the shore until drains and the docks took it.
      marsh: 1 - smooth(1700, 1850, year),
      stone: between([[140, 0], [150, 0.3], [230, 0.05], [1300, 0.1], [1500, 0.35], [1700, 0.6], [1800, 0.85], [1850, 1]], year),
      asphalt: smooth(1900, 1940, year),
      quays: smooth(1800, 1900, year),
      fresh: smooth(1750, 1900, year),
      // Ruins and empty lots after the English burnings of 1385 and 1544.
      thin: between([[1384, 0], [1386, 0.4], [1400, 0.1], [1410, 0], [1543, 0], [1545, 0.5], [1556, 0.1], [1565, 0]], year),
      // Kailyards and gardens behind the houses of the Old Town and of the villages, until the closes filled.
      yards: between([[1150, 0.9], [1500, 0.7], [1700, 0.4], [1800, 0.3], [1900, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.55, 0.45, 0.38], [0.44, 0.44, 0.45]],
  wetland: [3, 5, 11_000, 13_000],
} satisfies Ground;
