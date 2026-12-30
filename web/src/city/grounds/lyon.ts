// How Lyon's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Farms of the Gauls and villas around the Roman town, fewer after it, and open fields from the Middle Ages on.
    tilled: between([[-600, 0.15], [-100, 0.35], [80, 0.55], [250, 0.55], [480, 0.3], [800, 0.35], [1250, 0.7], [1800, 0.85]], year),
    wild: 1 - smooth(-1000, 80, year) * 0.45 - smooth(900, 1300, year) * 0.4,
    modern: smooth(1890, 1975, year),
    // Willows and gravel on the islands of the Rhône until its dykes of the 19th century.
    marsh: 1 - smooth(1760, 1870, year) * 0.85,
    stone: between([[-40, 0], [60, 0.7], [250, 0.7], [420, 0.1], [1050, 0.1], [1300, 0.4], [1700, 0.7], [1850, 0.9], [1890, 1]], year),
    asphalt: smooth(1900, 1955, year),
    quays: Math.max(smooth(1735, 1870, year), 0.3 * smooth(1100, 1300, year)),
    fresh: smooth(1760, 1900, year),
    // Grass over the Roman quarters of the hill, which emptied in the 3rd and 4th centuries.
    thin: between([[230, 0], [320, 0.45], [480, 0.6], [900, 0.5], [1200, 0.15], [1400, 0]], year),
    // Vineyards and gardens of the convents on the slopes, until the houses of the weavers.
    yards: between([[900, 0.9], [1780, 0.85], [1840, 0.5], [1900, 0.3], [1950, 0]], year),
  }),
  paved: [0, 0, -2, -1],
  green: 1,
  wetland: [163, 166.5, 9_000, 13_000],
  roofs: [[0.6, 0.42, 0.33], [0.55, 0.42, 0.35]],
} satisfies Ground;
