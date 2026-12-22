// How Tyre's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // The plain by the springs was gardens and fields in every age, sugar cane under the Fatimids and crusaders, and orange groves in the 20th century.
    tilled: between([[-2750, 0.2], [-1300, 0.4], [-300, 0.5], [200, 0.7], [700, 0.45], [1200, 0.6], [1350, 0.25], [1800, 0.35], [1950, 0.75], [2020, 0.6]], year),
    // Scrub and olives on the hills.
    wild: between([[-2750, 0.8], [100, 0.55], [1500, 0.6], [2000, 0.4]], year),
    modern: smooth(1945, 1995, year),
    // Lagoons behind the beach and at al-Bass, where the water stands until today.
    marsh: between([[-2750, 0.45], [100, 0.3], [800, 0.5], [1900, 0.45], [1970, 0.15]], year),
    stone: between([[-1000, 0.1], [50, 0.6], [550, 0.45], [800, 0.25], [1200, 0.35], [1300, 0.05], [1800, 0.15], [1900, 0.3]], year),
    asphalt: smooth(1925, 1965, year),
    quays: smooth(1900, 1960, year),
    fresh: smooth(1950, 1995, year),
    // Ruins and sand between the few houses after 551 and above all after 1291.
    thin: between([[550, 0], [552, 0.4], [700, 0.3], [1000, 0.1], [1290, 0], [1292, 0.7], [1600, 0.85], [1760, 0.6], [1850, 0.3], [1920, 0.1], [1960, 0]], year),
    yards: between([[-1000, 0.2], [500, 0.25], [1300, 0.6], [1900, 0.4], [1970, 0.1]], year),
  }),
  paved: [0, 0, -1, -1],
  green: 0.75,
  dry: 0.4,
  canals: 1,
  // Flat roofs of plaster and stone, paler since the city was built in concrete.
  roofs: [[0.7, 0.62, 0.49], [0.71, 0.67, 0.6]],
} satisfies Ground;
