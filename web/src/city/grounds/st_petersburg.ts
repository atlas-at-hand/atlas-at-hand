// How St Petersburg's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Forest of pine, spruce and birch on the islands, with a few fields around the Finnish and Ingrian villages, then
      // kitchen gardens and meadows around the town until the city covered them.
      tilled: between([[1000, 0.08], [1600, 0.15], [1720, 0.25], [1850, 0.4], [1950, 0.3]], year),
      wild: 1 - smooth(1703, 1780, year) * 0.5 - smooth(1800, 1930, year) * 0.35,
      modern,
      // The low islands were bog and wet meadow, drained by ditches and raised with earth from the 18th century on.
      marsh: between([[1000, 0.9], [1703, 0.85], [1760, 0.6], [1850, 0.35], [1930, 0.15], [1970, 0]], year),
      // Streets of earth and planks, cobbles from the 1760s, and asphalt from the 1920s.
      stone: between([[1710, 0], [1760, 0.15], [1800, 0.45], [1860, 0.8], [1900, 0.9]], year),
      asphalt: smooth(1925, 1965, year),
      // Granite embankments along the Neva from 1763, and along the canals after them.
      quays: smooth(1760, 1880, year),
      fresh: smooth(1850, 1960, year),
      thin: 0,
      // Kitchen gardens behind the wooden houses of the suburbs.
      yards: between([[1703, 0.85], [1800, 0.8], [1880, 0.55], [1930, 0.45], [1970, 0.25]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // Roofs of iron painted red-brown, green and grey.
  roofs: [[0.5, 0.46, 0.42], [0.5, 0.5, 0.49]],
  wetland: [3, 5.5, 9_000, 13_000],
} satisfies Ground;
