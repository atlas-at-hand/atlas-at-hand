// How Hanoi's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1960, 2005, year);
    return {
      // Wet rice on nearly all the land of the delta that the villages did not take, two crops a year.
      tilled: between([[-300, 0.75], [1000, 0.85], [1900, 0.9]], year),
      wild: between([[-300, 0.2], [1000, 0.08]], year),
      modern,
      // Reeds and pools in the low ground between the villages, drained and built on as the city grew.
      marsh: between([[-300, 0.8], [1010, 0.6], [1900, 0.45], [1960, 0.3], [2000, 0]], year),
      // The French paved the streets of the old quarter and their own with stone and tar.
      stone: smooth(1888, 1930, year) * 0.5,
      asphalt: smooth(1920, 1970, year),
      // The lakes in the middle had stone banks from the 1890s, and most of the others since the 1990s.
      quays: smooth(1888, 1930, year) * 0.5 + smooth(1995, 2015, year) * 0.5,
      fresh: smooth(1990, 2010, year),
      // The Mongols, the Ming and the wars of the 1780s left quarters empty.
      thin: between([[1010, 0.25], [1200, 0.1], [1258, 0.4], [1300, 0.2], [1407, 0.35], [1440, 0.15], [1600, 0.05], [1786, 0.3], [1820, 0.2], [1890, 0.1], [1930, 0]], year),
      // Gardens, ponds and bamboo behind the houses, until the city was built up after 1960.
      yards: between([[1000, 1], [1890, 0.8], [1960, 0.25], [1990, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  paddies: 1,
  // The Red River carries much silt, held in the land picture's alpha.
  silt: 1,
  // The courts of the palaces were gardens more than bare ground.
  lawns: 0.7,
  // The streams and ponds of the delta have banks of mud and grass, and narrow water keeps its dark colour.
  banks: 0.3,
  canals: 1,
  // Reeds and pools only in the lowest ground.
  wetland: [6, 8, 9_000, 13_000],
  // Roads across the fields with nothing beside them would draw lines from high up.
  waysBelow: 7_000,
  // Walls, dikes and ramparts too, which from higher up are lines a pixel wide.
  linesBelow: 7_000,
  // Fewest gardens behind the houses in the old quarter, the most from 450 m around it.
  yardsAround: [360, 110, 60, 450],
  // Thatch and brown tiles, then concrete and red and grey roofs.
  roofs: [[0.50, 0.42, 0.34], [0.60, 0.57, 0.54]],
} satisfies Ground;
