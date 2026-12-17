// How Bangkok's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 1995, year);
    return {
      // Wet rice on the delta, spreading with every canal dug, and the rice trade after 1855. Orchards on the west bank are trees.
      tilled: between([[1350, 0.35], [1550, 0.45], [1700, 0.55], [1850, 0.7], [1900, 0.9], [1950, 0.85]], year),
      // Swamp forest and nipa palms along the water before the canals.
      wild: between([[1350, 0.85], [1550, 0.75], [1700, 0.55], [1850, 0.35], [1900, 0.2]], year),
      modern,
      // Most of the delta was swamp until the canals drained it for rice.
      marsh: between([[1350, 0.8], [1550, 0.7], [1700, 0.55], [1800, 0.45], [1900, 0.25], [1960, 0.1], [1985, 0]], year),
      // Lanes of beaten earth and plank walks, a few paved roads from the 1860s, asphalt from the 1930s.
      stone: smooth(1862, 1920, year) * 0.45,
      asphalt: smooth(1930, 1975, year),
      // Walls against floods along the river since the 1980s.
      quays: smooth(1960, 1995, year) * 0.7,
      fresh: smooth(1950, 2000, year),
      // Grass and trees between the houses on posts until the shophouses and lanes filled the blocks.
      thin: between([[1350, 0.75], [1850, 0.6], [1920, 0.35], [1960, 0]], year),
      // Gardens and fruit trees around the houses until the city filled in.
      yards: between([[1350, 0.9], [1850, 0.85], [1920, 0.6], [1960, 0.4], [1990, 0.2]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  paddies: 1,
  canals: 1,
  banks: 0.4,
  // Thatch of nipa palm and old tiles, then corrugated iron and concrete.
  roofs: [[0.50, 0.42, 0.34], [0.58, 0.56, 0.53]],
  wetland: [4, 7, 11_000, 13_000],
  yardsAround: [-1000, 0, 250, 1300],
  // The courts of the temples and palaces had lawns and trees between their halls.
  lawns: 0.4,
  // Walls and bridges along lines are a pixel wide from higher up.
  linesBelow: 7_000,
} satisfies Ground;
