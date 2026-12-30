import { describe, expect, it } from 'vitest';
import { patched } from './cityLayer';

describe('the ground of an earlier age', () => {
  it('replaces a small piece of the finer ground and leaves the ground of today as it was', () => {
    const whole = { cells: 4, codes: Uint16Array.from({ length: 16 }, (_, i) => i), step: 0.05, low: -450 };
    const piece = { cells: 2, codes: Uint16Array.of(100, 101, 102, 103, 104, 105), step: 0.05, low: -450 };
    const old = patched(whole, piece, [2, 1]);
    expect([...old.codes]).toEqual([0, 1, 2, 3, 4, 5, 100, 101, 8, 9, 102, 103, 12, 13, 104, 105]);
    expect(whole.codes[6]).toBe(6);
    expect(old.cells).toBe(4);
  });
});
