// How the land and streets of Monte Albán and Oaxaca looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => ({
    // Maize on the wet land of the valley floor first, then on most of it and up the lower slopes, less after the
    // epidemics of the 16th century, and wheat, cane and maize again.
    tilled: between([[-1400, 0.15], [-500, 0.35], [-100, 0.6], [600, 0.8], [900, 0.6], [1500, 0.8], [1620, 0.4], [1800, 0.6], [1950, 0.75]], year),
    // Dry woods and scrub, cut for fuel and fields around the city on the hill.
    wild: between([[-1400, 0.75], [-500, 0.65], [-100, 0.4], [600, 0.25], [1000, 0.4], [1300, 0.45], [1500, 0.35], [1650, 0.5], [1900, 0.35], [1980, 0.4]], year),
    modern: smooth(1935, 1990, year),
    marsh: 0,
    // The plaza was plastered, and the streets of the Spanish town were cobbled.
    stone: between([[-400, 0.05], [1521, 0.05], [1600, 0.3], [1750, 0.6], [1900, 0.75]], year),
    asphalt: smooth(1935, 1980, year),
    quays: 0,
    fresh: smooth(1940, 1985, year),
    thin: between([[-1400, 0.75], [-300, 0.5], [600, 0.4], [1000, 0.7], [1521, 0.7], [1600, 0.35], [1750, 0.1]], year),
    // Kitchen gardens on the terraces and in the villages, and nopal cactus for the red dye behind the houses of the town.
    yards: between([[-1400, 0.5], [600, 0.5], [1500, 0.5], [1750, 0.35], [1900, 0.3], [1980, 0.05]], year),
  }),
  // The dense town lies east and north of the ground's middle.
  paved: [1560, 1745, 700, 1500],
  denseAround: [1560, 1745],
  // Green in the rains, yellow for the rest of the year.
  green: 0.25,
  // Thatch, then red tiles and grey concrete.
  roofs: [[0.56, 0.49, 0.36], [0.6, 0.52, 0.46]],
} satisfies Ground;
