// How the land and the streets of Vijayanagara looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1965, 2010, year);
    return {
      // Rice under the canals, and millet and beans on the dry plain. The dam of 1953 brought water to much more of it.
      tilled: between([[-2000, 0], [600, 0.15], [1336, 0.3], [1400, 0.5], [1520, 0.75], [1565, 0.7], [1600, 0.35], [1800, 0.45], [1950, 0.6], [1970, 0.85]], year),
      // Thorn and low woods on the plain and between the rocks, cut for fuel while the city stood.
      wild: between([[-2000, 0.7], [600, 0.6], [1336, 0.45], [1450, 0.2], [1565, 0.15], [1650, 0.5], [1850, 0.45], [1950, 0.35], [2000, 0.25]], year),
      modern,
      marsh: 0,
      // Streets of beaten earth, with stone in the courts and at the gates.
      stone: between([[1336, 0], [1500, 0.2], [1565, 0.2], [1600, 0]], year),
      asphalt: smooth(1935, 1995, year),
      quays: 0,
      fresh: smooth(1975, 2010, year),
      // Yards and grass between the houses, and more of both once the city was left.
      thin: between([[600, 0.7], [1336, 0.6], [1450, 0.35], [1520, 0.25], [1565, 0.3], [1580, 0.85], [1900, 0.7], [1980, 0.5], [2010, 0.3]], year),
      yards: between([[600, 0.9], [1400, 0.75], [1565, 0.7], [1950, 0.8], [2010, 0.45]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // Dry for most of the year, and green after the rains.
  green: 0.62,
  dry: 0.4,
  // Pale pink and grey granite.
  rock: { pale: [0.70, 0.62, 0.53], dark: [0.55, 0.48, 0.41], belt: [-13_000, 13_000, 1_500] },
  fields: 1,
  canals: 1,
  paddies: 1,
  banks: 0.6,
  // Thatch and flat roofs of earth, then concrete.
  roofs: [[0.58, 0.49, 0.37], [0.66, 0.61, 0.55]],
  lawns: 0.25,
  yardsAround: [3_200, 900, 300, 2_200],
  waysBelow: 9_000,
  linesBelow: 9_000,
} satisfies Ground;
