import { expect, it } from 'vitest';
import { figuresOf } from './crowd';

const wide = { ground: 1e6, room: 1e6 };

it('gives a crowd 70 figures, or as many as its story asks for', () => {
  expect(figuresOf({}, wide.ground, wide.room, false)).toBe(70);
  expect(figuresOf({ figures: 600 }, wide.ground, wide.room, false)).toBe(600);
  expect(figuresOf({ figures: 600, strength: 5 }, wide.ground, wide.room, false)).toBe(5);
});

it('has fewer on a phone, on a small ground and from afar', () => {
  expect(figuresOf({ figures: 600 }, wide.ground, wide.room, true)).toBe(250);
  expect(figuresOf({ figures: 600 }, 900, wide.room, false)).toBe(100);
  expect(figuresOf({ figures: 600 }, wide.ground, 2400, false)).toBe(100);
  expect(figuresOf({ figures: 600 }, wide.ground, 100, false)).toBe(70);
});
