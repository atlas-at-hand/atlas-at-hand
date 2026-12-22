// How Chichen Itza's land looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Maize fields between the house groups, cattle land around the ruins from the 16th century on, and today's fields of the villages.
    tilled: between([[-500, 0.03], [1, 0.12], [600, 0.25], [800, 0.55], [950, 0.8], [1050, 0.6], [1200, 0.25], [1450, 0.2], [1600, 0.3], [1840, 0.35], [1860, 0.15], [1950, 0.35], [2020, 0.25]], year),
    // The floor of the low forest, under the trees of the tiles.
    wild: between([[-500, 1], [1, 0.88], [600, 0.75], [800, 0.45], [950, 0.2], [1050, 0.4], [1200, 0.75], [1450, 0.8], [1600, 0.65], [1840, 0.6], [1860, 0.85], [1950, 0.65], [2020, 0.75]], year),
    modern: smooth(1100, 1280, year),
    marsh: 0,
    // White limestone shows through the thin red soil.
    stone: 0.75,
    asphalt: smooth(1923, 1960, year),
    quays: 0,
    fresh: smooth(1923, 1985, year),
    thin: between([[-500, 0.9], [800, 0.75], [950, 0.6], [1100, 0.85], [1923, 0.9]], year),
    // Fruit trees, palms and kitchen gardens around the courts.
    yards: between([[-500, 0.8], [950, 0.75], [1100, 0.85]], year),
  }),
  // No asphalt among the ruins, only in Pisté and on the roads.
  paved: [-150, 0, 1500, 1900],
  green: 1,
  // Palm leaves, new and weathered, and the flat grey roofs of today's houses.
  roofs: [[0.55, 0.47, 0.34], [0.62, 0.59, 0.54]],
  yardsAround: [0, 0, 150, 1500],
  lawns: 0.6,
  linesBelow: 12_000,
} satisfies Ground;
