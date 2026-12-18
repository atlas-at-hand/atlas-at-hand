import { expect, test } from 'vitest';
import { compressedBytes, levelFor, type TerrainIndex, tilesInView } from './terrain';
import type { Projection, View } from './view';

const INDEX: TerrainIndex = {
  tile: 450, border: 3, rows: 6, levels: 4, tiles: '', own_tiles: null, own: [],
  overviews: [{ path: '', width: 1080, height: 540 }, { path: '', width: 2160, height: 1080 }],
};
const view = (lat: number, lon: number, height: number, projection: Projection = 'globe'): View => ({
  camera: { lat, lon, height }, projection, viewport: { width: 1200, height: 800 },
});

test('zooming in goes from the overview to the finest tiles', () => {
  // Cells are 18.5 km in the overview, then 7.4, 3.7, 1.9 and 0.9 km.
  expect([20_000, 10_000, 4_000, 2_000, 1_000, 10].map((metres) => levelFor(INDEX, metres))).toEqual([-1, 0, 1, 2, 3, 3]);
});

test('the overview needs no tiles', () => {
  expect(tilesInView(INDEX, -1, view(0, 0, 4e7))).toEqual([]);
});

test('tiles in view start with the one under the camera', () => {
  // Level 3 tiles are 3.75 degrees wide. Stockholm is in row 8 from the north and column 52 from 180°W.
  const tiles = tilesInView(INDEX, 3, view(59.3, 18.1, 500_000));
  expect(tiles[0]).toEqual({ level: 3, row: 8, column: 52 });
  expect(tiles.length).toBeLessThan(12);
});

test('tiles wrap across 180 degrees', () => {
  const columns = new Set(tilesInView(INDEX, 2, view(0, 180, 2_000_000)).map((t) => t.column));
  expect(columns.has(0)).toBe(true);
  expect(columns.has(47)).toBe(true);
});

test('a view of the pole asks for every column around it, within the store', () => {
  const tiles = tilesInView(INDEX, 2, view(90, 0, 1_500_000));
  expect(new Set(tiles.filter((t) => t.row === 0).map((t) => t.column)).size).toBe(48);
  expect(tiles.length).toBeLessThanOrEqual(96);
});

test('the flat map asks for tiles up to its edges only', () => {
  const tiles = tilesInView(INDEX, 0, view(0, 0, 45_000_000, 'flat'));
  expect(tiles.length).toBe(72);
});

test('a compressed tile holds three levels of colours, then three of opacity', () => {
  // 456, 228 and 114 pixels: 76, 38 and 19 blocks of 6 x 6 of 16 bytes, then 114, 57 and 29 of 4 x 4 of 8 bytes (atlas.compressed).
  expect(compressedBytes(456)).toBe((76 ** 2 + 38 ** 2 + 19 ** 2) * 16 + (114 ** 2 + 57 ** 2 + 29 ** 2) * 8);
});
