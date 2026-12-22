// How the land and streets of Uruk and al-Khidhr looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1955, 1995, year);
    return {
      // Barley and dates on the watered plain: most while the city was great, few after Samsu-iluna, more for the temples of Eanna and
      // Anu, none once the canals had silted up, and again with the pumps of the 20th century.
      tilled: between([[-5000, 0.1], [-3900, 0.3], [-3100, 0.75], [-2800, 0.85], [-2300, 0.6], [-2050, 0.75], [-1750, 0.6], [-1650, 0.1], [-1350, 0.25], [-900, 0.2], [-560, 0.65], [-200, 0.75], [100, 0.5], [300, 0.1], [1500, 0.06], [1900, 0.15], [1975, 0.45]], year),
      wild: 0.12,
      modern,
      // Reeds and wet ground beside the first villages, and again after the city ended.
      marsh: between([[-5000, 0.85], [-3700, 0.65], [-3000, 0.4], [-2050, 0.2], [-1600, 0.3], [-1000, 0.15], [-300, 0.08], [250, 0.15], [500, 0.4], [1700, 0.35], [1920, 0.12], [1975, 0.03]], year),
      stone: 0,
      asphalt: smooth(1935, 1980, year),
      quays: 0,
      fresh: smooth(1945, 1990, year),
      // Weeds between the first huts and in the fallen houses.
      thin: between([[-5000, 0.5], [-3500, 0.15], [-3000, 0.03], [-2050, 0.03], [-1850, 0.08], [-1720, 0.35], [-1350, 0.2], [-900, 0.2], [-560, 0.05], [150, 0.08], [300, 0.3], [700, 0.2], [1900, 0.12], [1960, 0.05]], year),
      withered: between([[-4000, 0], [-3000, 0.1], [-2050, 0.1], [-1750, 0.15], [-1600, 0.55], [-1000, 0.55], [-560, 0.3], [-200, 0.25], [150, 0.4], [350, 0.75], [900, 0.9]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.8,
  dry: 0.95,
  // Roofs of earth on palm beams, and of concrete today.
  roofs: [[0.68, 0.59, 0.45], [0.64, 0.59, 0.5]],
} satisfies Ground;
