import { describe, expect, it } from 'vitest';
import { claim, nearest, sheetSize } from './shoreImages';

const held = (...urls: string[]) => new Map(urls.map((url, layer) => [url, { layer, width: 1, height: 1 }]));

describe('the images of shores', () => {
  it('take a free layer first, then the one unused for longest', () => {
    const full = held('a', 'b', 'c');
    expect(claim(full, 4, new Set())).toBe(3);
    expect(claim(full, 3, new Set(['a']))).toBe(1);
    expect([...full.keys()]).toEqual(['a', 'c']);
    expect(claim(held('a', 'b'), 2, new Set(['a', 'b']))).toBeNull();
  });

  it('get layers that hold the largest region', () => {
    // 250 cells a degree, and a little room beside them.
    expect(sheetSize([[0, 0, 4, 2], [10, 10, 12, 13]], [0, 0, 4, 2], 1000)).toEqual([1024, 768]);
    expect(sheetSize([[0, 0, 4.096, 2]], [0, 0, 4.096, 2], 1024)).toEqual([1088, 512]);
  });

  it('come for the regions closest to the camera first', () => {
    const region = (...box: [number, number, number, number]) => ({ box });
    const mississippi = region(-92.6, 28.4, -88.4, 30.6);
    const nile = region(28.9, 28.8, 33.6, 32.6);
    const po = region(11.2, 44, 13.6, 46);
    const yellow = region(113.3, 32.2, 121.6, 36.2);
    const all = [mississippi, nile, po, yellow];
    expect(nearest(all, { lat: 45, lon: 12 })).toEqual([po, nile, yellow, mississippi]);
    // Across the Pacific, the short way round.
    expect(nearest(all, { lat: 35, lon: -170 })).toEqual([yellow, mississippi, po, nile]);
  });
});
