import { describe, expect, it } from 'vitest';
import cases from '../../shared/chronology-cases.json';
import { type Era, formatYear, fromEra, parseYear, toEra } from './chronology';

describe('chronology', () => {
  it.each(cases.era)('converts $astronomical to and from $year $era', (c) => {
    expect(toEra(c.astronomical)).toEqual({ year: c.year, era: c.era });
    expect(fromEra(c.year, c.era as Era)).toBe(c.astronomical);
  });

  it.each(cases.parse)('parses "$text"', (c) => {
    expect(parseYear(c.text)).toBe(c.astronomical);
  });

  it.each(cases.parse_invalid)('rejects "%s"', (text) => {
    expect(() => parseYear(text)).toThrow(RangeError);
  });

  it('groups digits from five digits up', () => {
    expect(formatYear(-19999)).toBe('20,000 BCE');
    expect(formatYear(0)).toBe('1 BCE');
    expect(formatYear(2026)).toBe('2026 CE');
    expect(formatYear(-9699)).toBe('9700 BCE');
    expect(formatYear(-19999, 'de', { BCE: 'v. Chr.', CE: 'n. Chr.' })).toBe('20.000 v. Chr.');
  });
});
