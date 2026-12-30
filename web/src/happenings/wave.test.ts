import { expect, it } from 'vitest';
import type { Ground } from './fireAndFloats';
import { crestOf } from './wave';

/** A wave 200 m wide that runs up the screen, its middle 100 m ahead of its ends, at one metre to a pixel. */
const ground: Ground = { spot: { x: 500, y: 300 }, right: { x: 1, y: 0 }, ahead: { x: 0, y: -1 }, half: [100, 50] };

it('bows the crest of a wave forward', () => {
  const crest = crestOf(ground);
  expect(crest[0]).toEqual({ x: 400, y: 350 });
  expect(crest.at(-1)).toEqual({ x: 600, y: 350 });
  expect(crest[12]).toEqual({ x: 500, y: 250 });
});

it('puts the lower waves behind it', () => {
  expect(crestOf(ground, 9)[12]).toEqual({ x: 500, y: 259 });
});
