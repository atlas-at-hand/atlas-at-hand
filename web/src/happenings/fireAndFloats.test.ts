import { describe, expect, it } from 'vitest';
import { flamesOf, floatsOf, type Ground, puffsOf, reachOf } from './fireAndFloats';

/** A ground of 200 by 100 m, seen from above at one metre to a pixel. */
const ground: Ground = { spot: { x: 500, y: 300 }, right: { x: 1, y: 0 }, ahead: { x: 0, y: -1 }, half: [100, 50] };

describe('a fire', () => {
  it('has all its flames on its own ground, those further back first', () => {
    const flames = flamesOf(ground);
    expect(flames.length).toBeGreaterThan(20);
    for (const { x, y } of flames) expect(((x - 500) / 100) ** 2 + ((y - 300) / 50) ** 2).toBeLessThanOrEqual(1);
    expect(flames.map(({ y }) => y)).toEqual(flames.map(({ y }) => y).sort((a, b) => a - b));
  });

  it('has more flames as it grows, up to a limit', () => {
    const many = (size: number) => flamesOf({ ...ground, half: [size, size] }).length;
    expect(many(5)).toBeLessThan(many(50));
    expect(many(5000)).toBe(many(50_000));
  });
});

it('knows how far a ground reaches, so that its middle may lie off the screen', () => {
  expect(reachOf(ground)).toEqual([100, 50]);
  // Turned by a quarter, its length runs up and down.
  expect(reachOf({ ...ground, right: { x: 0, y: 1 }, ahead: { x: 1, y: 0 } })).toEqual([50, 100]);
});

it('spreads smoke over its own ground, with fewer puffs from afar', () => {
  const puffs = puffsOf(ground);
  for (const { x, y } of puffs) expect(((x - 500) / 100) ** 2 + ((y - 300) / 50) ** 2).toBeLessThanOrEqual(0.8 ** 2);
  expect(puffsOf({ ...ground, half: [1000, 1000] }).length).toBeGreaterThan(puffs.length);
});

describe('a line of floats', () => {
  it('reaches from one bank to the other', () => {
    const floats = floatsOf(ground, 1);
    expect(floats[0]).toEqual({ x: 400, y: 300 });
    expect(floats.at(-1)).toEqual({ x: 600, y: 300 });
    // One each 9 m.
    expect(floats).toHaveLength(23);
  });

  it('shows fewer floats from afar', () => {
    const far = floatsOf({ ...ground, right: { x: 0.1, y: 0 } }, 10);
    expect(far).toHaveLength(4);
  });
});
