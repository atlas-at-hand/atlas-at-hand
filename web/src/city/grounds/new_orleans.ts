// How New Orleans's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1890, 1960, year);
    return {
      // Indigo and then sugar cane on the plantations along the natural levee, from the 1720s until the town took them.
      tilled: between([[1700, 0], [1730, 0.3], [1800, 0.5], [1860, 0.55], [1900, 0.35], [1950, 0.1]], year),
      wild: 1 - smooth(1720, 1900, year) * 0.6,
      modern,
      // The back swamp, cypress and marsh, until Wood's pumps drained it in the 1910s; the marshes of the east lasted longer.
      marsh: between([[1700, 1], [1850, 0.9], [1895, 0.7], [1915, 0.35], [1940, 0.15], [1970, 0.08]], year),
      // Banquettes of brick and streets of stone blocks in the old town from the 1820s, and asphalt over them.
      stone: between([[1720, 0], [1800, 0.15], [1830, 0.4], [1880, 0.6], [1910, 0.7]], year),
      asphalt: smooth(1910, 1950, year),
      // Wharves of timber along the levee, and of concrete since.
      quays: smooth(1820, 1900, year),
      fresh: smooth(1900, 1960, year),
      // The lots burned in 1788 and 1794, and the empty lots after the flood of 2005.
      thin: between([[1787, 0], [1789, 0.4], [1794, 0.2], [1795, 0.4], [1800, 0.05], [1805, 0], [2004, 0], [2006, 0.3], [2015, 0.15], [2025, 0.1]], year),
      // Courtyards and gardens behind the houses, until the lots filled.
      yards: between([[1720, 1], [1800, 0.8], [1880, 0.5], [1950, 0.3]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1.1,
  // Roofs of tiles and slate at first, of grey shingles and tin today.
  roofs: [[0.55, 0.43, 0.37], [0.47, 0.46, 0.46]],
  // The back swamp lay below the natural levee, which is a metre or more above the sea today.
  wetland: [0.3, 1.2, 14_000, 16_000],
  banks: 0.4,
} satisfies Ground;
