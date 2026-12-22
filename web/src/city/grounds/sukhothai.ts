// How the land of Sukhothai looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1965, 2005, year);
    return {
      // Rice around the villages, most while the kingdom stood. The north was almost empty of people from 1584 and again after 1775.
      tilled: between([[1100, 0.25], [1250, 0.4], [1300, 0.65], [1400, 0.75], [1480, 0.6], [1583, 0.5], [1590, 0.15], [1750, 0.25], [1780, 0.12], [1850, 0.35], [1900, 0.5], [1960, 0.8], [1990, 0.95]], year),
      // Dry forest between the fields.
      wild: between([[1100, 0.8], [1250, 0.6], [1300, 0.4], [1400, 0.35], [1583, 0.5], [1600, 0.75], [1780, 0.8], [1900, 0.6], [1960, 0.3], [1990, 0.12]], year),
      modern,
      // The low ground by the Yom floods in the rains.
      marsh: between([[1100, 0.4], [1400, 0.3], [1600, 0.4], [1900, 0.3], [1970, 0.1], [2000, 0.03]], year),
      // Lanes of beaten earth.
      stone: 0,
      asphalt: smooth(1950, 1990, year),
      quays: 0,
      fresh: smooth(1970, 2000, year),
      // Grass and bush among the ruins.
      thin: between([[1100, 0.5], [1350, 0.35], [1583, 0.5], [1590, 0.85], [1900, 0.8], [1960, 0.5], [1990, 0.2]], year),
      yards: between([[1100, 1], [1350, 0.85], [1900, 0.95], [1980, 0.7], [2010, 0.45]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.9,
  paddies: 0.9,
  fields: 1,
  lawns: 0.6,
  canals: 1,
  waysBelow: 8_000,
  linesBelow: 9_000,
  // Thatch of grass and old tiles, then iron sheets and concrete.
  roofs: [[0.51, 0.43, 0.34], [0.58, 0.54, 0.50]],
} satisfies Ground;
