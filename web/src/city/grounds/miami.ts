// How Miami's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1915, 1965, year);
    return {
      // Pine woods, marsh and mangroves, with a few plantations by the river, and groves and fields of tomatoes before the suburbs.
      tilled: between([[-499, 0], [1820, 0.02], [1890, 0.05], [1912, 0.3], [1935, 0.3], [1960, 0.1], [1980, 0]], year),
      wild: 1 - 0.7 * smooth(1896, 1950, year),
      modern,
      // The Everglades began about five kilometres from the bay, until the canals dug from 1909 drained their edge.
      marsh: between([[-499, 1], [1909, 1], [1925, 0.6], [1950, 0.2], [1965, 0]], year),
      // Streets of crushed white limestone, then asphalt.
      stone: 0.5 * smooth(1896, 1912, year),
      asphalt: smooth(1912, 1945, year),
      // Sea walls of concrete along the bay and round the made islands.
      quays: smooth(1912, 1930, year),
      fresh: smooth(1950, 2005, year),
      // The storms of 1926 and 1935 left empty lots, and the riot of 1980 burned blocks of Liberty City.
      thin: between([[1925, 0], [1926, 0.1], [1930, 0.04], [1940, 0]], year),
      yards: between([[1896, 0.8], [1925, 0.5], [1950, 0.25], [1980, 0.1]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // Lawns and trees stay green all year.
  green: 1.15,
  // Shingles, tiles and tar at first, white and pale roofs today.
  roofs: [[0.56, 0.46, 0.40], [0.72, 0.70, 0.66]],
  // The marsh lay below about 2 metres, behind the ridge.
  wetland: [1.4, 2.4, 14_000, 16_000],
  banks: 0.3,
  // The first roads out of town would show as lines across the woods from higher up.
  waysBelow: 9_000,
} satisfies Ground;
