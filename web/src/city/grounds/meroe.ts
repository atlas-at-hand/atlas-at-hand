// How the land of Meroe and its paths looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2005, year);
    return {
      // Sorghum on the strip that the Nile floods, more of it while the city was large, and pumps since the 20th century.
      tilled: between([[-950, 0.3], [-300, 0.5], [50, 0.65], [350, 0.4], [600, 0.3], [1500, 0.4], [1910, 0.55], [1970, 0.85]], year),
      // Thorn savanna, greener in ancient times than now.
      wild: between([[-950, 0.6], [-300, 0.45], [100, 0.35], [500, 0.45], [1500, 0.3], [1900, 0.2], [1990, 0.08]], year),
      modern,
      // The lowest land goes under water in most summers.
      marsh: between([[-950, 0.35], [100, 0.2], [1900, 0.15], [1970, 0.05]], year),
      stone: 0,
      asphalt: smooth(1995, 2010, year) * 0.25,
      quays: 0,
      fresh: smooth(1960, 2005, year),
      // Trodden earth between the houses at every date, and rubble once the city had emptied.
      thin: between([[-950, 0.85], [-400, 0.35], [100, 0.15], [300, 0.4], [420, 0.8], [1900, 0.75], [2000, 0.6]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.55,
  // Sand and gravel with sparse grass away from the river.
  dry: 0.85,
  // Roofs of earth on palm and acacia beams, and today of earth and iron sheets.
  roofs: [[0.64, 0.53, 0.4], [0.66, 0.58, 0.48]],
} satisfies Ground;
