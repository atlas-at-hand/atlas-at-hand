import { describe, expect, it } from 'vitest';
import type { ActiveLayer } from './catalogue';
import { describeAnomaly, describeReading, formatMetres, formatResolution, shownDate, sourceDate } from './describe';
import type { Reading } from './inspect';

const active = (epochAssumed: boolean): ActiveLayer =>
  ({
    layer: 'ice',
    product: { epoch: 1950, epoch_assumed: epochAssumed },
    snapshot: { year: -19050, original_date: '21', original_unit: 'ka BP', image: '' },
  }) as ActiveLayer;

describe('describe', () => {
  it('shows the snapshot date and the source date with its epoch', () => {
    expect(shownDate(active(true))).toBe('19,051 BCE');
    expect(sourceDate(active(true))).toBe('21 ka BP, counting present as 1950 (assumed)');
    expect(sourceDate(active(false))).toBe('21 ka BP, counting present as 1950');
  });

  it('rounds resolution to two significant figures', () => {
    expect(formatResolution(18533)).toBe('19 km');
    expect(formatResolution(463)).toBe('460 m');
    expect(formatResolution(null)).toBe('Not stated by the source');
  });
});

const reading = (layer: ActiveLayer['layer'], variant: string, values: object, value: number | null, base: number | null = null): Reading => ({
  entry: { layer, product: { variant, values }, snapshot: {} } as ActiveLayer,
  value,
  base,
  failed: false,
});

describe('readings', () => {
  const elevation = { quantity: 'elevation', units: 'm', classes: [] };

  it('rounds metres to 10 m, with a sign for changes', () => {
    expect(formatMetres(1234.4)).toBe('1,230 m');
    expect(formatMetres(-4)).toBe('0 m');
    expect(formatMetres(118, true)).toBe('+120 m');
  });

  it('describes elevation, bedrock and the anomaly split', () => {
    const terrain = reading('terrain', 'surface', elevation, 1500, 300);
    expect(describeReading(terrain)).toBe('1,500 m relative to the sea level of the shown date');
    expect(describeAnomaly(terrain)).toBe('Modern GEBCO value 300 m, change since present +1,200 m');
    expect(describeReading(reading('terrain', 'bedrock', elevation, -320))).toMatch(/^Bedrock at -320 m/);
  });

  it('describes land and sea, classes, thickness and gaps', () => {
    expect(describeReading(reading('coastline', 'default', elevation, 5))).toBe('Land');
    expect(describeReading(reading('coastline', 'default', elevation, -5))).toBe('Sea');
    const classes = { quantity: 'surface_class', classes: [{ value: 2, label: 'Grounded ice' }] };
    expect(describeReading(reading('ice', 'extent', classes, 2))).toBe('Grounded ice');
    const thickness = { quantity: 'thickness', units: 'm', classes: [] };
    expect(describeReading(reading('ice', 'thickness', thickness, 2345))).toBe('2,350 m of ice');
    expect(describeReading(reading('ice', 'thickness', thickness, null))).toBe('No ice');
    expect(describeReading(reading('terrain', 'surface', elevation, null))).toBe('No value here');
  });
});
