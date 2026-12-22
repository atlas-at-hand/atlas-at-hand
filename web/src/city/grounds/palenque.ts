// How the land of Palenque looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Maize fields and gardens between the houses and in the plain, while people lived in the city, and the farms of later times.
    tilled: between([[-226, 0.05], [250, 0.15], [431, 0.3], [600, 0.45], [750, 0.6], [810, 0.6], [900, 0.2], [1000, 0], [1850, 0], [1930, 0.1], [1990, 0.2]], year),
    // The floor of the forest, under the trees of the tiles.
    wild: between([[-226, 0.95], [250, 0.85], [431, 0.7], [600, 0.55], [750, 0.4], [810, 0.4], [900, 0.7], [1000, 0.95], [1900, 0.95], [1960, 0.7], [1990, 0.5]], year),
    // Pastures take the place of the forest in the plain.
    modern: smooth(1925, 1985, year),
    // The low plain in the north stands wet in the rains.
    marsh: 0.15,
    stone: 0.6,
    asphalt: smooth(1950, 1990, year),
    quays: 0,
    fresh: smooth(1950, 1990, year),
    thin: between([[-226, 0.9], [600, 0.7], [750, 0.5], [900, 0.9], [1567, 0.7], [1900, 0.6], [1980, 0.25]], year),
    // Fruit trees, palms and kitchen gardens around the houses.
    yards: between([[-226, 0.9], [750, 0.7], [900, 0.9], [1950, 0.8], [2010, 0.35]], year),
  }),
  paved: [5700, 2300, 900, 3200],
  green: 1,
  closedWoods: 1,
  // Palm leaves, new and weathered, and today's sheets of iron and slabs of concrete.
  roofs: [[0.55, 0.47, 0.34], [0.62, 0.59, 0.54]],
  banks: 0.4,
  yardsAround: [-1190, -550, 120, 900],
  lawns: 0.7,
  linesBelow: 12_000,
} satisfies Ground;
