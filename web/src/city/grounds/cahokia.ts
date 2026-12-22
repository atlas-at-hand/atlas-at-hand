// How the land and streets of Cahokia and St. Louis looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Gardens of the Woodland villages, maize around Cahokia at its height, prairie again after it, and the farms of the French and the Americans.
    tilled: between([[600, 0.05], [900, 0.12], [1050, 0.35], [1100, 0.5], [1200, 0.35], [1350, 0.02], [1700, 0.04], [1800, 0.15], [1860, 0.5], [1940, 0.6], [1980, 0.45]], year),
    wild: between([[600, 0.6], [1100, 0.3], [1400, 0.65], [1800, 0.55], [1900, 0.1], [1950, 0]], year),
    modern: smooth(1880, 1960, year),
    // Wet prairie and sloughs, until the levees and drains of the early 20th century.
    marsh: between([[600, 0.7], [1100, 0.55], [1400, 0.75], [1850, 0.65], [1905, 0.4], [1930, 0.12]], year),
    // Limestone on the streets of St. Louis from the 1820s, then blocks and brick.
    stone: between([[1815, 0], [1840, 0.2], [1870, 0.55], [1900, 0.8]], year),
    asphalt: smooth(1900, 1945, year),
    quays: smooth(1820, 1880, year),
    fresh: smooth(1860, 1950, year),
    // The empty lots of both cities since 1950.
    thin: between([[1350, 0], [1950, 0], [1980, 0.25], [2026, 0.35]], year),
    yards: between([[600, 0.7], [1000, 0.45], [1050, 0.25], [1150, 0.3], [1300, 0.8], [1700, 1], [1850, 0.7], [1950, 0.5]], year),
  }),
  // Asphalt everywhere, since nothing keeps its old paving but the levee.
  paved: [0, 0, -2, -1],
  green: 1.05,
  roofs: [[0.6, 0.52, 0.38], [0.44, 0.43, 0.43]],
  // The bottom land lies between about 120 and 126 metres above the sea.
  wetland: [123.2, 125, 15_000, 18_000],
  banks: 0.7,
} satisfies Ground;
