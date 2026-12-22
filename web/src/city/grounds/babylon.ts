// How the land and streets of Babylon and Hillah looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1940, 1990, year);
    return {
      // Barley and date gardens on the watered plain: most under Nebuchadnezzar and the Persians, less as canals silted up.
      tilled: between([[-2300, 0.55], [-1750, 0.85], [-1550, 0.5], [-1300, 0.7], [-950, 0.45], [-700, 0.6], [-560, 0.95], [-300, 0.85], [200, 0.7], [600, 0.75], [1000, 0.55], [1300, 0.5], [1870, 0.35], [1920, 0.55], [1970, 0.75]], year),
      wild: 0.15,
      modern,
      // The Euphrates flooded the low land each spring until the barrages and dams of the 20th century.
      marsh: between([[-2300, 0.4], [-560, 0.2], [100, 0.35], [900, 0.45], [1900, 0.45], [1960, 0.05]], year),
      // Baked brick and slabs on the great streets of Nebuchadnezzar's city.
      stone: between([[-620, 0], [-580, 0.35], [-300, 0.3], [100, 0]], year),
      asphalt: smooth(1920, 1965, year),
      quays: between([[-610, 0], [-590, 0.6], [0, 0.4], [150, 0], [1950, 0], [1985, 0.6]], year),
      fresh: smooth(1930, 1985, year),
      // Dusty ground between the houses while the city lay half empty, and over its ruins.
      thin: between([[-2300, 0.5], [-1750, 0.15], [-1580, 0.6], [-1300, 0.3], [-950, 0.45], [-700, 0.25], [-685, 0.8], [-600, 0.25], [-540, 0.05], [-300, 0.25], [100, 0.7], [900, 0.8], [1150, 0.4], [1900, 0.2], [1960, 0.1]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.9,
  dry: 0.8,
  // Roofs of earth on palm beams, and of concrete today.
  roofs: [[0.66, 0.57, 0.44], [0.62, 0.57, 0.49]],
} satisfies Ground;
