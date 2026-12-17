// How Xi'an's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Millet fields on the loess from Banpo on, most of the plain tilled by the Han. Streets of earth until the 20th
  // century. After 904 most of the Tang city went back to fields.
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      tilled: between([[-4800, 0.12], [-1000, 0.45], [-200, 0.8], [1900, 0.85]], year),
      wild: 1 - 0.8 * smooth(-3000, 600, year),
      modern,
      marsh: 0,
      stone: between([[1370, 0.05], [1900, 0.1], [1930, 0.3]], year),
      asphalt: smooth(1930, 1985, year),
      quays: 0,
      fresh: smooth(1950, 1990, year),
      thin: between([[880, 0], [904, 0.6], [1000, 0.5], [1370, 0.3], [1500, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.75,
  // Grey tiles.
  roofs: [[0.47, 0.46, 0.44], [0.55, 0.54, 0.52]],
} satisfies Ground;
