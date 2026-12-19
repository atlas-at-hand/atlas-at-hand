// How Venice's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth, TILED } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1975, year);
    return {
      // Roman fields around Altinum, fewer after the Lombards, and the farms of the mainland again from the Middle Ages.
      tilled: between([[-99, 0.45], [300, 0.5], [600, 0.2], [1000, 0.35], [1400, 0.55], [1800, 0.65], [1950, 0.55]], year),
      wild: 1 - smooth(-200, 200, year) * 0.4 - smooth(1100, 1500, year) * 0.3,
      modern,
      // The salt marshes of the lagoon, larger before the 20th century.
      marsh: between([[-99, 1], [1500, 1], [1900, 0.9], [2000, 0.75]], year),
      // Brick paving in the campi from the 13th century, trachyte slabs in the calli from the 17th.
      stone: between([[700, 0], [1250, 0.3], [1500, 0.6], [1700, 0.85], [1850, 0.95]], year),
      asphalt: smooth(1930, 1970, year),
      // Banks of wood and earth at first, and the fondamenta of Istrian stone along the canals from the 14th century.
      quays: between([[1000, 0], [1350, 0.4], [1600, 0.85], [1800, 1]], year),
      fresh: smooth(1950, 2000, year),
      // Gardens, orchards and vineyards between the houses of the young city, filled in by the 16th century.
      thin: between([[700, 0.7], [1000, 0.55], [1200, 0.35], [1400, 0.15], [1550, 0.05], [1700, 0]], year),
      yards: between([[700, 1], [1200, 0.8], [1500, 0.45], [1700, 0.3], [1900, 0.25]], year),
    };
  },
  // The island city keeps its stone paving; asphalt comes on the Lido and the mainland.
  paved: [-400, -1450, 2300, 2800],
  green: 0.8,
  roofs: TILED,
  // The salt marshes lie a few decimetres above the water.
  wetland: [0.55, 0.9, 13_000, 15_000],
  banks: 0,
  quaysWithin: 6_000,
  canals: 1,
  yardsAround: [-400, -1450, 700, 1700],
} satisfies Ground;
