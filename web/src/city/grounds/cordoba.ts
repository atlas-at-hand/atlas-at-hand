// How Córdoba's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Wheat and olives on the campiña south of the river and on the foot of the sierra, orchards in the valley, and holm
  // oak and scrub on the Sierra Morena, where nobody tilled.
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      tilled: between([[-200, 0.45], [100, 0.6], [400, 0.45], [700, 0.4], [900, 0.65], [1000, 0.7], [1013, 0.5], [1300, 0.5], [1600, 0.65], [1900, 0.75], [1980, 0.7]], year),
      wild: 1 - smooth(-100, 100, year) * 0.25 - smooth(800, 1000, year) * 0.2,
      modern,
      marsh: 0,
      // Streets of beaten earth, paved with stones in the Roman town and again, in the centre, from the 16th century.
      stone: between([[-50, 0.1], [50, 0.45], [400, 0.3], [712, 0.15], [1500, 0.2], [1600, 0.45], [1850, 0.75], [1920, 0.9]], year),
      asphalt: smooth(1920, 1965, year),
      // The walls of the river's banks along the old town, from the 1950s.
      quays: smooth(1950, 1975, year),
      fresh: smooth(1950, 2000, year),
      // Gardens and empty plots between the houses of Corduba's last centuries and of the Castilian town.
      thin: between([[-150, 0.6], [100, 0.25], [400, 0.45], [712, 0.55], [900, 0.25], [1013, 0.5], [1236, 0.55], [1500, 0.35], [1800, 0.2], [1900, 0]], year),
      // Orchards and yards behind the houses until the 20th century built over them.
      yards: between([[-150, 0.8], [900, 0.75], [1500, 0.7], [1850, 0.55], [1950, 0.15], [1970, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // The grass of the valley is dry and yellow from June to October.
  green: 0.35,
  // Curved red tiles, then tiles, concrete and gravel.
  roofs: [[0.62, 0.44, 0.34], [0.60, 0.52, 0.46]],
  // The earth roads across the campiña would show as lines from higher up.
  waysBelow: 7_000,
  // The yards are fewest around the Great Mosque and the Corredera and come within 900 m of them.
  yardsAround: [1900, -150, 120, 900],
} satisfies Ground;
