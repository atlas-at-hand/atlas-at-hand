// What a surface is made of. cityShaders.ts draws the pattern of each, so walls need no pictures.

export const MATERIAL = {
  /** One colour with a little grain: stone, plaster, marble. */
  plain: 0,
  /** Rows of roof tiles. */
  tiles: 1,
  thatch: 2,
  /** Floors of windows, small and scattered as in old houses. `a` is the distance between windows and `b` between floors. */
  windows: 3,
  /** Floors of larger windows in even rows, with balconies here and there. */
  flats: 4,
  /** Arches against the dark behind them. `a` is the distance between piers and `b` the height of a storey. */
  arcade: 5,
  /** Arches that one can see through. */
  openArcade: 6,
  /** Columns before a shaded wall. `a` is the distance between them, `b` the height of the row. */
  colonnade: 7,
  /** Cut blocks, with their joints. */
  blocks: 8,
  grass: 9,
  /** Walkways, terraces and flat roofs of concrete. */
  terrace: 10,
  glass: 11,
  foliage: 12,
  sand: 13,
  water: 14,
  /** Rows of seats that climb a bank. */
  seats: 15,
  /** Courses of stone between bands of brick, with a few windows. */
  bands: 16,
  /** Even rows of tall windows, with long balconies of iron on the second and the fifth floor, as Haussmann's rules had it. */
  facade: 17,
  /** Sheets of zinc with their seams. On a steep roof there are dormer windows in them. */
  zinc: 18,
  /** Dark beams with plaster between them. `a` and `b` as for windows. */
  timber: 19,
  /** Bars of iron with air between them. */
  lattice: 20,
  /** Floors of flats behind balconies as long as the house, here and there with an awning. */
  balconies: 21,
  /** A plain ground floor, and bays of dark wooden screens standing out above it, as in the houses of old Cairo. `a` and `b` as for windows. */
  bays: 22,
  /** Courses of pale and red stone in turn, with a few windows. */
  striped: 23,
  /** Walls of red brick between pillars and floors of bare concrete, with windows here and there. */
  infill: 24,
  /** Zigzag lines cut in the stone of a dome. `a` is how wide one is. */
  carved: 25,
  /** Tall flat niches with two rows of windows in them. */
  recessed: 26,
} as const;
export type Material = (typeof MATERIAL)[keyof typeof MATERIAL];

/** Steps of `a` and `b` per metre. */
export const PATTERN_STEPS = 4;

export type Colour = readonly [number, number, number];
/** "#rrggbb" as bytes. */
export const colour = (hex: string): Colour => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as unknown as Colour;

/** A surface: its material, its colour, and the two distances of its pattern in metres. */
export interface Surface {
  material: Material;
  colour: Colour;
  a?: number;
  b?: number;
}

const surface = (material: Material, hex: string, a = 0, b = 0): Surface => ({ material, colour: colour(hex), a, b });

export const SURFACES = {
  travertine: surface(MATERIAL.plain, '#d9ccb0'),
  marble: surface(MATERIAL.plain, '#ece6d8'),
  tuff: surface(MATERIAL.blocks, '#b59d77'),
  brick: surface(MATERIAL.plain, '#b9805c'),
  plaster: surface(MATERIAL.plain, '#dcc7a0'),
  banded: surface(MATERIAL.bands, '#cbbd9f'),
  bronze: surface(MATERIAL.plain, '#a98a4e'),
  gold: surface(MATERIAL.plain, '#c9a44c'),
  granite: surface(MATERIAL.plain, '#b98f7f'),
  tiles: surface(MATERIAL.tiles, '#ad755a'),
  lead: surface(MATERIAL.plain, '#8f9ba3'),
  grass: surface(MATERIAL.grass, '#6f7b47'),
  foliage: surface(MATERIAL.foliage, '#4c6238'),
  sand: surface(MATERIAL.sand, '#d8bf8e'),
  paving: surface(MATERIAL.terrace, '#cbbfa5'),
  wood: surface(MATERIAL.blocks, '#8a6a4c'),
  concrete: surface(MATERIAL.terrace, '#c9c5bb'),
  water: surface(MATERIAL.water, '#4f7f86'),
  glass: surface(MATERIAL.glass, '#7f98a8'),
  slate: surface(MATERIAL.plain, '#79818a'),
  iron: surface(MATERIAL.lattice, '#7a6248', 3, 3),
  dark: surface(MATERIAL.plain, '#4a3f36'),
} as const;

/** A surface with another pattern. */
export const patterned = (base: Surface, material: Material, a: number, b: number): Surface => ({ ...base, material, a, b });
