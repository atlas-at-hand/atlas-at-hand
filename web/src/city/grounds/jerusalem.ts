// How Jerusalem's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      // Grain in the valleys and olives and vines on terraces, more of it when the city was large.
      tilled: between([[-1800, 0.25], [-700, 0.45], [-586, 0.25], [-100, 0.45], [70, 0.3], [300, 0.5], [614, 0.4], [1100, 0.35], [1500, 0.3], [1900, 0.4]], year),
      // Low scrub on the rocky hills, and the desert of Judea to the east.
      wild: 0.25,
      modern,
      marsh: 0,
      // Herod's paved streets, the colonnaded streets of Aelia and Byzantium, and stone in the Old City from the Ottomans.
      stone: between([[-40, 0], [20, 0.5], [70, 0.1], [135, 0.5], [700, 0.35], [1100, 0.25], [1540, 0.35], [1900, 0.5]], year),
      asphalt: smooth(1925, 1965, year),
      quays: 0,
      fresh: smooth(1920, 1990, year),
      // Ruins and gardens between the houses after the Babylonian and the Roman destructions, and when the walls were down.
      thin: between([[-600, 0], [-586, 0.6], [-516, 0.4], [-400, 0], [65, 0], [70, 0.7], [135, 0.3], [300, 0], [1215, 0], [1219, 0.25], [1260, 0.2], [1350, 0]], year),
      yards: 0.35,
    };
  },
  paved: [0, 0, -2, -1],
  green: 0,
  dry: 0,
  banks: 0,
  roofs: [[0.7, 0.64, 0.54], [0.72, 0.68, 0.6]],
} satisfies Ground;
