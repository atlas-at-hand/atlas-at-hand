// How Naples's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Vines, olives and wheat on the volcanic soil from the Greeks on, fewer after the wars of the 6th century, then the
      // gardens and vineyards of the casali until the city covered the plain and the hills after 1950.
      tilled: between([[-1000, 0.3], [-400, 0.55], [100, 0.8], [550, 0.5], [900, 0.6], [1300, 0.8], [1700, 0.9], [1950, 0.85]], year),
      wild: 1 - smooth(-600, 0, year) * 0.45 - smooth(1100, 1500, year) * 0.3,
      modern,
      // The marshes east of the walls, the Paludi, drained and turned into market gardens from the 15th century.
      marsh: between([[-1000, 1], [1400, 0.9], [1600, 0.4], [1800, 0.2], [1900, 0]], year),
      // Roman paving of the plateiai, earth and cobbles after it, and the grey lava slabs of the basoli from the 16th century.
      stone: between([[-470, 0], [-100, 0.3], [100, 0.55], [500, 0.3], [800, 0.1], [1300, 0.3], [1560, 0.6], [1800, 0.85]], year),
      asphalt: smooth(1925, 1965, year),
      quays: smooth(1860, 1930, year),
      fresh: smooth(1850, 1960, year),
      // Gardens and ruins inside the walls in the Byzantine centuries, and gardens on the slopes outside them until the 19th century.
      thin: between([[300, 0], [550, 0.45], [800, 0.5], [1100, 0.25], [1300, 0.1], [1600, 0], [1943, 0], [1944, 0.15], [1955, 0]], year),
      // Gardens and courts behind the houses of the boroughs, until the building of the 1950s and 1960s filled them.
      yards: between([[1000, 0.7], [1500, 0.8], [1750, 0.6], [1900, 0.45], [1970, 0]], year),
    };
  },
  // The old centre keeps its lava slabs.
  paved: [300, 500, 500, 1200],
  green: 0.6,
  // Flat terraces of grey and ochre plaster more than tiles, browner in the old city.
  roofs: [[0.58, 0.48, 0.4], [0.6, 0.55, 0.48]],
  wetland: [3, 6, 2_500, 13_000],
  // Few yards in the Greek grid, the port quarters and the Quartieri Spagnoli, more on the slopes of the Vomero and Capodimonte.
  yardsAround: [150, 500, 500, 1600],
  // Quays of the port from the Molo Beverello to Vigliena.
  quaysWithin: 6_000,
} satisfies Ground;
