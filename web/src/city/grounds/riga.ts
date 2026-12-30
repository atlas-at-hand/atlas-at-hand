// How the land and streets of Riga looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Small fields of the Liv villages in the pine forest, then the manors and gardens that fed the town. The Russian
      // sieges and the plague of 1710 left many fields empty.
      tilled: between([[900, 0.2], [1200, 0.25], [1500, 0.4], [1650, 0.5], [1709, 0.5], [1711, 0.35], [1780, 0.55], [1900, 0.65]], year),
      wild: 1 - smooth(1200, 1600, year) * 0.35 - smooth(1700, 1900, year) * 0.25,
      modern,
      // Wet meadows on the flat banks and islands of the Daugava, until harbours and houses took them.
      marsh: 0.55 - smooth(1860, 1960, year) * 0.45,
      // Paving in the walled town from the late Middle Ages, and in the suburbs in the 19th century.
      stone: between([[1230, 0], [1400, 0.25], [1600, 0.6], [1800, 0.75], [1890, 1]], year),
      asphalt: smooth(1910, 1960, year),
      // A rampart along the river from the 1640s, and quays of stone from the later 19th century.
      quays: between([[1300, 0], [1645, 0.2], [1850, 0.3], [1900, 0.65], [1970, 0.8]], year),
      fresh: smooth(1750, 1900, year),
      // Open yards in the young town. The plague of 1710 killed about half of the people.
      thin: between([[1000, 0.7], [1230, 0.5], [1400, 0.3], [1650, 0.12], [1709, 0.12], [1711, 0.35], [1770, 0.15], [1880, 0.05], [1914, 0]], year),
      // Gardens behind the wooden houses of the suburbs until the tenements filled the blocks.
      yards: between([[1000, 0.9], [1800, 0.85], [1890, 0.5], [1914, 0.25], [1960, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Shingles and brown tiles, then red tiles, tin and tar.
  roofs: [[0.54, 0.42, 0.36], [0.54, 0.45, 0.42]],
  // Few yards inside the ramparts, and gardens from the suburbs on. The first two numbers are the middle of the old town.
  yardsAround: [-150, -750, 380, 1200],
  // The islands and the flat banks of the Daugava down to the sea.
  wetland: [1.2, 2.6, 4_000, 13_000],
} satisfies Ground;
