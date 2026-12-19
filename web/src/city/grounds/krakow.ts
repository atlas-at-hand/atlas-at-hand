// How Kraków's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Fields on the loess from the first farmers on, fewer after the migrations, and more once the town grew.
      tilled: between([[-5300, 0.15], [-4000, 0.3], [-1000, 0.35], [400, 0.4], [550, 0.25], [900, 0.45], [1257, 0.7], [1650, 0.6], [1700, 0.75], [1900, 0.85]], year),
      wild: 1 - smooth(-5000, 1000, year) * 0.35 - smooth(1100, 1400, year) * 0.3,
      modern,
      // Wet meadows on the Vistula's flats and along its old arm until they were drained and built on.
      marsh: 1 - smooth(1850, 1960, year),
      // Stone houses on the Main Square from the 13th century, cobbles in the town's streets later.
      stone: between([[1000, 0], [1257, 0.3], [1400, 0.6], [1700, 0.75], [1850, 1]], year),
      asphalt: smooth(1910, 1955, year),
      // The Vistula's banks were walled from the 1880s to the 1930s.
      quays: smooth(1880, 1935, year),
      fresh: smooth(1700, 1900, year),
      // The town was half empty after the Mongols, the Swedish wars and the plagues of the 17th and 18th centuries.
      thin: between([[700, 0.6], [1000, 0.45], [1240, 0.3], [1242, 0.6], [1257, 0.4], [1300, 0.2], [1600, 0.15], [1655, 0.2], [1660, 0.45], [1750, 0.3], [1850, 0.1], [1890, 0]], year),
      // Gardens and courtyards behind the houses until the tenements filled them.
      yards: between([[1000, 0.9], [1800, 0.9], [1890, 0.4], [1930, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Shingles and tiles, then the red tiles and tin of the old towns.
  roofs: [[0.58, 0.44, 0.36], [0.6, 0.45, 0.38]],
  wetland: [201, 203, 11_000, 13_000],
  // Fewest yards around the Main Square, courtyards behind the houses a few streets from it, and gardens from the
  // Planty on.
  yardsAround: [-265, 634, 60, 420],
} satisfies Ground;
