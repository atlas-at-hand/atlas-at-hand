// How Calakmul's land looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Maize fields and gardens on the dry land between the house groups, while people lived here.
    tilled: between([[-550, 0], [-390, 0.1], [-200, 0.3], [150, 0.35], [435, 0.5], [636, 0.7], [700, 0.8], [810, 0.75], [900, 0.3], [1000, 0.05], [1080, 0]], year),
    // The floor of the forest, under the trees of the tiles.
    wild: between([[-550, 1], [-390, 0.9], [-200, 0.7], [150, 0.65], [435, 0.5], [636, 0.35], [700, 0.2], [810, 0.25], [900, 0.6], [1000, 0.9], [1080, 1]], year),
    modern: smooth(950, 1080, year),
    // The bajos stand under water in the rainy season; this shows them half dry.
    marsh: 0.4,
    stone: 0.6,
    asphalt: smooth(1990, 1996, year),
    quays: 0,
    fresh: smooth(1980, 1994, year),
    thin: between([[-550, 0.9], [636, 0.7], [760, 0.6], [900, 0.9]], year),
    // Fruit trees, palms and kitchen gardens around the courts.
    yards: between([[-550, 0.9], [760, 0.8], [950, 0.9]], year),
  }),
  // No asphalt among the ruins, only on the road that ends at the entrance.
  paved: [-150, 0, 1000, 1200],
  green: 1,
  closedWoods: 1,
  // Palm leaves, new and weathered, and today's few roofs.
  roofs: [[0.55, 0.47, 0.34], [0.60, 0.55, 0.48]],
  // The swamp El Laberinto lies some 25 m lower than the plaza.
  wetland: [218, 224, 14_000, 18_000],
  banks: 0.3,
  yardsAround: [-130, -70, 150, 1200],
  lawns: 0.7,
  linesBelow: 12_000,
} satisfies Ground;
