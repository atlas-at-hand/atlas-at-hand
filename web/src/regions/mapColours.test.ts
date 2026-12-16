import { expect, test } from 'vitest';
import { hexToOklch } from '../../../world-at-war/site/colors.js';
import { areaPattern, darkPattern, INKS } from '../wars/looks';
import { darkPeople, darkPolity, richPolity } from './mapColours';

const lightness = (hex: string) => hexToOklch(hex)[0];
const hue = (hex: string) => hexToOklch(hex)[2];

test('states and peoples turn dark and keep their hue', () => {
  const polity = darkPolity({ id: 'a', name: 'A', colour: '#d3dbff', muted: '#e8ebff' });
  expect(lightness(polity.colour)).toBeCloseTo(0.34, 1);
  expect(lightness(polity.muted)).toBeLessThan(lightness(polity.colour));
  expect(Math.abs(hue(polity.colour) - hue('#d3dbff'))).toBeLessThan(8);

  const people = { name: 'B', note: '', sources: [], colour: '#c0a060', ink: '#5a4410', ranges: [], moves: [] };
  const dark = darkPeople(people);
  expect(lightness(dark.colour)).toBeCloseTo(0.52, 1);
  // Lines and names turn light instead.
  expect(lightness(dark.ink)).toBeCloseTo(0.85, 1);
});

test('over the landscape in light mode, states are deeper and richer in the same hue', () => {
  const pale = { id: 'a', name: 'A', colour: '#d3dbff', muted: '#e8ebff' };
  const rich = richPolity(pale);
  const chroma = (hex: string) => hexToOklch(hex)[1];
  expect(lightness(rich.colour)).toBeLessThan(lightness(pale.colour) - 0.1);
  expect(chroma(rich.colour)).toBeGreaterThan(chroma(pale.colour) * 1.3);
  expect(Math.abs(hue(rich.colour) - hue(pale.colour))).toBeLessThan(8);
  // Those outside the story in view stay greyer.
  expect(chroma(rich.muted)).toBeLessThan(chroma(rich.colour) / 2);
});

test('every pattern of a war has a dark twin', () => {
  for (const ink of Object.keys(INKS) as (keyof typeof INKS)[]) {
    expect(darkPattern(areaPattern('occupied', ink, 0)).fill!.colour).toBe(INKS[ink][1]);
  }
  for (const style of ['gained', 'pledged', 'lost', 'outline'] as const) {
    const pattern = areaPattern(style, 'red', 0);
    expect(darkPattern(pattern).edge.colour).not.toBe(pattern.edge.colour);
    expect(darkPattern(pattern).edge.width).toBe(pattern.edge.width);
  }
});
