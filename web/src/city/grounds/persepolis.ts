// How the land around Persepolis looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1940, 1990, year);
    return {
      // Wheat, barley and vines, watered from the Kor and the Polvar: more under the Persian kings, the Sasanians and the Buyids, less after the
      // Mongols and the wars of the 18th century.
      tilled: between([[-5000, 0.15], [-3500, 0.12], [-1500, 0.2], [-600, 0.15], [-500, 0.5], [-330, 0.5], [-250, 0.35], [250, 0.55], [650, 0.45], [960, 0.6], [1260, 0.3], [1600, 0.45], [1750, 0.2], [1900, 0.3], [1960, 0.6], [2000, 0.75]], year),
      wild: between([[-5000, 0.45], [-1500, 0.35], [-500, 0.3], [1500, 0.2], [1950, 0.15]], year),
      modern,
      marsh: 0,
      // Paved courts below the terrace, and today's paths.
      stone: between([[-520, 0], [-500, 0.3], [-330, 0.2], [0, 0.1], [1000, 0], [1950, 0], [1975, 0.2]], year),
      asphalt: smooth(1940, 1980, year),
      quays: 0,
      fresh: smooth(1940, 1990, year),
      // The town of the kings lay open between its gardens, and Istakhr emptied slowly.
      thin: between([[-5000, 0.3], [-520, 0.6], [-450, 0.5], [-330, 0.6], [100, 0.3], [650, 0.35], [960, 0.45], [1050, 0.9], [1935, 0.5], [2000, 0.15]], year),
      yards: between([[-5000, 0.2], [-500, 0.7], [250, 0.5], [1050, 0.8], [1950, 0.6], [2000, 0.2]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // Dry steppe, pale in summer.
  green: 0.4,
  dry: 0.8,
  canals: 1,
  waysBelow: 7_000,
  linesBelow: 9_000,
  // Mud under the sun, and brick and concrete today.
  roofs: [[0.7, 0.61, 0.48], [0.66, 0.6, 0.53]],
} satisfies Ground;
