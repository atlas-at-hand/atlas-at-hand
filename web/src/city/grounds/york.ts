// How York's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      // Small fields of the Iron Age and of Rome, fewer after it, the open fields of the villages from the 10th century, waste
      // for some decades after the harrying of 1069, and the enclosed fields of the 18th century.
      tilled: between([[-1000, 0.2], [60, 0.35], [200, 0.5], [450, 0.25], [900, 0.45], [1068, 0.55], [1071, 0.2], [1120, 0.45], [1300, 0.65], [1700, 0.7], [1780, 0.85]], year),
      wild: 1 - smooth(-800, 200, year) * 0.3 - smooth(900, 1500, year) * 0.5,
      modern,
      // The Vale of York stayed wet, with carrs and commons, until drains of the 18th and 19th centuries.
      marsh: 1 - smooth(1700, 1860, year),
      stone: between([[71, 0], [120, 0.5], [380, 0.5], [450, 0.05], [900, 0], [1100, 0.1], [1300, 0.35], [1600, 0.5], [1770, 0.85], [1850, 1]], year),
      asphalt: smooth(1900, 1940, year),
      quays: smooth(1300, 1840, year),
      fresh: smooth(1720, 1900, year),
      // Empty lots after Rome, the fire of 1069 and the siege of 1644.
      thin: between([[380, 0], [430, 0.7], [860, 0.5], [920, 0.1], [1068, 0], [1070, 0.5], [1100, 0.1], [1643, 0], [1645, 0.2], [1665, 0]], year),
      // Yards and gardens behind the houses, which filled with cottages and workshops.
      yards: between([[380, 0], [450, 0.6], [900, 0.45], [1500, 0.4], [1700, 0.35], [1850, 0.15], [1900, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.55, 0.40, 0.32], [0.45, 0.43, 0.42]],
  wetland: [3, 5, 11_000, 13_000],
} satisfies Ground;
