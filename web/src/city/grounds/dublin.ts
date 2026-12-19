// How Dublin's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      // Pasture and fields around the town, more tilled in the Anglo-Norman manors of the Pale.
      tilled: between([[-1000, 0.25], [500, 0.4], [1000, 0.5], [1200, 0.75], [1350, 0.6], [1650, 0.7], [1800, 0.85], [1950, 0.8]], year),
      wild: 1 - smooth(-500, 600, year) * 0.3 - smooth(1100, 1400, year) * 0.45,
      modern,
      // Salt marsh and slob land along the estuary and at the mouths of the Tolka and the Dodder, until it was walled and filled.
      marsh: between([[1000, 1], [1650, 0.85], [1750, 0.55], [1850, 0.3], [1930, 0.1], [1970, 0]], year),
      // Earth lanes in the Norse town, cobbles in the medieval city, and granite setts and flagstones in the Georgian streets.
      stone: between([[900, 0], [1200, 0.2], [1600, 0.35], [1700, 0.5], [1780, 0.8], [1850, 1]], year),
      asphalt: smooth(1910, 1950, year),
      quays: smooth(1680, 1830, year),
      fresh: smooth(1700, 1850, year),
      // Gardens behind the houses of the Norse town and of the half-empty medieval city after the plague.
      thin: between([[900, 0.3], [1100, 0.15], [1300, 0.05], [1350, 0.3], [1550, 0.2], [1700, 0], [1800, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Slate and grey-brown roofs, browner before the 18th century.
  roofs: [[0.50, 0.42, 0.36], [0.45, 0.44, 0.44]],
  wetland: [3, 5, 4_000, 13_000],
  // Granite quays along the Liffey from Islandbridge to the port, and around the docks.
  quaysWithin: 6_000,
} satisfies Ground;
