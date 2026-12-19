// How Alexandria's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Vines, olives and gardens on the ridge between the sea and the lake in antiquity, fewer after the city shrank, and
      // fields on the lake's drained bed in the 20th century.
      tilled: between([[-1000, 0.25], [-300, 0.45], [100, 0.65], [700, 0.45], [1000, 0.25], [1600, 0.2], [1850, 0.45], [1960, 0.6]], year),
      wild: 1 - smooth(-500, 100, year) * 0.5,
      modern,
      // Reeds along the lake, most of all while it was a salt marsh and after the sea flooded it in 1801.
      marsh: between([[-1000, 0.6], [100, 0.4], [1400, 0.7], [1801, 0.8], [1950, 0.4], [2000, 0.2]], year),
      // The paved streets of the Ptolemies and Romans, earth after them, and stone again in the European city of the 19th century.
      stone: between([[-300, 0], [-250, 0.6], [400, 0.55], [700, 0.1], [1820, 0.1], [1870, 0.7]], year),
      asphalt: smooth(1910, 1960, year),
      quays: smooth(1870, 1910, year),
      fresh: smooth(1880, 1970, year),
      // Ruins and gardens between the houses of the shrinking walled town.
      thin: between([[300, 0], [700, 0.3], [1000, 0.5], [1500, 0.7], [1800, 0.7], [1870, 0.2], [1900, 0]], year),
      yards: between([[-300, 0.3], [400, 0.3], [700, 0.5], [1800, 0.5], [1900, 0.2], [1960, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.7,
  dry: 0.5,
  // Flat roofs of plaster and stone, paler since the city was rebuilt in concrete.
  roofs: [[0.68, 0.6, 0.48], [0.7, 0.65, 0.58]],
  wetland: [1, 3, 2_500, 13_000],
} satisfies Ground;
