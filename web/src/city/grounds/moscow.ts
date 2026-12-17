// How Moscow's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Forest until the Slavs cleared fields around their villages, and fields until the city covered them.
      tilled: smooth(950, 1300, year) * 0.8 + smooth(-500, 0, year) * 0.1,
      wild: 1 - smooth(1000, 1400, year) * 0.55 - smooth(1700, 1900, year) * 0.3,
      modern,
      // Meadows that the river flooded every spring, until it was held between walls.
      marsh: between([[1000, 0.8], [1500, 0.6], [1800, 0.4], [1937, 0.15], [1960, 0]], year),
      // Streets of logs and planks, then of cobbles from the late 18th century.
      stone: between([[1700, 0], [1780, 0.2], [1830, 0.5], [1900, 0.8]], year),
      asphalt: smooth(1925, 1960, year),
      quays: smooth(1830, 1950, year),
      fresh: smooth(1850, 1960, year),
      thin: 0,
      // Every house of the wooden town had its kitchen garden, and the estates their orchards.
      yards: between([[1400, 0.6], [1800, 0.8], [1900, 0.6], [1950, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.52, 0.47, 0.41], [0.50, 0.50, 0.48]],
  wetland: [124, 127, 6_000, 13_000],
} satisfies Ground;
