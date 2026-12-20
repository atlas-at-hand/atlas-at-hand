// How Toledo's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Wheat and barley on the plain, olives and vines on the dry hills, holm oaks where nobody tilled, and the irrigated
  // orchards of the Vega and the Huerta del Rey along the Tagus.
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      tilled: between([[-400, 0.25], [1, 0.45], [400, 0.4], [711, 0.35], [900, 0.45], [1100, 0.55], [1300, 0.65], [1561, 0.75], [1700, 0.65], [1950, 0.75]], year),
      wild: 1 - smooth(-200, 300, year) * 0.25 - smooth(900, 1400, year) * 0.35,
      modern,
      marsh: 0,
      // The steep lanes of the rock were paved with stones early; those outside stayed earth into the 19th century.
      stone: between([[1, 0.1], [450, 0.05], [1000, 0.15], [1300, 0.3], [1560, 0.55], [1800, 0.75], [1900, 0.95]], year),
      asphalt: smooth(1920, 1965, year),
      quays: 0,
      fresh: smooth(1950, 2000, year),
      // Gardens and empty ground between the houses of the rock, most after the Visigoths and after the court left.
      thin: between([[-400, 0.6], [1, 0.4], [400, 0.35], [711, 0.5], [900, 0.3], [1085, 0.2], [1300, 0.1], [1561, 0.05], [1650, 0.3], [1800, 0.3], [1900, 0.1], [1960, 0]], year),
      // Patios with fig trees, vines and wells behind the walls of the houses.
      yards: between([[711, 0.7], [1200, 0.6], [1561, 0.45], [1700, 0.6], [1900, 0.4], [1970, 0.2]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // The grass of the hills is dry and pale for most of the summer.
  green: 0.4,
  // Red tiles, then tiles, concrete and gravel.
  roofs: [[0.62, 0.46, 0.36], [0.58, 0.50, 0.44]],
  waysBelow: 7_000,
  // The yards are fewest between Zocodover and the cathedral and come within 700 m of them.
  yardsAround: [250, -90, 120, 700],
} satisfies Ground;
