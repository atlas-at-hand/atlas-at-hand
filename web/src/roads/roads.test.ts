import { describe, expect, it } from 'vitest';
import { inUse, legsAround, LOOKS, type ModernRoad, type NearLeg, type NearRoad, type OldWay, PIECE, pieces, roadsAround, touches, unpack, yearOfUse } from './roads';

const ROAD: NearRoad = [0, -311, 480, [125_000, 419_000, 5_000, -4_000], 'Roma-Capua', 'Via Appia', -311, null, 'A book', 1750];
const TRACK: NearRoad = [5, 100, 200, [125_000, 418_000, 5_000, -4_000], 'A-B', null, null, null, null, 0];

describe('roads', () => {
  it('unpacks a line from its steps', () => {
    expect(unpack(ROAD[3], 10_000)).toEqual([[12.5, 41.9], [13, 41.5]]);
  });

  it('makes a piece for each step, with the way along the road', () => {
    const made = pieces([[3, -10, 20, [0, 0, 100, 0, 0, 100]], [0, 1, 2, [0, 0]]], 100);
    expect(made.length).toBe(2 * PIECE);
    const degree = Math.PI / 180;
    expect([...made.slice(PIECE)].map((n) => Number(n.toFixed(5)))).toEqual(
      [degree, 0, degree, degree, degree, 2 * degree, 3, -10, 20].map((n) => Number(n.toFixed(5))));
  });

  it('finds the roads of a year near a place, the nearest first', () => {
    const on = { lon: 12.75, lat: 41.7 };
    const found = roadsAround([TRACK, ROAD], 10_000, on, 150, 20);
    expect(found.map(({ name }) => name)).toEqual(['Roma-Capua', 'A-B']);
    expect(found[0]).toMatchObject({ main: true, certainty: 'certain', road: 'Via Appia', start: -311, end: null, last: 480, replaced: 1750 });
    expect(found[0]!.km).toBeLessThan(0.01);
    expect(found[1]).toMatchObject({ main: false, certainty: 'hypothetical' });
    expect(roadsAround([TRACK, ROAD], 10_000, on, 300, 20)).toHaveLength(1);
    expect(roadsAround([TRACK, ROAD], 10_000, { lon: 12.75, lat: 45 }, 150, 20)).toEqual([]);
  });

  it('tells what kind of road of today one is, and how its year is known', () => {
    const today: ModernRoad = [2, 1820, 9999, [125_000, 419_000, 5_000, -4_000], 1, 2];
    const [found] = roadsAround([today], 10_000, { lon: 12.75, lat: 41.7 }, 1900, 20);
    expect(found).toMatchObject({ first: 1820, main: true, modern: { kind: 'primary', dated: 'replaced' } });
    expect(roadsAround([today], 10_000, { lon: 12.75, lat: 41.7 }, 1800, 20)).toEqual([]);
    expect(roadsAround([ROAD], 10_000, { lon: 12.75, lat: 41.7 }, 1, 20)[0]!.modern).toBeNull();
  });

  it('reads the end of a replaced road in older releases', () => {
    const old = [...ROAD.slice(0, 9), 1] as unknown as NearRoad;
    expect(roadsAround([old], 10_000, { lon: 12.75, lat: 41.7 }, 1, 20)[0]).toMatchObject({ last: 480, replaced: 480 });
  });

  it('says that nobody wrote down an estimated way', () => {
    const way: OldWay = [4, 900, 1850, [125_000, 419_000, 5_000, -4_000], 'way'];
    const [found] = roadsAround([way], 10_000, { lon: 12.75, lat: 41.7 }, 1200, 20);
    expect(found).toMatchObject({ guessed: true, certainty: 'hypothetical', first: 900, last: 1850, modern: null });
    expect(roadsAround([ROAD], 10_000, { lon: 12.75, lat: 41.7 }, 1, 20)[0]!.guessed).toBe(false);
  });

  it('knows which boxes lie near a place, with degrees of longitude that narrow to the north', () => {
    const box = [10, 60, 12, 61] as const;
    expect(touches([...box], { lon: 9.9, lat: 60 }, 5)).toBe(false);
    expect(touches([...box], { lon: 9.9, lat: 60 }, 6)).toBe(true);
    expect(touches([...box], { lon: 11, lat: 60.5 }, 0)).toBe(true);
  });

  it('gives the pieces of a trade route its number beside their look', () => {
    const made = pieces([[3, 0, 1, [0, 0, 1, 1], 0], [2, 0, 1, [0, 0, 1, 1], 6]], 100);
    expect([made[6], made[PIECE + 6]]).toEqual([3 + LOOKS, 2 + 7 * LOOKS]);
    // The name of a road is no number of a route.
    expect(pieces([ROAD], 10_000)[6]).toBe(0);
  });

  it('finds the trade routes of a year near a place, also past 180 degrees', () => {
    const lane: NearLeg = [2, 1565, 1815, [17_000, 1_000, 3_000, 0], 4, 'Eastward', 'sea'];
    expect(legsAround([lane], 100, { lon: -175, lat: 10.1 }, 1600, 25)).toMatchObject([{ route: 4, name: 'Eastward', way: 'sea', certainty: 'conjectured' }]);
    expect(legsAround([lane], 100, { lon: -175, lat: 10.1 }, 1900, 25)).toEqual([]);
    expect(legsAround([lane], 100, { lon: -175, lat: 11 }, 1600, 25)).toEqual([]);
  });

  it('finds a year when a route with a gap was in use', () => {
    const route = { periods: [[-2500, -1150], [-275, 9999]] as [number, number][] };
    expect([-1150, -500, -275].map((year) => inUse(route, year))).toEqual([true, false, true]);
    expect(yearOfUse(route, 2026)).toBe(876);
    expect(yearOfUse({ periods: [[1000, 1500], [1600, 1650]] }, 2026)).toBe(1250);
  });
});
