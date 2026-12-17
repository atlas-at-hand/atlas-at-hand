// How a city's land and streets looked in a year: numbers from 0 to 1 that the ground's shader mixes its colours by.

import type { CityId } from './cities';

export interface Ages {
  /** How much of the country was fields, and how much of it was still wild wood. */
  tilled: number;
  wild: number;
  /** How far today's parks, woods and fields count, and gardens inside the blocks. */
  modern: number;
  /** Marsh by the river. */
  marsh: number;
  /** Paving in stone instead of earth, and asphalt over both. */
  stone: number;
  asphalt: number;
  /** Walls along the water instead of beaches. */
  quays: number;
  /** Old roofs, seen from far away, were browner. */
  fresh: number;
  /** How much of the city's ground had gone back to grass and gardens between its houses. */
  thin: number;
  /** Gardens inside the blocks before our time, as `modern` draws them today. */
  yards?: number;
}

/** Where asphalt stops, around the part that keeps its paving: its middle, and between which distances. */
export interface Ground {
  ages: (year: number) => Ages;
  paved: readonly [x: number, y: number, from: number, to: number];
  /** How green the grass is in summer. */
  green: number;
  /** 1 where the country beyond the river's valley is desert. */
  dry?: number;
  /** 1 where fields climb slopes, as in the Andes, and not only the flat land. */
  slopes?: number;
  /** The colour of roofs from far away, in old times and today, as shares of red, green and blue. */
  roofs: readonly [old: readonly [number, number, number], today: readonly [number, number, number]];
  /** Where marsh lies: below which height in metres, up to which one it thins out, and between which distances from the middle it ends. */
  wetland?: readonly [below: number, until: number, from: number, to: number];
  /** How much sand lies at the banks of the water, 1 if not given: none along canals with banks of earth and grass. */
  banks?: number;
  /** How far from the middle `quays` take the sand from the banks, in metres: 4,500 if not given. */
  quaysWithin?: number;
  /** 1 where narrow water takes the dark colour of deep water and mirrors less of the sky, so that canals read as water. */
  canals?: number;
  /** 1 where the fields are wet rice in small beds between banks of earth, as in the Red River's delta. */
  paddies?: number;
  /** 1 where the land picture's alpha holds the courses of a river heavy with silt, which the map draws brown. */
  silt?: number;
  /** How much more of the yards between old buildings is grass, from 0 to 1, where the city's courts had lawns and trees. */
  lawns?: number;
  /** Below which height in metres the streets are drawn, where long avenues across fields would show as lines from higher up. */
  waysBelow?: number;
  /** Above which height in metres walls, banks and bridges along lines are left out, where they would draw thin lines across the fields. */
  linesBelow?: number;
  /** Around which middle the yards before our time are fewest, and between which distances from it they come (YARDS_AROUND). */
  yardsAround?: readonly [x: number, y: number, from: number, to: number];
  /**
   * Fields of wet rice in squares of strips: the grid's middle in metres, the side of a square, and its turn from north in
   * degrees. Inside `box` (west, south, east, north) the squares are `inside` metres across instead.
   */
  paddyGrid?: { at: readonly [x: number, y: number]; side: number; turn: number; box?: readonly [number, number, number, number]; inside?: number };
}

/** Around Rome's Tiber. */
export const WETLAND = [13, 19, 2500, 4000] as const;
/** The yards before our time are fewest in the city's middle and come between 900 m and 2.4 km from it. */
export const YARDS_AROUND = [0, 0, 900, 2400] as const;

const TILED = [[0.62, 0.46, 0.36], [0.64, 0.53, 0.43]] as const;

const smooth = (from: number, to: number, value: number) => {
  const part = Math.min(1, Math.max(0, (value - from) / (to - from)));
  return part * part * (3 - 2 * part);
};

/** A value that runs straight between the years it is given for. */
export function between(years: readonly (readonly [year: number, value: number])[], year: number): number {
  const next = years.findIndex(([at]) => at > year);
  if (next === 0) return years[0]![1];
  if (next < 0) return years.at(-1)![1];
  const [[a, from], [b, to]] = [years[next - 1]!, years[next]!];
  return from + ((to - from) * (year - a)) / (b - a);
}

export const GROUNDS: Record<CityId, Ground> = {
  rome: {
    ages: (year) => {
      const modern = smooth(1900, 1990, year);
      return {
        tilled: smooth(-600, -300, year) * (1 - 0.55 * smooth(450, 700, year) * (1 - smooth(1450, 1750, year))),
        wild: 1 - smooth(-500, -100, year) * 0.8,
        modern,
        marsh: 1 - smooth(-640, -520, year),
        stone: smooth(-350, -100, year) * (1 - 0.6 * smooth(500, 700, year) * (1 - smooth(1400, 1600, year))),
        asphalt: smooth(1900, 1950, year),
        quays: smooth(1880, 1900, year),
        fresh: Math.max(modern, 1 - smooth(-400, -100, year)),
        thin: 0,
      };
    },
    paved: [-700, 400, 900, 2200],
    green: 0,
    roofs: TILED,
  },
  constantinople: {
    ages: (year) => {
      const modern = smooth(1930, 1990, year);
      return {
        tilled: smooth(-600, -200, year) * (1 - 0.4 * smooth(600, 700, year) * (1 - smooth(850, 1000, year))),
        wild: 1 - smooth(-500, 300, year) * 0.7,
        modern,
        marsh: 0,
        stone: between([[-400, 0], [200, 0.6], [330, 1], [600, 1], [750, 0.5], [1000, 0.75], [1200, 0.75], [1300, 0.35], [1450, 0.2], [1600, 0.45], [1850, 0.6]], year),
        asphalt: smooth(1925, 1965, year),
        quays: smooth(1890, 1960, year),
        fresh: Math.max(modern, 1 - smooth(-300, 100, year)),
        thin: between([[560, 0], [700, 0.75], [850, 0.7], [1050, 0.25], [1180, 0.15], [1230, 0.6], [1350, 0.75], [1450, 1], [1480, 0.7], [1560, 0.2], [1700, 0.1], [1900, 0]], year),
      };
    },
    // Nowhere.
    paved: [0, 0, -2, -1],
    green: 0.5,
    roofs: TILED,
  },
  paris: {
    ages: (year) => {
      const modern = smooth(1900, 1980, year);
      return {
        tilled: smooth(-500, 50, year) * (1 - 0.45 * smooth(300, 500, year) * (1 - smooth(900, 1150, year))),
        wild: 1 - smooth(-300, 100, year) * 0.5 - smooth(950, 1250, year) * 0.35,
        modern,
        marsh: 0,
        stone: between([[-50, 0], [60, 0.7], [250, 0.8], [400, 0.35], [900, 0.15], [1185, 0.3], [1300, 0.5], [1700, 0.8], [1850, 1]], year),
        asphalt: smooth(1900, 1940, year),
        quays: smooth(1750, 1850, year),
        fresh: smooth(1780, 1890, year),
        thin: between([[290, 0], [350, 0.4], [900, 0.6], [1100, 0.2], [1200, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    roofs: [[0.55, 0.43, 0.35], [0.57, 0.57, 0.57]],
  },
  athens: {
    ages: (year) => {
      const modern = smooth(1890, 1975, year);
      return {
        tilled: smooth(-900, -500, year) * (1 - 0.45 * smooth(560, 700, year) * (1 - smooth(1000, 1200, year))),
        wild: 1 - smooth(-800, -400, year) * 0.75,
        modern,
        marsh: 0,
        stone: between([[-600, 0], [-400, 0.25], [-100, 0.4], [130, 0.75], [267, 0.6], [600, 0.35], [1100, 0.3], [1450, 0.2], [1833, 0.15], [1900, 0.5]], year),
        asphalt: smooth(1905, 1955, year),
        quays: smooth(1840, 1930, year),
        fresh: Math.max(modern, 1 - smooth(-300, 100, year)),
        thin: between([[-1000, 0.8], [-600, 0.4], [-450, 0.1], [266, 0.05], [280, 0.6], [400, 0.3], [600, 0.8], [1000, 0.6], [1180, 0.3], [1350, 0.7], [1600, 0.4], [1834, 0.6], [1880, 0]], year),
      };
    },
    // The bare rock of the Acropolis.
    paved: [35, 20, 190, 260],
    green: 0,
    roofs: [[0.64, 0.47, 0.36], [0.66, 0.63, 0.58]],
  },
  london: {
    ages: (year) => {
      const modern = smooth(1860, 1960, year);
      return {
        tilled: smooth(-900, -100, year) * (1 - 0.45 * smooth(400, 600, year) * (1 - smooth(800, 1086, year))),
        wild: 1 - smooth(-500, 100, year) * 0.35 - smooth(900, 1300, year) * 0.5,
        modern,
        // Walls along the river and drains made meadows of it from the Middle Ages on.
        marsh: between([[1000, 1], [1300, 0.7], [1600, 0.4], [1800, 0.15], [1850, 0]], year),
        stone: between([[50, 0], [120, 0.6], [250, 0.6], [420, 0.2], [886, 0.05], [1100, 0.2], [1300, 0.35], [1660, 0.5], [1770, 0.85], [1850, 1]], year),
        asphalt: smooth(1900, 1940, year),
        quays: smooth(1450, 1870, year),
        fresh: smooth(1667, 1850, year),
        thin: between([[200, 0], [300, 0.3], [410, 0.6], [900, 0.7], [1000, 0.4], [1100, 0.1], [1200, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    roofs: [[0.53, 0.41, 0.34], [0.50, 0.47, 0.45]],
    wetland: [3, 5, 11_000, 13_000],
  },
  cairo: {
    ages: (year) => {
      const modern = smooth(1930, 1990, year);
      return {
        tilled: between([[-2700, 0.55], [-1500, 0.8], [0, 1]], year),
        wild: 1 - smooth(-2700, 0, year) * 0.9,
        modern,
        marsh: 1 - 0.8 * smooth(-2400, -300, year) - 0.2 * smooth(600, 1300, year),
        stone: 0,
        asphalt: smooth(1900, 1955, year),
        quays: smooth(1865, 1910, year),
        fresh: smooth(1900, 1980, year),
        thin: 0,
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    dry: 1,
    roofs: [[0.66, 0.55, 0.41], [0.58, 0.51, 0.43]],
  },
  baghdad: {
    ages: (year) => {
      const modern = smooth(1940, 1990, year);
      return {
        // Canals watered the plain under the caliphs. After 1258 many silted up, and the palm groves by the river were most of what was left.
        tilled: between([[700, 0.75], [900, 0.95], [1250, 0.85], [1300, 0.55], [1850, 0.5], [1960, 0.7]], year),
        wild: 0.15,
        modern,
        // The river flooded the low land each spring until the dykes and the Tharthar channel of the 1950s.
        marsh: between([[700, 0.35], [1260, 0.5], [1900, 0.5], [1960, 0.05]], year),
        stone: 0,
        asphalt: smooth(1915, 1960, year),
        quays: smooth(1935, 1975, year),
        fresh: smooth(1930, 1985, year),
        thin: between([[1250, 0], [1262, 0.5], [1450, 0.35], [1650, 0.25], [1850, 0.1], [1920, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    dry: 1,
    roofs: [[0.64, 0.54, 0.41], [0.6, 0.55, 0.48]],
  },
  beijing: {
    ages: (year) => {
      const modern = smooth(1950, 2000, year);
      return {
        tilled: smooth(-1100, -500, year),
        wild: 1 - smooth(-1000, 500, year) * 0.8,
        modern,
        marsh: 0,
        // Streets of earth, and some of stone slabs on the ways of the court. Asphalt from the republic on.
        stone: between([[1400, 0.1], [1900, 0.15], [1915, 0.4]], year),
        asphalt: smooth(1915, 1960, year),
        quays: smooth(1420, 1600, year) * 0.6,
        fresh: smooth(1950, 1990, year),
        // Zhongdu lay waste after the Mongols burned it.
        thin: between([[1210, 0], [1225, 0.5], [1260, 0.3], [1290, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 0.8,
    // Grey tiles.
    roofs: [[0.47, 0.46, 0.44], [0.55, 0.54, 0.52]],
  },
  mexico_city: {
    // Maize on the shores and on the chinampas in the lake, oak and pine on the hills until they were cut, and the bed of
    // the drained lake, which `dry` draws as bare salty ground until the city covers it.
    ages: (year) => {
      const modern = smooth(1930, 1990, year);
      return {
        tilled: between([[-1200, 0.35], [1200, 0.55], [1450, 0.9], [1550, 0.75], [1700, 0.85]], year),
        wild: 1 - 0.5 * smooth(-1200, 1450, year) - 0.35 * smooth(1530, 1880, year),
        modern,
        marsh: 0,
        stone: 0.8 * smooth(1785, 1805, year),
        asphalt: smooth(1905, 1960, year),
        quays: 0,
        fresh: smooth(1900, 1980, year),
        thin: 0,
      };
    },
    paved: [0, 0, -2, -1],
    green: 0.7,
    dry: 1,
    roofs: [[0.78, 0.74, 0.64], [0.6, 0.57, 0.53]],
  },
  delhi: {
    ages: (year) => {
      const modern = smooth(1920, 1990, year);
      return {
        tilled: between([[-1000, 0.4], [-300, 0.6], [1200, 0.75], [1900, 0.85]], year),
        // Thorny woods on the Ridge and along the river, cut back as the cities grew.
        wild: 1 - smooth(-1000, 1400, year) * 0.55,
        modern,
        marsh: 0,
        stone: between([[1050, 0], [1200, 0.12], [1350, 0.2], [1650, 0.35], [1900, 0.4]], year),
        asphalt: smooth(1915, 1965, year),
        quays: 0,
        fresh: smooth(1930, 1990, year),
        thin: between([[1300, 0], [1420, 0.35], [1550, 0.2], [1650, 0.05], [1760, 0.3], [1830, 0.1], [1950, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 0.55,
    roofs: [[0.66, 0.57, 0.47], [0.62, 0.58, 0.53]],
  },
  moscow: {
    ages: (year) => {
      const modern = smooth(1900, 1980, year);
      return {
        // Forest until the Slavs cleared fields around their villages, and fields until the city covered them.
        tilled: smooth(950, 1300, year) * 0.8 + smooth(-500, 0, year) * 0.1,
        wild: 1 - smooth(1000, 1400, year) * 0.55 - smooth(1700, 1900, year) * 0.3,
        modern,
        // Meadows that the river flooded every spring, until it was held between walls.
        marsh: between([[1000, 0.8], [1500, 0.6], [1800, 0.4], [1937, 0.15], [1960, 0]], year),
        // Streets of logs and planks, then of cobbles from the late 18th century.
        stone: between([[1700, 0], [1780, 0.2], [1830, 0.5], [1900, 0.8]], year),
        asphalt: smooth(1925, 1960, year),
        quays: smooth(1830, 1950, year),
        fresh: smooth(1850, 1960, year),
        thin: 0,
        // Every house of the wooden town had its kitchen garden, and the estates their orchards.
        yards: between([[1400, 0.6], [1800, 0.8], [1900, 0.6], [1950, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    roofs: [[0.52, 0.47, 0.41], [0.50, 0.50, 0.48]],
    wetland: [124, 127, 6_000, 13_000],
  },
  xian: {
    // Millet fields on the loess from Banpo on, most of the plain tilled by the Han. Streets of earth until the 20th
    // century. After 904 most of the Tang city went back to fields.
    ages: (year) => {
      const modern = smooth(1950, 2000, year);
      return {
        tilled: between([[-4800, 0.12], [-1000, 0.45], [-200, 0.8], [1900, 0.85]], year),
        wild: 1 - 0.8 * smooth(-3000, 600, year),
        modern,
        marsh: 0,
        stone: between([[1370, 0.05], [1900, 0.1], [1930, 0.3]], year),
        asphalt: smooth(1930, 1985, year),
        quays: 0,
        fresh: smooth(1950, 1990, year),
        thin: between([[880, 0], [904, 0.6], [1000, 0.5], [1370, 0.3], [1500, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 0.75,
    // Grey tiles.
    roofs: [[0.47, 0.46, 0.44], [0.55, 0.54, 0.52]],
  },
  vienna: {
    ages: (year) => {
      const modern = smooth(1900, 1980, year);
      return {
        // Fields and vineyards around the town from the Middle Ages, and fewer while the Roman camp's land lay waste.
        tilled: between([[-1000, 0.25], [100, 0.55], [450, 0.3], [900, 0.35], [1200, 0.8], [1900, 0.9]], year),
        wild: 1 - smooth(-500, 200, year) * 0.25 - smooth(1000, 1400, year) * 0.45,
        modern,
        // Meadow woods and backwaters along the Danube until its regulation in the 1870s.
        marsh: 1 - smooth(1870, 1900, year),
        stone: between([[100, 0], [150, 0.5], [400, 0.4], [500, 0.05], [1200, 0.1], [1400, 0.35], [1700, 0.6], [1830, 0.9], [1880, 1]], year),
        asphalt: smooth(1900, 1940, year),
        quays: smooth(1870, 1905, year),
        fresh: smooth(1700, 1900, year),
        thin: between([[380, 0], [450, 0.5], [900, 0.7], [1050, 0.3], [1200, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    roofs: [[0.58, 0.42, 0.34], [0.54, 0.45, 0.4]],
    wetland: [160, 162.5, 11_000, 13_000],
  },
  tokyo: {
    ages: (year) => {
      const modern = smooth(1900, 1975, year);
      return {
        // Rice in the low land from the Yayoi period on, and fields and woods on the plateau.
        tilled: smooth(-300, 700, year) * 0.8 + smooth(1600, 1700, year) * 0.2,
        wild: 1 - smooth(-300, 800, year) * 0.5 - smooth(1600, 1750, year) * 0.3,
        modern,
        // Reeds on the delta east of the Sumida, until it was drained for rice and later for houses.
        marsh: between([[-1000, 1], [700, 0.8], [1600, 0.55], [1700, 0.2], [1900, 0]], year),
        // Edo's streets were of beaten earth.
        stone: smooth(1870, 1925, year) * 0.6,
        asphalt: smooth(1920, 1965, year),
        quays: smooth(1600, 1700, year) * 0.6 + smooth(1900, 1935, year) * 0.4,
        fresh: smooth(1950, 2000, year),
        thin: 0,
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    roofs: [[0.40, 0.41, 0.43], [0.62, 0.61, 0.60]],
    wetland: [3, 4.5, 11_000, 13_000],
  },
  kyoto: {
    ages: (year) => {
      const modern = smooth(1950, 2000, year);
      return {
        // Rice fields filled the basin from before the city, and woods covered the hills.
        tilled: smooth(400, 800, year),
        wild: 1 - smooth(500, 900, year) * 0.7,
        modern,
        marsh: 0,
        stone: 0,
        asphalt: smooth(1912, 1965, year),
        quays: smooth(1890, 1940, year) * 0.6,
        fresh: smooth(1950, 1990, year),
        // The western capital went back to fields, and the Ōnin war left Kamigyō waste for years.
        thin: between([[900, 0], [1000, 0.3], [1200, 0.2], [1466, 0.1], [1470, 0.5], [1500, 0.3], [1590, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    // Boards and bark, then grey tiles.
    roofs: [[0.44, 0.4, 0.36], [0.4, 0.41, 0.42]],
  },
  isfahan: {
    ages: (year) => {
      const modern = smooth(1930, 1990, year);
      return {
        // Canals from the river, the madis, and qanats watered the plain. Fields were left after the Mongols and after 1722.
        tilled: between([[300, 0.6], [1000, 0.8], [1240, 0.8], [1260, 0.6], [1350, 0.7], [1600, 0.9], [1722, 0.85], [1740, 0.65], [1900, 0.7], [1960, 0.8]], year),
        wild: 0.1,
        modern,
        marsh: 0,
        stone: 0,
        asphalt: smooth(1925, 1965, year),
        quays: smooth(1950, 2000, year),
        fresh: smooth(1930, 1990, year),
        // Empty quarters of mud brick after the Mongols, Timur and the Afghan siege.
        thin: between([[1235, 0], [1245, 0.4], [1300, 0.15], [1387, 0.1], [1390, 0.3], [1450, 0.05], [1720, 0], [1725, 0.45], [1800, 0.35], [1900, 0.15], [1950, 0]], year),
        // Gardens with fruit trees and a pool in the courts and behind the houses, until the town was built up after 1960.
        yards: between([[300, 1], [1900, 1], [1960, 0.4], [1990, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 0.6,
    dry: 1,
    waysBelow: 7_000,
    // Bare around the Naqsh-e Jahan, with gardens in the courts from the bazaar on.
    yardsAround: [160, 280, 450, 1200],
    roofs: [[0.70, 0.60, 0.47], [0.64, 0.59, 0.52]],
  },
  cusco: {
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
  },
  damascus: {
    ages: (year) => {
      const modern = smooth(1925, 1990, year);
      return {
        // The Barada's canals water the Ghouta, fields among orchards, more of it tilled as the canals grew.
        tilled: between([[-1000, 0.35], [0, 0.45], [700, 0.5], [1401, 0.4], [1500, 0.5]], year),
        // Orchards, drawn as wood: the Ghouta was famous for them.
        wild: 0.75,
        modern,
        marsh: 0,
        // Paved streets under Rome, earth again after, and stone in the old city from the 1880s.
        stone: between([[-60, 0], [100, 0.5], [700, 0.3], [1300, 0.2], [1880, 0.5]], year),
        asphalt: smooth(1925, 1965, year),
        quays: smooth(1950, 1980, year),
        fresh: smooth(1930, 1990, year),
        thin: between([[700, 0], [760, 0.35], [900, 0.2], [1150, 0], [1395, 0], [1405, 0.4], [1500, 0.1], [1600, 0]], year),
        yards: 0.5,
      };
    },
    paved: [0, 0, -2, -1],
    green: 0.9,
    dry: 1,
    banks: 0,
    canals: 1,
    roofs: [[0.66, 0.58, 0.47], [0.62, 0.6, 0.55]],
  },
  fez: {
    ages: (year) => {
      const modern = smooth(1920, 1990, year);
      return {
        // Wheat and barley on the plain of the Saïss and the slopes, gardens in the river's valley.
        tilled: between([[750, 0.4], [1100, 0.55], [1350, 0.6], [1550, 0.5], [1700, 0.55], [1900, 0.65]], year),
        // Scrub of oak, lentisk and dwarf palm on the hills that the olive groves leave.
        wild: 0.5,
        modern,
        marsh: 0,
        // Lanes of beaten earth, cobbled in the medina over the centuries.
        stone: between([[750, 0.05], [1250, 0.3], [1900, 0.45]], year),
        asphalt: smooth(1925, 1970, year),
        // The river and its channels ran between the walls of houses and mills.
        quays: between([[750, 0.2], [1070, 0.7]], year),
        fresh: smooth(1930, 1990, year),
        // Gardens and ruins between the houses while the towns were young, after the sieges of 1145 and the 1550s, and in
        // the wars and plagues after Moulay Ismail's death.
        thin: between([[750, 0.6], [900, 0.35], [1070, 0.12], [1145, 0.3], [1200, 0.05], [1465, 0.1], [1550, 0.3], [1600, 0.1], [1730, 0.3], [1800, 0.1], [1912, 0]], year),
        // Orange trees and vines in the courts of the riads and gardens behind the houses, until the medina filled up.
        yards: between([[750, 0.7], [1900, 0.6], [1950, 0.35], [1990, 0.15]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 0.75,
    banks: 0,
    canals: 1,
    waysBelow: 7_000,
    // Fewest yards around the Qarawiyyin and the markets, the most from 500 m out.
    yardsAround: [1076, 529, 260, 900],
    // Flat terraces of lime plaster, and today's concrete and whitewash.
    roofs: [[0.74, 0.69, 0.6], [0.79, 0.76, 0.71]],
  },
  seoul: {
    ages: (year) => {
      const modern = smooth(1920, 1985, year);
      return {
        // Fields and rice in the valleys from the Bronze Age on, most of the low land tilled under the Joseon.
        tilled: between([[-4000, 0.05], [-1000, 0.25], [300, 0.5], [1400, 0.75], [1900, 0.85]], year),
        wild: 1 - smooth(-1500, 500, year) * 0.5 - smooth(1400, 1700, year) * 0.3,
        modern,
        // Reeds and sand on the Han's banks and islands, until the embankments of 1967 to 1986.
        marsh: between([[-4000, 0.7], [1900, 0.5], [1965, 0.4], [1986, 0]], year),
        // Yards, courts and lanes of pale sand of weathered granite, and the palace courts paved with granite. Streets
        // were of beaten earth, so less of it in the town than in the courts.
        stone: between([[1390, 0.25], [1400, 0.5], [1900, 0.55], [1940, 0.4]], year),
        asphalt: smooth(1930, 1975, year),
        quays: smooth(1967, 1986, year),
        fresh: smooth(1960, 2000, year),
        // Gardens and open ground while Hanyang was young, and after the Imjin War, when many houses had burned.
        thin: between([[1394, 0.55], [1450, 0.35], [1591, 0.25], [1592, 0.75], [1610, 0.55], [1700, 0.3], [1800, 0.2], [1900, 0.15], [1940, 0.05], [1960, 0]], year),
        // Kitchen gardens and trees in the yards of the houses, fewest along Jongno.
        yards: between([[1394, 0.9], [1900, 0.8], [1940, 0.4], [1965, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    // Roads across fields would show as pale lines from high up.
    waysBelow: 7_000,
    // Fewest yards around Jongno and the markets, the most from 1 km out.
    yardsAround: [-1850, 130, 250, 1000],
    // Grey tiles and brown thatch, and today's concrete.
    roofs: [[0.49, 0.47, 0.43], [0.56, 0.55, 0.53]],
    wetland: [5, 8, 11_000, 13_000],
  },
  st_petersburg: {
    ages: (year) => {
      const modern = smooth(1900, 1980, year);
      return {
        // Forest of pine, spruce and birch on the islands, with a few fields around the Finnish and Ingrian villages, then
        // kitchen gardens and meadows around the town until the city covered them.
        tilled: between([[1000, 0.08], [1600, 0.15], [1720, 0.25], [1850, 0.4], [1950, 0.3]], year),
        wild: 1 - smooth(1703, 1780, year) * 0.5 - smooth(1800, 1930, year) * 0.35,
        modern,
        // The low islands were bog and wet meadow, drained by ditches and raised with earth from the 18th century on.
        marsh: between([[1000, 0.9], [1703, 0.85], [1760, 0.6], [1850, 0.35], [1930, 0.15], [1970, 0]], year),
        // Streets of earth and planks, cobbles from the 1760s, and asphalt from the 1920s.
        stone: between([[1710, 0], [1760, 0.15], [1800, 0.45], [1860, 0.8], [1900, 0.9]], year),
        asphalt: smooth(1925, 1965, year),
        // Granite embankments along the Neva from 1763, and along the canals after them.
        quays: smooth(1760, 1880, year),
        fresh: smooth(1850, 1960, year),
        thin: 0,
        // Kitchen gardens behind the wooden houses of the suburbs.
        yards: between([[1703, 0.85], [1800, 0.8], [1880, 0.55], [1930, 0.45], [1970, 0.25]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    // Roofs of iron painted red-brown, green and grey.
    roofs: [[0.5, 0.46, 0.42], [0.5, 0.5, 0.49]],
    wetland: [3, 5.5, 9_000, 13_000],
  },
  lisbon: {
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
  },
  amsterdam: {
    ages: (year) => {
      const modern = smooth(1920, 1990, year);
      return {
        // Peat bog until farmers drained it from about 1000. They grew grain at first, and as the peat sank the land
        // became wet meadow for cattle.
        tilled: between([[1000, 0.05], [1200, 0.45], [1350, 0.4], [1500, 0.15], [1900, 0.12]], year),
        wild: 1 - smooth(900, 1300, year) * 0.85,
        modern,
        marsh: between([[1000, 1], [1150, 0.85], [1300, 0.35], [1600, 0.15], [1900, 0.05], [1950, 0]], year),
        // Brick paving from the 16th century, which the map draws as stone.
        stone: between([[1250, 0], [1450, 0.25], [1600, 0.6], [1700, 0.85], [1900, 0.9]], year),
        asphalt: smooth(1925, 1975, year),
        // Wooden banks at first, and brick walls along the canals from the 16th century.
        quays: between([[1300, 0], [1500, 0.3], [1620, 0.9]], year),
        fresh: smooth(1950, 2000, year),
        // Open ground between the rows on the dikes while the town was young.
        thin: between([[1250, 0.7], [1400, 0.55], [1500, 0.4], [1600, 0.2], [1650, 0.05], [1700, 0]], year),
        // The long gardens behind the houses on the dikes and canals, built over from the 17th century on.
        yards: between([[1250, 1], [1500, 0.95], [1600, 0.8], [1700, 0.6], [1850, 0.5], [1900, 0.3], [1950, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    // The Dam and its market stay paved; the gardens come from 60 m out.
    yardsAround: [0, 0, 60, 220],
    // Red and dark glazed tiles.
    roofs: [[0.5, 0.38, 0.33], [0.47, 0.4, 0.37]],
    // The peat that the polders were drained from lies below the sea.
    wetland: [-0.5, 1, 12_000, 14_000],
  },
  stockholm: {
    ages: (year) => {
      const modern = smooth(1880, 1970, year);
      return {
        // Pine on the rocks and mixed forest in the valleys, with fields on the old sea bed around the farms of the Iron Age and later,
        // until the suburbs took them in the 20th century.
        tilled: between([[-999, 0.08], [0, 0.25], [600, 0.4], [1300, 0.5], [1700, 0.56], [1900, 0.52], [1950, 0.25], [1980, 0.08]], year),
        wild: 1 - smooth(1000, 1700, year) * 0.35 - smooth(1850, 1960, year) * 0.4,
        modern,
        // Reeds and wet meadow in the shallow bays that the rising land left behind.
        marsh: between([[-999, 0.35], [1300, 0.3], [1700, 0.2], [1900, 0.05], [1940, 0]], year),
        // Cobbles in the town from the 15th century, and asphalt from the 1920s.
        stone: between([[1300, 0], [1450, 0.2], [1650, 0.5], [1880, 0.85], [1920, 0.9]], year),
        asphalt: smooth(1925, 1965, year),
        // Quays of stone along Skeppsbron from the 17th century, and along most shores of the inner city by 1900.
        quays: smooth(1620, 1900, year),
        fresh: smooth(1850, 1960, year),
        // Grass between the houses of the young town and the malmar, until the stone city filled the blocks.
        thin: between([[1250, 0.85], [1450, 0.75], [1550, 0.6], [1640, 0.45], [1700, 0.35], [1880, 0.15], [1930, 0]], year),
        // Kitchen gardens and trees behind the wooden houses of the malmar.
        yards: between([[1300, 1], [1640, 0.9], [1700, 0.8], [1880, 0.55], [1930, 0.4], [1970, 0.25]], year),
      };
    },
    // Few yards around Storkyrkan and Stortorget, and yards and gardens behind the houses in the rest of the town between the bridges.
    yardsAround: [886, -89, 40, 170],
    paved: [0, 0, -2, -1],
    green: 1,
    // Red tiles and tarred boards, then copper and black iron sheet over the stone city.
    roofs: [[0.52, 0.42, 0.37], [0.5, 0.49, 0.47]],
    wetland: [1.5, 3, 9_000, 13_000],
  },
  hanoi: {
    ages: (year) => {
      const modern = smooth(1960, 2005, year);
      return {
        // Wet rice on nearly all the land of the delta that the villages did not take, two crops a year.
        tilled: between([[-300, 0.75], [1000, 0.85], [1900, 0.9]], year),
        wild: between([[-300, 0.2], [1000, 0.08]], year),
        modern,
        // Reeds and pools in the low ground between the villages, drained and built on as the city grew.
        marsh: between([[-300, 0.8], [1010, 0.6], [1900, 0.45], [1960, 0.3], [2000, 0]], year),
        // The French paved the streets of the old quarter and their own with stone and tar.
        stone: smooth(1888, 1930, year) * 0.5,
        asphalt: smooth(1920, 1970, year),
        // The lakes in the middle had stone banks from the 1890s, and most of the others since the 1990s.
        quays: smooth(1888, 1930, year) * 0.5 + smooth(1995, 2015, year) * 0.5,
        fresh: smooth(1990, 2010, year),
        // The Mongols, the Ming and the wars of the 1780s left quarters empty.
        thin: between([[1010, 0.25], [1200, 0.1], [1258, 0.4], [1300, 0.2], [1407, 0.35], [1440, 0.15], [1600, 0.05], [1786, 0.3], [1820, 0.2], [1890, 0.1], [1930, 0]], year),
        // Gardens, ponds and bamboo behind the houses, until the city was built up after 1960.
        yards: between([[1000, 1], [1890, 0.8], [1960, 0.25], [1990, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    paddies: 1,
    // The Red River carries much silt, held in the land picture's alpha.
    silt: 1,
    // The courts of the palaces were gardens more than bare ground.
    lawns: 0.7,
    // The streams and ponds of the delta have banks of mud and grass, and narrow water keeps its dark colour.
    banks: 0.3,
    canals: 1,
    // Reeds and pools only in the lowest ground.
    wetland: [6, 8, 9_000, 13_000],
    // Roads across the fields with nothing beside them would draw lines from high up.
    waysBelow: 7_000,
    // Walls, dikes and ramparts too, which from higher up are lines a pixel wide.
    linesBelow: 7_000,
    // Fewest gardens behind the houses in the old quarter, the most from 450 m around it.
    yardsAround: [360, 110, 60, 450],
    // Thatch and brown tiles, then concrete and red and grey roofs.
    roofs: [[0.50, 0.42, 0.34], [0.60, 0.57, 0.54]],
  },
  nara: {
    ages: (year) => {
      const modern = smooth(1950, 2000, year);
      return {
        // Rice fields filled the basin from the Kofun period, and woods covered the hills, Mount Kasuga's never cut.
        tilled: smooth(400, 750, year) * 0.85 + 0.1,
        wild: 1 - smooth(400, 800, year) * 0.7,
        modern,
        marsh: 0,
        stone: 0,
        // The lanes of the town and the villages were paved later than Kyoto's.
        asphalt: smooth(1925, 1980, year),
        quays: smooth(1890, 1940, year) * 0.6,
        fresh: smooth(1950, 1990, year),
        // Heijō-kyō emptied after 784 but for the outer capital, and its blocks became fields. The towns of the temples
        // that grew there had gardens and fields between their houses until the Edo period.
        thin: between([[790, 0], [850, 0.3], [1000, 0.4], [1180, 0.4], [1182, 0.7], [1200, 0.6], [1560, 0.6], [1600, 0.2], [1650, 0]], year),
        // Gardens and trees in the yards of the mansions and houses, and in the first suburbs of the 1960s.
        yards: between([[700, 0.8], [850, 0.7], [1580, 0.5], [1700, 0.55], [1900, 0.45], [1960, 0.4], [1985, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    // Boards and bark, then grey tiles.
    roofs: [[0.44, 0.4, 0.36], [0.4, 0.41, 0.42]],
    // The fields lie in squares of strips on the lines of Heijō-kyō: its blocks of 133 m inside the city's bounds, and
    // squares of 109 m, the old land division of the basin, beyond them (pipeline/src/atlas/derivations/nara/grid.py).
    // Yards of grass and gardens everywhere in the old city, not only away from its middle.
    yardsAround: [0, 0, -2, -1],
    lawns: 0.5,
    paddyGrid: { at: [-1621.1, 736.8], side: 109, turn: 0.46, box: [-3762, -3008, 2119, 2070], inside: 133.125 },
  },
  bangkok: {
    ages: (year) => {
      const modern = smooth(1950, 1995, year);
      return {
        // Wet rice on the delta, spreading with every canal dug, and the rice trade after 1855. Orchards on the west bank are trees.
        tilled: between([[1350, 0.35], [1550, 0.45], [1700, 0.55], [1850, 0.7], [1900, 0.9], [1950, 0.85]], year),
        // Swamp forest and nipa palms along the water before the canals.
        wild: between([[1350, 0.85], [1550, 0.75], [1700, 0.55], [1850, 0.35], [1900, 0.2]], year),
        modern,
        // Most of the delta was swamp until the canals drained it for rice.
        marsh: between([[1350, 0.8], [1550, 0.7], [1700, 0.55], [1800, 0.45], [1900, 0.25], [1960, 0.1], [1985, 0]], year),
        // Lanes of beaten earth and plank walks, a few paved roads from the 1860s, asphalt from the 1930s.
        stone: smooth(1862, 1920, year) * 0.45,
        asphalt: smooth(1930, 1975, year),
        // Walls against floods along the river since the 1980s.
        quays: smooth(1960, 1995, year) * 0.7,
        fresh: smooth(1950, 2000, year),
        // Grass and trees between the houses on posts until the shophouses and lanes filled the blocks.
        thin: between([[1350, 0.75], [1850, 0.6], [1920, 0.35], [1960, 0]], year),
        // Gardens and fruit trees around the houses until the city filled in.
        yards: between([[1350, 0.9], [1850, 0.85], [1920, 0.6], [1960, 0.4], [1990, 0.2]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    paddies: 1,
    canals: 1,
    banks: 0.4,
    // Thatch of nipa palm and old tiles, then corrugated iron and concrete.
    roofs: [[0.50, 0.42, 0.34], [0.58, 0.56, 0.53]],
    wetland: [4, 7, 11_000, 13_000],
    yardsAround: [-1000, 0, 250, 1300],
    // The courts of the temples and palaces had lawns and trees between their halls.
    lawns: 0.4,
    // Walls and bridges along lines are a pixel wide from higher up.
    linesBelow: 7_000,
  },
  berlin: {
    ages: (year) => {
      const modern = smooth(1890, 1970, year);
      return {
        // Small Slav fields, then the clearing of the woods by the German settlers of the 13th century.
        tilled: between([[-1000, 0.2], [200, 0.3], [700, 0.15], [1150, 0.25], [1300, 0.75], [1640, 0.55], [1700, 0.8], [1900, 0.9]], year),
        wild: 1 - smooth(1150, 1350, year) * 0.55 - smooth(1700, 1850, year) * 0.2,
        modern,
        // Wet meadows in the valley of the Spree, drained from the 18th century on.
        marsh: 1 - smooth(1700, 1880, year),
        stone: between([[1230, 0], [1400, 0.15], [1680, 0.3], [1800, 0.6], [1880, 1]], year),
        asphalt: smooth(1890, 1935, year),
        quays: smooth(1840, 1900, year),
        fresh: smooth(1700, 1900, year),
        // Gardens between the houses of the young towns, and after the Thirty Years' War, which left about a third of
        // the houses empty. Cleared ruins went back to grass after 1945.
        thin: between([[1230, 0.35], [1350, 0.2], [1620, 0.15], [1640, 0.45], [1690, 0.2], [1750, 0], [1944, 0], [1948, 0.35], [1960, 0.2], [1990, 0]], year),
        // Kitchen gardens, yards and trees behind the houses, until the back houses and wings filled the lots.
        yards: between([[1230, 0.9], [1650, 0.8], [1750, 0.55], [1850, 0.25], [1890, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    // Fewest yards around the markets of Berlin and Cölln.
    yardsAround: [780, -150, 120, 320],
    // Roads across the fields and through the Tiergarten would show as pale lines from high up.
    waysBelow: 6_000,
    // The Landwehrkanal and the other canals are narrow: dark like deep water, so that they do not read as grass.
    canals: 1,
    roofs: [[0.58, 0.42, 0.34], [0.55, 0.48, 0.44]],
    wetland: [31.6, 32.6, 11_000, 13_000],
  },
  madrid: {
    // Wheat, barley, vines and olives on the dry plateau, holm oak woods where nobody tilled, and the court's orchards and
    // gardens by the Manzanares.
    ages: (year) => {
      const modern = smooth(1900, 1980, year);
      return {
        tilled: between([[1, 0.35], [400, 0.3], [700, 0.2], [900, 0.4], [1100, 0.55], [1300, 0.7], [1561, 0.8], [1700, 0.85], [1950, 0.8]], year),
        wild: 1 - smooth(800, 1300, year) * 0.4 - smooth(1500, 1700, year) * 0.3,
        modern,
        marsh: 0,
        // The streets were of earth until the court paved them with cobbles from the late 16th century.
        stone: between([[1100, 0.05], [1560, 0.15], [1620, 0.45], [1765, 0.75], [1880, 0.95]], year),
        asphalt: smooth(1910, 1960, year),
        // The walls of the Manzanares's channel, from 1914.
        quays: smooth(1914, 1930, year),
        fresh: smooth(1950, 2000, year),
        // Gardens and empty ground between the houses of Mayrit and the medieval town, which filled once the court came.
        thin: between([[860, 0.65], [1085, 0.55], [1300, 0.45], [1561, 0.35], [1650, 0.2], [1750, 0.1], [1850, 0]], year),
        // Kitchen gardens, orchards and vines in the yards and behind the houses, until the 19th century built over them.
        yards: between([[860, 0.85], [1561, 0.8], [1700, 0.65], [1800, 0.45], [1870, 0.15], [1950, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    // The plateau's grass is dry and pale for most of the summer.
    green: 0.45,
    // Red tiles, then tiles, concrete and gravel.
    roofs: [[0.60, 0.45, 0.36], [0.58, 0.50, 0.44]],
    // The earth roads out of town would show as lines across the fields from higher up.
    waysBelow: 7_000,
    // The yards are fewest around the Plaza Mayor and the Puerta del Sol and come within 600 m of them.
    yardsAround: [80, -110, 90, 600],
  },
  samarkand: {
    ages: (year) => {
      const modern = smooth(1930, 1990, year);
      return {
        // The Zarafshan's canals water fields of wheat, barley, melons and later cotton among the orchards and vineyards.
        // Fewer were tilled after the Mongols and in the empty years of the 18th century.
        tilled: between([[-700, 0.45], [700, 0.6], [1220, 0.45], [1300, 0.4], [1400, 0.6], [1720, 0.4], [1800, 0.55], [1900, 0.65]], year),
        // Orchards, drawn as wood.
        wild: 0.6,
        modern,
        marsh: 0,
        // Earth streets of loess. Timur's squares and the Registan were paved with brick and stone, and the old city's streets from the 1930s.
        stone: between([[1370, 0], [1400, 0.15], [1900, 0.15], [1930, 0.3]], year),
        asphalt: smooth(1930, 1970, year),
        quays: smooth(1950, 1990, year),
        fresh: smooth(1930, 1990, year),
        // Gardens between the houses after the Mongols, and when the city was almost left in the 1720s to 1770s.
        thin: between([[1220, 0], [1225, 0.4], [1300, 0.25], [1370, 0.2], [1500, 0.2], [1720, 0.2], [1725, 0.5], [1780, 0.35], [1880, 0.15], [1950, 0]], year),
        // A vine, a mulberry, a plot of greens and a small pool in the yards of the houses, until flats took many of them.
        yards: between([[-700, 0.8], [1900, 0.9], [1960, 0.4], [1990, 0.15]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 0.7,
    dry: 1,
    banks: 0,
    canals: 1,
    waysBelow: 7_000,
    // Bare around the Registan and the bazaar, with gardens in the courts from a few streets away.
    yardsAround: [-35, -790, 120, 900],
    roofs: [[0.68, 0.6, 0.48], [0.62, 0.6, 0.56]],
  },
  prague: {
    ages: (year) => {
      const modern = smooth(1900, 1980, year);
      return {
        // Fields from the Slavs on, more of them once the towns grew, and vineyards on the slopes from Charles IV.
        tilled: between([[550, 0.25], [900, 0.45], [1200, 0.7], [1420, 0.6], [1480, 0.7], [1620, 0.6], [1700, 0.8], [1900, 0.85]], year),
        wild: 1 - smooth(600, 1100, year) * 0.45 - smooth(1200, 1400, year) * 0.25,
        modern,
        // Wet meadows on the river's flats at Holešovice, Libeň and below Karlín until they were built on.
        marsh: 1 - smooth(1820, 1900, year),
        // Stone houses in the market town from the 12th century, cobbles in the towns' streets later.
        stone: between([[900, 0], [1100, 0.2], [1250, 0.45], [1400, 0.65], [1700, 0.8], [1850, 1]], year),
        asphalt: smooth(1910, 1950, year),
        // Stone embankments from the 1840s to the 1930s.
        quays: smooth(1840, 1930, year),
        fresh: smooth(1700, 1900, year),
        // The hamlets had fields around their huts, the New Town filled slowly from 1348, and the Lesser Town and Hradčany
        // lay half empty after the fires of 1420 and 1541.
        thin: between([[550, 0.6], [900, 0.45], [1100, 0.3], [1230, 0.15], [1348, 0.3], [1419, 0.25], [1422, 0.5], [1480, 0.3], [1541, 0.25], [1543, 0.5], [1570, 0.3], [1650, 0.25], [1800, 0.15], [1880, 0]], year),
        // Gardens, orchards and courtyards behind the houses, and the palace gardens under the castle, until the 19th century.
        yards: between([[900, 0.9], [1800, 0.9], [1880, 0.4], [1930, 0]], year),
      };
    },
    paved: [0, 0, -2, -1],
    green: 1,
    // Tiles and shingles, then the red tiles of the old towns.
    roofs: [[0.58, 0.44, 0.36], [0.6, 0.45, 0.38]],
    wetland: [181, 183, 11_000, 13_000],
    // Fewest yards around the Old Town Square, courtyards behind the houses a few streets from it, and gardens from the
    // edge of the Old Town on.
    yardsAround: [590, 110, 60, 450],
  },
};
