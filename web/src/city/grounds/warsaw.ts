// How Warsaw's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Fields of the villages on the plain, emptied by the Swedish wars, and given up to the city from the 19th century.
      tilled: between([[1000, 0.3], [1300, 0.5], [1500, 0.7], [1655, 0.7], [1660, 0.4], [1720, 0.7], [1900, 0.8]], year),
      wild: 1 - smooth(1100, 1500, year) * 0.5,
      modern,
      // Willow thickets, backwaters and sandbanks along the Vistula until its banks were built up in the 19th and 20th centuries.
      marsh: 1 - smooth(1880, 1960, year) * 0.8,
      stone: between([[1300, 0], [1400, 0.2], [1607, 0.4], [1656, 0.3], [1700, 0.4], [1800, 0.6], [1880, 1]], year),
      asphalt: smooth(1900, 1950, year),
      quays: smooth(1880, 1930, year),
      fresh: smooth(1700, 1900, year),
      // Grass over the burned suburbs after the Swedish wars, and over the ruins and cleared ground after 1944.
      thin: between([[1600, 0], [1657, 0.5], [1700, 0.2], [1760, 0], [1943, 0], [1945, 0.7], [1955, 0.3], [1970, 0]], year),
      // Gardens and courtyards behind the houses of the suburbs, until the tenements filled the blocks.
      yards: between([[1770, 0.9], [1850, 0.8], [1900, 0.35], [1935, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  roofs: [[0.6, 0.42, 0.34], [0.5, 0.46, 0.42]],
  wetland: [80, 82.5, 11_000, 13_000],
} satisfies Ground;
