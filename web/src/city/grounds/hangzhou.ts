// How Hangzhou's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 2005, year);
    return {
      // Wet rice on the plain from Kuahuqiao on, most of it tilled from the Tang; tea and woods on the hills around the lake.
      tilled: between([[-6000, 0.2], [-200, 0.4], [600, 0.6], [1100, 0.8], [1900, 0.85]], year),
      wild: 1 - smooth(-3000, 1100, year) * 0.6,
      modern,
      // Reeds and mud flats on the shore of the bay, and by the Qiantang until the seawalls held it.
      marsh: between([[-6000, 0.7], [600, 0.5], [910, 0.4], [1750, 0.25], [1950, 0.1], [1990, 0]], year),
      // Streets paved with slabs of stone in Lin'an, and asphalt from the republic on.
      stone: between([[900, 0.1], [1138, 0.35], [1276, 0.3], [1900, 0.3], [1930, 0.2]], year),
      asphalt: smooth(1915, 1975, year),
      // Stone banks along the lake shore from the Song, and along the river from the seawalls of the Qing.
      quays: smooth(1100, 1300, year) * 0.4 + smooth(1720, 1800, year) * 0.3,
      fresh: smooth(1980, 2010, year),
      // The Mongols and the Taiping left quarters empty.
      thin: between([[1270, 0], [1280, 0.25], [1350, 0.1], [1360, 0.3], [1400, 0.1], [1500, 0], [1860, 0], [1864, 0.45], [1900, 0.15], [1930, 0]], year),
      // Gardens and fish ponds behind the houses, until the city was built up after 1960.
      yards: between([[600, 0.9], [1138, 0.4], [1276, 0.7], [1900, 0.6], [1960, 0.3], [1990, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  paddies: 1,
  // The temples and villas by the lake have gardens more than bare courts.
  lawns: 0.6,
  // The canals and the streams have banks of stone and mud, and narrow water keeps its dark colour.
  banks: 0.4,
  canals: 1,
  // Reeds only on the lowest ground by the rivers.
  wetland: [5, 7, 7_000, 13_000],
  // Roads across the fields with nothing beside them would draw lines from high up.
  waysBelow: 7_000,
  linesBelow: 7_000,
  // Fewest gardens behind the houses in the walled city, the most from 2.5 km around its middle.
  yardsAround: [1000, 300, 900, 2500],
  // Grey tiles, then concrete.
  roofs: [[0.46, 0.46, 0.45], [0.58, 0.57, 0.55]],
} satisfies Ground;
