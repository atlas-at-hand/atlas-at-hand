// How the land and the streets of the royal cities around Mandalay looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1965, 2010, year);
    return {
      // Rice under canals from the hills, and millet, sesame and cotton on the drier ground. Fields were given up when a capital fell.
      tilled: between([[1167, 0.45], [1365, 0.6], [1527, 0.5], [1650, 0.75], [1754, 0.5], [1800, 0.8], [1857, 0.9], [1900, 1]], year),
      // The dry thorn forest was cut for timber and firewood.
      wild: between([[1167, 0.75], [1365, 0.6], [1783, 0.45], [1857, 0.35], [1968, 0.2]], year),
      modern,
      marsh: between([[1167, 0.5], [1857, 0.35], [1920, 0.2], [1990, 0]], year),
      // Streets of earth, tarred from the 1910s on.
      stone: smooth(1890, 1930, year) * 0.3,
      asphalt: smooth(1910, 1980, year),
      quays: smooth(1858, 1862, year) * 0.4 + smooth(1990, 2010, year) * 0.4,
      fresh: smooth(1985, 2010, year),
      thin: between([[1365, 0.1], [1526, 0], [1528, 0.35], [1600, 0.05], [1752, 0], [1754, 0.4], [1770, 0.1], [1809, 0], [1811, 0.35], [1822, 0.1], [1838, 0], [1840, 0.4], [1859, 0.1], [1885, 0], [1891, 0], [1893, 0.25], [1905, 0.1], [1941, 0], [1942, 0.45], [1946, 0.45], [1960, 0.1], [1980, 0], [1982, 0.15], [1990, 0]], year),
      // Every house of bamboo stood in a yard with fruit trees and palms.
      yards: between([[1167, 1], [1890, 0.95], [1960, 0.75], [1990, 0.45], [2020, 0.2]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.8,
  dry: 0.45,
  paddies: 0.5,
  fields: 1,
  lawns: 0.4,
  banks: 0.3,
  canals: 1,
  // Roads across the fields with nothing beside them would draw lines from high up, and walls too, which are a pixel wide there.
  waysBelow: 7_000,
  linesBelow: 9_000,
  // Thatch and brown tiles, then iron sheets and concrete.
  roofs: [[0.52, 0.44, 0.35], [0.60, 0.57, 0.54]],
} satisfies Ground;
