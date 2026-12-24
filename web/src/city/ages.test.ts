import { describe, expect, it } from 'vitest';
import { roadAges } from './ages';
import { GROUNDS } from './grounds';

describe('the roads of a city', () => {
  it('have no asphalt and no painted lines in London in 1888, and both today', () => {
    const at = (year: number) => { const { stone, asphalt } = GROUNDS.london.ages(year); return roadAges(stone, asphalt, year); };
    expect(at(1888)).toEqual({ stoned: 1, asphalted: 0, lined: 0 });
    expect(at(2026)).toEqual({ stoned: 1, asphalted: 1, lined: 1 });
  });

  it('have no painted lines in any city before the 1920s', () => {
    for (const { ages } of Object.values(GROUNDS)) {
      for (const year of [-500, 1300, 1888, 1920]) expect(roadAges(ages(year).stone, ages(year).asphalt, year).lined).toBe(0);
    }
  });

  it('are of asphalt today where the ground between the houses is still bare', () => {
    expect(roadAges(0.3, 0.08, 2026)).toEqual({ stoned: 0.3, asphalted: 1, lined: 1 });
  });
});
