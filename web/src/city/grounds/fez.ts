// How Fez's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      // Wheat and barley on the plain of the Saïss and the slopes, gardens in the river's valley.
      tilled: between([[750, 0.4], [1100, 0.55], [1350, 0.6], [1550, 0.5], [1700, 0.55], [1900, 0.65]], year),
      // Scrub of oak, lentisk and dwarf palm on the hills that the olive groves leave.
      wild: 0.5,
      modern,
      marsh: 0,
      // Lanes of beaten earth, cobbled in the medina over the centuries.
      stone: between([[750, 0.05], [1250, 0.3], [1900, 0.45]], year),
      asphalt: smooth(1925, 1970, year),
      // The river and its channels ran between the walls of houses and mills.
      quays: between([[750, 0.2], [1070, 0.7]], year),
      fresh: smooth(1930, 1990, year),
      // Gardens and ruins between the houses while the towns were young, after the sieges of 1145 and the 1550s, and in
      // the wars and plagues after Moulay Ismail's death.
      thin: between([[750, 0.6], [900, 0.35], [1070, 0.12], [1145, 0.3], [1200, 0.05], [1465, 0.1], [1550, 0.3], [1600, 0.1], [1730, 0.3], [1800, 0.1], [1912, 0]], year),
      // Orange trees and vines in the courts of the riads and gardens behind the houses, until the medina filled up.
      yards: between([[750, 0.7], [1900, 0.6], [1950, 0.35], [1990, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.75,
  banks: 0,
  canals: 1,
  waysBelow: 7_000,
  // Fewest yards around the Qarawiyyin and the markets, the most from 500 m out.
  yardsAround: [1076, 529, 260, 900],
  // Flat terraces of lime plaster, and today's concrete and whitewash.
  roofs: [[0.74, 0.69, 0.6], [0.79, 0.76, 0.71]],
} satisfies Ground;
