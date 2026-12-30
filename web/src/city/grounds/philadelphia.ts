// How Philadelphia's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Farms took the place of the forest in the century after Penn came.
    tilled: smooth(1675, 1770, year) * (1 - 0.6 * smooth(1880, 1950, year)),
    wild: 1 - smooth(1680, 1780, year) * 0.65,
    modern: smooth(1870, 1950, year),
    // The meadows and marshes of the Neck, between the two rivers in the south, filled for the yards, the port and the refineries.
    marsh: between([[1500, 1], [1750, 0.9], [1870, 0.7], [1920, 0.3], [1950, 0.1], [1970, 0]], year),
    // Pebbles covered the main streets from the 1760s on, blocks of stone in the 19th century and asphalt after 1880.
    stone: between([[1690, 0], [1762, 0.15], [1800, 0.6], [1850, 0.85], [1900, 0.95]], year),
    asphalt: smooth(1882, 1930, year),
    quays: smooth(1700, 1880, year),
    fresh: smooth(1800, 1900, year),
    thin: 0,
  }),
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.50, 0.40, 0.35], [0.44, 0.43, 0.43]],
  wetland: [2.2, 3.8, 11_000, 13_000],
  closedWoods: 1,
} satisfies Ground;
