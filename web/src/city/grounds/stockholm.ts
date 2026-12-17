// How Stockholm's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1880, 1970, year);
    return {
      // Pine on the rocks and mixed forest in the valleys, with fields on the old sea bed around the farms of the Iron Age and later,
      // until the suburbs took them in the 20th century.
      tilled: between([[-999, 0.08], [0, 0.25], [600, 0.4], [1300, 0.5], [1700, 0.56], [1900, 0.52], [1950, 0.25], [1980, 0.08]], year),
      wild: 1 - smooth(1000, 1700, year) * 0.35 - smooth(1850, 1960, year) * 0.4,
      modern,
      // Reeds and wet meadow in the shallow bays that the rising land left behind.
      marsh: between([[-999, 0.35], [1300, 0.3], [1700, 0.2], [1900, 0.05], [1940, 0]], year),
      // Cobbles in the town from the 15th century, and asphalt from the 1920s.
      stone: between([[1300, 0], [1450, 0.2], [1650, 0.5], [1880, 0.85], [1920, 0.9]], year),
      asphalt: smooth(1925, 1965, year),
      // Quays of stone along Skeppsbron from the 17th century, and along most shores of the inner city by 1900.
      quays: smooth(1620, 1900, year),
      fresh: smooth(1850, 1960, year),
      // Grass between the houses of the young town and the malmar, until the stone city filled the blocks.
      thin: between([[1250, 0.85], [1450, 0.75], [1550, 0.6], [1640, 0.45], [1700, 0.35], [1880, 0.15], [1930, 0]], year),
      // Kitchen gardens and trees behind the wooden houses of the malmar.
      yards: between([[1300, 1], [1640, 0.9], [1700, 0.8], [1880, 0.55], [1930, 0.4], [1970, 0.25]], year),
    };
  },
  // Few yards around Storkyrkan and Stortorget, and yards and gardens behind the houses in the rest of the town between the bridges.
  yardsAround: [886, -89, 40, 170],
  paved: [0, 0, -2, -1],
  green: 1,
  // Red tiles and tarred boards, then copper and black iron sheet over the stone city.
  roofs: [[0.52, 0.42, 0.37], [0.5, 0.49, 0.47]],
  wetland: [1.5, 3, 9_000, 13_000],
} satisfies Ground;
