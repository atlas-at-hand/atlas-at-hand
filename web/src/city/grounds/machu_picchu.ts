// How Machu Picchu's land and paths looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1931, 1990, year);
    return {
      // Maize and potatoes on the terraces while the estate lived, then the farmers' few fields, and grass since.
      tilled: between([[1000, 0.1], [1440, 0.15], [1460, 0.85], [1530, 0.85], [1570, 0.2], [1900, 0.15], [1907, 0.5], [1925, 0.3], [1960, 0.15]], year),
      // Cloud forest everywhere the Inca and later people did not clear (the trees in the tiles).
      wild: 0.85,
      modern,
      marsh: 0,
      // Paths and plazas of stone in the city; grass and weeds over them once it emptied, cleared again since 1912.
      stone: between([[1440, 0.1], [1460, 0.6], [1530, 0.6], [1600, 0.15], [1911, 0.15], [1915, 0.4], [1990, 0.5]], year),
      asphalt: smooth(1990, 2010, year),
      quays: 0,
      fresh: smooth(1960, 2000, year),
      thin: between([[1000, 0.9], [1440, 0.8], [1460, 0.35], [1530, 0.4], [1600, 0.85], [1911, 0.85], [1915, 0.55]], year),
      yards: between([[1450, 0.3], [1530, 0.3], [1600, 0], [1990, 0.2]], year),
    };
  },
  // The old paving is kept within the sites; Aguas Calientes's streets are concrete and asphalt.
  paved: [0, 0, 1200, 1800],
  green: 0.95,
  // Thatch of ichu grass; corrugated iron and concrete today.
  roofs: [[0.55, 0.47, 0.36], [0.6, 0.56, 0.52]],
  lawns: 0.7,
} satisfies Ground;
