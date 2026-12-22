// How the plain of Bagan looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1970, 2010, year);
    return {
      // Millet, sesame and beans on dry ground. The plain was fullest of people around 1200, and most of it lay open for centuries after that.
      tilled: between([[650, 0.15], [1000, 0.35], [1200, 0.55], [1300, 0.4], [1400, 0.3], [1780, 0.45], [1890, 0.65], [1990, 0.8]], year),
      // Thorn and scrub. The woods of the plain went into the fires that baked its bricks, and grew back in part.
      wild: between([[650, 0.8], [1000, 0.6], [1200, 0.3], [1300, 0.35], [1450, 0.6], [1780, 0.5], [1890, 0.35], [1990, 0.3]], year),
      modern,
      marsh: 0,
      // Yards and roads of earth and sand.
      stone: 0,
      asphalt: smooth(1935, 1995, year),
      quays: 0,
      fresh: smooth(1990, 2010, year),
      thin: between([[650, 0], [1290, 0], [1310, 0.35], [1400, 0.1], [1500, 0]], year),
      yards: between([[650, 1], [1200, 0.8], [1890, 0.95], [1980, 0.8], [2015, 0.5]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.6,
  dry: 0.55,
  fields: 1,
  lawns: 0.25,
  canals: 1,
  waysBelow: 7_000,
  linesBelow: 9_000,
  // Thatch, then iron sheets, tiles and concrete.
  roofs: [[0.52, 0.44, 0.35], [0.58, 0.52, 0.48]],
} satisfies Ground;
