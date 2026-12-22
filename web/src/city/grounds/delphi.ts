// How Delphi, its slopes and its plain looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1935, 1985, year);
    return {
      // Fields and vines around the towns. The plain below was holy ground from about 590 BCE, where nobody might plough.
      tilled: between([[-4000, 0.03], [-2500, 0.12], [-1300, 0.3], [-1050, 0.1], [-650, 0.3], [-585, 0.12], [390, 0.14], [600, 0.12], [900, 0.08], [1500, 0.25], [1800, 0.35], [1950, 0.45]], year),
      // Woods and scrub on the slopes, which goats and axes thinned.
      wild: between([[-4000, 0.6], [-1300, 0.45], [-1000, 0.55], [-400, 0.35], [650, 0.5], [1800, 0.32], [2000, 0.4]], year),
      modern, marsh: 0,
      stone: between([[-700, 0], [-550, 0.25], [-330, 0.45], [150, 0.5], [450, 0.45], [620, 0.15], [700, 0], [1400, 0.05], [1850, 0.2], [1950, 0.4]], year),
      asphalt: smooth(1930, 1965, year),
      quays: smooth(1880, 1915, year),
      fresh: Math.max(modern, 1 - smooth(-300, 100, year)),
      thin: between([[-4000, 0.8], [-1300, 0.6], [-800, 0.7], [-400, 0.45], [150, 0.4], [550, 0.45], [700, 0.85], [1500, 0.7], [1850, 0.55], [1960, 0.4]], year),
      yards: 0.5,
    };
  },
  paved: [0, 0, -2, -1],
  // Grey limestone and dry scrub above a plain of olives.
  green: 0.4,
  roofs: [[0.68, 0.48, 0.36], [0.7, 0.45, 0.34]],
  quaysWithin: 0,
  waysBelow: 9_000,
  linesBelow: 12_000,
} satisfies Ground;
