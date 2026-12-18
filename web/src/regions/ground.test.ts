import { expect, it } from 'vitest';
import { outlineOf, trianglesOf } from './ground';
import { buildMesh, VERTEX_FLOATS } from './mesh';
import { decode, type RegionFile } from './topology';

// Two squares that share a border, 10 to 20 and 20 to 30 degrees east.
const FILE: RegionFile = {
  scale: [1, 1],
  translate: [0, 0],
  arcs: [
    [[20, 10], [0, -10]],
    [[20, 0], [-10, 0], [0, 10], [10, 0]],
    [[20, 10], [10, 0], [0, -10], [-10, 0]],
  ],
  atoms: [{ arcs: [[[0, 1]]] }, { arcs: [[[-1, 2]]] }],
  world: [], lakes: [], rivers: [], marshes: [],
};
const mesh = buildMesh(decode(FILE), 0);
const degrees = (line: [number, number][]) => line.map(([lon, lat]) => [lon, lat].map((v) => Math.round((v * 180) / Math.PI)));

it('finds the triangles of the atoms asked for', () => {
  const lons = trianglesOf(mesh, new Set([1])).map((i) => (mesh.fill.vertices[i * VERTEX_FLOATS]! * 180) / Math.PI);
  expect(Math.min(...lons)).toBeCloseTo(20);
  expect(Math.max(...lons)).toBeCloseTo(30);
  expect(trianglesOf(mesh, new Set([0])).length + lons.length).toBe(mesh.fill.atoms[1]);
});

it('goes around the atoms in one closed line, without the border between them', () => {
  for (const [atoms, west, east] of [[[0], 10, 20], [[0, 1], 10, 30]] as const) {
    const lines = outlineOf(mesh, new Set<number>(atoms));
    expect(lines).toHaveLength(1);
    const line = degrees(lines[0]!);
    expect(line[0]).toEqual(line.at(-1));
    const lons = line.map(([lon]) => lon!);
    expect([Math.min(...lons), Math.max(...lons)]).toEqual([west, east]);
    const inside = line.filter(([lon, lat]) => lon === 20 && lat! > 0 && lat! < 10);
    expect(inside.length > 0).toBe(atoms.length === 1);
  }
});
