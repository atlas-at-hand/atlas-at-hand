// How Vienna's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Fields and vineyards around the town from the Middle Ages, and fewer while the Roman camp's land lay waste.
      tilled: between([[-1000, 0.25], [100, 0.55], [450, 0.3], [900, 0.35], [1200, 0.8], [1900, 0.9]], year),
      wild: 1 - smooth(-500, 200, year) * 0.25 - smooth(1000, 1400, year) * 0.45,
      modern,
      // Meadow woods and backwaters along the Danube until its regulation in the 1870s.
      marsh: 1 - smooth(1870, 1900, year),
      stone: between([[100, 0], [150, 0.5], [400, 0.4], [500, 0.05], [1200, 0.1], [1400, 0.35], [1700, 0.6], [1830, 0.9], [1880, 1]], year),
      asphalt: smooth(1900, 1940, year),
      quays: smooth(1870, 1905, year),
      fresh: smooth(1700, 1900, year),
      thin: between([[380, 0], [450, 0.5], [900, 0.7], [1050, 0.3], [1200, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.58, 0.42, 0.34], [0.54, 0.45, 0.4]],
  wetland: [160, 162.5, 11_000, 13_000],
} satisfies Ground;
