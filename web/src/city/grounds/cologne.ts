// How Cologne's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Clearings of the first farmers on the loess, the farms and villas around the Roman town, fewer after it, and open fields
      // from the Middle Ages on.
      tilled: between([[-5300, 0.08], [-4900, 0.12], [-1200, 0.2], [-50, 0.35], [60, 0.55], [250, 0.65], [460, 0.3], [800, 0.4], [1250, 0.8], [1900, 0.85]], year),
      wild: 1 - smooth(-3000, 50, year) * 0.45 - smooth(900, 1300, year) * 0.4,
      modern,
      // Willows, old arms and gravel along the Rhine until its regulation and the quays of the 19th century.
      marsh: 1 - smooth(1810, 1900, year) * 0.9,
      stone: between([[30, 0], [80, 0.6], [350, 0.6], [470, 0.1], [950, 0.1], [1250, 0.45], [1700, 0.6], [1850, 0.9], [1880, 1]], year),
      asphalt: smooth(1900, 1950, year),
      quays: Math.max(smooth(1840, 1900, year), 0.3 * smooth(1180, 1250, year)),
      fresh: smooth(1750, 1900, year),
      // Grass over Roman quarters that fell empty, and over ruins and cleared ground after 1942.
      thin: between([[340, 0], [360, 0.35], [470, 0.6], [900, 0.5], [1100, 0.2], [1200, 0], [1941, 0], [1945, 0.65], [1955, 0.25], [1970, 0]], year),
      // Vineyards, orchards and gardens behind the houses until the city filled the ground inside its wall.
      yards: between([[950, 0.9], [1794, 0.9], [1850, 0.7], [1880, 0.35], [1935, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.5, 0.42, 0.38], [0.48, 0.43, 0.41]],
  wetland: [41, 44, 11_000, 13_000],
} satisfies Ground;
