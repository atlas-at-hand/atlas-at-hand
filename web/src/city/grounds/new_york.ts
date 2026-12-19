// How New York's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1910, 1970, year);
    return {
      // The Lenape's fields of maize, beans and squash, then the farms of the Dutch and English, until the town took them.
      tilled: between([[1500, 0.08], [1625, 0.1], [1700, 0.35], [1800, 0.55], [1850, 0.45], [1900, 0.15], [1930, 0.03]], year),
      // Forest of oak, chestnut and hickory over most of the land, cleared for farms.
      wild: 1 - smooth(1630, 1830, year) * 0.8,
      modern,
      // Salt marshes along the rivers and the bay, filled from the 19th century.
      marsh: between([[1500, 1], [1800, 0.85], [1870, 0.5], [1920, 0.15], [1960, 0.05]], year),
      // Cobbles from the 17th century in the town, then granite blocks.
      stone: between([[1650, 0], [1700, 0.25], [1800, 0.5], [1870, 0.75], [1920, 0.6]], year),
      asphalt: smooth(1895, 1950, year),
      // Wooden wharves at first, piers and stone bulkheads from the 1870s.
      quays: between([[1650, 0], [1750, 0.2], [1870, 0.5], [1910, 0.9]], year),
      fresh: smooth(1960, 2005, year),
      // Gardens and empty lots between the houses while the town was young.
      thin: between([[1625, 0.7], [1700, 0.45], [1800, 0.25], [1850, 0.1], [1900, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.9,
  // Slate and wooden shingles at first, then flat roofs of tar and gravel.
  roofs: [[0.46, 0.43, 0.42], [0.52, 0.5, 0.48]],
  // The salt marshes of the Hackensack Meadowlands, Jamaica Bay and Flushing Bay, low by the water.
  wetland: [1.5, 3, 4_000, 6_000],
} satisfies Ground;
