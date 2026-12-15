import { expect, test } from 'vitest';
import { type ColourStop, linearPixels, reliefPixels } from './ramp';

const at = (pixels: Uint8Array, i: number) => [...pixels.slice(i * 4, i * 4 + 4)];

test('a relief ramp breaks hard at sea level and holds its ends', () => {
  const stops: ColourStop[] = [[-8000, '#000000'], [0, '#0000ff'], [0, '#00ff00'], [5000, '#ffffff']];
  const pixels = reliefPixels(stops);
  expect(at(pixels, 511)).toEqual([0, 0, 255, 255]);
  expect(at(pixels, 512)).toEqual([0, 255, 0, 255]);
  expect(at(pixels, 0)).toEqual([0, 0, 0, 255]);
  expect(at(pixels, 1023)).toEqual([255, 255, 255, 255]);
  expect(() => reliefPixels([[0, '#000000'], [10, '#ffffff']])).toThrow();
});

test('a linear ramp runs from 0 to its last stop', () => {
  const pixels = linearPixels([[0, '#000000'], [100, '#ffffff']]);
  expect(at(pixels, 0)[0]).toBe(0);
  expect(at(pixels, 512)[0]).toBe(128);
  expect(at(pixels, 1023)[0]).toBe(255);
});
