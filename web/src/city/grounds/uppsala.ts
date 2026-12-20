// How Uppsala's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      // Forest on the ridges and moraine, with fields on the clay of the old sea bed around the farms of the Iron Age and later,
      // until the suburbs took them in the 20th century.
      tilled: between([[-999, 0.05], [0, 0.2], [600, 0.4], [1300, 0.55], [1700, 0.6], [1900, 0.58], [1950, 0.35], [1990, 0.2]], year),
      wild: 1 - smooth(800, 1700, year) * 0.35 - smooth(1880, 1970, year) * 0.35,
      modern,
      // Reeds and wet meadow on the clay that the rising land left along the Fyris, Kungsängen among them, until it was drained.
      marsh: between([[-999, 0.4], [1300, 0.35], [1700, 0.3], [1880, 0.15], [1950, 0.05]], year),
      // Cobbles in the town from the 17th century, and asphalt from the 1920s.
      stone: between([[1300, 0], [1643, 0.15], [1700, 0.35], [1880, 0.8], [1920, 0.9]], year),
      asphalt: smooth(1925, 1965, year),
      // Banks of stone along the river through the town from the 19th century.
      quays: smooth(1800, 1910, year),
      fresh: smooth(1850, 1960, year),
      // Grass between the wooden houses, until the grid of the 1640s and later the blocks of flats filled the town.
      thin: between([[1100, 0.9], [1300, 0.8], [1640, 0.55], [1702, 0.5], [1880, 0.2], [1930, 0]], year),
      // Kitchen gardens and trees behind the wooden houses.
      yards: between([[1100, 1], [1640, 0.9], [1702, 0.85], [1880, 0.6], [1930, 0.45], [1970, 0.3]], year),
    };
  },
  // Few yards around Stora torget, and yards and gardens behind the houses in the rest of the town.
  yardsAround: [218, -2048, 40, 170],
  paved: [0, 0, -2, -1],
  green: 1,
  // Tarred boards, turf and red tiles, then black iron sheet and tiles over the town of flats.
  roofs: [[0.52, 0.42, 0.37], [0.52, 0.47, 0.44]],
  wetland: [2, 4, 11_000, 13_000],
  // The river through the town is narrow: no sand on its banks.
  banks: 0.4,
} satisfies Ground;
