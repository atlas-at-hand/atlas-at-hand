// How the land of Great Zimbabwe and its paths looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1960, 2005, year);
    return {
      // Small fields of millet and sorghum in the valleys, more while the city was large, and many more since the 20th century.
      tilled: between([[300, 0.05], [1000, 0.12], [1300, 0.3], [1420, 0.35], [1550, 0.18], [1850, 0.15], [1930, 0.3], [2000, 0.5]], year),
      // Open woods of msasa, cut for firewood and poles around the city and again for today's villages.
      wild: between([[300, 0.6], [1000, 0.5], [1300, 0.35], [1420, 0.3], [1700, 0.5], [1900, 0.45], [2000, 0.25]], year),
      modern,
      marsh: 0,
      stone: 0,
      asphalt: smooth(1950, 1985, year) * 0.2,
      quays: 0,
      fresh: smooth(1960, 2005, year),
      // Trodden earth and grass between the houses at every date.
      thin: between([[300, 0.9], [1200, 0.65], [1400, 0.45], [1600, 0.8], [1900, 0.9], [2000, 0.8]], year),
      yards: 0.35,
    };
  },
  paved: [0, 0, -2, -1],
  // Grass is green in the rains and pale yellow in the dry months.
  green: 0.5,
  dry: 0.4,
  banks: 0.4,
  // Thatch gone grey, and sheets of iron and asbestos cement.
  roofs: [[0.6, 0.52, 0.38], [0.66, 0.64, 0.61]],
  waysBelow: 12_000,
  linesBelow: 9_000,
} satisfies Ground;
