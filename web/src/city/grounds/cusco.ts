// How Cusco's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Maize and potatoes on the valley floor and on terraces and fields up the slopes, puna grass above, few trees until
  // eucalyptus was planted on the hills from the late 19th century (the trees in the tiles).
  ages: (year) => {
    const modern = smooth(1940, 1990, year);
    return {
      tilled: between([[-1000, 0.5], [900, 0.6], [1440, 0.85], [1540, 0.6], [1700, 0.7], [1900, 0.75]], year),
      wild: 0.15,
      modern,
      marsh: 0,
      // The Inca paved the streets and courts of their city with stone, and the Spanish city's streets were cobbled.
      // The old city keeps its stones.
      stone: between([[1400, 0.1], [1460, 0.9], [1536, 0.85], [1560, 0.45], [1700, 0.6], [1900, 0.7]], year),
      asphalt: smooth(1950, 1990, year),
      // The Inca set the streams in channels of stone, without banks of sand.
      quays: between([[1440, 0], [1470, 0.7]], year),
      fresh: smooth(1950, 1990, year),
      // Before the Inca, farms with fields between them. Gardens and fields lay between the compounds of the Inca city.
      // The siege of 1536 burned the city, and it emptied as its people died of disease.
      thin: between([[-1000, 0.7], [1420, 0.6], [1450, 0.3], [1530, 0.3], [1537, 0.45], [1570, 0.25], [1620, 0.05]], year),
      // Gardens of maize and potatoes inside the compounds and around the houses of the outer quarters.
      yards: between([[1300, 0.4], [1440, 0.55], [1534, 0.5], [1600, 0.3], [1900, 0.25], [1970, 0]], year),
    };
  },
  paved: [0, 0, 700, 1300],
  green: 0.15,
  slopes: 1,
  // Thatch, then red tiles.
  roofs: [[0.56, 0.48, 0.37], [0.53, 0.45, 0.39]],
} satisfies Ground;
