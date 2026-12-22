// How the land and the streets of Mohenjo-daro looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1965, 2010, year);
    return {
      // Wheat, barley and cotton on the ground that the flood left wet. Few fields after the city, more with the canals of the Kalhoras,
      // and nearly all of the plain since the barrage at Sukkur.
      tilled: between([[-2800, 0.35], [-2500, 0.55], [-2200, 0.8], [-1900, 0.55], [-1700, 0.25], [-1000, 0.15], [-300, 0.3], [200, 0.45], [500, 0.35], [1350, 0.4], [1600, 0.4], [1750, 0.55], [1900, 0.65], [1931, 0.68], [1936, 0.9], [2010, 0.96]], year),
      // Tamarisk and thorn between the fields, cut for the brick kilns of the city and later for the canals.
      wild: between([[-2800, 0.8], [-2500, 0.65], [-2200, 0.45], [-1900, 0.5], [-1500, 0.65], [150, 0.5], [1350, 0.5], [1750, 0.4], [1932, 0.25], [2000, 0.1]], year),
      modern,
      marsh: between([[-2800, 0.35], [-1900, 0.3], [1700, 0.3], [1932, 0.1], [1990, 0]], year),
      // The streets were trodden earth. The paths of the site are brick today.
      stone: smooth(1970, 2000, year) * 0.3,
      asphalt: smooth(1950, 1985, year),
      quays: 0,
      fresh: smooth(1985, 2010, year),
      // Scrub between the houses: hardly any in the full city, much while it emptied, and in the villages.
      thin: between([[-2800, 0.6], [-2500, 0.3], [-2400, 0.05], [-1950, 0.05], [-1850, 0.4], [-1750, 0.8], [-1000, 0.9], [100, 0.7], [1900, 0.5], [2000, 0.3]], year),
      yards: between([[-2800, 0.6], [-2450, 0.1], [-1900, 0.1], [-1700, 0.6], [1950, 0.6], [2010, 0.35]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // A dry plain, green only where water is led.
  green: 0.55,
  dry: 0.55,
  paddies: 0.3,
  fields: 1,
  lawns: 0.2,
  banks: 0.35,
  canals: 1,
  waysBelow: 7_000,
  linesBelow: 9_000,
  // Roofs of earth, then more concrete.
  roofs: [[0.67, 0.58, 0.45], [0.66, 0.60, 0.53]],
} satisfies Ground;
