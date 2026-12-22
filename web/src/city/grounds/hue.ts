// How Huế's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1960, 2010, year);
    return {
      // Wet rice around the villages, on the plain that fields.webp holds. The rest was forest, cut to scrub over time.
      tilled: 1,
      wild: between([[-300, 0.9], [1307, 0.8], [1802, 0.5], [1900, 0.4], [1968, 0.25]], year),
      modern,
      // Reeds and pools in the low ground between the villages and along the lagoon, drained as the city grew.
      marsh: between([[-300, 0.8], [1307, 0.65], [1700, 0.45], [1960, 0.3], [2005, 0]], year),
      // The French paved the streets of their quarter and of Gia Hội with stone and tar.
      stone: smooth(1898, 1935, year) * 0.5,
      asphalt: smooth(1920, 1975, year),
      // The moats have had stone banks since the 19th century, the river's by the parks since the French.
      quays: smooth(1818, 1840, year) * 0.4 + smooth(1998, 2020, year) * 0.5,
      fresh: smooth(1990, 2010, year),
      // The wars of 1775 to 1801, the night of July 1885, and the battles of 1947 and 1968 left quarters empty.
      thin: between([[1306, 0.25], [1636, 0.1], [1774, 0.05], [1776, 0.3], [1802, 0.25], [1830, 0.08], [1884, 0.05], [1886, 0.25], [1905, 0.05], [1946, 0], [1947, 0.3], [1955, 0.05], [1967, 0], [1968, 0.45], [1976, 0.05], [1985, 0]], year),
      // Huế is a city of garden houses, and many quarters kept their gardens into our time.
      yards: between([[1000, 1], [1890, 0.95], [1960, 0.7], [1990, 0.4], [2020, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  paddies: 1,
  fields: 1,
  // The courts of the palaces were gardens more than bare ground.
  lawns: 0.7,
  // The canals and ponds have banks of grass, and narrow water keeps its dark colour.
  banks: 0.3,
  canals: 1,
  // Reeds and pools only in the lowest ground.
  wetland: [6, 8, 9_000, 13_000],
  // Roads across the fields with nothing beside them would draw lines from high up.
  waysBelow: 7_000,
  // Walls, dikes and ramparts too, which from higher up are lines a pixel wide.
  linesBelow: 7_000,
  // Thatch and brown tiles, then concrete and red and grey sheets.
  roofs: [[0.50, 0.42, 0.34], [0.60, 0.57, 0.54]],
} satisfies Ground;
