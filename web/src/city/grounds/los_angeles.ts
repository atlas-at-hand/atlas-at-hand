// How Los Angeles's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Grass, sage scrub and oaks grazed by the ranchos' cattle, then vineyards, orange groves and fields of the 19th
  // century, which the city covered in the 20th. The river ran between sand bars and willows until its channel.
  ages: (year) => {
    const modern = smooth(1910, 1960, year);
    return {
      tilled: between([[1000, 0.02], [1781, 0.05], [1800, 0.2], [1850, 0.3], [1880, 0.55], [1910, 0.6], [1950, 0.35], [1990, 0.2]], year),
      wild: 1 - 0.3 * smooth(1781, 1850, year) - 0.4 * smooth(1880, 1950, year),
      modern,
      // Willow and tule marsh along the river and its old courses, drained for farms and then the channel.
      marsh: 0.6 - 0.3 * smooth(1850, 1900, year) - 0.3 * smooth(1900, 1940, year),
      stone: 0.6 * smooth(1880, 1905, year),
      asphalt: smooth(1895, 1935, year),
      // The river's walls of concrete, from 1938.
      quays: smooth(1938, 1960, year),
      fresh: smooth(1940, 2000, year),
      thin: 0,
      // Gardens and orchards behind the adobes and the first wooden houses.
      yards: between([[1781, 0.6], [1850, 0.6], [1890, 0.35], [1930, 0.15], [1960, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // The hills turn golden in the long dry summer, and only watered lawns stay green.
  green: 0.4,
  dry: 0,
  // Tar and tile, then shingles, then grey and white roofs.
  roofs: [[0.55, 0.47, 0.40], [0.62, 0.60, 0.57]],
  // The earth roads out of town would show as lines across the plain from higher up.
  waysBelow: 9_000,
} satisfies Ground;
