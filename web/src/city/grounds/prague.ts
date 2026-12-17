// How Prague's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Fields from the Slavs on, more of them once the towns grew, and vineyards on the slopes from Charles IV.
      tilled: between([[550, 0.25], [900, 0.45], [1200, 0.7], [1420, 0.6], [1480, 0.7], [1620, 0.6], [1700, 0.8], [1900, 0.85]], year),
      wild: 1 - smooth(600, 1100, year) * 0.45 - smooth(1200, 1400, year) * 0.25,
      modern,
      // Wet meadows on the river's flats at Holešovice, Libeň and below Karlín until they were built on.
      marsh: 1 - smooth(1820, 1900, year),
      // Stone houses in the market town from the 12th century, cobbles in the towns' streets later.
      stone: between([[900, 0], [1100, 0.2], [1250, 0.45], [1400, 0.65], [1700, 0.8], [1850, 1]], year),
      asphalt: smooth(1910, 1950, year),
      // Stone embankments from the 1840s to the 1930s.
      quays: smooth(1840, 1930, year),
      fresh: smooth(1700, 1900, year),
      // The hamlets had fields around their huts, the New Town filled slowly from 1348, and the Lesser Town and Hradčany
      // lay half empty after the fires of 1420 and 1541.
      thin: between([[550, 0.6], [900, 0.45], [1100, 0.3], [1230, 0.15], [1348, 0.3], [1419, 0.25], [1422, 0.5], [1480, 0.3], [1541, 0.25], [1543, 0.5], [1570, 0.3], [1650, 0.25], [1800, 0.15], [1880, 0]], year),
      // Gardens, orchards and courtyards behind the houses, and the palace gardens under the castle, until the 19th century.
      yards: between([[900, 0.9], [1800, 0.9], [1880, 0.4], [1930, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Tiles and shingles, then the red tiles of the old towns.
  roofs: [[0.58, 0.44, 0.36], [0.6, 0.45, 0.38]],
  wetland: [181, 183, 11_000, 13_000],
  // Fewest yards around the Old Town Square, courtyards behind the houses a few streets from it, and gardens from the
  // edge of the Old Town on.
  yardsAround: [590, 110, 60, 450],
} satisfies Ground;
