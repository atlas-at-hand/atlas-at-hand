// How the land around the Thermaic Gulf and the streets of Thessaloniki looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1915, 1980, year);
    return {
      // Wheat and barley on the low hills and the plain, fewest in the centuries of the Slavic raids and after the wars of the 14th.
      tilled: between([[-2000, 0.15], [-1000, 0.2], [-400, 0.4], [200, 0.6], [550, 0.45], [680, 0.2], [1100, 0.5], [1320, 0.4], [1440, 0.2], [1700, 0.4], [1910, 0.5], [1980, 0.6]], year),
      // Oak woods, cut back to scrub by the end of the Ottoman age. The pines of Seih Sou were planted from 1929 on.
      wild: between([[-2000, 0.75], [-400, 0.5], [200, 0.3], [680, 0.5], [1100, 0.35], [1440, 0.45], [1700, 0.3], [1910, 0.15], [2000, 0.2]], year),
      modern,
      // Reeds and salt marsh on the young land of the Axios and the Gallikos, until the rivers were moved and the plain drained about 1930.
      marsh: between([[-2000, 0.6], [400, 0.7], [1900, 0.75], [1930, 0.5], [1950, 0.2], [2000, 0.15]], year),
      stone: between([[-315, 0], [-200, 0.15], [-40, 0.35], [200, 0.75], [580, 0.65], [700, 0.3], [1180, 0.35], [1430, 0.2], [1600, 0.35], [1890, 0.5]], year),
      asphalt: smooth(1918, 1965, year),
      quays: smooth(1868, 1905, year),
      fresh: Math.max(modern, smooth(-160, 60, year) * (1 - smooth(300, 600, year))),
      // Gardens and empty lots between the houses of the villages, the Byzantine and the first Ottoman city.
      thin: between([[-2000, 0.7], [-330, 0.7], [-280, 0.45], [-100, 0.25], [200, 0.05], [560, 0.1], [660, 0.55], [1150, 0.35], [1420, 0.5], [1445, 0.8], [1520, 0.45], [1850, 0.35], [1920, 0.25], [1970, 0]], year),
      yards: between([[-300, 0.4], [200, 0.2], [700, 0.6], [1500, 0.5], [1900, 0.3], [1970, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // Fields and scrub that are yellow in summer, and green in the wet plain.
  green: 0.4,
  dry: 0.45,
  // Red tiles of clay, and the pale flat roofs of the flats.
  roofs: [[0.66, 0.45, 0.35], [0.67, 0.61, 0.55]],
  denseAround: [-300, 1700],
  yardsAround: [-300, 1900, 900, 2_600],
  wetland: [2, 5, 4_500, 13_000],
  quaysWithin: 5_000,
  waysBelow: 13_000,
  linesBelow: 14_000,
} satisfies Ground;
