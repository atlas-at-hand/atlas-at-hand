// How Nara's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      // Rice fields filled the basin from the Kofun period, and woods covered the hills, Mount Kasuga's never cut.
      tilled: smooth(400, 750, year) * 0.85 + 0.1,
      wild: 1 - smooth(400, 800, year) * 0.7,
      modern,
      marsh: 0,
      stone: 0,
      // The lanes of the town and the villages were paved later than Kyoto's.
      asphalt: smooth(1925, 1980, year),
      quays: smooth(1890, 1940, year) * 0.6,
      fresh: smooth(1950, 1990, year),
      // Heijō-kyō emptied after 784 but for the outer capital, and its blocks became fields. The towns of the temples
      // that grew there had gardens and fields between their houses until the Edo period.
      thin: between([[790, 0], [850, 0.3], [1000, 0.4], [1180, 0.4], [1182, 0.7], [1200, 0.6], [1560, 0.6], [1600, 0.2], [1650, 0]], year),
      // Gardens and trees in the yards of the mansions and houses, and in the first suburbs of the 1960s.
      yards: between([[700, 0.8], [850, 0.7], [1580, 0.5], [1700, 0.55], [1900, 0.45], [1960, 0.4], [1985, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Boards and bark, then grey tiles.
  roofs: [[0.44, 0.4, 0.36], [0.4, 0.41, 0.42]],
  // The fields lie in squares of strips on the lines of Heijō-kyō: its blocks of 133 m inside the city's bounds, and
  // squares of 109 m, the old land division of the basin, beyond them (pipeline/src/atlas/derivations/nara/grid.py).
  // Yards of grass and gardens everywhere in the old city, not only away from its middle.
  yardsAround: [0, 0, -2, -1],
  lawns: 0.5,
  paddyGrid: { at: [-1621.1, 736.8], side: 109, turn: 0.46, box: [-3762, -3008, 2119, 2070], inside: 133.125 },
} satisfies Ground;
