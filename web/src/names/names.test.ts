import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { metresPerPixel, project, type View } from '../gl/view';
import { outlines, roomsOf } from '../regions/rooms';
import { decode, type RegionFile } from '../regions/topology';
import { besides, boxAt, capitalBudget, Space } from './arrange';
import { linesOf } from './nameImage';
import { capitalsAround, type NameFile, Names, zoomOf } from './names';

// The made-up world of pipeline/tests/made_up_world.py.
const read = <T>(path: string) => JSON.parse(readFileSync(new URL(`../../../shared/gl-case/made-up-world/${path}`, import.meta.url), 'utf8')) as T;
const names = new Names(read<NameFile>('names.json'));
const world = decode(read<RegionFile>('regions.json'));
const view = (projection: View['projection'], lon = 0, lat = 20, height = 8e6): View => ({ camera: { lon, lat, height }, projection, viewport: { width: 800, height: 600 } });

describe('names of a date', () => {
  const seats = (date: number) => names.capitalsAt(date).map(({ name, polity }) => `${name} ${polity}`);

  it('follows the changes of capital', () => {
    expect(seats(-480)).toEqual([]);
    expect(seats(-479)).toEqual(['Rustburg 0']);
    expect(seats(1499.9999)).toEqual(['Rustburg 0', 'Azure 1']);
    expect(seats(1500)).toEqual(['Azure 1', 'Crimson 0', 'Crimson 1']);
    expect(names.capitalsAt(1600)).toBe(names.capitalsAt(1700));
  });

  it('shows a label in its period', () => {
    const texts = (date: number) => names.labelsAt(date).map(({ text }) => text);
    expect([999, 1000, 1799, 1800].map((date) => texts(date).length)).toEqual([1, 2, 2, 1]);
  });

  it('finds every state that shares a seat', () => {
    expect(capitalsAround(names.capitalsAt(1600), { lat: 30, lon: -5 }).map(({ polity }) => polity)).toEqual([0, 1]);
    expect(capitalsAround(names.capitalsAt(1600), { lat: 30, lon: -4.9 })).toEqual([]);
  });
});

describe('room for names', () => {
  const rooms = (owners: number[], at: View, hints: [number, [number, number][]][] = []) =>
    roomsOf(world, { owners: Int16Array.from(owners), hints, peoples: [], view: at }).states;

  it('joins the areas of a state into one outline', () => {
    const points = (owners: number[]) => [...outlines(world, Int16Array.from(owners))].map(([of, rings]) => [of, rings.length]);
    // Two areas side by side make one ring, and the island has a hole.
    expect(points([0, 0, -1])).toEqual([[0, 1]]);
    expect(points([0, 1, 1])).toEqual([[0, 1], [1, 3]]);
  });

  for (const projection of ['globe', 'flat'] as const) {
    it(`puts a name inside its state on the ${projection}`, () => {
      const [red, blue] = rooms([0, 1, -1], view(projection, 5));
      expect([red!.of, blue!.of]).toEqual([0, 1]);
      // Red holds 40 W to 10 E and Blue 10 E to 50 E, both from 5 N to 40 N.
      for (const [room, west, east] of [[red!, -40, 10], [blue!, 10, 50]] as const) {
        expect(room.at[0]).toBeGreaterThan(west + 8);
        expect(room.at[0]).toBeLessThan(east - 8);
        expect(Math.abs(room.at[1] - 22)).toBeLessThan(8);
      }
      const [left, right] = [-40, 10].map((lon) => project(view(projection, 5), { lat: 10, lon })!.x);
      expect(red!.width).toBeLessThanOrEqual((right! - left!) * 1.05);
    });
  }

  it('keeps clear of a hole and of what is off screen', () => {
    // The island reaches from 100 E to 120 E with a hole from 108 E to 112 E.
    const [island] = rooms([-1, -1, 1], view('flat', 110, -20, 4e6));
    const [lon, lat] = island!.at;
    expect(lon > 108 && lon < 112 && lat > -22 && lat < -18).toBe(false);
    // Only the western end of Red is in view.
    const west = rooms([0, 0, -1], view('flat', -50, 22, 3e6));
    expect(west).toHaveLength(1);
    expect(west[0]!.at[0]).toBeLessThan(-40 + (400 * metresPerPixel(view('flat', -50, 22, 3e6))) / 111_000);
  });

  it('has none behind the globe or for a speck', () => {
    expect(rooms([0, 1, 1], view('globe', 150, -20))).toHaveLength(1);
    expect(rooms([-1, -1, 1], view('globe', -70, 20))).toEqual([]);
    expect(rooms([-1, -1, 1], view('flat', 110, -20, 5e7))).toEqual([]);
  });

  it('shows a state on both sides of the edge of the flat map', () => {
    // The map ends at 10 W, inside Red.
    const found = rooms([0, 1, -1], view('flat', 170, 20, 4.2e7));
    expect(found.map(({ of }) => of).sort()).toEqual([0, 1]);
  });

  it("takes the source's own place when it lies on screen", () => {
    expect(rooms([0, 1, -1], view('flat', 5), [[0, [[-100, 0], [-20, 10]]]])[0]!.at.map(Math.round)).toEqual([-20, 10]);
  });

  it('keeps the name of a people off a smaller one inside it', () => {
    const square = (size: number): [number, number][] => [[-size, -size], [size, -size], [size, size], [-size, size]];
    const ask = (peoples: [number, number][][][]) => roomsOf(world, { owners: null, hints: [], peoples, view: view('flat', 0, 0) }).peoples;
    const [large, small] = ask([[square(20)], [square(8)]]);
    expect(Math.max(...large!.at.map(Math.abs))).toBeGreaterThan(8);
    expect(small!.at.map((v) => Math.abs(Math.round(v)))).toEqual([0, 0]);
    // With nothing of it left to see, it has no name.
    expect(ask([[square(8)], [square(9)]]).map(({ of }) => of)).toEqual([1]);
  });

  it('finds the room of a people past 180 degrees', () => {
    const ring: [number, number][] = [[170, -10], [200, -10], [200, 10], [170, 10]];
    const { peoples } = roomsOf(world, { owners: null, hints: [], peoples: [[ring]], view: view('flat', -175, 0) });
    expect(peoples[0]!.at.map(Math.round)[1]).toBe(0);
    expect(Math.abs(peoples[0]!.at[0])).toBeGreaterThan(160);
  });
});

describe('arranging', () => {
  it('lets the first name keep its place', () => {
    const space = new Space(100, 100);
    expect(space.take([10, 10, 40, 20])).toBe(true);
    expect(space.take([30, 15, 60, 25])).toBe(false);
    expect(space.take([41, 10, 60, 20])).toBe(true);
    expect(space.take([90, 50, 101, 60])).toBe(false);
    expect(space.take([10, 50, 20, 60], 10)).toBe(true);
    expect(space.free([25, 50, 35, 60])).toBe(false);
  });

  it('puts the name of a capital beside its ring', () => {
    const size = { width: 40, height: 14 };
    for (const [x, y] of besides(size)) {
      const [left, top, right, bottom] = boxAt({ x: 0, y: 0 }, size, x, y);
      expect(left >= 4 || right <= -4 || top >= 4 || bottom <= -4).toBe(true);
    }
  });

  it('names more capitals closer in, and none on the whole globe', () => {
    expect(capitalBudget(1000, 850, zoomOf(17_000))).toBe(0);
    expect(capitalBudget(390, 480, zoomOf(6_700))).toBe(2);
    expect(capitalBudget(1000, 850, zoomOf(2_857.142857))).toBe(45);
  });

  it('cuts a long name near its middle', () => {
    expect(linesOf('Sweden')).toEqual(['Sweden']);
    expect(linesOf('Grand Duchy of Lithuania')).toEqual(['Grand Duchy', 'of Lithuania']);
    expect(linesOf('Nordschleswigholstein')).toEqual(['Nordschleswigholstein']);
  });
});
