// The map's colours for states and peoples where the release's own, for a light map, do not show.
// In dark mode they are World at War's. The land, its rivers and its ice stay as they are.

import { darkFill, hexToOklch, mutedFill, oklchToHex } from '../../../world-at-war/site/colors.js';
import type { People } from './peoples';
import type { Polity } from './timeline';

export const darkPolity = (polity: Polity): Polity => ({
  ...polity, colour: darkFill(polity.colour), muted: mutedFill(polity.colour, true),
});

/**
 * For the landscape in light mode. Laid on strongly, the release's pale colours would
 * cover it in white haze, so these are deeper and richer in the same hue.
 */
export function richPolity(polity: Polity): Polity {
  const [, chroma, hue] = hexToOklch(polity.colour);
  return { ...polity, colour: oklchToHex(0.72, Math.min(0.14, chroma * 2 + 0.02), hue), muted: oklchToHex(0.72, Math.min(0.04, chroma * 0.6), hue) };
}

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
