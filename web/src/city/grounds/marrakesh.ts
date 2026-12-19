// How Marrakesh's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      // Barley and wheat on the plain of the Haouz, watered by the khettaras, with orchards around the city.
      tilled: between([[1000, 0.3], [1130, 0.5], [1250, 0.55], [1400, 0.4], [1580, 0.55], [1650, 0.4], [1870, 0.55], [1950, 0.6]], year),
      // Steppe of jujube and argan scrub on the dry plain that the water does not reach.
      wild: 0.55,
      modern,
      marsh: 0,
      // Lanes of beaten earth, paved in the medina only in the 20th century.
      stone: between([[1000, 0.02], [1200, 0.15], [1900, 0.2], [1990, 0.45]], year),
      asphalt: smooth(1925, 1975, year),
      quays: 0,
      fresh: smooth(1930, 1990, year),
      // Gardens and ruins between the houses while the town was young, after the sack of 1147, under the Marinids, in the
      // famines of the 1510s and 1520s, and in the plagues of 1598 to 1607 and 1799.
      thin: between([[1000, 0.6], [1100, 0.35], [1130, 0.15], [1147, 0.35], [1200, 0.08], [1269, 0.2], [1450, 0.3], [1525, 0.4], [1580, 0.1],
        [1600, 0.3], [1650, 0.15], [1700, 0.25], [1790, 0.12], [1800, 0.25], [1850, 0.1], [1912, 0]], year),
      // Orange trees in the courts of the riads and the gardens behind the houses, until the medina filled up.
      yards: between([[1000, 0.7], [1900, 0.6], [1950, 0.35], [1990, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.5,
  // The plain of the Haouz beyond the gardens is a dry steppe, though not a desert.
  dry: 0.6,
  banks: 0,
  canals: 0,
  waysBelow: 7_000,
  // Fewest yards around Jemaa el-Fnaa and the souks, the most from 600 m out.
  yardsAround: [430, 150, 260, 1000],
  // Flat terraces of lime plaster and earth in the city's ochre, and today's concrete.
  roofs: [[0.72, 0.56, 0.47], [0.77, 0.66, 0.58]],
} satisfies Ground;
