// How Samarkand's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1990, year);
    return {
      // The Zarafshan's canals water fields of wheat, barley, melons and later cotton among the orchards and vineyards.
      // Fewer were tilled after the Mongols and in the empty years of the 18th century.
      tilled: between([[-700, 0.45], [700, 0.6], [1220, 0.45], [1300, 0.4], [1400, 0.6], [1720, 0.4], [1800, 0.55], [1900, 0.65]], year),
      // Orchards, drawn as wood.
      wild: 0.6,
      modern,
      marsh: 0,
      // Earth streets of loess. Timur's squares and the Registan were paved with brick and stone, and the old city's streets from the 1930s.
      stone: between([[1370, 0], [1400, 0.15], [1900, 0.15], [1930, 0.3]], year),
      asphalt: smooth(1930, 1970, year),
      quays: smooth(1950, 1990, year),
      fresh: smooth(1930, 1990, year),
      // Gardens between the houses after the Mongols, and when the city was almost left in the 1720s to 1770s.
      thin: between([[1220, 0], [1225, 0.4], [1300, 0.25], [1370, 0.2], [1500, 0.2], [1720, 0.2], [1725, 0.5], [1780, 0.35], [1880, 0.15], [1950, 0]], year),
      // A vine, a mulberry, a plot of greens and a small pool in the yards of the houses, until flats took many of them.
      yards: between([[-700, 0.8], [1900, 0.9], [1960, 0.4], [1990, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.7,
  dry: 1,
  banks: 0,
  canals: 1,
  waysBelow: 7_000,
  // Bare around the Registan and the bazaar, with gardens in the courts from a few streets away.
  yardsAround: [-35, -790, 120, 900],
  roofs: [[0.68, 0.6, 0.48], [0.62, 0.6, 0.56]],
} satisfies Ground;
