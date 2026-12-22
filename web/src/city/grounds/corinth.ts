// How the land between the two gulfs and the streets of Corinth looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1985, year);
    return {
      // Barley, vines and olives on the coastal plain, fewest after 146 BCE and in the 7th century.
      tilled: between([[-6500, 0.03], [-2500, 0.15], [-1100, 0.05], [-700, 0.35], [-400, 0.6], [-147, 0.55], [-140, 0.3], [100, 0.65], [400, 0.5], [650, 0.15], [1100, 0.45], [1400, 0.25], [1800, 0.4], [1825, 0.2], [1900, 0.6], [2000, 0.6]], year),
      // Pines, oaks and scrub on the hills and the Isthmus.
      wild: between([[-6500, 0.75], [-2500, 0.55], [-1000, 0.65], [-400, 0.25], [100, 0.2], [650, 0.55], [1100, 0.35], [1400, 0.5], [1900, 0.3], [2000, 0.2]], year),
      modern,
      marsh: 0,
      stone: between([[-600, 0], [-400, 0.2], [-146, 0.2], [-140, 0], [-44, 0], [60, 0.6], [170, 0.75], [400, 0.55], [600, 0.2], [1000, 0.2], [1450, 0.1], [1800, 0.15], [1890, 0.3]], year),
      asphalt: smooth(1930, 1970, year),
      quays: smooth(1880, 1940, year),
      fresh: Math.max(modern, smooth(-60, 60, year) * (1 - smooth(300, 600, year))),
      // Grass between the houses of the hamlets, the Ottoman gardens and the villages.
      thin: between([[-6500, 0.8], [-900, 0.75], [-600, 0.45], [-400, 0.25], [-147, 0.25], [-140, 0.9], [-44, 0.8], [100, 0.1], [270, 0.2], [450, 0.4], [650, 0.8], [1100, 0.3], [1350, 0.7], [1800, 0.65], [1860, 0.5], [1930, 0.2]], year),
      yards: 0.4,
    };
  },
  paved: [0, 0, -2, -1],
  // A plain of orchards under hills that are dry and yellow in summer.
  green: 0.25,
  dry: 0.5,
  // Corinth's pale clay tiles, and the red ones of today's villages.
  roofs: [[0.7, 0.54, 0.41], [0.68, 0.47, 0.38]],
  waysBelow: 12_000,
  linesBelow: 14_000,
} satisfies Ground;
