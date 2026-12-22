// How Herat's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1935, 1995, year);
    return {
      // The canals of the Hari Rud water wheat, barley, melons and vines. Fewer fields were tilled after the Mongols and in
      // the wars of the 18th and 19th century.
      tilled: between([[-500, 0.35], [0, 0.5], [900, 0.65], [1220, 0.3], [1300, 0.45], [1420, 0.6], [1500, 0.7], [1600, 0.55], [1720, 0.4], [1838, 0.35], [1900, 0.5], [1970, 0.65]], year),
      // Orchards, drawn as wood.
      wild: 0.5,
      modern,
      marsh: 0,
      // Streets of earth, some paved with brick in the 15th century, and asphalt in the new town from the 1930s.
      stone: between([[1200, 0], [1210, 0.05], [1410, 0.12], [1700, 0.05], [1930, 0.1], [1960, 0.25]], year),
      asphalt: smooth(1935, 1980, year),
      quays: 0,
      fresh: smooth(1940, 1995, year),
      // Rubble and gardens between the houses after the Mongols, the sieges of the 1730s and 1838, and the bombs of the 1980s.
      thin: between([[1220, 0], [1225, 0.55], [1300, 0.35], [1400, 0.2], [1450, 0.05], [1510, 0.1], [1732, 0.3], [1838, 0.45], [1890, 0.4], [1930, 0.15], [1975, 0], [1984, 0.3], [2000, 0.1], [2010, 0]], year),
      // The courts of the crowded city were small, with a mulberry or a pine, and larger in the villages.
      yards: between([[-500, 0.8], [950, 0.5], [1222, 0.8], [1450, 0.45], [1510, 0.55], [1838, 0.7], [1930, 0.5], [1970, 0.35], [2000, 0.15]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.65,
  dry: 1,
  banks: 0,
  canals: 1,
  waysBelow: 7_000,
  // Bare around the bazaars, with gardens in the courts from a few streets away.
  yardsAround: [-867, 577, 450, 1300],
  roofs: [[0.7, 0.62, 0.5], [0.63, 0.58, 0.52]],
} satisfies Ground;
