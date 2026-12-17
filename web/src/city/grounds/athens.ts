// How Athens's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1890, 1975, year);
    return {
      tilled: smooth(-900, -500, year) * (1 - 0.45 * smooth(560, 700, year) * (1 - smooth(1000, 1200, year))),
      wild: 1 - smooth(-800, -400, year) * 0.75,
      modern,
      marsh: 0,
      stone: between([[-600, 0], [-400, 0.25], [-100, 0.4], [130, 0.75], [267, 0.6], [600, 0.35], [1100, 0.3], [1450, 0.2], [1833, 0.15], [1900, 0.5]], year),
      asphalt: smooth(1905, 1955, year),
      quays: smooth(1840, 1930, year),
      fresh: Math.max(modern, 1 - smooth(-300, 100, year)),
      thin: between([[-1000, 0.8], [-600, 0.4], [-450, 0.1], [266, 0.05], [280, 0.6], [400, 0.3], [600, 0.8], [1000, 0.6], [1180, 0.3], [1350, 0.7], [1600, 0.4], [1834, 0.6], [1880, 0]], year),
    };
  },
  // The bare rock of the Acropolis.
  paved: [35, 20, 190, 260],
  green: 0,
  roofs: [[0.64, 0.47, 0.36], [0.66, 0.63, 0.58]],
} satisfies Ground;
