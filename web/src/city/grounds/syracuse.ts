// How the land and streets around Syracuse looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1925, 1990, year);
    return {
      // Small fields of the first farmers and of the Sicels, the grain, vines and olives of the Greek and Roman country, fewer after 878, and
      // the grain, almonds, olives and lemon groves of the big estates until houses, works and greenhouses took many of them.
      tilled: between([[-5500, 0.12], [-1400, 0.2], [-750, 0.25], [-600, 0.5], [-450, 0.75], [-240, 0.85], [100, 0.8], [500, 0.6], [900, 0.35], [1200, 0.45], [1550, 0.55], [1800, 0.75], [1950, 0.85]], year),
      wild: between([[-5500, 1], [-1400, 0.9], [-700, 0.75], [-400, 0.45], [100, 0.4], [600, 0.55], [900, 0.7], [1500, 0.55], [1900, 0.4]], year),
      modern,
      // The marshes Lysimeleia and Syrako at the mouths of the Anapo and the Ciane, drained since the end of the 19th century but for the reserve.
      marsh: between([[-5500, 1], [-400, 0.95], [100, 0.85], [900, 1], [1800, 0.9], [1900, 0.5], [1950, 0.25]], year),
      // Beaten earth and rock with ruts, paved main streets in Roman times, and slabs of pale limestone and lava from the 18th century.
      stone: between([[-700, 0], [-400, 0.25], [-200, 0.4], [100, 0.55], [500, 0.35], [880, 0.1], [1300, 0.25], [1700, 0.4], [1850, 0.75]], year),
      asphalt: smooth(1925, 1965, year),
      quays: smooth(1875, 1935, year),
      fresh: smooth(1850, 1960, year),
      thin: between([[-733, 0.7], [-600, 0.4], [-450, 0.1], [-240, 0], [-205, 0.35], [100, 0.2], [290, 0.45], [600, 0.5], [877, 0.4], [880, 0.95], [1050, 0.4], [1300, 0.15], [1600, 0], [1692, 0], [1693, 0.55], [1730, 0.05], [1760, 0]], year),
      yards: between([[1000, 0.6], [1500, 0.35], [1750, 0.2], [1900, 0.3], [1970, 0]], year),
    };
  },
  // The narrow streets of Ortygia keep their slabs.
  paved: [2480, -2150, 450, 800],
  green: 0.25,
  // Pale old tiles, and the terraces of today's blocks.
  roofs: [[0.68, 0.53, 0.4], [0.68, 0.62, 0.54]],
  wetland: [1.6, 3.2, 600, 6_000],
  denseAround: [2300, -1700],
  yardsAround: [2400, -2000, 700, 1800],
  quaysWithin: 13_000,
} satisfies Ground;
