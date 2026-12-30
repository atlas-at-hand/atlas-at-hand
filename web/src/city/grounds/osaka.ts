// How Osaka's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1890, 1970, year);
    return {
      // Rice in the plain from the Yayoi period on, and on the bed of the drained ponds after 1704.
      tilled: smooth(-400, 700, year) * 0.75 + smooth(1600, 1750, year) * 0.25,
      wild: 1 - smooth(-300, 800, year) * 0.5 - smooth(1500, 1720, year) * 0.35,
      modern,
      // Reeds on the low ground between the river's branches, which poets named with Naniwa.
      marsh: between([[-4000, 1], [600, 0.9], [1400, 0.6], [1704, 0.35], [1760, 0.1], [1900, 0]], year),
      stone: smooth(1870, 1925, year) * 0.6,
      asphalt: smooth(1920, 1965, year),
      quays: smooth(1590, 1650, year) * 0.6 + smooth(1890, 1935, year) * 0.4,
      fresh: smooth(1950, 2000, year),
      thin: 0,
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Boards and thatch, then grey tiles.
  roofs: [[0.42, 0.41, 0.4], [0.6, 0.6, 0.59]],
  wetland: [3, 4.5, 11_000, 13_000],
  denseAround: [300, 3000],
} satisfies Ground;
