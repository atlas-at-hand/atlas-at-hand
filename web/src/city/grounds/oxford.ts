// How Oxford's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      // The open fields of the villages until they were enclosed in the 18th and 19th centuries, with some of them left to grass after 1349.
      tilled: between([[700, 0.3], [1086, 0.5], [1300, 0.68], [1360, 0.52], [1550, 0.55], [1850, 0.72]], year),
      wild: 1 - smooth(500, 900, year) * 0.35 - smooth(1000, 1300, year) * 0.4,
      modern,
      // Reeds and willows in the meadows of both rivers, less since weirs and drains.
      marsh: 0.55 - smooth(1000, 1250, year) * 0.25 - smooth(1790, 1960, year) * 0.2,
      stone: between([[890, 0], [920, 0.25], [1250, 0.45], [1700, 0.6], [1775, 0.9], [1850, 1]], year),
      asphalt: smooth(1900, 1940, year),
      quays: 0.3 * smooth(1790, 1900, year),
      fresh: smooth(1780, 1900, year),
      // Empty plots after the burnings of 1009 and 1142, after the Black Death and where St Ebbe's was cleared.
      thin: between([[1008, 0], [1009, 0.4], [1022, 0], [1141, 0], [1142, 0.4], [1152, 0], [1348, 0], [1352, 0.35], [1500, 0.3], [1600, 0]], year),
      // Gardens behind the houses.
      yards: between([[900, 0.9], [1600, 0.8], [1850, 0.6], [1940, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Thatch and stone slates, later slates and tiles.
  roofs: [[0.5, 0.46, 0.38], [0.47, 0.41, 0.38]],
  wetland: [55, 57.5, 11_000, 13_000],
  lawns: 0.6,
  banks: 0.15,
  canals: 1,
} satisfies Ground;
