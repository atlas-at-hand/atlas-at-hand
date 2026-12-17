// How Madrid's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Wheat, barley, vines and olives on the dry plateau, holm oak woods where nobody tilled, and the court's orchards and
  // gardens by the Manzanares.
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      tilled: between([[1, 0.35], [400, 0.3], [700, 0.2], [900, 0.4], [1100, 0.55], [1300, 0.7], [1561, 0.8], [1700, 0.85], [1950, 0.8]], year),
      wild: 1 - smooth(800, 1300, year) * 0.4 - smooth(1500, 1700, year) * 0.3,
      modern,
      marsh: 0,
      // The streets were of earth until the court paved them with cobbles from the late 16th century.
      stone: between([[1100, 0.05], [1560, 0.15], [1620, 0.45], [1765, 0.75], [1880, 0.95]], year),
      asphalt: smooth(1910, 1960, year),
      // The walls of the Manzanares's channel, from 1914.
      quays: smooth(1914, 1930, year),
      fresh: smooth(1950, 2000, year),
      // Gardens and empty ground between the houses of Mayrit and the medieval town, which filled once the court came.
      thin: between([[860, 0.65], [1085, 0.55], [1300, 0.45], [1561, 0.35], [1650, 0.2], [1750, 0.1], [1850, 0]], year),
      // Kitchen gardens, orchards and vines in the yards and behind the houses, until the 19th century built over them.
      yards: between([[860, 0.85], [1561, 0.8], [1700, 0.65], [1800, 0.45], [1870, 0.15], [1950, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // The plateau's grass is dry and pale for most of the summer.
  green: 0.45,
  // Red tiles, then tiles, concrete and gravel.
  roofs: [[0.60, 0.45, 0.36], [0.58, 0.50, 0.44]],
  // The earth roads out of town would show as lines across the fields from higher up.
  waysBelow: 7_000,
  // The yards are fewest around the Plaza Mayor and the Puerta del Sol and come within 600 m of them.
  yardsAround: [80, -110, 90, 600],
} satisfies Ground;
