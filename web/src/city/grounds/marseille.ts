// How Marseille's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  // Dry hills with pines, vines and grain around the Greek town, then the vines, olives and country houses of the 18th century, which the city built over.
  ages: (year) => ({
    tilled: between([[-600, 0.05], [-450, 0.2], [-100, 0.4], [150, 0.45], [480, 0.25], [800, 0.2], [1250, 0.4], [1700, 0.65], [1850, 0.7], [1960, 0.3]], year),
    wild: 1 - smooth(-550, 100, year) * 0.4 - smooth(1000, 1500, year) * 0.35,
    modern: smooth(1880, 1970, year),
    // Mud and reeds at the horn of the harbour and salt pans on its south shore.
    marsh: between([[-600, 0.5], [160, 0.35], [600, 0.5], [1100, 0.35], [1510, 0.15], [1665, 0]], year),
    stone: between([[-500, 0], [-200, 0.35], [60, 0.7], [400, 0.5], [600, 0.15], [1000, 0.1], [1300, 0.3], [1600, 0.5], [1780, 0.75], [1880, 0.95]], year),
    asphalt: smooth(1905, 1955, year),
    // The quays of the ports since 1844 are walls of their own (marseille/__init__.py). These are the ones of the Vieux-Port.
    quays: between([[-600, 0], [-500, 0.15], [40, 0.5], [160, 0.35], [450, 0.1], [1505, 0.1], [1515, 0.6], [1670, 0.9], [1850, 1]], year),
    fresh: smooth(1925, 1995, year),
    // Grass between the houses after the sacks of 739, 838 and 1423, and after the war.
    thin: between([[180, 0], [350, 0.2], [600, 0.3], [735, 0.4], [745, 0.7], [1000, 0.55], [1200, 0.15], [1340, 0], [1352, 0.2], [1424, 0.3], [1470, 0.1], [1600, 0], [1942, 0], [1944, 0.1], [1955, 0]], year),
    yards: between([[-500, 0.4], [450, 0.6], [1000, 0.8], [1300, 0.45], [1600, 0.3], [1780, 0.2], [1870, 0.1], [1930, 0]], year),
  }),
  // The old streets of the Panier keep their stone.
  paved: [-690, 450, 250, 700],
  green: 0.45,
  roofs: [[0.63, 0.47, 0.36], [0.62, 0.49, 0.4]],
  wetland: [1.4, 2.6, 900, 2_600],
  denseAround: [-560, 340],
  yardsAround: [-560, 340, 450, 1_300],
  // The beaches and rocks beyond the harbours keep their shores.
  quaysWithin: 1_300,
  waysBelow: 9_000,
} satisfies Ground;
