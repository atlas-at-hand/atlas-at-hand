// How Angkor's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    // Today's forest, which grew back over the plain after the court left in 1431, and today's fields and parks.
    const modern = smooth(1431, 1600, year);
    return {
      // Rice fields on the plain, fed by rain and by the canals, as far as the city reached. Fewer after it emptied.
      tilled: between([[800, 0.5], [950, 0.7], [1150, 0.85], [1300, 0.85], [1431, 0.7], [1550, 0.35], [1800, 0.4], [1950, 0.6], [2000, 0.7]], year),
      // Forest between the villages before the city, and over the old city after it.
      wild: between([[800, 0.5], [950, 0.3], [1150, 0.15], [1300, 0.15], [1431, 0.3], [1600, 0.75], [1900, 0.65], [2000, 0.4]], year),
      modern,
      // Wet ground in the low fields towards the lake.
      marsh: between([[800, 0.5], [1100, 0.3], [1500, 0.5], [1950, 0.4], [2000, 0.2]], year),
      // Roads of earth and laterite; asphalt from the 1930s around Siem Reap and to the temples.
      stone: 0.1,
      asphalt: smooth(1935, 2000, year),
      quays: 0,
      fresh: smooth(1960, 2005, year),
      // Grass and gardens between the houses on mounds.
      thin: between([[800, 0.8], [1200, 0.7], [1431, 0.8], [1960, 0.6], [2000, 0.3]], year),
      // Fruit trees and palms around the houses.
      yards: between([[800, 0.9], [1950, 0.85], [2000, 0.5]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  paddies: 1,
  canals: 1,
  banks: 0.3,
  // Thatch of palm leaves and grass, then corrugated iron and tiles.
  roofs: [[0.52, 0.44, 0.33], [0.60, 0.52, 0.46]],
  // The low fields towards the Tonle Sap, south of the town.
  wetland: [8, 11, 9_000, 13_000],
  yardsAround: [0, 0, 200, 1500],
  // The courts of the temples had grass and trees between their galleries.
  lawns: 0.6,
  linesBelow: 7_000,
} satisfies Ground;
