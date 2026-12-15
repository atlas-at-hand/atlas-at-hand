// How the map fades from one date to the next.

/** A change of owner fades over this many milliseconds. */
export const FADE = 600;

export function ease(part: number): number {
  return part < 0.5 ? 4 * part ** 3 : 1 - (2 - 2 * part) ** 3 / 2;
}
