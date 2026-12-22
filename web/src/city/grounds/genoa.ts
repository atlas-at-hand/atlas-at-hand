// How Genoa's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Little flat land: small fields of the Ligurians, terraces with olives and vines on the slopes in the Middle Ages, the gardens of the
      // villas from the 16th century, and woods that took the upper terraces back after 1950.
      tilled: between([[-800, 0.08], [-200, 0.2], [100, 0.35], [600, 0.2], [1000, 0.3], [1300, 0.5], [1600, 0.6], [1900, 0.55], [2000, 0.3]], year),
      wild: 1 - smooth(-500, 100, year) * 0.2 - smooth(1000, 1500, year) * 0.35,
      modern,
      // The shingle and pools at the mouths of the Bisagno and the Polcevera.
      marsh: between([[-800, 0.5], [1300, 0.35], [1800, 0.15], [1930, 0]], year),
      // Beaten earth and steps, brick and stone in the lanes of the republic, and slabs of stone from the 18th century.
      stone: between([[-150, 0], [50, 0.4], [400, 0.35], [600, 0.12], [1000, 0.12], [1200, 0.35], [1400, 0.6], [1600, 0.8], [1800, 0.92]], year),
      asphalt: smooth(1925, 1962, year),
      quays: between([[1200, 0], [1300, 0.3], [1600, 0.55], [1870, 0.7], [1900, 1]], year),
      fresh: smooth(1855, 1960, year),
      // Gardens and ruins inside the small town of the early Middle Ages, and the ruins of the bombs until the 1950s.
      thin: between([[250, 0], [500, 0.4], [900, 0.35], [1050, 0.1], [1150, 0], [1684, 0], [1685, 0.12], [1700, 0], [1941, 0], [1943, 0.18], [1960, 0]], year),
      yards: between([[1000, 0.6], [1300, 0.35], [1600, 0.45], [1900, 0.4], [1970, 0]], year),
    };
  },
  // The lanes of the old town keep their slabs of stone.
  paved: [650, -950, 500, 1_100],
  green: 0.85,
  // Grey slate on the old houses, and terraces with tiles and plaster.
  roofs: [[0.5, 0.49, 0.47], [0.55, 0.5, 0.46]],
  wetland: [2, 4, 1_500, 13_000],
  yardsAround: [650, -950, 600, 1_500],
  // Quays from the Lanterna to the fair, Sampierdarena and the yards of Sestri.
  quaysWithin: 13_000,
} satisfies Ground;
