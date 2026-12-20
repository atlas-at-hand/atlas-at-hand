// How Washington's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Planters cleared the forest for tobacco from the 1680s on.
    tilled: smooth(1660, 1760, year) * (1 - 0.5 * smooth(1880, 1950, year)),
    wild: 1 - smooth(1660, 1760, year) * 0.6,
    modern: smooth(1870, 1950, year),
    // The marshes of the Anacostia and the flats of the Potomac, filled from the 1880s to the 1920s.
    marsh: between([[1500, 1], [1790, 0.9], [1880, 0.6], [1920, 0.15], [1940, 0]], year),
    // The streets were earth until Shepherd's Board of Public Works paved them in the 1870s, many with asphalt.
    stone: between([[1750, 0], [1800, 0.05], [1860, 0.15], [1872, 0.6], [1900, 0.9]], year),
    asphalt: smooth(1874, 1925, year),
    quays: smooth(1760, 1930, year),
    fresh: smooth(1800, 1900, year),
    thin: 0,
  }),
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.52, 0.42, 0.36], [0.48, 0.46, 0.45]],
  wetland: [2.5, 4.5, 11_000, 13_000],
} satisfies Ground;
