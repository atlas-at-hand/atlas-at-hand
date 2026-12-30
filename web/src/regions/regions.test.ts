import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { dashSegments, moveSegments } from '../gl/regionLayer';
import { EARTH_RADIUS_M } from '../gl/view';
import { buildMesh, detailFor, LEVELS, type Mesh, shapeNumbers, VERTEX_FLOATS } from './mesh';
import { type KnownFrom, overGlobe, type People, Peoples, peoplesAround, unwrap } from './peoples';
import { BARE, tables, waterTier } from './tables';
import { type ChangeFile, inPeriod, polityName, type RegionIndex, shows, Timeline } from './timeline';
import { atomAt, COAST, decode, type RegionFile, unit, weights } from './topology';
import type { RegionInfo } from './worker';

// The made-up world of pipeline/tests/made_up_world.py: Red in the west (40 W to 10 E),
// Blue in the east (10 E to 50 E), both 5 N to 40 N, and an island with a hole.
const read = <T>(path: string) => JSON.parse(readFileSync(new URL(`../../../shared/gl-case/${path}`, import.meta.url), 'utf8')) as T;
const INDEX = read<RegionIndex>('made-up-world/index.json');
const WORLD = decode(read<RegionFile>('made-up-world/regions.json'));
const [WEST, EAST, ISLAND] = [0, 1, 2];
const [RED, BLUE] = [0, 1];
const RAD = Math.PI / 180;

describe('timeline', () => {
  const timeline = (load = async (path: string) => read<ChangeFile>(path)) => new Timeline(INDEX, load);

  it('shows a year as it stood at its end, across the files of changes', async () => {
    const t = timeline();
    expect(await t.owners(-480)).toBeNull();
    for (const [year, owners] of [
      [-479, [RED, RED, -1]], [13, [RED, RED, -1]], [14, [RED, BLUE, -1]], [1647, [RED, BLUE, -1]],
      [1648, [RED, BLUE, BLUE]], [1899, [RED, BLUE, BLUE]], [1900, [BLUE, BLUE, BLUE]], [2026, [BLUE, BLUE, BLUE]],
    ] as const) {
      expect([...(await t.owners(year))!], String(year)).toEqual(owners);
    }
    // Years between the same changes share one list.
    expect(await t.owners(20)).toBe(await t.owners(1000));
  });

  it('finds the change that gave a place its holder, in an earlier file too', async () => {
    const t = timeline();
    expect(await t.lastChange(EAST, 1950)).toMatchObject({ year: 14, change: { note: 'Blue takes the east.' } });
    expect(await t.lastChange(WEST, 1950)).toMatchObject({ year: 1900 });
    expect(await t.lastChange(WEST, 1899)).toMatchObject({ year: -479 });
    expect(await t.lastChange(ISLAND, 1000)).toBeNull();
    expect(await t.lastChange(WEST, -3000)).toBeNull();
  });

  it('tries a failed file again', async () => {
    let tries = 0;
    const t = timeline(async (path) => {
      if (tries++ === 0) throw new Error('offline');
      return read(path);
    });
    await expect(t.owners(100)).rejects.toThrow('offline');
    expect([...(await t.owners(100))!]).toEqual([RED, BLUE, -1]);
  });

  it('counts a period from its first year until before its last', () => {
    expect([1883, 1884, 1909, 1910].map((year) => inPeriod(year, [1884, 1910]))).toEqual([false, true, true, false]);
    expect(shows(-5000, [[null, 1850]])).toBe(true);
    expect(shows(1850, [[null, 1850]])).toBe(false);
    expect(shows(1900, [])).toBe(false);
  });

  it('uses the name of the time', () => {
    expect([1699, 1700].map((year) => polityName(INDEX.polities[BLUE]!, year))).toEqual(['Old Blue', 'Blue']);
    expect(polityName(INDEX.polities[RED]!, -479)).toBe('Red');
  });
});

describe('topology', () => {
  it('finds the area at a place, and none in holes, the sea and other land', () => {
    const at = (lat: number, lon: number) => atomAt(WORLD, lat, lon);
    expect([at(20, 0), at(20, 30), at(-15, 102)]).toEqual([WEST, EAST, ISLAND]);
    expect([at(-20, 110), at(50, 0), at(20, 60), at(20, -100)]).toEqual([-1, -1, -1, -1]);
  });

  it('knows both sides of every arc', () => {
    const sides = (arc: number) => [...WORLD.sides.slice(arc * 2, arc * 2 + 2)];
    expect(sides(0)).toEqual([WEST, EAST]);
    expect(sides(1)).toEqual([WEST, COAST]);
    // Land that is no area lies beyond.
    expect(sides(3)).toEqual([EAST, -1]);
  });

  it('weighs a point by the area it adds, keeps the ends, and never less than one left out before', () => {
    // A small bump on a line with a large one.
    const line = [0, 0, 1, 0.01, 2, 0, 3, 2, 4, 0];
    const weight = weights(Float64Array.from(line), Int32Array.from([0, 5]));
    expect([weight[0], weight[4]]).toEqual([Infinity, Infinity]);
    expect(weight[1]).toBeLessThan(weight[2]!);
    expect(weight[2]).toBeLessThanOrEqual(weight[3]!);
    // The triangle 2,0 - 3,2 - 4,0 covers two square degrees, or slightly more after the bump goes.
    expect(weight[3]! / RAD ** 2).toBeGreaterThan(1.9);
  });

  it('marks cuts in the data, which are no coast', () => {
    const file: RegionFile = {
      scale: [1, 1], translate: [-180, -90], atoms: [], world: [], lakes: [], rivers: [], marshes: [],
      arcs: [[[0, 100], [0, 20]], [[1, 100], [0, 20]], [[0, 0], [90, 0]]],
    };
    expect([...decode(file).seam]).toEqual([1, 0, 1]);
  });
});

/** The area of every shape's triangles in square degrees, on the flat map. */
function areas({ fill }: Mesh): Map<number, number> {
  const sums = new Map<number, number>();
  const at = (i: number) => [fill.vertices[i * VERTEX_FLOATS]! / RAD, fill.vertices[i * VERTEX_FLOATS + 1]! / RAD] as const;
  for (let i = 0; i < fill.indices.length; i += 3) {
    const [a, b, c] = [at(fill.indices[i]!), at(fill.indices[i + 1]!), at(fill.indices[i + 2]!)];
    const double = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
    // Every triangle turns the same way, so the far side of the globe can be dropped.
    expect(double).toBeGreaterThan(0);
    const shape = fill.shapes[fill.indices[i]!]!;
    sums.set(shape, (sums.get(shape) ?? 0) + double / 2);
  }
  return sums;
}

describe('mesh', () => {
  const numbers = shapeNumbers(WORLD);

  it.each(LEVELS.map((level, i) => [level.edge, i]))('covers each shape exactly with edges up to %i degrees', (edge, level) => {
    const mesh = buildMesh(WORLD, level);
    const found = areas(mesh);
    expect(found.get(WEST)).toBeCloseTo(50 * 35, 2);
    expect(found.get(EAST)).toBeCloseTo(40 * 35, 2);
    expect(found.get(ISLAND)).toBeCloseTo(20 * 19 - 4 * 4, 2);
    expect(found.get(numbers.lakes)).toBeCloseTo(8 * 6, 2);
    expect(found.get(numbers.marshes)).toBeCloseTo(10 * 8, 2);

    const { vertices, shapes, indices } = mesh.fill;
    const point = (i: number) => unit(vertices[i * VERTEX_FLOATS]! / RAD, vertices[i * VERTEX_FLOATS + 1]! / RAD);
    let longest = 0;
    for (let i = 0; i < indices.length; i++) {
      const [a, b] = [point(indices[i]!), point(indices[i % 3 === 2 ? i - 2 : i + 1]!)];
      longest = Math.max(longest, Math.hypot(a[0]! - b[0]!, a[1]! - b[1]!, a[2]! - b[2]!));
    }
    // Both axes may reach the limit.
    expect(longest / RAD).toBeLessThan(edge * 1.5);
    expect(shapes).toHaveLength(vertices.length / VERTEX_FLOATS);
  });

  it('keeps areas, each marsh and lakes in runs of their own, in the order they are drawn', () => {
    const { atoms, marshes, lakes, indices, shapes } = buildMesh(WORLD, 0).fill;
    const within = ([start, count]: readonly [number, number]) => [...new Set(indices.slice(start, start + count).map((i) => shapes[i]!))];
    expect(marshes).toHaveLength(1);
    expect(marshes[0]).toMatchObject({ kind: 'marsh', anchor: [35, 10] });
    expect(Math.max(...within(atoms))).toBeLessThan(numbers.lakes);
    expect(within(marshes[0]!.run)).toEqual([numbers.marshes]);
    expect(within(lakes).every((shape) => shape >= numbers.lakes && shape < numbers.rivers)).toBe(true);
    expect([atoms[0], atoms[0] + atoms[1], marshes[0]!.run[0] + marshes[0]!.run[1], lakes[0] + lakes[1]])
      .toEqual([0, marshes[0]!.run[0], lakes[0], indices.length]);
  });

  it('gives the three corners of every triangle the same shape, so its colour is the same all over', () => {
    for (const level of LEVELS.keys()) {
      const { indices, shapes } = buildMesh(WORLD, level).fill;
      for (let i = 0; i < indices.length; i += 3) {
        expect(new Set([shapes[indices[i]!], shapes[indices[i + 1]!], shapes[indices[i + 2]!]]).size).toBe(1);
      }
    }
  });

  it('draws borders between areas, coasts at the sea, and rivers by length', () => {
    const { lines } = buildMesh(WORLD, 0);
    const pairs = (group: keyof Mesh['lines']['groups']) => {
      const [start, count] = lines.groups[group];
      const found = new Set<string>();
      for (let i = start; i < start + count; i++) {
        const [a, b] = [lines.sides[i * 2]!, lines.sides[i * 2 + 1]!];
        if (a !== b) found.add(`${a} ${b}`);
      }
      return [...found].sort();
    };
    const none = numbers.nothing;
    expect(pairs('borders')).toEqual([`${WEST} ${EAST}`, `${EAST} ${none}`]);
    expect(pairs('coasts')).toEqual([`${WEST} ${none}`, `${EAST} ${none}`, `${ISLAND} ${none}`]);
    // The first river is about 2,900 km long and the second 440 km.
    expect(pairs('majorRivers')).toEqual([`${numbers.rivers} ${none}`]);
    expect(pairs('water')).toEqual([numbers.lakes, numbers.lakes + 1, numbers.rivers + 1].map((shape) => `${shape} ${none}`).sort());
    // No segment joins the end of one line to the start of the next.
    expect([lines.sides.at(-2), lines.sides.at(-1)]).toEqual([none, none]);
  });

  it('leaves out detail too small to see, the same on both sides of a border', () => {
    expect([0, 7_999, 8_000, 50_000].map(detailFor)).toEqual([0, 0, 1, 1]);
    // A border with a bump 1 km high and 22 km long, in hundredths of a degree.
    const file: RegionFile = {
      scale: [0.01, 0.01], translate: [0, 0], world: [], lakes: [], rivers: [], marshes: [],
      arcs: [[[500, 500], [0, 90], [1, 10], [-1, 10], [0, 90]], [[500, 700], [-200, 0], [0, -200], [200, 0]], [[500, 700], [200, 0], [0, -200], [-200, 0]]],
      atoms: [{ arcs: [[[0, 1]]] }, { arcs: [[[0, 2]]] }],
    };
    const bump = (level: number) => {
      const found = areas(buildMesh(decode(file), level));
      return [found.get(0)!, found.get(1)!];
    };
    expect(bump(0)[0]).toBeCloseTo(4.001, 4);
    expect(bump(0)[1]).toBeCloseTo(3.999, 4);
    for (const area of bump(1)) expect(area).toBeCloseTo(4, 4);
  });
});

describe('tables', () => {
  const numbers = shapeNumbers(WORLD);
  const water = (shapes: { r?: number; w?: number }[]) => shapes.map(({ r, w }) => ({ rank: r ?? 0, entry: w ?? null }));
  const info: RegionInfo = { numbers, lakes: water(WORLD.lakes), rivers: water(WORLD.rivers), marshes: WORLD.marshes.map(({ w }) => w) };
  const states = { owners: Int16Array.from([RED, BLUE, -1]), colours: ['#ff0000', '#0000ff'], muted: ['#880000', '#000088'], focus: null, borders: '#000000' };
  const wet = { entries: [true, false, true], river: '#4f86b3', lake: '#9fc3dc', marsh: '#5f8db1' };
  const pixel = (colours: Uint8Array, shape: number) => [...colours.slice(shape * 4, shape * 4 + 4)];

  it('paints areas in premultiplied colours of their owners, and gives lines their two sides', () => {
    const { colours, holders, width, height } = tables(info, { states, water: null }, 1);
    expect([WEST, EAST, ISLAND].map((atom) => pixel(colours, atom))).toEqual([[204, 0, 0, 204], [0, 0, 204, 204], [...BARE]]);
    expect([...holders.slice(0, 3)]).toEqual([RED, BLUE, -1]);
    expect(holders[numbers.nothing]).toBe(-1);
    expect(holders).toHaveLength(width * height);
    expect(width * height).toBeGreaterThan(numbers.nothing);
  });

  it('marks land without a state so that nothing else looks like it', () => {
    // Premultiplied, no other pixel has more of a colour than its opacity, also once the veil has weakened both and rounded them.
    for (const veil of [0.45, 0.6, 1]) expect(Math.round(BARE[0] * veil)).toBeGreaterThan(Math.round(BARE[3] * veil) + 1);
    const { colours } = tables(info, { states, water: wet }, 5);
    const more = [...Array(numbers.nothing).keys()].filter((shape) => pixel(colours, shape).slice(0, 3).some((v) => v > pixel(colours, shape)[3]!));
    expect(more).toEqual([ISLAND]);
  });

  it('shows dated water in its time, and small lakes only near', () => {
    const shown = (entries: boolean[], tier: number) => {
      const { holders } = tables(info, { states: null, water: { ...wet, entries } }, tier);
      return [...holders.slice(numbers.lakes, numbers.marshes)].map((holder) => holder === 0);
    };
    // The dated lake, the small lake, the long river, the dated river.
    expect(shown([true, false], 1)).toEqual([true, false, true, false]);
    expect(shown([false, true], 1)).toEqual([false, false, true, true]);
    expect(shown([true, true], 5)).toEqual([true, true, true, true]);
    expect([10_000, 5_000, 3_000, 1_500, 1_000].map(waterTier)).toEqual([1, 2, 3, 4, 5]);
  });

  it('shows marshes in their time, from the second step of zoom on', () => {
    const entry = WORLD.marshes[0]!.w;
    const alpha = (there: boolean, tier: number) => {
      const entries = INDEX.water.map((_, i) => i === entry && there);
      return pixel(tables(info, { states: null, water: { ...wet, entries } }, tier).colours, numbers.marshes)[3];
    };
    expect([alpha(true, 1), alpha(true, 2), alpha(false, 2)]).toEqual([0, 102, 0]);
  });
});

describe('dashed treaty lines', () => {
  it('measures the distance along the line, so the dashes run on through its corners', () => {
    const numbers = dashSegments([{ inks: ['#ff0000', '#0000ff'], lines: [[[0, 0], [10, 0], [10, 5]]] }]);
    const size = 2 * VERTEX_FLOATS + 8;
    expect(numbers.length / size).toBe(15);
    const segment = (i: number) => [...numbers.slice(i * size, (i + 1) * size)];
    const [from, to] = [2 * VERTEX_FLOATS, 2 * VERTEX_FLOATS + 1];
    for (let i = 1; i < 15; i++) expect(segment(i)[from]).toBeCloseTo(segment(i - 1)[to]!, 6);
    expect((segment(14)[to]! * EARTH_RADIUS_M) / 1000).toBeCloseTo(1668, 0);
    expect(segment(0).slice(-6)).toEqual([1, 0, 0, 0, 0, 1]);
    [10, 5].forEach((degrees, i) => expect(segment(14)[VERTEX_FLOATS + i]! / RAD).toBeCloseTo(degrees, 6));
  });
});

describe('peoples', () => {
  const PEOPLES = read<People[]>('made-up-world/peoples.json');
  const peoples = new Peoples(PEOPLES);
  const names = (people: People[]) => people.map(({ name }) => name);

  it('lists a year\'s peoples with the widest first, and its migrations', () => {
    const at = (year: number) => names(peoples.at(year).marks.map(({ people }) => people));
    expect([-480, -479, 499, 500, 1499, 1500].map(at)).toEqual([
      [], ['Large people'], ['Large people'], ['Large people', 'Small people'], ['Large people', 'Small people'], [],
    ]);
    expect([999, 1000, 1099, 1100].map((year) => peoples.at(year).moving)).toEqual([[], ['Large people'], ['Large people'], []]);
    expect(peoples.at(1000)).toBe(peoples.at(1099));
  });

  it('finds the peoples around a place, the smallest first, and none in a hole', () => {
    const marks = peoples.at(1000).marks;
    expect(names(peoplesAround(marks, -40, -60))).toEqual(['Small people', 'Large people']);
    expect(names(peoplesAround(marks, -30, -40))).toEqual(['Large people']);
    expect(peoplesAround(marks, -48, -78)).toEqual([]);
    expect(peoplesAround(marks, 0, 0)).toEqual([]);
  });

  it('finds places on both sides of 180 degrees in an outline across it', () => {
    const ring: [number, number][] = [[170, -10], [-170, -10], [-170, 10], [170, 10]];
    const people = { ...PEOPLES[0]!, ranges: [{ period: [null, null] as [null, null], size: 1, rings: [ring] }] };
    const found = (lon: number) => peoplesAround(new Peoples([people]).at(0).marks, 0, lon).length;
    expect([175, -175, 165, -165, 0].map(found)).toEqual([1, 1, 0, 0, 0]);
  });

  it('leads a migration the shortest way over the globe, also across 180 degrees', () => {
    const path = overGlobe([[170, 0], [-170, 0]]);
    expect(path).toHaveLength(21);
    path.forEach(([lon, lat], i) => {
      expect(lon).toBeCloseTo(170 + i, 6);
      expect(lat).toBeCloseTo(0, 6);
    });
    // The way between two places on the same parallel runs nearer the pole.
    expect(Math.max(...overGlobe([[-60, 50], [0, 50]]).map(([, lat]) => lat))).toBeGreaterThan(53);
    expect(unwrap([[-175, 0], [178, 1], [-179, 2]])).toEqual([[-175, 0], [-182, 1], [-179, 2]]);

    const numbers = moveSegments([{ people: PEOPLES[0]!, path: [[170, 0], [-170, 0]], inferred: false }]);
    const size = 2 * VERTEX_FLOATS + 8;
    for (let i = 0; i < numbers.length; i += size) {
      const [from, to] = [numbers[i]! / RAD, numbers[i + VERTEX_FLOATS]! / RAD];
      expect(from).toBeGreaterThanOrEqual(-180.001);
      expect(from).toBeLessThanOrEqual(180.001);
      expect(to - from).toBeCloseTo(1, 3);
    }
  });

  it('tells migrations that are inferred from those that somebody wrote down', () => {
    const moved = (known_from?: KnownFrom[]) => {
      const [people] = PEOPLES;
      const { moves } = new Peoples([{ ...people!, moves: [{ period: [0, 10], path: [[0, 0], [5, 0]], known_from }] }]).at(5);
      return [moves[0]!.inferred, moveSegments(moves)[2 * VERTEX_FLOATS + 5]];
    };
    expect(moved()).toEqual([false, 0]);
    expect(moved(['archaeology', 'writing'])).toEqual([false, 0]);
    expect(moved(['genetics'])).toEqual([true, 1]);
  });

  it('has the migrations with their ink', () => {
    expect(peoples.at(1050).moves).toMatchObject([{ people: { name: 'Large people' }, path: [[-150, 0], [-110, 0]] }]);
  });
});
