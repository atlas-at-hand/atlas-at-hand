// How Novgorod's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1975, year);
    return {
      // Rye, oats and flax on the low rises, and hay from the wide flood meadows, which fed the town's horses and cattle.
      tilled: between([[750, 0.35], [1100, 0.5], [1500, 0.55], [1620, 0.3], [1800, 0.5], [1930, 0.5], [1950, 0.35], [1990, 0.35]], year),
      // Strips in open fields until the reform of 1906 and the collective farms of about 1930.
      strips: 1 - smooth(1907, 1932, year),
      wild: 1 - smooth(900, 1500, year) * 0.35 - smooth(1700, 1950, year) * 0.25,
      modern,
      // The floods of the lake and the river, which rise by some metres every spring, kept the low ground wet.
      marsh: between([[750, 0.45], [1800, 0.4], [1950, 0.3], [1990, 0.22]], year),
      // Streets of split logs and earth until the 19th century, then cobbles on the main ones, and asphalt after the war.
      stone: between([[1780, 0], [1830, 0.2], [1900, 0.45], [1940, 0.55]], year),
      asphalt: smooth(1946, 1972, year),
      // The bank is still of grass, but for the walls by the Detinets and the market.
      quays: smooth(1830, 1970, year) * 0.35,
      fresh: smooth(1860, 1965, year),
      // The medieval ends were built close, the town of the 17th and 18th centuries was half grass.
      thin: between([[950, 0.55], [1100, 0.3], [1500, 0.3], [1580, 0.7], [1620, 0.95], [1780, 0.85], [1850, 0.6], [1940, 0.5], [1944, 0.8], [1965, 0.35], [2000, 0.3]], year),
      // Kitchen gardens, apple trees and yards behind the fences.
      yards: between([[950, 0.7], [1500, 0.6], [1620, 1], [1785, 0.95], [1930, 0.8], [1960, 0.55], [2000, 0.5]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  fields: 1,
  // Boards and shingles grey with age, then sheet iron and grey slates.
  roofs: [[0.42, 0.39, 0.35], [0.47, 0.46, 0.45]],
  // The lake and the river stand about 18 m up, and the spring flood reaches some 3 m higher.
  wetland: [19.5, 21.5, 1_500, 13_000],
  banks: 0.5,
} satisfies Ground;
