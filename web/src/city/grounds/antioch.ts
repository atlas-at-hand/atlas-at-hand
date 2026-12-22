// How Antioch's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // The river and the streams water the plain. Much of it went back to marsh and pasture between the 7th century and the 19th.
    tilled: between([[-306, 0.3], [-100, 0.6], [500, 0.65], [700, 0.35], [1100, 0.45], [1300, 0.25], [1800, 0.35], [1950, 0.7]], year),
    // Scrub of oak, laurel and olive on the slopes, thinner from the grazing of later centuries.
    wild: between([[-306, 0.8], [500, 0.6], [1500, 0.55]], year),
    modern: smooth(1935, 1990, year),
    // The shore of the Lake of Antioch and the wet ground by the river, until the lake was drained.
    marsh: between([[-306, 0.35], [300, 0.25], [800, 0.45], [1900, 0.45], [1975, 0]], year),
    stone: between([[-306, 0.1], [20, 0.6], [540, 0.4], [700, 0.25], [1300, 0.15], [1880, 0.3]], year),
    asphalt: smooth(1930, 1970, year),
    quays: smooth(1960, 1980, year),
    fresh: between([[1930, 0], [1990, 1], [2022, 1], [2024, 0.5]], year),
    // Bare ground between the houses after each great earthquake and sack, and above all after 2023.
    thin: between([[114, 0], [116, 0.5], [135, 0], [259, 0], [262, 0.35], [300, 0], [525, 0], [527, 0.5], [536, 0.25], [541, 0.6], [570, 0.25], [700, 0.5], [1000, 0.5], [1267, 0.55], [1270, 0.75], [1450, 0.85], [1600, 0.4], [1850, 0.2], [1950, 0], [2022, 0], [2025, 0.55]], year),
    yards: 0.45,
  }),
  paved: [0, 0, -1, -1],
  green: 0.9,
  // The hills carry scrub and olives, as this is one of the wettest corners of Syria's coast.
  dry: 0.15,
  banks: 0.5,
  canals: 1,
  roofs: [[0.68, 0.42, 0.32], [0.63, 0.55, 0.47]],
} satisfies Ground;
