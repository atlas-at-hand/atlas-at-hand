// How the land around Aksum looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1965, 2010, year);
    return {
      // Teff, wheat and barley. fields.webp says where, and this which share is under crops: more while the city was large, less after it.
      tilled: between([[-800, 0.5], [300, 0.8], [560, 0.85], [750, 0.5], [1100, 0.45], [1520, 0.65], [1620, 0.45], [1850, 0.7], [1960, 0.85]], year),
      // Open woods on the hills, which the ground also shows between the houses, so the numbers are low. People cut them for the city's fires, and they grew back in part.
      wild: between([[-800, 0.4], [100, 0.3], [560, 0.05], [900, 0.15], [1300, 0.12], [1800, 0.04], [2000, 0.04]], year),
      modern,
      marsh: 0,
      stone: between([[200, 0], [330, 0.25], [600, 0.2], [900, 0], [1960, 0], [2005, 0.15]], year),
      asphalt: smooth(1995, 2012, year) * 0.5,
      quays: 0,
      fresh: smooth(1965, 2010, year) * 0.5,
      // Trodden earth, stones and grass between the houses.
      thin: between([[-800, 0.7], [100, 0.5], [400, 0.3], [600, 0.3], [800, 0.7], [1500, 0.4], [1620, 0.6], [1900, 0.45], [2000, 0.35]], year),
      yards: 0.35,
    };
  },
  paved: [0, 0, -2, -1],
  // Green in the rains from June to September, straw and brown earth in the other months.
  green: 0.14,
  fields: 1,
  banks: 0.4,
  // Earth and thatch, and sheets of iron.
  roofs: [[0.64, 0.55, 0.41], [0.66, 0.64, 0.61]],
  waysBelow: 12_000,
  linesBelow: 9_000,
} satisfies Ground;
