import { describe, expect, it } from 'vitest';
import { bilinearCells, pixelAt } from './sample';

describe('pixelAt', () => {
  const globe = [-180, -90, 180, 90] as const;

  it('finds the cell containing a point', () => {
    expect(pixelAt(globe, 360, 180, 89.5, -179.5)).toEqual([0, 0]);
    expect(pixelAt(globe, 360, 180, 0.5, 0.5)).toEqual([180, 89]);
    expect(pixelAt(globe, 360, 180, -89.9, 179.9)).toEqual([359, 179]);
  });

  it('wraps longitude and clamps latitude', () => {
    expect(pixelAt(globe, 360, 180, 90, 180)).toEqual([0, 0]);
    expect(pixelAt(globe, 360, 180, -90, -181)).toEqual([359, 179]);
  });
});

describe('bilinearCells', () => {
  const globe = [-180, -90, 180, 90] as const;
  // A 4 x 2 grid: cell centres at 135°W, 45°W, 45°E, 135°E and at 45°N, 45°S.
  const value = (grid: number[][], lat: number, lon: number) =>
    bilinearCells(globe, 4, 2, lat, lon).reduce((sum, { x, y, weight }) => sum + grid[y]![x]! * weight, 0);
  const GRID = [[0, 100, 200, 300], [400, 500, 600, 700]];

  it('gives a cell its own value at its centre and a mix between centres', () => {
    expect(value(GRID, 45, -45)).toBe(100);
    expect(value(GRID, 45, 0)).toBe(150);
    expect(value(GRID, 0, 0)).toBe(350);
  });

  it('wraps at 180 degrees and holds the outermost row to the pole', () => {
    expect(value(GRID, 45, 180)).toBe(150);
    expect(value(GRID, 45, -180)).toBe(150);
    expect(value(GRID, 90, -45)).toBe(100);
    expect(value(GRID, -90, -45)).toBe(500);
  });
});
