// How Hebron's hills and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1930, 1995, year);
    return {
      // Vines, olives and grain on the terraces, fewest when the hills were left to herds in the Late Bronze Age.
      tilled: between([[-3300, 0.1], [-2700, 0.35], [-2200, 0.12], [-1750, 0.35], [-1450, 0.1], [-1100, 0.3], [-700, 0.45], [-586, 0.25], [-100, 0.45], [70, 0.3], [330, 0.5], [614, 0.35], [1100, 0.35], [1500, 0.4], [1900, 0.5], [2000, 0.45]], year),
      // Oak scrub on the hills, cut back over the ages.
      wild: between([[-3300, 0.5], [-2600, 0.35], [-2200, 0.45], [-1400, 0.45], [-700, 0.25], [1900, 0.15]], year),
      modern,
      marsh: 0,
      // The lanes of the old town were paved with stone under the Mamluks and the Ottomans.
      stone: between([[-40, 0], [30, 0.15], [70, 0], [330, 0.15], [700, 0.1], [1250, 0.1], [1330, 0.35], [1900, 0.5]], year),
      asphalt: smooth(1930, 1968, year),
      quays: 0,
      fresh: smooth(1920, 1990, year),
      // Grass and rubble between few houses: before the walls, after each fall, and between the scattered houses of the Romans' small town.
      thin: between([[-3300, 0.9], [-2700, 0.35], [-2400, 0.4], [-2250, 0.9], [-1800, 0.5], [-1700, 0.3], [-1500, 0.85], [-1100, 0.5], [-720, 0.3], [-586, 0.9], [-200, 0.5], [-10, 0.4], [69, 0.85], [330, 0.6], [985, 0.4], [1240, 0.4], [1245, 0.7], [1320, 0.2], [1540, 0.05]], year),
      yards: 0.45,
    };
  },
  paved: [0, 0, -2, -1],
  // Terraces that dry out in summer.
  green: 0.15,
  roofs: [[0.7, 0.64, 0.54], [0.74, 0.7, 0.63]],
  // The old town lies three kilometres west of the ground's middle.
  denseAround: [-2950, -100],
  yardsAround: [-2950, -100, 350, 1100],
  quaysWithin: 0,
  waysBelow: 12_000,
} satisfies Ground;
