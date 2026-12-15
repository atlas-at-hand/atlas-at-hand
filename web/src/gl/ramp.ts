// Colour ramps from the catalogue, as pixels for a one-row texture.

export type ColourStop = [metres: number, colour: string];

const WIDTH = 1024;
/** shaders.ts uses the same limit. */
const RELIEF_LIMIT = 8000;

export function rgb(colour: string): [number, number, number] {
  return [1, 3, 5].map((i) => Number.parseInt(colour.slice(i, i + 2), 16) / 255) as [number, number, number];
}

/** Linear interpolation between stops in ascending order, held at both ends, as 0 to 255. */
export function colourAt(stops: readonly ColourStop[], metres: number): number[] {
  const above = stops.findIndex(([stop]) => stop >= metres);
  const [high, highColour] = stops[above === -1 ? stops.length - 1 : above]!;
  const [low, lowColour] = stops[above === -1 ? stops.length - 1 : Math.max(0, above - 1)]!;
  const part = high === low ? 0 : (metres - low) / (high - low);
  const [a, b] = [rgb(lowColour), rgb(highColour)];
  return a.map((v, i) => Math.round((v + (b[i]! - v) * part) * 255));
}

/**
 * Sea colours right to left and land colours left to right, from the middle, by
 * the square root of height. The stops hold 0 m twice: the last sea colour, then
 * the first land colour.
 */
export function reliefPixels(stops: readonly ColourStop[]): Uint8Array {
  const shore = stops.findIndex(([metres], i) => metres === 0 && stops[i + 1]?.[0] === 0);
  if (shore === -1) throw new Error('a relief ramp needs two stops at 0 m');
  const [sea, land] = [stops.slice(0, shore + 1), stops.slice(shore + 1)];
  const out = new Uint8Array(WIDTH * 4);
  const half = WIDTH / 2;
  for (let i = 0; i < half; i++) {
    const metres = (i / (half - 1)) ** 2 * RELIEF_LIMIT;
    out.set([...colourAt(sea, -metres), 255], (half - 1 - i) * 4);
    out.set([...colourAt(land, metres), 255], (half + i) * 4);
  }
  return out;
}

/** Evenly spaced from 0 to the last stop. */
export function linearPixels(stops: readonly ColourStop[]): Uint8Array {
  const out = new Uint8Array(WIDTH * 4);
  const end = stops.at(-1)![0];
  for (let i = 0; i < WIDTH; i++) out.set([...colourAt(stops, (i / (WIDTH - 1)) * end), 255], i * 4);
  return out;
}
