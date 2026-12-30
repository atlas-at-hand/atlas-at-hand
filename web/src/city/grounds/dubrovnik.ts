// How Dubrovnik's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth, TILED } from '../ages';

export default {
  ages: (year) => ({
    // Little land can be ploughed: terraces with olives and vines on the slopes, left to the pines since the Second World War.
    tilled: between([[300, 0.12], [900, 0.1], [1300, 0.35], [1600, 0.45], [1900, 0.4], [1960, 0.25], [2000, 0.1]], year),
    // Oaks at first, then scrub that goats kept low.
    wild: between([[300, 0.85], [1000, 0.7], [1400, 0.4], [1900, 0.35], [2000, 0.55]], year),
    modern: smooth(1900, 1990, year),
    // The wet ground at the western end of the cove, and by the Ombla.
    marsh: between([[300, 0.7], [1100, 0.6], [1280, 0.1], [1900, 0.05], [1950, 0]], year),
    // Brick paved the first streets in the 14th century and stone all of them by the 1430s.
    stone: between([[300, 0.05], [600, 0.12], [1200, 0.25], [1390, 0.4], [1440, 0.85], [1700, 0.95]], year),
    asphalt: smooth(1925, 1965, year),
    quays: between([[1200, 0], [1330, 0.4], [1500, 0.7], [1900, 0.85], [1950, 1]], year),
    fresh: smooth(1880, 1995, year),
    thin: between([[300, 0.7], [640, 0.5], [900, 0.2], [1200, 0.05], [1666, 0], [1667, 0.3], [1700, 0]], year),
    // Gardens between the houses outside the walls.
    yards: between([[600, 0.5], [1200, 0.25], [1300, 0.3], [1900, 0.9]], year),
  }),
  // The old town keeps its slabs of limestone.
  paved: [745, -550, 420, 620],
  green: 0.5,
  roofs: TILED,
  // The marsh lies only where the cove ended, not along the cliffs.
  wetland: [5, 7, 700, 1_000],
  denseAround: [745, -550],
  yardsAround: [745, -550, 310, 500],
  lawns: 0.7,
  banks: 0.12,
  quaysWithin: 3_000,
} satisfies Ground;
