// How Florence's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1905, 1985, year);
    return {
      // The fields of the colony, fewer after the wars of the 6th century, then the sharecroppers' rows of vines, olives and
      // wheat on every slope until the 1950s.
      tilled: between([[-1000, 0.1], [-400, 0.3], [-40, 0.5], [100, 0.75], [550, 0.35], [900, 0.45], [1200, 0.75], [1330, 0.9], [1360, 0.75], [1600, 0.9], [1950, 0.85]], year),
      wild: 1 - smooth(-500, 100, year) * 0.45 - smooth(1000, 1400, year) * 0.35,
      modern,
      // Ponds and marshes of the plain to the west, drained by the colony and again from the Middle Ages to the 18th century.
      marsh: between([[-1000, 1], [-50, 0.85], [150, 0.45], [600, 0.8], [1100, 0.6], [1500, 0.35], [1800, 0.1], [1930, 0]], year),
      // Slabs in the Roman streets, earth after them, and paving stones in all streets from the 14th century.
      stone: between([[-30, 0], [50, 0.5], [400, 0.5], [600, 0.15], [1100, 0.1], [1240, 0.4], [1340, 0.8], [1800, 0.9]], year),
      asphalt: smooth(1920, 1960, year),
      quays: smooth(1860, 1890, year),
      fresh: smooth(1850, 1960, year),
      // Ruins and gardens inside the Roman walls, and what the plague and the mines left empty.
      thin: between([[300, 0], [550, 0.5], [800, 0.45], [1050, 0.2], [1172, 0], [1348, 0], [1370, 0.12], [1550, 0.05], [1750, 0], [1943, 0], [1944, 0.12], [1955, 0]], year),
      yards: between([[1000, 0.6], [1330, 0.55], [1600, 0.5], [1865, 0.45], [1910, 0.35], [1970, 0]], year),
    };
  },
  // The middle keeps its grey slabs of pietraforte and pietra serena.
  paved: [0, 0, 900, 1700],
  green: 0.7,
  // Red-brown tiles on nearly every roof.
  roofs: [[0.62, 0.42, 0.32], [0.64, 0.47, 0.37]],
  wetland: [3, 6, 3_500, 13_000],
  yardsAround: [0, 0, 900, 2000],
  // Walled river banks between the bridges.
  quaysWithin: 1_700,
} satisfies Ground;
