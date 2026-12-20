// How Umeå's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1975, year);
    return {
      // Pine and spruce forest on the moraine, with fields and meadows on the old sea bed along the river from the Iron Age on,
      // which grew until the 19th century and gave way to the suburbs in the 20th.
      // The share of the villages' fields under barley and potatoes rather than hay, which fed the cattle through the winter.
      tilled: between([[-999, 0.15], [1300, 0.25], [1700, 0.3], [1900, 0.4], [1950, 0.35], [1990, 0.3]], year),
      // Strips of the open fields until laga skifte enclosed them, in Västerbotten from about 1820 to 1880.
      strips: 1 - smooth(1820, 1880, year),
      wild: 1 - smooth(1300, 1850, year) * 0.25 - smooth(1900, 1990, year) * 0.35,
      modern,
      // Reeds and wet meadow on the flats that the rising land leaves by the river's mouth, mowed for hay.
      marsh: between([[-999, 0.4], [1300, 0.35], [1800, 0.3], [1950, 0.12], [1990, 0.05]], year),
      // Earth streets in the town of timber until the 1890s, a few paved after the fire, and asphalt from the 1940s.
      stone: between([[1622, 0], [1850, 0.05], [1890, 0.25], [1930, 0.45], [1960, 0.7]], year),
      asphalt: smooth(1940, 1975, year),
      // Quays along the river below the town from the 19th century.
      quays: smooth(1850, 1960, year),
      fresh: smooth(1890, 1975, year),
      // Grass between the houses of the town of timber, until the blocks filled in the 20th century.
      thin: between([[1622, 0.9], [1800, 0.8], [1888, 0.7], [1930, 0.4], [1970, 0.15], [2000, 0.1]], year),
      // Kitchen gardens, potato beds and birches in the yards.
      yards: between([[1622, 1], [1888, 0.95], [1930, 0.75], [1970, 0.5], [2000, 0.4]], year),
    };
  },
  // Few yards around the town hall square, and yards and gardens behind the houses of timber further out.
  yardsAround: [142, 1946, 150, 900],
  paved: [0, 0, -2, -1],
  green: 1,
  fields: 1,
  // Grey boards and red tiles, then sheet iron painted red, black and green, and grey concrete tiles today.
  roofs: [[0.46, 0.4, 0.36], [0.45, 0.43, 0.42]],
  wetland: [1.5, 3.5, 2_500, 13_000],
} satisfies Ground;
