// How the land and streets of the valley of Teotihuacan looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Maize and beans on the floor of the valley, which fields.webp holds, and later prickly pears and barley too.
      tilled: between([[-600, 0.6], [100, 0.9], [560, 0.8], [900, 0.6], [1450, 0.95], [1600, 0.6], [1800, 0.85]], year),
      // Oak and pine on the hills, cut for the city's beams and lime, and never as thick again.
      wild: between([[-600, 0.75], [1, 0.6], [450, 0.2], [900, 0.35], [1450, 0.2], [1900, 0.12]], year),
      modern,
      marsh: 0,
      // Floors of white plaster covered the avenue, its squares and the alleys of the great city.
      stone: between([[-100, 0], [100, 0.5], [250, 0.85], [550, 0.85], [650, 0.35], [900, 0], [1890, 0], [1960, 0.3]], year),
      asphalt: smooth(1950, 1990, year),
      quays: 0,
      fresh: smooth(1960, 2000, year),
      // Villages with their fields between the houses, and grass over the ruins.
      thin: between([[-600, 0.7], [1, 0.5], [200, 0.25], [300, 0.05], [550, 0.05], [600, 0.35], [750, 0.7], [1200, 0.6], [1500, 0.4], [1600, 0.5], [1900, 0.3], [1980, 0]], year),
      yards: between([[-600, 0.8], [200, 0.4], [300, 0.05], [550, 0.05], [650, 0.6], [1900, 0.7], [1960, 0.5], [2010, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.4,
  fields: 1,
  // The beds of the rivers are dry for most of the year.
  banks: 0.5,
  // Roads across the fields with nothing beside them would draw lines from high up.
  waysBelow: 8_000,
  linesBelow: 7_000,
  // Lime plaster and earth, then grey concrete.
  roofs: [[0.74, 0.69, 0.60], [0.62, 0.59, 0.55]],
} satisfies Ground;
