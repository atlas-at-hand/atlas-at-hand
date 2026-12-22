// How Shiraz' land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1935, 1990, year);
    return {
      // Springs, qanats and the wet months' rivers water wheat, vines and orchards. Fewer fields were tilled after 1287, 1724 and 1744 and about 1830.
      tilled: between([[-509, 0.35], [300, 0.45], [700, 0.45], [980, 0.7], [1150, 0.55], [1258, 0.65], [1290, 0.45], [1360, 0.6], [1610, 0.7], [1724, 0.45], [1745, 0.35], [1775, 0.6], [1831, 0.4], [1900, 0.55], [1970, 0.65]], year),
      // Orchards and vineyards, drawn as wood.
      wild: 0.4,
      modern,
      marsh: 0,
      stone: between([[1760, 0], [1775, 0.06], [1930, 0.1], [1960, 0.25]], year),
      asphalt: smooth(1930, 1970, year),
      quays: smooth(1960, 1995, year),
      fresh: smooth(1940, 1995, year),
      // Rubble and gardens between the houses after the hard years about 1100 and 1290, the sieges of 1724 and 1744 and the earthquake of 1853.
      thin: between([[1060, 0], [1120, 0.25], [1200, 0.15], [1260, 0], [1290, 0.3], [1350, 0.05], [1720, 0], [1725, 0.45], [1740, 0.3], [1745, 0.6], [1775, 0.1], [1822, 0.2], [1831, 0.4], [1852, 0.2], [1854, 0.65], [1870, 0.25], [1890, 0.05], [1995, 0]], year),
      // Bitter oranges, cypresses and a pool in the courts.
      yards: between([[-509, 0.8], [980, 0.6], [1500, 0.7], [1900, 0.7], [1960, 0.4], [1995, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.6,
  dry: 1,
  banks: 0,
  canals: 1,
  waysBelow: 7_000,
  // Bare around the bazaars, with gardens in the courts from a few streets away.
  yardsAround: [280, -400, 350, 1100],
  roofs: [[0.71, 0.62, 0.49], [0.65, 0.60, 0.53]],
} satisfies Ground;
