// How Siena's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1925, 1990, year);
    return {
      // Small fields among oak woods, more of them under Rome, then the vines, olives and wheat of the sharecroppers, fewer
      // after the plague, until the 1950s.
      tilled: between([[-900, 0.08], [-400, 0.25], [-28, 0.4], [150, 0.6], [550, 0.3], [900, 0.4], [1200, 0.7], [1340, 0.88], [1370, 0.6], [1500, 0.7], [1750, 0.85], [1950, 0.85]], year),
      wild: 1 - smooth(-500, 100, year) * 0.4 - smooth(1000, 1340, year) * 0.38,
      modern,
      // The valley floors of small streams.
      marsh: between([[-900, 0.3], [100, 0.15], [600, 0.25], [1300, 0.08], [1800, 0]], year),
      // Beaten earth, and brick and stone in the streets of the commune.
      stone: between([[-28, 0], [50, 0.4], [400, 0.4], [600, 0.12], [1100, 0.1], [1240, 0.35], [1340, 0.8], [1800, 0.9]], year),
      asphalt: smooth(1925, 1962, year),
      quays: 0,
      fresh: smooth(1860, 1960, year),
      // Ruins and gardens on the hills after Rome, and what the plague emptied.
      thin: between([[250, 0], [450, 0.5], [800, 0.4], [1050, 0.15], [1200, 0], [1348, 0], [1365, 0.2], [1550, 0.15], [1800, 0.05], [1900, 0]], year),
      yards: between([[1000, 0.6], [1340, 0.5], [1600, 0.55], [1900, 0.5], [1970, 0]], year),
    };
  },
  // The streets of the old town keep their grey slabs of pietra serena.
  paved: [0, 0, 750, 1500],
  green: 0.75,
  // Red-brown tiles on nearly every roof.
  roofs: [[0.6, 0.4, 0.31], [0.63, 0.46, 0.36]],
  yardsAround: [0, 0, 700, 1700],
} satisfies Ground;
