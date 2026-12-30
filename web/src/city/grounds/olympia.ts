// How the valley of Olympia looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Fields of the villages of Elis in the valley, a plain left to the floods in the Middle Ages, and orchards and maize today.
      tilled: between([[-3000, 0.04], [-1300, 0.15], [-1000, 0.08], [-500, 0.32], [150, 0.36], [600, 0.15], [900, 0.1], [1500, 0.2], [1850, 0.32], [1960, 0.6], [2000, 0.68]], year),
      // Pines, oaks and scrub on the soft hills of sand and clay.
      wild: between([[-3000, 0.7], [-500, 0.5], [150, 0.42], [700, 0.6], [1500, 0.5], [1850, 0.4], [2000, 0.46]], year),
      modern,
      // Wet ground along the rivers.
      marsh: between([[-3000, 0.35], [-400, 0.2], [600, 0.35], [1850, 0.25], [1960, 0.06]], year),
      stone: between([[-600, 0], [-300, 0.12], [150, 0.2], [600, 0.05], [1900, 0.1], [1960, 0.3]], year),
      asphalt: smooth(1935, 1970, year),
      quays: 0,
      fresh: Math.max(modern, 1 - smooth(300, 600, year)),
      thin: between([[-3000, 0.75], [-500, 0.55], [150, 0.45], [600, 0.6], [1500, 0.6], [1850, 0.5], [2000, 0.35]], year),
      yards: 0.6,
    };
  },
  paved: [0, 0, -2, -1],
  // The greenest corner of the Peloponnese.
  green: 0.62,
  roofs: [[0.7, 0.44, 0.32], [0.72, 0.47, 0.35]],
  waysBelow: 9_000,
  linesBelow: 12_000,
} satisfies Ground;
