// How Milan's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    const modern = smooth(1920, 1990, year);
    return {
      // Clearings in the oak wood of the plain, the squared fields of the Roman town, woods again after the wars of the 6th
      // century, and from the 12th century on the watered fields of the monks and the great farms.
      tilled: between([[-590, 0.15], [-222, 0.25], [-49, 0.5], [150, 0.75], [400, 0.65], [560, 0.35], [900, 0.45], [1150, 0.7], [1300, 0.85], [1700, 0.95], [1950, 0.9]], year),
      wild: 1 - smooth(-222, 100, year) * 0.4 - smooth(1000, 1400, year) * 0.45,
      modern,
      // Springs and wet ground in the south, drained by the canals and turned into water meadows.
      marsh: between([[-590, 0.9], [100, 0.6], [600, 0.8], [1135, 0.6], [1300, 0.3], [1700, 0.12], [1930, 0]], year),
      // Slabs in the Roman streets, earth and cobbles after them, and granite tracks for the carts from the 18th century.
      stone: between([[-60, 0], [50, 0.5], [400, 0.55], [600, 0.15], [1150, 0.1], [1290, 0.35], [1450, 0.55], [1800, 0.85]], year),
      asphalt: smooth(1925, 1965, year),
      // Banks of earth, and quays of brick and granite from the 15th century.
      quays: between([[1171, 0], [1390, 0.25], [1500, 0.7], [1820, 1]], year),
      fresh: smooth(1860, 1970, year),
      // Ground left empty by the Goths and by Barbarossa.
      thin: between([[300, 0], [538, 0.1], [540, 0.55], [800, 0.45], [1050, 0.15], [1161, 0.03], [1163, 0.7], [1180, 0.3], [1230, 0.05], [1300, 0], [1943, 0], [1944, 0.12], [1956, 0]], year),
      yards: between([[-49, 0.5], [300, 0.4], [600, 0.8], [1150, 0.6], [1300, 0.5], [1600, 0.55], [1850, 0.5], [1910, 0.3], [1970, 0]], year),
    };
  },
  // The middle keeps its paving of granite and porphyry.
  paved: [0, -400, 700, 1500],
  green: 0.85,
  // Red-brown tiles, and more flat and grey roofs today.
  roofs: [[0.61, 0.42, 0.33], [0.6, 0.47, 0.39]],
  // The Lambro's low ground and the plain in the south.
  wetland: [99, 103, 9_000, 13_000],
  // The canals run between walls and towpaths.
  banks: 0.1,
  quaysWithin: 6_000,
  canals: 1,
  yardsAround: [0, -600, 700, 2_000],
} satisfies Ground;
