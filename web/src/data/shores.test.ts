import { describe, expect, it } from 'vitest';
import type { Catalogue } from './catalogue';
import { framesAt, holds, shored, shoresOf } from './shores';

const FRAMES = [-19999, -7999, 1000].map((year) => ({ year, path: String(year) }));

describe('shores', () => {
  it('are those of every region in the release', () => {
    const vectors = [['shores-a', 'shores'], ['roads', 'itiner-e-2026'], ['shores-b', 'shores']].map(([id, source_id]) => ({ id, source_id }));
    expect(shoresOf({ vectors } as unknown as Catalogue).map(({ id }) => id)).toEqual(['shores-a', 'shores-b']);
    expect(shoresOf(null)).toEqual([]);
  });

  it('lie between the frames around a year', () => {
    expect(framesAt(FRAMES, -30000)).toEqual({ before: '-19999', after: '-19999', turn: 0 });
    expect(framesAt(FRAMES, -13999)).toEqual({ before: '-19999', after: '-7999', turn: 0.5 });
    expect(framesAt(FRAMES, 1000)).toEqual({ before: '1000', after: '1000', turn: 0 });
    expect(framesAt([], 0)).toBeNull();
  });

  it('raise land and lower water, as far as they count', () => {
    expect(shored(-1, null)).toBe(-1);
    expect(shored(-1, { distance: 5000, counts: 1 })).toBe(2);
    expect(shored(30, { distance: 5000, counts: 1 })).toBe(30);
    expect(shored(1, { distance: -5000, counts: 1 })).toBe(-4);
    expect(shored(1, { distance: -5000, counts: 0.5 })).toBe(-1.5);
  });

  it('count only in their box', () => {
    expect(holds([29, 29, 33, 32], { lat: 31, lon: 30 })).toBe(true);
    expect(holds([29, 29, 33, 32], { lat: 33, lon: 30 })).toBe(false);
  });
});
