// How the oasis of Jericho and the desert around it looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1935, 1995, year);
    return {
      // Barley, wheat and vegetables on the watered land: little for the first farmers, most under Herod and his heirs, and next to none in the
      // poor village of the Ottomans.
      tilled: between([[-9500, 0], [-8300, 0.12], [-6500, 0.18], [-5800, 0.03], [-3300, 0.15], [-2600, 0.4], [-2300, 0.15], [-1650, 0.4], [-1500, 0.1], [-700, 0.4], [-580, 0.12], [-80, 0.6], [60, 0.65], [560, 0.55], [985, 0.5], [1180, 0.55], [1300, 0.3], [1500, 0.15], [1850, 0.12], [1930, 0.35], [1965, 0.5], [2026, 0.45]], year),
      wild: 0.4,
      modern,
      // Reeds where the spring ran out over the plain, before it was led in channels.
      marsh: between([[-10000, 0.5], [-8000, 0.35], [-3000, 0.15], [-100, 0.02]], year),
      stone: 0,
      asphalt: 0.4 * smooth(1935, 1975, year),
      quays: 0,
      fresh: smooth(1930, 1990, year),
      thin: between([[-9500, 0.6], [-8300, 0.1], [-7500, 0.4], [-6500, 0.1], [-3000, 0.05], [-1500, 0.5], [-700, 0.1], [-100, 0.4], [500, 0.2], [1300, 0.6], [1900, 0.4], [1980, 0.2]], year),
      // The nearness to the springs below which the ground was dry: 1 less the shares of `oasis` in content/jericho/geography.yaml.
      withered: between([[-8499, 1], [-7999, 0.94], [-6499, 0.92], [-5799, 0.98], [-3299, 0.9], [-2599, 0.75], [-2299, 0.88], [-1649, 0.72], [-1499, 0.9], [-1199, 0.9], [-699, 0.7], [-579, 0.88], [-139, 0.75], [-79, 0.35], [-19, 0.05], [70, 0.15], [300, 0.3], [560, 0.25], [700, 0.25], [985, 0.35], [1180, 0.45], [1300, 0.65], [1450, 0.88], [1700, 0.94], [1870, 0.92], [1925, 0.75], [1950, 0.5], [1966, 0.4], [1975, 0.55], [2000, 0.4], [2026, 0.4]], year),
      // No grass grew between the houses on the mound.
      yards: between([[-200, 0], [0, 0.35]], year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 0.55,
  dry: 1,
  oasis: 1,
  banks: 0,
  canals: 1,
  // Flat roofs of clay, and of concrete today.
  roofs: [[0.7, 0.6, 0.46], [0.7, 0.66, 0.58]],
  denseAround: [780, -650],
  yardsAround: [780, -650, 250, 700],
} satisfies Ground;
