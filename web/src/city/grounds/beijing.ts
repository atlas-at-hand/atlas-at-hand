// How Beijing's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      tilled: smooth(-1100, -500, year),
      wild: 1 - smooth(-1000, 500, year) * 0.8,
      modern,
      marsh: 0,
      // Streets of earth, and some of stone slabs on the ways of the court. Asphalt from the republic on.
      stone: between([[1400, 0.1], [1900, 0.15], [1915, 0.4]], year),
      asphalt: smooth(1915, 1960, year),
      quays: smooth(1420, 1600, year) * 0.6,
      fresh: smooth(1950, 1990, year),
      // Zhongdu lay waste after the Mongols burned it.
      thin: between([[1210, 0], [1225, 0.5], [1260, 0.3], [1290, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.8,
  // Grey tiles.
  roofs: [[0.47, 0.46, 0.44], [0.55, 0.54, 0.52]],
} satisfies Ground;
