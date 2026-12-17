// How Lisbon's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth, TILED } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      // Olives, vines and wheat around the town from Roman times, and market gardens and orchards in the valleys.
      tilled: between([[-1000, 0.3], [-100, 0.55], [100, 0.75], [450, 0.55], [900, 0.75], [1500, 0.85], [1930, 0.85]], year),
      wild: 1 - smooth(-500, 100, year) * 0.45 - smooth(1100, 1500, year) * 0.3,
      modern,
      // Salt marsh along the river in the north-east, until it was filled for docks and factories.
      marsh: between([[1000, 1], [1800, 0.8], [1900, 0.5], [1950, 0.1], [1990, 0]], year),
      // Roman paving, earth after it, and from the 1840s the black and white stones of the Portuguese pavement.
      stone: between([[-100, 0], [50, 0.5], [400, 0.4], [500, 0.05], [1500, 0.15], [1700, 0.3], [1760, 0.6], [1850, 0.85]], year),
      asphalt: smooth(1920, 1960, year),
      quays: smooth(1850, 1910, year),
      fresh: smooth(1850, 1960, year),
      // Gardens between the houses of the late Roman and Moorish town, and on the slopes outside the crowded quarters until the 19th century.
      thin: between([[300, 0], [450, 0.4], [700, 0.6], [900, 0.4], [1100, 0.6], [1755, 0.6], [1850, 0.2], [1900, 0]], year),
      // Gardens, orchards and olives behind the houses, the quintais, until the town filled them after 1900.
      yards: between([[900, 0.6], [1150, 0.85], [1755, 0.85], [1900, 0.55], [1960, 0]], year),
    };
  },
  // The Baixa keeps its stone pavement.
  paved: [250, -250, 600, 1100],
  green: 0.6,
  roofs: TILED,
  wetland: [3, 5, 5_000, 13_000],
  // Few yards in the crowded Baixa, Alfama and Mouraria, more from Graça, the Bairro Alto and the slopes to the west on.
  yardsAround: [150, 150, 400, 1000],
  // Quays from Pedrouços to the Expo and along the Almada shore, with no sand at their foot.
  quaysWithin: 8_000,
} satisfies Ground;
