// How Kyiv's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1975, year);
    return {
      // Forest on the hills and fields around the villages, cleared further after Rus' and again in the 19th century.
      tilled: smooth(-800, -200, year) * 0.2 + smooth(850, 1100, year) * 0.6 - smooth(1240, 1260, year) * 0.25 + smooth(1500, 1700, year) * 0.25,
      wild: 1 - smooth(900, 1200, year) * 0.5 - smooth(1750, 1900, year) * 0.3,
      modern,
      // The meadows and lakes of the left bank flooded every spring, until sand raised the estates and the dams held the river.
      marsh: between([[1000, 0.85], [1700, 0.75], [1900, 0.6], [1955, 0.45], [1975, 0.1], [1990, 0]], year),
      // Streets of earth and logs, then of cobbles in the 19th century.
      stone: between([[1780, 0], [1830, 0.3], [1880, 0.6], [1910, 0.8]], year),
      asphalt: smooth(1930, 1965, year),
      quays: smooth(1890, 1975, year),
      fresh: smooth(1850, 1960, year),
      thin: 0,
      // Kitchen gardens and orchards behind the houses of Podil and the suburbs.
      yards: between([[1300, 0.6], [1800, 0.75], [1900, 0.55], [1960, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.52, 0.47, 0.41], [0.52, 0.50, 0.47]],
  wetland: [96, 100, 3_000, 13_000],
} satisfies Ground;
