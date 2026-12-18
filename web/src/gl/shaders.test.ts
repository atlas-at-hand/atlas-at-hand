import { expect, test } from 'vitest';
import * as city from '../city/cityShaders';
import * as regions from './regionShaders';
import * as shaders from './shaders';

// See HEADER: a flat value makes ANGLE rewrite indices on Apple devices and add a geometry shader on Windows.
test('no shader has a flat value', () => {
  const sources = [city, regions, shaders].flatMap((module) => Object.values(module)).filter((s): s is string => typeof s === 'string' && s.includes('#version'));
  expect(sources.length).toBeGreaterThan(30);
  for (const source of sources) expect(source).not.toMatch(/\bflat\s+(in|out)\b/);
});
