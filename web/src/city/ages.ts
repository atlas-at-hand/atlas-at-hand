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
}

/** Where asphalt stops, around the part that keeps its paving: its middle, and between which distances. */
export interface Ground {
  ages: (year: number) => Ages;
  paved: readonly [x: number, y: number, from: number, to: number];
  /** How green the grass is in summer. */
  green: number;
}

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
  },
};
