// How Barcelona's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Woods and small fields of the Laietani, then the vines, wheat and orchards of the plain, which the factories and the Eixample built over.
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      tilled: between([[-600, 0.15], [-100, 0.35], [100, 0.55], [500, 0.35], [800, 0.3], [1100, 0.55], [1340, 0.75], [1400, 0.6], [1700, 0.8], [1900, 0.75], [1980, 0.35]], year),
      wild: 1 - smooth(-300, 100, year) * 0.25 - smooth(1000, 1400, year) * 0.35,
      modern,
      // Pools and reeds at the mouths of the Llobregat and the Besòs and around the Cagalell.
      marsh: between([[-600, 0.7], [1000, 0.6], [1500, 0.45], [1800, 0.3], [1920, 0.15], [1970, 0]], year),
      // Slabs in Barcino, beaten earth and cobbles in the medieval lanes, and slabs again from the late 18th century.
      stone: between([[-12, 0], [60, 0.7], [400, 0.5], [600, 0.15], [1000, 0.1], [1300, 0.35], [1500, 0.5], [1780, 0.7], [1880, 0.92]], year),
      asphalt: smooth(1905, 1955, year),
      // The beaches between the port and the Besòs keep their sand. The quays of the port are walls of their own (barcelona/__init__.py).
      quays: between([[1600, 0], [1885, 0.2]], year),
      fresh: smooth(1925, 1995, year),
      // Gardens and ruins inside the walls after Rome, after al-Mansur and after the plague, and the gaps of the bombs of 1938.
      thin: between([[280, 0.05], [450, 0.35], [900, 0.35], [985, 0.55], [1050, 0.25], [1200, 0.1], [1340, 0], [1352, 0.15], [1480, 0.1], [1650, 0], [1713, 0], [1715, 0.15], [1740, 0], [1936, 0], [1938, 0.1], [1955, 0]], year),
      yards: between([[-10, 0.35], [450, 0.6], [1000, 0.75], [1300, 0.5], [1600, 0.4], [1780, 0.25], [1870, 0.1], [1930, 0]], year),
    };
  },
  // The Gothic Quarter keeps its slabs of stone.
  paved: [560, -230, 350, 900],
  green: 0.62,
  // Tiles, and today the terraces of red clay tiles that cover most of the city's flat roofs.
  roofs: [[0.61, 0.47, 0.37], [0.62, 0.51, 0.43]],
  wetland: [1.8, 3.2, 1_500, 13_000],
  denseAround: [560, -230],
  yardsAround: [600, -230, 350, 1_100],
  // The port from the old harbour to the Llobregat.
  quaysWithin: 9_500,
  waysBelow: 9_000,
} satisfies Ground;
