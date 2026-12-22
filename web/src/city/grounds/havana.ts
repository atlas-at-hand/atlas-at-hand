// How Havana's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1935, 1985, year);
    return {
      // Gardens and pens of cattle from the 16th century, tobacco, then sugar cane and pasture, and less since the mills closed.
      tilled: between([[1000, 0.05], [1540, 0.12], [1700, 0.35], [1820, 0.75], [1950, 0.75], [2000, 0.6]], year),
      // The forest of cedar and mahogany went into ships, boilers and houses.
      wild: between([[1000, 0.95], [1550, 0.85], [1720, 0.6], [1820, 0.3], [1900, 0.2]], year),
      modern,
      // Mangroves around the coves of the bay, filled for wharves.
      marsh: between([[1000, 0.6], [1700, 0.4], [1850, 0.2], [1930, 0]], year),
      // Tacón had the main streets paved in the 1830s, and granite blocks came later.
      stone: between([[1700, 0], [1760, 0.15], [1838, 0.5]], year),
      asphalt: smooth(1908, 1940, year),
      quays: between([[1580, 0], [1700, 0.2], [1850, 0.45], [1920, 0.9]], year),
      fresh: smooth(1950, 1975, year) * (1 - 0.5 * smooth(1990, 2015, year)),
      // Sores burnt the town in 1555, and hurricanes struck in 1768 and 1846. Since 1990 houses fall down every year.
      thin: between([[1519, 0.4], [1554, 0.2], [1555, 0.6], [1570, 0.3], [1700, 0.12], [1800, 0.04], [1845, 0.02], [1846, 0.12], [1852, 0.02], [1960, 0], [1990, 0.03], [2025, 0.07]], year),
      yards: between([[1519, 0.7], [1650, 0.45], [1800, 0.2], [1900, 0.1], [1960, 0.05]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.9,
  fields: 1,
  lawns: 0.4,
  waysBelow: 9_000,
  // Palm thatch and red tiles, then flat roofs of brick and concrete, grey with weather.
  roofs: [[0.60, 0.45, 0.35], [0.66, 0.63, 0.58]],
} satisfies Ground;
