import { describe, expect, test } from 'vitest';
import { MAX_YEAR, MIN_YEAR } from '../state/mapState';
import { dialSteps, isMultiple, notchOf, positionOf, turned, yearAtPosition, yearOfNotch } from './years';

describe('the dial', () => {
  test('moves a year at a time from 3000 BCE, and ten years at a time before', () => {
    expect(turned(1914, 1)).toBe(1915);
    expect(turned(1, -1)).toBe(0);
    expect(turned(-2999, 1)).toBe(-2998);
    expect(turned(-2999, -1)).toBe(-3009);
    expect(turned(-11999, 1)).toBe(-11989);
  });

  test('stays within the years of the atlas', () => {
    expect(turned(MAX_YEAR, 5)).toBe(MAX_YEAR);
    expect(turned(MIN_YEAR, -5)).toBe(MIN_YEAR);
  });

  test('gives every year a notch that leads back to it', () => {
    for (let year = MIN_YEAR; year <= MAX_YEAR; year++) {
      if (yearOfNotch(notchOf(year)) !== year) throw new Error(`${year} became ${yearOfNotch(notchOf(year))}`);
    }
  });

  test('marks round years as historians count them', () => {
    expect(isMultiple(notchOf(-479), 10)).toBe(true); // 480 BCE
    expect(isMultiple(notchOf(-480), 10)).toBe(false);
    expect(isMultiple(notchOf(1480), 10)).toBe(true);
    expect(isMultiple(notchOf(-11999), 50)).toBe(true); // 12,000 BCE
    expect(isMultiple(notchOf(-11899), 50)).toBe(false); // 11,900 BCE, with notches of ten years
  });

  test('leaves room for its labels at any width', () => {
    for (const perNotch of [1.5, 2.4, 3.3, 4, 8]) {
      const { minor, major, label } = dialSteps(perNotch);
      expect(label * perNotch).toBeGreaterThanOrEqual(78);
      expect(label % minor).toBe(0);
      expect(major! % minor).toBe(0);
    }
  });
});

describe('the long slider', () => {
  test('runs from end to end, with more room for recent centuries', () => {
    expect(positionOf(MIN_YEAR)).toBe(0);
    expect(positionOf(MAX_YEAR)).toBe(1);
    expect(positionOf(1900) - positionOf(1800)).toBeGreaterThan(5 * (positionOf(-9900) - positionOf(-10000)));
  });

  test('finds the year of a position', () => {
    for (const year of [MIN_YEAR, -4999, 0, 1, 1648, MAX_YEAR]) expect(yearAtPosition(positionOf(year))).toBe(year);
  });
});
