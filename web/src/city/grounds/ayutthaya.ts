// How Ayutthaya's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 1995, year);
    return {
      // Wet rice on the floodplain around the capital from the start, fewer hands after the fall of 1767, and the rice
      // trade after 1855.
      tilled: between([[1300, 0.55], [1450, 0.7], [1700, 0.8], [1767, 0.8], [1780, 0.55], [1850, 0.7], [1900, 0.9], [1960, 0.85]], year),
      // Swamp and floodplain forest along the rivers, which came back on the island after its fall.
      wild: between([[1300, 0.6], [1450, 0.4], [1700, 0.25], [1767, 0.25], [1790, 0.55], [1850, 0.45], [1900, 0.3], [1960, 0.15]], year),
      modern,
      // The plain floods each year from September to November, and lay wetter before the dams upstream.
      marsh: between([[1300, 0.55], [1700, 0.4], [1767, 0.4], [1800, 0.5], [1900, 0.35], [1960, 0.15], [1990, 0.05]], year),
      // Lanes of beaten earth and brick inside the walls, then roads of the 20th century.
      stone: between([[1300, 0.1], [1550, 0.25], [1767, 0.25], [1780, 0.05], [1900, 0.1], [1930, 0.35]], year),
      asphalt: smooth(1940, 1980, year),
      // Walls against floods along the rivers since the 1990s, raised after 2011.
      quays: smooth(1980, 2015, year) * 0.5,
      fresh: smooth(1950, 2000, year),
      // Grass and trees between the houses, and after 1767 the island gone back to grass and brush among the ruins.
      thin: between([[1300, 0.7], [1500, 0.55], [1700, 0.45], [1767, 0.45], [1775, 0.9], [1850, 0.85], [1930, 0.6], [1970, 0.3], [1990, 0.2]], year),
      // Gardens and fruit trees around the houses.
      yards: between([[1300, 0.9], [1700, 0.8], [1767, 0.8], [1775, 0.95], [1950, 0.7], [1990, 0.4]], year),
    };
  },
  paved: [0, 600, -2, -1],
  green: 1,
  paddies: 1,
  canals: 1,
  banks: 0.4,
  // Thatch of palm leaves and old tiles, then corrugated iron and concrete.
  roofs: [[0.50, 0.42, 0.34], [0.58, 0.56, 0.53]],
  wetland: [3, 6, 10_000, 13_000],
  yardsAround: [-400, 600, 300, 1800],
  // The courts of the temples and palaces had lawns and trees between their halls, and the ruins stand in grass.
  lawns: 0.6,
  // Walls and bridges along lines are a pixel wide from higher up.
  linesBelow: 7_000,
} satisfies Ground;
