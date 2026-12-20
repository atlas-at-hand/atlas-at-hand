// How Hillerød's land and streets looked in a year (ages.ts).

import { between, type Ground, smooth } from '../ages';

export default {
  ages: (year) => {
    // Today's woods and fields count more as the forests were planted again after the forest law of 1805 and the farms
    // moved out to their fields.
    const modern = smooth(1790, 1900, year);
    return {
      // The villages' open fields on the clay of north Zealand, cleared from the woods through the Middle Ages, then the
      // fields of the farms after the land reforms, until the town and its suburbs took them.
      tilled: between([[1000, 0.35], [1300, 0.55], [1650, 0.6], [1800, 0.7], [1900, 0.7], [1960, 0.6], [2000, 0.5]], year),
      wild: 1 - smooth(1000, 1400, year) * 0.5 - smooth(1650, 1800, year) * 0.15 - smooth(1850, 1960, year) * 0.2,
      modern,
      // Bogs and wet meadows in the hollows, drained from the 19th century.
      marsh: between([[1000, 0.35], [1700, 0.3], [1850, 0.2], [1950, 0.06], [2000, 0.04]], year),
      // Cobbles in the street at the castle gate from the 17th century, and asphalt from the 1920s.
      stone: between([[1600, 0], [1700, 0.3], [1800, 0.55], [1900, 0.85]], year),
      asphalt: smooth(1925, 1965, year),
      // The lakes have banks of grass and reeds.
      quays: 0,
      fresh: smooth(1850, 1960, year),
      // Open ground between the low houses of the small town, less as it filled in the 19th century.
      thin: between([[1600, 0.2], [1750, 0.15], [1850, 0.1], [1950, 0.05]], year),
      // Kitchen gardens behind the houses, built over with back houses and later with flats.
      yards: between([[1550, 1], [1750, 0.95], [1850, 0.85], [1930, 0.6], [1970, 0.45]], year),
      // The villages kept their open fields in strips until the enclosures of about 1770 to 1800.
      strips: 1 - smooth(1770, 1800, year),
    };
  },
  paved: [0, 0, -2, -1],
  green: 1,
  // The villages' fields of each age (fields.webp).
  fields: 1,
  // Thatch and red tiles, then red tiles and dark roofs of slate, fibre cement and concrete.
  roofs: [[0.54, 0.44, 0.36], [0.5, 0.45, 0.42]],
  // Bogs and wet meadows in the low ground between the hills, mostly away from the town.
  wetland: [25, 32, 1_500, 13_000],
  banks: 0,
} satisfies Ground;
