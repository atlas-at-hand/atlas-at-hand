import { describe, expect, it } from 'vitest';
import { agreement, current, distanceKm, nearby, type Observation } from './observations';

const obs = (overrides: Partial<Observation>): Observation => ({
  id: 'x',
  lat: 0,
  lon: 0,
  sample_code: 's',
  location: 'L',
  age_bp: 10000,
  age_uncertainty: 100,
  dating_method: 'radiocarbon',
  epoch: 1950,
  epoch_assumed: false,
  year: -8049,
  type: 'index',
  rsl: -30,
  rsl_upper: 2,
  rsl_lower: 2,
  models: {},
  ...overrides,
});

describe('observations', () => {
  it('classifies agreement and the direction of a misfit', () => {
    expect(agreement(obs({ models: { m: { rsl: -31, residual: -1, consistent: true, near_ice: false } } }), 'm')).toBe('within');
    expect(agreement(obs({ models: { m: { rsl: -20, residual: 10, consistent: false, near_ice: false } } }), 'm')).toBe('too_high');
    expect(agreement(obs({ models: { m: { rsl: -40, residual: -10, consistent: false, near_ice: false } } }), 'm')).toBe('too_low');
    expect(agreement(obs({ models: { m: { rsl: null, residual: null, consistent: null, near_ice: false } } }), 'm')).toBe('no_model');
    expect(agreement(obs({}), 'other')).toBe('no_model');
    expect(agreement(obs({ models: { m: { rsl: -40, residual: -10, consistent: false, near_ice: true } } }), 'm')).toBe('near_ice');
  });

  it('keeps observations within the date window and the nearby radius', () => {
    const list = [obs({ id: 'a', year: -8000 }), obs({ id: 'b', year: -9000 }), obs({ id: 'c', lat: 2, year: -8000 })];
    expect(current(list, -8100).map((o) => o.id)).toEqual(['a', 'c']);
    expect(nearby(list, { lat: 0.5, lon: 0 }, -8100).map((o) => o.id)).toEqual(['a']);
  });

  it('measures great-circle distance', () => {
    expect(distanceKm({ lat: 0, lon: 0 }, { lat: 0, lon: 1 })).toBeCloseTo(111.2, 1);
    expect(distanceKm({ lat: 0, lon: 179.5 }, { lat: 0, lon: -179.5 })).toBeCloseTo(111.2, 1);
  });
});
