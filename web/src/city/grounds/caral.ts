// How the land around Caral looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Cotton, squash, beans and sweet potato on small plots along the Supe, sugar cane on the estates, and maize, chilli and fruit today.
  // Where the water does not reach there is bare desert (`dry`, and the valley in the land picture).
  ages: (year) => {
    const modern = smooth(1955, 1995, year);
    return {
      tilled: between([[-3100, 0.12], [-2900, 0.3], [-2500, 0.65], [-2200, 0.7], [-1800, 0.45], [-900, 0.5], [900, 0.6], [1450, 0.7], [1560, 0.4], [1700, 0.6], [1900, 0.85]], year),
      // The dry wood of huarango on the valley's floor, cut little by little.
      wild: between([[-3100, 0.75], [-2500, 0.4], [-1800, 0.35], [900, 0.25], [1700, 0.15], [1950, 0.05]], year),
      modern,
      // Wet ground with reeds by the river, drained in part by the first farmers.
      marsh: between([[-3100, 0.5], [-2500, 0.25], [1500, 0.2], [1950, 0]], year),
      stone: 0,
      // Most lanes of the villages are earth to this day.
      asphalt: 0.25 * smooth(1955, 2005, year),
      quays: 0,
      fresh: smooth(1960, 2000, year),
      // Sand blows in between the houses, and covered the city once it was left.
      thin: between([[-3000, 0.7], [-2600, 0.55], [-2100, 0.55], [-1850, 0.7], [1900, 0.5], [1970, 0]], year),
      // Bare earth and sand between the houses.
      yards: 0,
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.55,
  dry: 1,
  // Bare hills of one colour, whose layers hardly show.
  rock: { pale: [0.72, 0.63, 0.48], dark: [0.66, 0.57, 0.43], belt: [-20_000, 20_000, 1] },
  waysBelow: 9_000,
  // Roofs of mats and earth, then of iron sheets and concrete, under the same dust.
  roofs: [[0.68, 0.59, 0.45], [0.62, 0.58, 0.52]],
} satisfies Ground;
