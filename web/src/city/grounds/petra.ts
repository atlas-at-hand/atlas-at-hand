// How the land and the streets of Petra and Wadi Musa looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1965, 2010, year);
    return {
      // Barley and wheat, olives and vines on the terraces of the high land in the east, most of all under the Nabataeans and the Romans.
      tilled: between([[-7000, 0.1], [-1000, 0.2], [-700, 0.3], [-300, 0.2], [50, 0.7], [350, 0.65], [600, 0.45], [1100, 0.25], [1800, 0.2], [1950, 0.3], [2000, 0.35]], year),
      // Open woods of oak and juniper on the heights, cut over time.
      wild: between([[-7000, 0.5], [-700, 0.35], [50, 0.2], [700, 0.25], [1850, 0.2], [1950, 0.1]], year),
      modern,
      marsh: 0,
      // The paved street and the courts of the temples.
      stone: between([[-60, 0], [80, 0.6], [363, 0.4], [600, 0.3], [800, 0], [1960, 0], [1995, 0.3]], year),
      asphalt: smooth(1960, 1995, year),
      quays: 0,
      fresh: smooth(1965, 2000, year),
      // The city thinned after the earthquake of 363, and then lay empty.
      thin: between([[-60, 0.3], [50, 0], [300, 0.05], [363, 0.45], [551, 0.6], [700, 0.9], [1900, 0.9], [2000, 0.3]], year),
      yards: 0.2,
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.1,
  dry: 0.9,
  slopes: 1,
  banks: 0,
  // The rose sandstone runs from north to south through Petra, with pale limestone in the east and older dark rock down in the west.
  rock: { pale: [0.72, 0.52, 0.41], dark: [0.58, 0.38, 0.30], belt: [-4_200, 1_900, 500] },
  // Flat roofs of earth on sandstone, and then of concrete.
  roofs: [[0.66, 0.53, 0.42], [0.72, 0.68, 0.62]],
  waysBelow: 7_000,
  linesBelow: 9_000,
} satisfies Ground;
