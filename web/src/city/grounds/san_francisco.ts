// How San Francisco's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Grass, scrub and sand under the wind from the ocean, grazed by the mission's cattle, with market gardens and dairies
  // in the valleys until the city covered them.
  ages: (year) => {
    const modern = smooth(1880, 1940, year);
    return {
      tilled: between([[-2999, 0], [1776, 0.02], [1800, 0.08], [1850, 0.12], [1880, 0.2], [1910, 0.14], [1940, 0]], year),
      wild: 1 - 0.3 * smooth(1790, 1850, year) - 0.45 * smooth(1870, 1940, year),
      modern,
      // Salt marsh along the bay, at the mouths of the creeks and by West Oakland, filled from the 1860s on.
      marsh: between([[-2999, 0.9], [1850, 0.9], [1880, 0.6], [1910, 0.3], [1940, 0]], year),
      // Planks and cobbles, then asphalt.
      stone: 0.55 * smooth(1851, 1870, year),
      asphalt: smooth(1895, 1925, year),
      // The seawall, built in pieces from 1867 to 1929.
      quays: smooth(1867, 1910, year),
      fresh: smooth(1920, 1990, year),
      // The burned district in the years after the fire of 1906, and the ground cleared around Geary in the 1960s.
      thin: between([[1905, 0], [1906, 0.16], [1909, 0.08], [1914, 0], [1959, 0], [1968, 0.04], [1982, 0]], year),
      yards: between([[1847, 0.3], [1890, 0.2], [1930, 0.08], [1960, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // The hills are green from January to April and golden the rest of the year.
  green: 0.55,
  // Shingles and tar, then pale grey roofs.
  roofs: [[0.50, 0.43, 0.38], [0.66, 0.64, 0.61]],
  wetland: [1.2, 2.4, 12_000, 16_000],
  // Ocean Beach is drawn as a strip of its own, and the bay had mud rather than sand.
  banks: 0.45,
  quaysWithin: 4_200,
  // The paths before the city would show as lines across the hills from higher up.
  waysBelow: 9_000,
} satisfies Ground;
