// How the land and streets of Susa looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 1995, year);
    return {
      // Barley, wheat and dates between the rivers, most under the Sukkalmah and from the Parthians to the Abbasids, who grew sugar cane. After the
      // Mongol wars the canals broke and herds took the plain, until the dam on the Dez brought water again.
      tilled: between([[-4200, 0.25], [-3300, 0.3], [-2300, 0.4], [-1700, 0.6], [-1200, 0.5], [-1000, 0.2], [-650, 0.3], [-500, 0.4], [50, 0.7], [300, 0.75], [600, 0.65], [900, 0.75], [1200, 0.5], [1300, 0.12], [1850, 0.12], [1930, 0.25], [1963, 0.4], [1980, 0.85]], year),
      wild: between([[-4200, 0.5], [-1700, 0.25], [-1000, 0.45], [50, 0.2], [900, 0.2], [1300, 0.5], [1950, 0.35], [1980, 0.05]], year),
      modern,
      // The Karkheh and the Dez flooded their banks in spring until their dams.
      marsh: between([[-4200, 0.3], [-1700, 0.2], [900, 0.15], [1300, 0.25], [1963, 0.15], [2001, 0]], year),
      // The paved courts of the Persian kings.
      stone: between([[-520, 0], [-500, 0.25], [-330, 0.2], [-250, 0]], year),
      asphalt: smooth(1950, 1985, year),
      quays: 0,
      fresh: smooth(1950, 1995, year),
      // Bare earth between the houses where the mounds lay half empty.
      thin: between([[-4200, 0.35], [-3700, 0.7], [-3300, 0.35], [-1750, 0.1], [-1080, 0.7], [-650, 0.5], [-600, 0.7], [-330, 0.7], [50, 0.2], [335, 0.3], [345, 0.8], [640, 0.6], [850, 0.15], [1100, 0.4], [1260, 0.85], [1900, 0.7], [1980, 0.35], [2015, 0.15]], year),
      yards: between([[-4200, 0.3], [-1750, 0.15], [-500, 0.6], [50, 0.25], [850, 0.2], [1260, 0.8], [1950, 0.5], [2000, 0.2]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // Green in winter and spring, burnt in summer.
  green: 0.62,
  dry: 0.74,
  canals: 1,
  // Mud and straw on palm beams, and concrete today.
  roofs: [[0.69, 0.6, 0.47], [0.66, 0.61, 0.54]],
} satisfies Ground;
