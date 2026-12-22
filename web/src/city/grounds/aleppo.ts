// How Aleppo's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1925, 1990, year);
    return {
      // The plain gets enough rain for wheat and barley. Fewer fields were tilled when the towns of the Bronze Age had fallen, and
      // after the Mongols and Timur.
      tilled: between([[-2500, 0.4], [-1800, 0.55], [-1590, 0.35], [-300, 0.5], [400, 0.75], [650, 0.55], [962, 0.4], [1200, 0.6], [1261, 0.3], [1401, 0.3], [1580, 0.55], [1800, 0.35], [1900, 0.55], [1970, 0.8]], year),
      // Hardly any wood on the plain.
      wild: 0.08,
      modern,
      marsh: 0,
      // Paved streets in Beroea, fewer after, stone in the old city again from the 1880s.
      stone: between([[-300, 0], [-100, 0.3], [100, 0.5], [540, 0.4], [700, 0.25], [1200, 0.35], [1401, 0.2], [1550, 0.35], [1880, 0.55]], year),
      asphalt: smooth(1925, 1965, year),
      quays: smooth(1950, 1980, year),
      fresh: smooth(1925, 1990, year),
      // Rubble and open ground between the houses after the sacks and the earthquakes.
      thin: between([[539, 0], [541, 0.5], [600, 0.2], [900, 0.1], [961, 0], [963, 0.55], [1050, 0.2], [1137, 0.05], [1139, 0.4], [1180, 0.05], [1259, 0], [1261, 0.6], [1330, 0.25], [1399, 0.1], [1401, 0.6], [1450, 0.2], [1516, 0], [1821, 0], [1823, 0.4], [1870, 0.05]], year),
      yards: between([[-2500, 0.6], [-100, 0.4], [1200, 0.3], [1600, 0.2], [1950, 0.2]], year),
    };
  },
  // The lanes of the old city and the slope of the citadel keep their stone.
  paved: [100, -50, 650, 1000],
  green: 0.3,
  dry: 0.6,
  banks: 0,
  canals: 1,
  waysBelow: 9_000,
  // Bare in the streets around the citadel and the markets.
  yardsAround: [-200, 0, 900, 2000],
  // Flat roofs of pale limestone and lime plaster.
  roofs: [[0.72, 0.66, 0.55], [0.68, 0.64, 0.57]],
} satisfies Ground;
