// What each shape shows on a date, as tables the shaders look shapes up in.

import { rgb } from '../gl/ramp';
import type { RegionInfo, Water } from './worker';

/** The date's content. A null layer is off. */
export interface RegionView {
  /** Every area's owner, or -1, and each owner's colour. */
  states: { owners: Int16Array; colours: string[]; borders: string; /** Paler colours for every owner not in focus. */ muted: string[]; focus: ReadonlySet<number> | null } | null;
  /** Whether each dated entry shows. */
  water: { entries: boolean[]; river: string; lake: string; marsh: string } | null;
}

/** Finer lakes and rivers show as the map zooms in: the highest rank, and the most metres per CSS pixel it shows at. */
const WATER_TIERS = [[5, Infinity], [5.5, 5_700], [7, 3_170], [9, 1_790], [Infinity, 1_100]] as const;

/** Marshes have no rank in the source. This one brings them in between the large lakes and the finer ones. */
const MARSH_RANK = 5.5;

/** Changes when other ranks come into view. */
export function waterTier(metresPerPixel: number): number {
  return WATER_TIERS.filter(([, most]) => metresPerPixel <= most).length;
}

const WIDTH = 256;
export const STATE_OPACITY = 0.8;
const LAKE_OPACITY = 0.95;
/** Faint: a hint of wet ground. */
const MARSH_OPACITY = 0.4;
/** Land that no state holds: too faint to see, and with more colour than its opacity allows, which nothing else has. By it the shader
 *  knows such land from ground outside the source's coasts (`bare` in AREA_OVERLAY_FRAGMENT). */
export const BARE = [8, 0, 0, 2] as const;

export interface Tables {
  width: number;
  height: number;
  /** Premultiplied. */
  colours: Uint8Array;
  /** A value per shape. A line shows between two different ones. */
  holders: Int16Array;
}

const premultiplied = (colour: string, opacity: number) => [...rgb(colour), 1].map((v) => Math.round(v * opacity * 255));

/** The polities' colours stay the same for a release, so they are worked out once. */
const inksOf = new WeakMap<string[], Uint8Array[]>();
function stateInks(colours: string[]): Uint8Array[] {
  let inks = inksOf.get(colours);
  if (!inks) inksOf.set(colours, (inks = colours.map((colour) => new Uint8Array(premultiplied(colour, STATE_OPACITY)))));
  return inks;
}

export function tables({ numbers, lakes, rivers, marshes }: RegionInfo, { states, water }: RegionView, tier: number): Tables {
  const height = Math.ceil((numbers.nothing + 1) / WIDTH);
  const colours = new Uint8Array(WIDTH * height * 4);
  const holders = new Int16Array(WIDTH * height).fill(-1);
  const paint = (shape: number, pixel: ArrayLike<number>) => colours.set(pixel, shape * 4);

  if (states) {
    const [inks, muted] = [stateInks(states.colours), stateInks(states.muted)];
    states.owners.forEach((owner, atom) => {
      holders[numbers.atoms + atom] = owner;
      paint(numbers.atoms + atom, owner < 0 ? BARE : (states.focus && !states.focus.has(owner) ? muted : inks)[owner]!);
    });
  }
  if (water) {
    const highest = WATER_TIERS[tier - 1]![0];
    const shown = ({ rank, entry }: Water) => rank <= highest && (entry === null || water.entries[entry] === true);
    const lakeInk = premultiplied(water.lake, LAKE_OPACITY);
    lakes.forEach((lake, i) => {
      if (!shown(lake)) return;
      holders[numbers.lakes + i] = 0;
      paint(numbers.lakes + i, lakeInk);
    });
    rivers.forEach((river, i) => {
      if (shown(river)) holders[numbers.rivers + i] = 0;
    });
    const marshInk = premultiplied(water.marsh, MARSH_OPACITY);
    marshes.forEach((entry, i) => {
      if (shown({ rank: MARSH_RANK, entry })) paint(numbers.marshes + i, marshInk);
    });
  }
  return { width: WIDTH, height, colours, holders };
}
