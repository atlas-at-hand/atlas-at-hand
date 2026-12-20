// How Luoyang's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Millet and wheat on the loess of the Luo plain since the Zhou. Streets of earth until the 20th century. After 1127
  // most of the Tang city went back to fields, and the Han and Wei city after 534.
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      tilled: between([[-1100, 0.4], [-200, 0.75], [1900, 0.85]], year),
      wild: 1 - 0.8 * smooth(-1100, 600, year),
      modern,
      marsh: 0,
      stone: between([[1373, 0.05], [1900, 0.1], [1930, 0.3]], year),
      asphalt: smooth(1930, 1985, year),
      quays: 0,
      fresh: smooth(1950, 1990, year),
      thin: between([[530, 0], [534, 0.5], [600, 0.3], [1100, 0], [1127, 0.6], [1250, 0.5], [1500, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.75,
  // Grey tiles.
  roofs: [[0.47, 0.46, 0.44], [0.55, 0.54, 0.52]],
} satisfies Ground;
