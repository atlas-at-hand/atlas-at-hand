import { describe, expect, it } from 'vitest';
import { formatCoordinates, parseCoordinates } from './coordinates';

describe('parseCoordinates', () => {
  it.each([
    ['59.33, 18.07', { lat: 59.33, lon: 18.07 }],
    ['59.33 18.07', { lat: 59.33, lon: 18.07 }],
    ['-33.9,151.2', { lat: -33.9, lon: 151.2 }],
    ['59.33N 18.07E', { lat: 59.33, lon: 18.07 }],
    ['33.9° S, 151.2° E', { lat: -33.9, lon: 151.2 }],
    ['64.1n 21.9w', { lat: 64.1, lon: -21.9 }],
    ['-90, 0', { lat: -90, lon: 0 }],
  ])('parses "%s"', (text, expected) => {
    expect(parseCoordinates(text)).toEqual(expected);
  });

  it.each(['', 'Baltic Ice Lake', '91, 0', '0, 181', '-33.9S 151.2E', '59.33N 18.07', '1, 2, 3'])(
    'rejects "%s"',
    (text) => {
      expect(parseCoordinates(text)).toBeNull();
    },
  );
});

describe('formatCoordinates', () => {
  it('uses hemisphere letters', () => {
    expect(formatCoordinates({ lat: -33.9, lon: -70.65 })).toBe('33.9000° S, 70.6500° W');
  });
});
