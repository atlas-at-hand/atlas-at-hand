import { expect, it } from 'vitest';
import { COVERS } from './covers';
import { labelsOf } from './drawField';
import { type Field, GROUNDS, isThere, toLonLat, toMetres } from './field';
import { housesFor } from './houses';

const square = (x: number, y: number, size: number) => [x, y, x + size, y, x + size, y + size, x, y + size];
const field: Field = {
  center: [4.41, 50.68], box: [[-3000, -2000], [3000, 2000]], ground: 'stubble', areas: [{ kind: 'woods', label: 'The wood', rings: [square(0, 0, 100)], until: 800 }],
  features: [
    { kind: 'road', name: 'The road', lines: [[0, 0, 100, 0]] },
    { kind: 'village', name: 'Plancenoit', rings: [square(500, 0, 200)] },
    { kind: 'block', name: 'House', settlement: 'Hof', rings: [square(0, 500, 50)] },
    { kind: 'earthwork', name: 'New works', lines: [[0, 0, 9, 9]], from: 600, until: 700 },
  ],
  interval: 5, contours: [], relief: 'made up',
};

it('goes from metres to degrees and back, also across the date line', () => {
  expect(toMetres(field.center, toLonLat(field.center, 1200, -800)).map(Math.round)).toEqual([1200, -800]);
  expect(toMetres([179.99, 0], { lon: -179.99, lat: 0 })[0]).toBeCloseTo(0.02 * 111_320, 0);
});

it('names what is there at the time, settlements first', () => {
  expect(labelsOf(field, 0).map(({ name }) => name)).toEqual(['Hof', 'Plancenoit', 'The wood', 'The road']);
  expect(labelsOf(field, 650).map(({ name }) => name)).toContain('New works');
  expect(labelsOf(field, 650, ['New works']).map(({ name }) => name)).not.toContain('New works');
  expect(isThere(field.features[3]!, 700)).toBe(false);
  expect(labelsOf(field, 800).map(({ name }) => name)).not.toContain('The wood');
});

it('lines a block with the same houses each time, none beyond its walls by more than a yard', () => {
  const ring = square(0, 0, 80);
  const houses = housesFor(ring, true);
  expect(houses.length).toBeGreaterThan(15);
  expect(housesFor(ring, true)).toEqual(houses);
  expect(houses.flatMap(({ walls }) => walls).every((at) => at > -0.01 && at < 80.01)).toBe(true);
});

it('draws a cover for every kind of ground, ice paler than water', () => {
  const light = (hex: string) => [1, 3, 5].reduce((sum, at) => sum + parseInt(hex.slice(at, at + 2), 16), 0);
  expect(GROUNDS.filter((kind) => !COVERS[kind])).toEqual([]);
  expect(light(COVERS.ice[0])).toBeGreaterThan(light(COVERS.flooded[0]) + 100);
  expect(light(COVERS.snow[0])).toBeGreaterThan(light(COVERS.ice[0]));
});
