// How Uxmal's land looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Maize fields between the house groups, cattle land around the ruins from the 16th century on, and today's fields of Santa Elena.
    tilled: between([[-500, 0.05], [1, 0.12], [500, 0.2], [700, 0.5], [900, 0.8], [980, 0.45], [1100, 0.15], [1500, 0.08], [1700, 0.2], [1840, 0.3], [1860, 0.12], [1950, 0.25], [2020, 0.25]], year),
    // The floor of the low forest, under the trees of the tiles.
    wild: between([[-500, 0.98], [1, 0.9], [500, 0.8], [700, 0.5], [900, 0.2], [980, 0.5], [1100, 0.85], [1500, 0.95], [1700, 0.75], [1840, 0.65], [1860, 0.88], [1950, 0.75], [2020, 0.75]], year),
    modern: smooth(1050, 1200, year),
    marsh: 0,
    // The hills have deep red soil, and limestone shows only on their backs.
    stone: 0.45,
    asphalt: smooth(1936, 1965, year),
    quays: 0,
    fresh: smooth(1936, 1985, year),
    thin: between([[-500, 0.9], [700, 0.75], [900, 0.6], [1050, 0.85], [1936, 0.9]], year),
    // Fruit trees, palms and kitchen gardens around the courts.
    yards: between([[-500, 0.8], [900, 0.75], [1050, 0.85]], year),
  }),
  // No asphalt among the ruins, only in the villages and on the roads.
  paved: [-150, 0, 1500, 1900],
  green: 1,
  // Palm leaves, new and weathered, and the flat grey roofs of today's houses.
  roofs: [[0.55, 0.47, 0.34], [0.62, 0.59, 0.54]],
  yardsAround: [0, 0, 150, 1500],
  lawns: 0.6,
  linesBelow: 12_000,
} satisfies Ground;
