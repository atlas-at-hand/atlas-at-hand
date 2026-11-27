import { describe, expect, it } from 'vitest';
import { pixelAt } from './sample';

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
