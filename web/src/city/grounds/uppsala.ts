// How Uppsala's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      // The share of the fields under crops rather than hay. The meadows were as large as the fields until the enclosures
      // of 1750 to 1870, when most of them were ploughed.
      tilled: between([[-999, 0.3], [600, 0.35], [1300, 0.4], [1700, 0.45], [1870, 0.7], [1950, 0.85]], year),
      // Uppland's villages kept their fields in strips until storskifte and laga skifte, from about 1750 to 1870.
      strips: 1 - smooth(1750, 1870, year),
      wild: 1 - smooth(800, 1700, year) * 0.5 - smooth(1880, 1970, year) * 0.25,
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
  // Fields lie where fields.webp says: today's near the villages from their first houses, and those of geography.yaml.
  fields: 1,
  // Tarred boards, turf and red tiles, then black iron sheet and tiles over the town of flats.
  roofs: [[0.52, 0.42, 0.37], [0.52, 0.47, 0.44]],
  wetland: [2, 4, 11_000, 13_000],
  // The river through the town is narrow: no sand on its banks.
  banks: 0.4,
} satisfies Ground;
