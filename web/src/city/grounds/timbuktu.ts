// How Timbuktu's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1960, 2005, year);
    return {
      // Rice, millet and gardens on the floodplain of the Niger, which the flood waters each year; sand everywhere else.
      tilled: between([[1000, 0.35], [1350, 0.5], [1600, 0.45], [1900, 0.5], [1990, 0.6]], year),
      // Grass and thorn trees on the floodplain's edge, cut for firewood as the town grew and dried out in the droughts of
      // the 1970s and 1980s.
      wild: between([[1000, 0.5], [1600, 0.4], [1970, 0.3], [1990, 0.2]], year),
      modern,
      marsh: 0.6,
      // Lanes of sand; only a few streets of asphalt or paving stones since the 1990s, which the streets draw themselves.
      stone: 0,
      asphalt: smooth(1990, 2015, year) * 0.08,
      quays: 0,
      fresh: smooth(1960, 2005, year),
      // Open sand between the houses and huts of the young town, and after the Moroccan conquest and the wars of the 18th
      // century, when the town shrank.
      thin: between([[1000, 0.8], [1300, 0.5], [1450, 0.3], [1590, 0.25], [1700, 0.45], [1850, 0.4], [1950, 0.2], [2000, 0.1]], year),
      yards: between([[1000, 0.3], [1900, 0.2], [2000, 0.1]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.6,
  dry: 1,
  banks: 0.6,
  waysBelow: 7_000,
  // Flat roofs of banco, grey-brown, and today's of banco and cement.
  roofs: [[0.66, 0.57, 0.46], [0.7, 0.63, 0.53]],
} satisfies Ground;
