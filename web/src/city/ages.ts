// How a city's land and streets looked in a year: numbers from 0 to 1 that the ground's shader mixes its colours by.
// Each city's own numbers are in grounds/<city>.ts, and grounds/index.ts gathers them.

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
  /** In a `dry` country: how far the valley has gone back to bare ground, except where today's fields and woods are. */
  withered?: number;
  /** Gardens inside the blocks before our time, as `modern` draws them today. */
  yards?: number;
  /** Where the ground has `fields`: the share of them still in the strips of open fields, before they were enclosed in blocks. */
  strips?: number;
}

/** Where asphalt stops, around the part that keeps its paving: its middle, and between which distances. */
export interface Ground {
  ages: (year: number) => Ages;
  paved: readonly [x: number, y: number, from: number, to: number];
  /** How green the grass is in summer. */
  green: number;
  /**
   * 1 where the city's own fields of each age (fields.webp, atlas/derivations/city/fields.py) say where fields lie,
   * instead of noise. Woods then keep off them and the meadows around them, and cover the rest as far as `wild` says.
   * `tilled` is then the share of those fields under crops rather than hay. The index must have `fields`.
   */
  fields?: number;
  /** 1 where the country beyond the river's valley is desert. */
  dry?: number;
  /**
   * The colour of the desert's bare rock where the city's own differs, pale and dark in its layers, and where it lies: from how
   * far west to how far east of the ground's middle in metres, and over how many metres it ends. Only with `dry`.
   */
  rock?: { pale: readonly [number, number, number]; dark: readonly [number, number, number]; belt: readonly [west: number, east: number, soft: number] };
  /** Between which heights in metres mountains go over into bare grey limestone. Below, only cliffs show it. */
  crags?: readonly [from: number, to: number];
  /**
   * 1 where the watered land is an oasis that grew and shrank around its springs. The blue of the land picture is then how near to them
   * the ground lies (`valley` in atlas/derivations/city/ground.py), and `withered` is the nearness below which it was dry. Only with `dry`.
   */
  oasis?: number;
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
  /** The middle of the dense town, metres east and north of the ground's, if they differ: no grass between its houses. */
  denseAround?: readonly [x: number, y: number];
  /** 1 where narrow water takes the dark colour of deep water and mirrors less of the sky, so that canals read as water. */
  canals?: number;
  /** 1 where the fields are wet rice in small beds between banks of earth, as in the Red River's delta. */
  paddies?: number;
  /** 1 where the land picture's alpha holds the courses of a river heavy with silt, which the map draws brown. */
  silt?: number;
  /** How much more of the yards between old buildings is grass, from 0 to 1, where the city's courts had lawns and trees. */
  lawns?: number;
  /** 1 where `wild` is the share of the land under forest, up to all of it. Otherwise woods cover half the land at most. */
  closedWoods?: number;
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

/** Roofs of red tiles. */
export const TILED = [[0.62, 0.46, 0.36], [0.64, 0.53, 0.43]] as const;

/** 0 before `from`, 1 after `to`, and a smooth step between. */
export const smooth = (from: number, to: number, value: number) => {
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

/**
 * How today's larger roads looked in a year, for the shader of streets. Until asphalt they were like the streets around them.
 * Where the ground of a city stays bare to this day, its roads are of asphalt by 1970 all the same. Lines on roads began in
 * Britain in 1918 and in the United States a year or so before, and spread from the 1920s on.
 */
export function roadAges(stone: number, asphalt: number, year: number): { stoned: number; asphalted: number; lined: number } {
  const asphalted = Math.max(asphalt, smooth(1930, 1970, year));
  return { stoned: stone, asphalted, lined: asphalted * smooth(1925, 1950, year) };
}
