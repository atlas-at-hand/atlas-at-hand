// How Seville's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Wheat on the plain, olives on the Aljarafe and orchards around the walls. The wet land by the river was pasture.
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      tilled: between([[-3000, 0.12], [-800, 0.25], [-200, 0.4], [100, 0.62], [400, 0.5], [700, 0.42], [950, 0.6], [1200, 0.72], [1249, 0.5], [1500, 0.62], [1900, 0.75], [1980, 0.7]], year),
      wild: 1 - smooth(-800, 100, year) * 0.35 - smooth(900, 1200, year) * 0.15 - smooth(1500, 1900, year) * 0.15,
      modern,
      marsh: 0,
      // Beaten earth, stone in the Roman streets, bricks set on edge from the 14th century, cobbles in the 19th.
      stone: between([[-50, 0.1], [50, 0.45], [400, 0.3], [712, 0.15], [1400, 0.2], [1600, 0.45], [1850, 0.75], [1920, 0.9]], year),
      asphalt: smooth(1920, 1965, year),
      // The walls of the quays along the old town.
      quays: smooth(1860, 1930, year),
      fresh: smooth(1950, 2000, year),
      // Gardens and empty plots between the houses, most in the north of the walled town.
      thin: between([[-3000, 0.9], [-700, 0.6], [100, 0.25], [400, 0.45], [712, 0.5], [1050, 0.3], [1200, 0.25], [1249, 0.55], [1500, 0.3], [1650, 0.4], [1800, 0.25], [1900, 0]], year),
      // Orchards and yards behind the houses until the 20th century built over them.
      yards: between([[-700, 0.8], [1100, 0.75], [1500, 0.7], [1850, 0.55], [1950, 0.15], [1970, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // The grass of the plain is dry and yellow from June to October.
  green: 0.35,
  // Curved red tiles and flat roofs of brick, then concrete and gravel.
  roofs: [[0.63, 0.47, 0.37], [0.62, 0.55, 0.49]],
  // The earth roads across the plain would show as lines from higher up.
  waysBelow: 7_000,
  // The yards are fewest around the cathedral and the Plaza de San Francisco.
  yardsAround: [-60, 150, 120, 900],
} satisfies Ground;
