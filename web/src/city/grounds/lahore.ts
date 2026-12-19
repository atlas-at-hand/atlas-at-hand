// How Lahore's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      // Wheat and orchards on the plain of the Bari Doab, more of it in the Mughal years and after the canals of the British.
      tilled: between([[1000, 0.55], [1240, 0.35], [1300, 0.45], [1580, 0.75], [1750, 0.55], [1800, 0.6], [1870, 0.85]], year),
      // Scrub and tamarisk by the Ravi and on the waste ground, cut back as the city grew.
      wild: 1 - smooth(1000, 1700, year) * 0.5,
      modern,
      marsh: 0,
      // Brick paving in the lanes of the walled city from the Mughals on.
      stone: between([[1100, 0], [1590, 0.15], [1650, 0.35], [1900, 0.4]], year),
      asphalt: smooth(1900, 1965, year),
      quays: 0,
      fresh: smooth(1930, 1990, year),
      // Ruins and gardens between the houses after the Mongols, and when the suburbs emptied in the 18th century.
      thin: between([[1230, 0], [1241, 0.6], [1270, 0.3], [1400, 0.2], [1590, 0.05], [1740, 0.1], [1780, 0.4], [1810, 0.2], [1900, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.5,
  // Burnt brick, and flat roofs of lime and earth.
  roofs: [[0.64, 0.52, 0.42], [0.62, 0.57, 0.52]],
} satisfies Ground;
