// How Trier's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Farms of the Treveri, the villas around the Roman town, fewer fields after it, and open fields and vines from the Middle Ages on.
      tilled: between([[-100, 0.3], [50, 0.45], [150, 0.6], [350, 0.6], [480, 0.25], [800, 0.35], [1250, 0.75], [1900, 0.8]], year),
      wild: 1 - smooth(-200, 100, year) * 0.35 - smooth(900, 1300, year) * 0.4,
      modern,
      // Willows and gravel along the Mosel until its banks were straightened and dammed.
      marsh: 1 - smooth(1840, 1964, year) * 0.9,
      stone: between([[-17, 0], [60, 0.5], [120, 0.7], [400, 0.65], [480, 0.12], [950, 0.1], [1250, 0.45], [1700, 0.55], [1850, 0.85], [1890, 1]], year),
      asphalt: smooth(1905, 1955, year),
      quays: Math.max(smooth(1850, 1935, year), 0.4 * smooth(90, 150, year) * (1 - smooth(420, 520, year)), 0.2 * smooth(1300, 1420, year)),
      fresh: smooth(1750, 1900, year),
      // Grass over the Roman town as it emptied, over the ground cleared in 1674, and over ruins after 1944.
      thin: between([[270, 0], [276, 0.3], [295, 0], [400, 0], [450, 0.6], [900, 0.6], [1150, 0.2], [1250, 0], [1944, 0], [1945, 0.5], [1955, 0.2], [1965, 0]], year),
      // Vineyards, orchards and gardens behind the houses until the town filled the ground inside its wall.
      yards: between([[950, 0.9], [1800, 0.9], [1860, 0.7], [1900, 0.35], [1940, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.5, 0.42, 0.38], [0.44, 0.44, 0.46]],
  wetland: [125, 128, 11_000, 13_000],
} satisfies Ground;
