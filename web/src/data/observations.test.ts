import { describe, expect, it } from 'vitest';
import { current, distanceKm, nearby, parseObservations, sourcesOf, type Observation } from './observations';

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
  attribution: 'A',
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
  it('keeps observations within the date window and the nearby radius', () => {
    const list = [obs({ id: 'a', year: -8000 }), obs({ id: 'b', year: -9000 }), obs({ id: 'c', lat: 2, year: -8000 })];
    expect(current(list, -8100).map((o) => o.id)).toEqual(['a', 'c']);
    expect(nearby(list, { lat: 0.5, lon: 0 }, -8100).map((o) => o.id)).toEqual(['a']);
  });

  it('names each set that the listed observations come from once', () => {
    expect(sourcesOf([obs({ attribution: 'A' }), obs({ attribution: 'B' }), obs({ attribution: 'A' })])).toEqual(['A', 'B']);
  });

  it('gives every parsed observation the epoch and credit of its set', () => {
    const properties = { ...obs({}), lat: undefined, lon: undefined, epoch: undefined, attribution: undefined };
    const [parsed] = parseObservations({ features: [{ geometry: { coordinates: [12, 34] }, properties }] }, { epoch: 1950, attribution: 'Hibbert et al. 2018 (CC BY 4.0), changed' });
    expect(parsed).toMatchObject({ id: 'x', lat: 34, lon: 12, epoch: 1950, attribution: 'Hibbert et al. 2018 (CC BY 4.0), changed' });
  });

  it('measures great-circle distance', () => {
    expect(distanceKm({ lat: 0, lon: 0 }, { lat: 0, lon: 1 })).toBeCloseTo(111.2, 1);
    expect(distanceKm({ lat: 0, lon: 179.5 }, { lat: 0, lon: -179.5 })).toBeCloseTo(111.2, 1);
  });
});
