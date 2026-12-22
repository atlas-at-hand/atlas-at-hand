// How the land and streets of Merv looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1950, 1995, year);
    return {
      // The canals of the Murghab water wheat, barley, melons and mulberries, and cotton since the Tsar's estate. The oasis dried up when
      // the dam was broken in 1221 and in the 1780s.
      tilled: between([[-540, 0.3], [-280, 0.45], [500, 0.6], [900, 0.72], [980, 0.6], [1150, 0.78], [1154, 0.6], [1220, 0.72], [1223, 0.08], [1400, 0.1], [1415, 0.4], [1500, 0.5], [1780, 0.4], [1790, 0.05], [1825, 0.12], [1860, 0.25], [1895, 0.4], [1930, 0.55], [1965, 0.78]], year),
      // Orchards, drawn as wood.
      wild: between([[1220, 0.45], [1225, 0.1], [1415, 0.3], [1780, 0.3], [1790, 0.05], [1900, 0.2]], year),
      modern,
      marsh: 0,
      // Streets of earth, a few paved with brick under the Seljuks.
      stone: between([[1060, 0], [1100, 0.08], [1220, 0.08], [1225, 0], [1900, 0], [1930, 0.1]], year),
      asphalt: smooth(1945, 1985, year),
      quays: 0,
      fresh: smooth(1950, 1995, year),
      // Rubble and dust between the houses after the Oghuz, the Mongols and the emir of Bukhara.
      thin: between([[800, 0], [980, 0.25], [1060, 0.05], [1152, 0], [1154, 0.4], [1190, 0.1], [1220, 0], [1222, 0.8], [1400, 0.8], [1420, 0.1], [1510, 0.25], [1785, 0.2], [1790, 0.85], [1885, 0.7], [1910, 0.2], [1960, 0]], year),
      // How far the land without fields goes back to dust and salt: most of it while the dams lay broken, and the ruins since.
      withered: between([[-540, 0.6], [-280, 0.45], [500, 0.35], [900, 0.25], [1150, 0.2], [1220, 0.25], [1224, 0.8], [1400, 0.85], [1420, 0.6], [1780, 0.65], [1792, 0.9], [1890, 0.9], [1960, 0.85]], year),
      yards: between([[-540, 0.8], [300, 0.6], [900, 0.55], [1150, 0.45], [1222, 0.85], [1420, 0.6], [1790, 0.9], [1900, 0.7], [1980, 0.5]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.3,
  dry: 1,
  banks: 0,
  canals: 1,
  waysBelow: 7_000,
  // Bare around the markets on the Majan canal, with gardens in the courts from a few streets away.
  yardsAround: [-1290, 330, 450, 1300],
  roofs: [[0.72, 0.62, 0.48], [0.64, 0.56, 0.45]],
} satisfies Ground;
