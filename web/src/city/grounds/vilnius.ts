// How the land and streets of Vilnius looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Clearings in the pine forest from the Neolithic on, more fields once the town grew, and fewer after the wars.
      tilled: between([[-3000, 0.1], [-1000, 0.2], [500, 0.3], [1000, 0.35], [1323, 0.5], [1600, 0.6], [1655, 0.6], [1700, 0.5], [1800, 0.65], [1900, 0.75]], year),
      wild: 1 - smooth(-2000, 1000, year) * 0.3 - smooth(1300, 1600, year) * 0.3,
      modern,
      // Wet meadows on the flats of the Neris until they were built on.
      marsh: 1 - smooth(1850, 1960, year),
      // Houses of brick below the castles from the 14th century, cobbles in the town's streets after the fire of 1610.
      stone: between([[1300, 0], [1400, 0.2], [1610, 0.5], [1750, 0.7], [1850, 1]], year),
      asphalt: smooth(1910, 1960, year),
      // The banks of the Neris were walled in parts from the 1930s.
      quays: smooth(1930, 1970, year),
      fresh: smooth(1700, 1900, year),
      // The town was half empty after the Russian sack of 1655 and the plague of 1710, and again after the war.
      thin: between([[1000, 0.5], [1320, 0.35], [1400, 0.25], [1600, 0.15], [1654, 0.15], [1656, 0.5], [1700, 0.35], [1710, 0.45], [1760, 0.25], [1850, 0.1], [1890, 0]], year),
      // Gardens and courtyards behind the houses until the tenements filled them.
      yards: between([[1000, 0.9], [1800, 0.9], [1890, 0.45], [1930, 0.1]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Shingles and tiles, then the red tiles and tin of the old town.
  roofs: [[0.56, 0.44, 0.37], [0.6, 0.46, 0.4]],
  // Fewest yards in the walled town, courtyards behind the houses a few streets from it, and gardens from the suburbs on.
  yardsAround: [225, -334, 500, 1300],
} satisfies Ground;
