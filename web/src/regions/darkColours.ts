// The map's colours for dark mode, as World at War has them. The land, its rivers and its ice stay as they are.

import { darkFill, hexToOklch, mutedFill, oklchToHex } from '../../../world-at-war/site/colors.js';
import type { People } from './peoples';
import type { Polity } from './timeline';

export const darkPolity = (polity: Polity): Polity => ({
  ...polity, colour: darkFill(polity.colour), muted: mutedFill(polity.colour, true),
});

/** The release has a people's colours for a light map (mark_colour and line_ink in pipeline/src/atlas/colour.py). */
export function darkPeople(people: People): People {
  const [, chroma, hue] = hexToOklch(people.colour);
  return { ...people, colour: oklchToHex(0.52, chroma * 0.85, hue), ink: darkInk(people.ink) };
}

/** For a line or a name in a strong ink, which turns light. */
export function darkInk(ink: string): string {
  const [, chroma, hue] = hexToOklch(ink);
  return oklchToHex(0.85, Math.min(0.09, chroma), hue);
}
