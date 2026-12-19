// How the land and streets of Carthage and Tunis looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      // Wheat and barley on the plain, olive groves and gardens, fewer after the wars of the 5th to 7th centuries and the
      // fall of Carthage, and more again under the Hafsids and the Andalusian refugees of the 17th century.
      tilled: between([[-850, 0.25], [-500, 0.5], [-146, 0.55], [-140, 0.35], [100, 0.6], [400, 0.55], [700, 0.35], [900, 0.4], [1250, 0.55], [1609, 0.6], [1900, 0.65], [1990, 0.4]], year),
      // Scrub of lentisk, wild olive and juniper on the hills that the fields leave.
      wild: 0.45,
      modern,
      // Salt marsh on the shores of the lake and the sebkhas.
      marsh: between([[-850, 0.5], [1880, 0.5], [1990, 0.2]], year),
      // Roman streets of stone in Carthage, lanes of beaten earth in the medina, cobbled over the centuries.
      stone: between([[-850, 0.02], [-300, 0.15], [-146, 0.05], [100, 0.5], [698, 0.2], [800, 0.05], [1250, 0.25], [1900, 0.4]], year),
      asphalt: smooth(1920, 1965, year),
      // The quays of the harbours of Carthage, of the port of Tunis from 1893 and of the canal.
      quays: between([[-850, 0], [-200, 0.15], [698, 0.15], [800, 0], [1893, 0.4]], year),
      fresh: smooth(1930, 1990, year),
      // Gardens and ruins between the houses: in Carthage after 146 BCE and again in its last centuries, in Tunis while
      // it was young and after the Spanish sack of 1535.
      thin: between([[-850, 0.6], [-700, 0.3], [-300, 0.08], [-146, 0.08], [-140, 0.8], [-29, 0.4], [100, 0.08], [400, 0.12], [533, 0.3], [698, 0.45], [900, 0.2], [1250, 0.08], [1535, 0.3], [1600, 0.1], [1900, 0]], year),
      // Courts with a fig, an orange tree or a vine, until the medina filled.
      yards: between([[-850, 0.6], [1900, 0.5], [1950, 0.3], [1990, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.6,
  dry: 0.25,
  banks: 0.6,
  waysBelow: 8_000,
  // Fewest yards around the Zaytuna and the souks, the most from 1.2 km out.
  yardsAround: [-6756, -3186, 300, 1200],
  // Lime plaster and whitewash, and today's concrete and whitewash.
  roofs: [[0.8, 0.77, 0.7], [0.82, 0.8, 0.76]],
} satisfies Ground;
