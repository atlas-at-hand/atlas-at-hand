// How Shanghai's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Rice on the flat plain, and from about 1300 more cotton than rice, as the land by the sea is salty.
      tilled: between([[950, 0.55], [1200, 0.7], [1400, 0.85], [1900, 0.88]], year),
      wild: 0.4 - smooth(950, 1400, year) * 0.3,
      modern,
      // Reeds and mud along the wide Wusong, until it silted up and its bed was tilled.
      marsh: between([[950, 0.7], [1250, 0.55], [1403, 0.35], [1700, 0.2], [1900, 0.12], [1950, 0.05], [1990, 0]], year),
      stone: between([[1100, 0.1], [1292, 0.25], [1600, 0.35], [1900, 0.3], [1930, 0.2]], year),
      // The settlements began to lay asphalt before the First World War.
      asphalt: smooth(1905, 1950, year),
      // The bank of the Bund from 1848, and walls along both rivers in the 20th century.
      quays: smooth(1848, 1935, year) * 0.7,
      fresh: smooth(1985, 2010, year),
      thin: between([[1552, 0], [1554, 0.2], [1600, 0], [1853, 0], [1855, 0.3], [1866, 0], [1937, 0], [1938, 0.25], [1950, 0]], year),
      yards: between([[950, 0.9], [1300, 0.7], [1843, 0.5], [1930, 0.2], [1990, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  paddies: 1,
  lawns: 0.5,
  // Creeks between banks of mud and stone, and narrow water keeps its dark colour.
  banks: 0.4,
  canals: 1,
  // Roads across the fields with nothing beside them would draw lines from high up.
  waysBelow: 7_000,
  linesBelow: 7_000,
  yardsAround: [1000, 300, 900, 2500],
  // Grey tiles, then concrete.
  roofs: [[0.46, 0.45, 0.44], [0.58, 0.57, 0.55]],
} satisfies Ground;
