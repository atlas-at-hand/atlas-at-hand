import { describe, expect, it } from 'vitest';
import type { ActiveLayer } from './catalogue';
import { formatResolution, shownDate, sourceDate } from './describe';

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
