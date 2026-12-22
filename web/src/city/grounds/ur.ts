// How the land and streets of Ur and Nasiriyah looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1955, 1995, year);
    return {
      // Barley and dates on the watered plain: most from Ur-Nammu to Hammurabi, little once the river had moved away, and again
      // with the pumps and canals of the 20th century.
      tilled: between([[-4500, 0.12], [-3200, 0.35], [-2500, 0.6], [-2050, 0.85], [-1750, 0.75], [-1650, 0.15], [-1350, 0.45], [-950, 0.25], [-560, 0.45], [-300, 0.1], [1500, 0.08], [1870, 0.15], [1930, 0.3], [1975, 0.5]], year),
      wild: 0.12,
      modern,
      // Reeds and wet ground of the first village's marshes, and of the floods by the new river before the dams.
      marsh: between([[-4500, 0.85], [-3300, 0.65], [-2700, 0.4], [-2050, 0.2], [-1600, 0.3], [-1000, 0.15], [-300, 0.05], [1600, 0.12], [1930, 0.12], [1975, 0.03]], year),
      stone: 0,
      asphalt: smooth(1935, 1980, year),
      quays: smooth(1965, 1990, year) * 0.6,
      fresh: smooth(1945, 1990, year),
      // Weeds between the huts of the first village and in the fallen houses. The ground dries out as the river and the canals
      // leave, and today only the land by the Euphrates and its canals is green again.
      thin: between([[-4500, 0.5], [-3000, 0.2], [-2050, 0.03], [-2000, 0.2], [-1850, 0.03], [-1720, 0.35], [-1350, 0.1], [-900, 0.2], [-560, 0.05], [-300, 0.2], [1870, 0.15], [1960, 0.05]], year),
      withered: between([[-4000, 0], [-3000, 0.1], [-2050, 0.05], [-1750, 0.1], [-1600, 0.5], [-1350, 0.3], [-1000, 0.5], [-560, 0.3], [-350, 0.5], [-200, 0.85], [100, 0.92]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.8,
  dry: 0.95,
  // Roofs of earth on palm beams, and of concrete today.
  roofs: [[0.68, 0.59, 0.45], [0.64, 0.59, 0.5]],
} satisfies Ground;
