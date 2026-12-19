// How Granada's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // The Vega is watered by channels from the Genil and the Darro and tilled closely from the Islamic centuries, with wheat,
  // olives and vines on the dry hills around it, and pine, holm oak and scrub on the mountains, where nobody tilled.
  ages: (year) => {
    const modern = smooth(1900, 1980, year);
    return {
      tilled: between([[-650, 0.25], [-200, 0.35], [100, 0.5], [400, 0.4], [713, 0.35], [900, 0.5], [1100, 0.65], [1300, 0.75], [1492, 0.8], [1570, 0.6], [1700, 0.65], [1900, 0.8], [1980, 0.7]], year),
      wild: 1 - smooth(-200, 100, year) * 0.2 - smooth(1000, 1300, year) * 0.2,
      modern,
      marsh: 0,
      // Streets of beaten earth, paved with pebbles in the Albaicín and the Alhambra, with stones in the centre from the 16th century.
      stone: between([[-50, 0.1], [50, 0.35], [400, 0.2], [713, 0.1], [1238, 0.25], [1500, 0.3], [1600, 0.45], [1850, 0.7], [1920, 0.85]], year),
      asphalt: smooth(1920, 1965, year),
      // The walls of the Genil's banks through the city, from the 1950s.
      quays: smooth(1950, 1975, year),
      fresh: smooth(1950, 2000, year),
      // Gardens and empty plots between the houses of Florentia's last centuries, the early Zirid town and the emptied Albaicín.
      thin: between([[-650, 0.6], [0, 0.3], [400, 0.5], [713, 0.6], [1013, 0.4], [1100, 0.3], [1450, 0.15], [1570, 0.5], [1800, 0.35], [1900, 0.2], [1950, 0]], year),
      // Orchards and yards behind the houses until the 20th century built over them.
      yards: between([[-650, 0.8], [1100, 0.7], [1450, 0.55], [1570, 0.75], [1850, 0.6], [1950, 0.15], [1970, 0]], year),
    };
  },
  paved: [0, 0, -2, -1],
  // The grass of the Vega's edges and the hills is dry and yellow from June to October.
  green: 0.4,
  // Curved red tiles, then tiles, concrete and gravel.
  roofs: [[0.62, 0.44, 0.34], [0.60, 0.52, 0.46]],
  // The earth roads across the Vega would show as lines from higher up.
  waysBelow: 7_000,
  // The yards are fewest around the cathedral and Bib-Rambla and come within 1 km of them.
  yardsAround: [900, -200, 150, 1000],
} satisfies Ground;
