// How Kaifeng's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Millet and later wheat on the flat loam of the plain, most of it tilled by the Han. Each flood left sand and silt
  // that lay bare for some years: after 225 BCE, after 1642 and after 1841. Streets of earth until the 20th century.
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      tilled: between([[-750, 0.45], [-225, 0.55], [-224, 0.2], [-150, 0.6], [1642, 0.8], [1643, 0.1], [1680, 0.55], [1841, 0.75], [1842, 0.35], [1860, 0.7], [1900, 0.8]], year),
      wild: 1 - 0.8 * smooth(-1500, -200, year),
      modern,
      marsh: between([[-750, 0.1], [1642, 0.1], [1643, 0.35], [1700, 0.15], [1950, 0.05]], year),
      // The Song paved some streets with brick; the Qing city had streets of earth and some of stone slabs.
      stone: between([[960, 0.05], [1127, 0.02], [1662, 0.05], [1900, 0.1], [1930, 0.3]], year),
      asphalt: smooth(1930, 1985, year),
      quays: 0,
      fresh: smooth(1950, 1990, year),
      // Gardens, ponds and empty plots between the houses: the Qing city filled its walls slowly after 1662 and again after 1841.
      thin: between([[1126, 0], [1127, 0.4], [1233, 0.5], [1300, 0.3], [1368, 0.2], [1500, 0.05], [1662, 0.7], [1750, 0.35], [1841, 0.3], [1843, 0.6], [1900, 0.3], [1950, 0.1]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.7,
  // The Yellow River carries much silt, held in the land picture's alpha.
  silt: 1,
  // Grey tiles.
  roofs: [[0.47, 0.46, 0.44], [0.55, 0.54, 0.52]],
} satisfies Ground;
