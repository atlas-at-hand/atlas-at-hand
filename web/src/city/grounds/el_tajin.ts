// How the land of El Tajín looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Fields of maize and beans and gardens between the houses while people lived in the city, the small fields of the Totonacs in the
    // forest after it, and the groves and farms of today.
    tilled: between([[-99, 0.08], [350, 0.2], [600, 0.4], [900, 0.6], [1100, 0.6], [1215, 0.15], [1300, 0.06], [1500, 0.12], [1600, 0.04], [1850, 0.08], [1940, 0.2], [1990, 0.35]], year),
    // The floor of the forest, under the trees of the tiles.
    wild: between([[-99, 0.95], [350, 0.8], [600, 0.6], [900, 0.4], [1100, 0.4], [1230, 0.8], [1350, 0.95], [1900, 0.9], [1960, 0.6], [1990, 0.45]], year),
    // Pastures and orange groves take the place of the forest.
    modern: smooth(1930, 1985, year),
    marsh: 0.05,
    stone: 0.5,
    asphalt: smooth(1950, 1990, year),
    quays: 0,
    fresh: smooth(1950, 1990, year),
    thin: between([[-99, 0.9], [600, 0.7], [900, 0.5], [1230, 0.9], [1900, 0.6], [1980, 0.25]], year),
    // Fruit trees, palms and kitchen gardens around the houses.
    yards: between([[-99, 0.9], [900, 0.7], [1230, 0.9], [1950, 0.8], [2010, 0.35]], year),
  }),
  // The wide town of Poza Rica lies at the edge of the ground, eleven kilometres from its middle.
  paved: [5700, 2300, 900, 3200],
  green: 1,
  closedWoods: 1,
  // Palm leaves, new and weathered, and today's sheets of iron and slabs of concrete.
  roofs: [[0.55, 0.47, 0.34], [0.62, 0.59, 0.54]],
  banks: 0.4,
  yardsAround: [815, -655, 200, 1100],
  lawns: 0.7,
  linesBelow: 12_000,
} satisfies Ground;
