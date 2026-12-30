// How Ravenna's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1985, year);
    return {
      // Reeds and dunes at first, squared fields of the Romans inland, marsh again in the early Middle Ages, and fields on the land that
      // the monks, the popes' engineers and the labourers of the 19th century drained.
      tilled: between([[-499, 0.08], [-130, 0.2], [50, 0.4], [400, 0.35], [650, 0.15], [1000, 0.25], [1300, 0.45], [1600, 0.55], [1800, 0.7], [1900, 0.9]], year),
      wild: 1 - smooth(-200, 100, year) * 0.25 - smooth(1000, 1850, year) * 0.5,
      modern,
      // The delta of the Po and of the rivers of Romagna, drained field by field until the 1950s.
      marsh: between([[-499, 1], [0, 0.85], [600, 0.95], [1300, 0.75], [1700, 0.55], [1850, 0.3], [1930, 0.08], [1960, 0]], year),
      // Trachyte in the Roman streets, earth in the Middle Ages, cobbles from the time of Venice and slabs in the 19th century.
      stone: between([[-100, 0], [50, 0.5], [500, 0.55], [700, 0.15], [1300, 0.12], [1480, 0.45], [1700, 0.65], [1850, 0.88]], year),
      asphalt: smooth(1925, 1965, year),
      // Quays of wood and brick in the Roman canals and at Classe, earth banks, and the dock of the canal Corsini.
      quays: between([[-30, 0], [20, 0.5], [500, 0.6], [750, 0.05], [1737, 0.1], [1865, 0.7], [1960, 1]], year),
      fresh: smooth(1870, 1970, year),
      // Empty lots of the 3rd century, and gardens inside the wide walls from the 7th century to the 19th.
      thin: between([[200, 0], [270, 0.35], [400, 0.15], [500, 0.05], [700, 0.45], [900, 0.6], [1300, 0.55], [1480, 0.35], [1700, 0.25], [1850, 0.12], [1943, 0.05], [1944, 0.2], [1955, 0]], year),
      yards: between([[-49, 0.5], [450, 0.4], [700, 0.9], [1300, 0.8], [1850, 0.6], [1950, 0.35], [1980, 0.15]], year),
    };
  },
  // The old town keeps its cobbles and slabs.
  paved: [-760, 40, 650, 1100],
  green: 0.95,
  // Tiles of a yellowish red.
  roofs: [[0.62, 0.43, 0.33], [0.6, 0.45, 0.36]],
  // The plain lies about as high as the sea.
  wetland: [1.8, 3.4, 13_000, 15_000],
  banks: 0.15,
  quaysWithin: 11_000,
  denseAround: [-760, 40],
  canals: 1,
  yardsAround: [-760, 40, 500, 1300],
} satisfies Ground;
