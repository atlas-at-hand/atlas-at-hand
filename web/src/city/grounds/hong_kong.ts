// How Hong Kong's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 1985, year);
    return {
      // Wet rice, vegetables and incense trees in the valleys, less in the years when the coast was cleared.
      tilled: between([[700, 0.6], [1300, 0.8], [1661, 0.85], [1663, 0.15], [1669, 0.2], [1720, 0.85], [1950, 0.9]], year),
      // The hills lost their woods to fire and axes over the centuries. The British called the island a barren rock.
      wild: between([[700, 0.75], [1300, 0.5], [1661, 0.35], [1841, 0.14], [1870, 0.16], [1940, 0.35], [1945, 0.12], [1955, 0.2], [1990, 0.35]], year),
      modern,
      // Mud and mangroves at the heads of the bays.
      marsh: between([[700, 0.5], [1841, 0.35], [1930, 0.15], [1970, 0]], year),
      stone: between([[1841, 0], [1860, 0.25], [1900, 0.45], [1930, 0.4]], year),
      asphalt: smooth(1910, 1955, year),
      quays: between([[1843, 0], [1860, 0.25], [1890, 0.55], [1904, 0.7], [1935, 0.85], [1975, 1]], year),
      fresh: smooth(1955, 1990, year),
      thin: between([[1894, 0], [1895, 0.05], [1904, 0], [1941, 0], [1944, 0.2], [1950, 0]], year),
      yards: between([[700, 0.8], [1841, 0.5], [1900, 0.25], [1960, 0.05]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  fields: 1,
  paddies: 1,
  lawns: 0.5,
  wetland: [1.6, 3, 1_500, 13_000],
  banks: 0.6,
  // Quays on both sides of the harbour, and beaches on the south side and the islands.
  quaysWithin: 9_000,
  waysBelow: 9_000,
  linesBelow: 7_000,
  yardsAround: [-900, -2300, 900, 2_500],
  // Dark tiles, then concrete.
  roofs: [[0.44, 0.42, 0.4], [0.62, 0.61, 0.59]],
} satisfies Ground;
