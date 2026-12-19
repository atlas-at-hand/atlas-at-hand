// How Copenhagen's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      // Fields of the villages on the clay of Zealand and on Amager, where Dutch farmers grew vegetables for the town from
      // 1521, until the bridge quarters and the suburbs took them.
      tilled: between([[1000, 0.4], [1300, 0.55], [1700, 0.6], [1860, 0.55], [1920, 0.35], [1960, 0.12], [1990, 0.06]], year),
      wild: 1 - smooth(1000, 1500, year) * 0.5 - smooth(1850, 1960, year) * 0.35,
      modern,
      // Salt meadow and reeds on the low shores of the harbour and Amager, drained and filled from the 17th century.
      marsh: between([[1000, 0.4], [1600, 0.3], [1800, 0.15], [1900, 0.05], [1950, 0]], year),
      // Cobbles in the town from the 16th century, and asphalt from the 1920s.
      stone: between([[1300, 0], [1500, 0.25], [1650, 0.55], [1800, 0.8], [1900, 0.9]], year),
      asphalt: smooth(1925, 1965, year),
      // Wooden bulwarks along the harbour, then quays of stone from the 17th century, and along most of it by 1900.
      quays: between([[1300, 0], [1550, 0.25], [1650, 0.6], [1900, 0.95]], year),
      fresh: smooth(1850, 1960, year),
      // Open ground between the houses of the young town, until the brick town filled the blocks.
      thin: between([[1100, 0.8], [1300, 0.65], [1500, 0.5], [1650, 0.3], [1730, 0.15], [1880, 0.05], [1920, 0]], year),
      // Kitchen gardens behind the houses, built over with wings and back houses from the 18th century.
      yards: between([[1100, 1], [1500, 0.9], [1650, 0.75], [1730, 0.55], [1880, 0.35], [1930, 0.25], [1970, 0.2]], year),
    };
  },
  // Few yards around Our Lady, Gammeltorv and Nytorv, and more towards the edge of the medieval town.
  yardsAround: [-758, -33, 60, 500],
  paved: [0, 0, -2, -1],
  green: 1,
  // Red tiles and thatch, then red tiles, slate and green copper.
  roofs: [[0.52, 0.4, 0.35], [0.5, 0.45, 0.42]],
  // The low shores of Amager and the harbour, and the meadows of Kalvebod.
  wetland: [0.5, 1.5, 6_000, 13_000],
} satisfies Ground;
