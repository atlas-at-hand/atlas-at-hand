// How Nanjing's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Rice fields on the plain between the hills from Beiyinyangying on, most of it tilled by the Six Dynasties. Streets
  // of earth, some of stone slabs, until the avenues of the Republic.
  ages: (year) => {
    const modern = smooth(1950, 2000, year);
    return {
      tilled: between([[-4000, 0.1], [-500, 0.35], [300, 0.7], [1900, 0.85]], year),
      wild: 1 - 0.8 * smooth(-3000, 500, year),
      modern,
      marsh: 0,
      stone: between([[1368, 0.1], [1900, 0.15], [1929, 0.4]], year),
      asphalt: smooth(1929, 1975, year),
      quays: smooth(1400, 1600, year) * 0.4,
      fresh: smooth(1950, 1990, year),
      // Jiankang razed by the Sui, Jiankang burned by the Jin, and the city emptied by the Taiping war.
      thin: between([[585, 0], [592, 0.6], [700, 0.4], [920, 0], [1128, 0], [1131, 0.4], [1145, 0], [1852, 0], [1858, 0.4], [1864, 0.5], [1885, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.8,
  // Grey tiles.
  roofs: [[0.47, 0.46, 0.44], [0.55, 0.54, 0.52]],
} satisfies Ground;
