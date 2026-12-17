// How Amsterdam's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      // Peat bog until farmers drained it from about 1000. They grew grain at first, and as the peat sank the land
      // became wet meadow for cattle.
      tilled: between([[1000, 0.05], [1200, 0.45], [1350, 0.4], [1500, 0.15], [1900, 0.12]], year),
      wild: 1 - smooth(900, 1300, year) * 0.85,
      modern,
      marsh: between([[1000, 1], [1150, 0.85], [1300, 0.35], [1600, 0.15], [1900, 0.05], [1950, 0]], year),
      // Brick paving from the 16th century, which the map draws as stone.
      stone: between([[1250, 0], [1450, 0.25], [1600, 0.6], [1700, 0.85], [1900, 0.9]], year),
      asphalt: smooth(1925, 1975, year),
      // Wooden banks at first, and brick walls along the canals from the 16th century.
      quays: between([[1300, 0], [1500, 0.3], [1620, 0.9]], year),
      fresh: smooth(1950, 2000, year),
      // Open ground between the rows on the dikes while the town was young.
      thin: between([[1250, 0.7], [1400, 0.55], [1500, 0.4], [1600, 0.2], [1650, 0.05], [1700, 0]], year),
      // The long gardens behind the houses on the dikes and canals, built over from the 17th century on.
      yards: between([[1250, 1], [1500, 0.95], [1600, 0.8], [1700, 0.6], [1850, 0.5], [1900, 0.3], [1950, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // The Dam and its market stay paved; the gardens come from 60 m out.
  yardsAround: [0, 0, 60, 220],
  // Red and dark glazed tiles.
  roofs: [[0.5, 0.38, 0.33], [0.47, 0.4, 0.37]],
  // The peat that the polders were drained from lies below the sea.
  wetland: [-0.5, 1, 12_000, 14_000],
} satisfies Ground;
