// How the Kathmandu valley's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1955, 2000, year);
    return {
      // Rice in small beds on the valley floor and on terraces up the slopes, tilled more and more from the Licchavis on;
      // forest on the hills until the 20th century cut much of it.
      tilled: between([[-300, 0.3], [500, 0.55], [1200, 0.7], [1700, 0.85], [1950, 0.9]], year),
      wild: 1 - smooth(-300, 800, year) * 0.4 - smooth(1850, 1970, year) * 0.25,
      modern,
      // Gravel and sand in the beds of the Bagmati and the Bishnumati, mined since the 1980s.
      marsh: between([[-300, 0.4], [1950, 0.35], [2000, 0.1]], year),
      // The Newar towns paved their squares and lanes with brick and stone.
      stone: between([[300, 0.1], [600, 0.3], [1200, 0.45], [1500, 0.7], [1900, 0.75], [1960, 0.55]], year),
      asphalt: smooth(1950, 1995, year),
      quays: smooth(1990, 2020, year),
      fresh: smooth(1965, 2005, year),
      // Gardens and fields between the houses of the Licchavi towns and the early Malla ones.
      thin: between([[-300, 0.8], [500, 0.6], [900, 0.45], [1255, 0.5], [1300, 0.45], [1500, 0.25], [1700, 0.1], [1950, 0.05]], year),
      // Kitchen gardens behind the rows of houses, built over from the 1960s.
      yards: between([[-300, 0.9], [1200, 0.7], [1700, 0.45], [1950, 0.35], [1990, 0]], year),
    };
  },
  // Kathmandu's old city keeps its brick and stone.
  paved: [-2235, 1056, 700, 1300],
  green: 0.85,
  slopes: 1,
  paddies: 1,
  waysBelow: 8_000,
  // Tiles of fired clay gone brown, and today's concrete roofs.
  roofs: [[0.5, 0.39, 0.33], [0.58, 0.55, 0.52]],
} satisfies Ground;
