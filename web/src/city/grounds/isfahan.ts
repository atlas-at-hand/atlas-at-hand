// How Isfahan's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1990, year);
    return {
      // Canals from the river, the madis, and qanats watered the plain. Fields were left after the Mongols and after 1722.
      tilled: between([[300, 0.6], [1000, 0.8], [1240, 0.8], [1260, 0.6], [1350, 0.7], [1600, 0.9], [1722, 0.85], [1740, 0.65], [1900, 0.7], [1960, 0.8]], year),
      wild: 0.1,
      modern,
      marsh: 0,
      stone: 0,
      asphalt: smooth(1925, 1965, year),
      quays: smooth(1950, 2000, year),
      fresh: smooth(1930, 1990, year),
      // Empty quarters of mud brick after the Mongols, Timur and the Afghan siege.
      thin: between([[1235, 0], [1245, 0.4], [1300, 0.15], [1387, 0.1], [1390, 0.3], [1450, 0.05], [1720, 0], [1725, 0.45], [1800, 0.35], [1900, 0.15], [1950, 0]], year),
      // Gardens with fruit trees and a pool in the courts and behind the houses, until the town was built up after 1960.
      yards: between([[300, 1], [1900, 1], [1960, 0.4], [1990, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.6,
  dry: 1,
  waysBelow: 7_000,
  // Bare around the Naqsh-e Jahan, with gardens in the courts from the bazaar on.
  yardsAround: [160, 280, 450, 1200],
  roofs: [[0.70, 0.60, 0.47], [0.64, 0.59, 0.52]],
} satisfies Ground;
