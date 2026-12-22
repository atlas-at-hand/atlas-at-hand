// How Tikal's land looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Maize fields and gardens on the dry land between the house groups, while people lived here.
    tilled: between([[-1000, 0], [-700, 0.1], [-350, 0.25], [1, 0.45], [250, 0.55], [550, 0.7], [700, 0.8], [830, 0.85], [900, 0.35], [1000, 0.05], [1080, 0]], year),
    // The floor of the forest, under the trees of the tiles.
    wild: between([[-1000, 1], [-700, 0.9], [-350, 0.75], [1, 0.55], [250, 0.45], [550, 0.3], [700, 0.2], [830, 0.15], [900, 0.55], [1000, 0.9], [1080, 1]], year),
    modern: smooth(950, 1080, year),
    // The bajos stand under water in the rainy season; this shows them half dry.
    marsh: 0.35,
    stone: 0.6,
    asphalt: smooth(1978, 1990, year),
    quays: 0,
    fresh: smooth(1956, 1985, year),
    thin: between([[-1000, 0.9], [700, 0.7], [830, 0.6], [950, 0.9]], year),
    // Fruit trees, palms and kitchen gardens around the courts.
    yards: between([[-1000, 0.9], [830, 0.8], [950, 0.9]], year),
  }),
  // No asphalt among the ruins, only at the camp and on the road to it.
  paved: [-150, 0, 850, 1050],
  green: 1,
  // Palm leaves, new and weathered, and today's sheets of iron.
  roofs: [[0.55, 0.47, 0.34], [0.60, 0.55, 0.48]],
  yardsAround: [0, 0, 150, 1200],
  lawns: 0.7,
  linesBelow: 12_000,
} satisfies Ground;
