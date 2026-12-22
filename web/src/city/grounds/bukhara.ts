// How Bukhara's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1990, year);
    return {
      // The Zarafshan's canals water fields of wheat, barley, melons and later cotton among the orchards and vineyards.
      // Fewer were tilled after the Mongols and in the empty years of the 18th century.
      tilled: between([[-500, 0.35], [0, 0.5], [900, 0.65], [1220, 0.4], [1300, 0.4], [1400, 0.5], [1590, 0.65], [1720, 0.4], [1800, 0.55], [1900, 0.65]], year),
      // Orchards, drawn as wood.
      wild: 0.6,
      modern,
      marsh: 0,
      // Streets of earth. The squares before the great mosques were paved with brick, and the old city's streets from the 1930s.
      stone: between([[1120, 0], [1130, 0.08], [1550, 0.12], [1900, 0.12], [1930, 0.3]], year),
      asphalt: smooth(1930, 1970, year),
      quays: smooth(1950, 1990, year),
      fresh: smooth(1930, 1990, year),
      // Gardens and rubble between the houses after the Mongols, and when the city was almost left in the 1720s.
      thin: between([[1220, 0], [1225, 0.5], [1300, 0.4], [1400, 0.25], [1500, 0.15], [1590, 0.05], [1720, 0.1], [1728, 0.45], [1780, 0.3], [1850, 0.05], [1950, 0]], year),
      // The courts of the crowded city were small, with a vine or a mulberry, and larger in the villages.
      yards: between([[-500, 0.8], [850, 0.6], [1220, 0.8], [1590, 0.45], [1900, 0.4], [1960, 0.3], [1990, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.7,
  dry: 1,
  banks: 0,
  canals: 1,
  waysBelow: 7_000,
  // Bare around the bazaars and the minaret, with gardens in the courts from a few streets away.
  yardsAround: [-1500, 650, 450, 1300],
  roofs: [[0.68, 0.6, 0.48], [0.62, 0.6, 0.56]],
} satisfies Ground;
