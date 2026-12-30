import { gunzipSync } from 'node:zlib';
import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { halfFloats } from '../gl/half';
import { limitCamera, type View } from '../gl/view';
import { CITIES, cityUnder } from './cities';
import { eyeOver, patches, sees, toGlobe, toPlane } from './eye';
import { GROUNDS } from './grounds';
import { type CityIndex, cityNameIn, type Look, nameIn, phaseAt, populationAt, type Shape, shownIn, stageAt } from './model';
import { addLandmark, addLine } from './landmarks';
import { pushed } from './petersburg';
import { wings } from './roofs';
import { MATERIAL } from './materials';
import { cityNames } from './names';
import { CitySolids, runShows, standsIn, strips, WAY_STRIDE } from './shapes';
import { SOLID_STRIDE, Solids } from './solids';
import { bodies } from './teotihuacan';
import { BLOCK_STRIDE, blockShape, boxAround, inset, MOST_CORNERS, readBlocks, readTile, ROOF_STRIDE, STAND_STRIDE, TREE_STRIDE, WALL_STRIDE } from './tiles';

// The made-up town of the pipeline's tests (pipeline/tests/made_up_city.py).
const file = (path: string) => readFileSync(new URL(`../../../shared/gl-case/${path}`, import.meta.url));
const index = JSON.parse(file('rome/index.json').toString()) as CityIndex;
const port = JSON.parse(file('constantinople/index.json').toString()) as CityIndex;
const rome = CITIES[0]!;
const arena = index.landmarks[0]!;

const view = (more: Partial<View['camera']> = {}, projection: View['projection'] = 'globe'): View =>
  ({ camera: limitCamera({ lat: rome.lat, lon: rome.lon, height: 1000, tilt: 0, heading: 0, ...more }), projection, viewport: { width: 800, height: 600 } });

describe('places', () => {
  it('go to the city’s plane and back, as in the pipeline', () => {
    expect(toPlane(rome, arena.lat, arena.lon).map((v) => Math.abs(v))).toEqual([expect.closeTo(arena.at[0], 0), expect.closeTo(arena.at[1], 0)]);
    const [x, y] = toPlane(rome, rome.lat + 0.01, rome.lon + 0.01);
    expect([x, y]).toEqual([expect.closeTo(827.6, 0), expect.closeTo(1112, 0)]);
    const back = toGlobe(rome, x, y);
    expect([back.lat, back.lon]).toEqual([expect.closeTo(rome.lat + 0.01, 8), expect.closeTo(rome.lon + 0.01, 8)]);
  });

  it('belong to a city only from close by', () => {
    expect(cityUnder({ lat: 41.9, lon: 12.5, height: 5_000 })?.id).toBe('rome');
    expect(cityUnder({ lat: 41.9, lon: 12.5, height: 50_000 })).toBeNull();
    expect(cityUnder({ lat: 41.03, lon: 29, height: 5_000 })?.id).toBe('constantinople');
    expect(cityUnder({ lat: 51.48, lon: 0, height: 5_000 })?.id).toBe('london');
    expect(cityUnder({ lat: 46.5, lon: 8, height: 5_000 })).toBeNull();
    // Abusir is in reach of Cairo too, but nearer to Memphis, and the pyramids of Giza are Cairo's.
    expect(cityUnder({ lat: 29.8975, lon: 31.2034, height: 5_000 })?.id).toBe('memphis');
    expect(cityUnder({ lat: 29.9792, lon: 31.1342, height: 5_000 })?.id).toBe('cairo');
  });

  it('each have a ground of their own, and no ground is left without a city', () => {
    expect(Object.keys(GROUNDS).sort()).toEqual(CITIES.map(({ id }) => id).sort());
  });
});

describe('the eye', () => {
  it('is straight above, or behind and lower when the camera leans', () => {
    const close = (at: number[]) => at.map((v) => expect.closeTo(v, 0));
    expect(eyeOver(rome, view()).at).toEqual(close([0, 0, 1000]));
    expect(eyeOver(rome, { ...view({ tilt: 60 }), lift: 20 }).at).toEqual(close([0, -866, 520]));
    expect(eyeOver(rome, view({ tilt: 60, heading: 90 })).at).toEqual(close([-866, 0, 500]));
  });

  it('sees what lies ahead and not what lies behind it', () => {
    const eye = eyeOver(rome, view({ tilt: 70 }));
    expect(sees(eye, 0, 0, 0, 10)).toBe(true);
    expect(sees(eye, 0, -5000, 0, 100)).toBe(false);
    expect(sees(eye, 5000, 0, 0, 100)).toBe(false);
  });

  it('sees the ground under it on the flat map far north, where the map is twice as wide', () => {
    const north = { lat: 59.94, lon: 30.3 };
    const found = patches(eyeOver(north, view({ lat: north.lat, lon: north.lon, height: 2000 }, 'flat')), 13_000);
    expect(found.some(({ x, y, size }) => x <= 0 && 0 < x + size && y <= 0 && 0 < y + size)).toBe(true);
  });

  it('cuts the ground into squares that do not overlap, small ones near it', () => {
    const found = patches(eyeOver(rome, view({ height: 300, tilt: 70 })), index.half);
    const at = found.filter(({ x, y, size }) => x <= 1 && 1 < x + size && y <= 1 && 1 < y + size);
    expect(at).toHaveLength(1);
    expect(at[0]!.size).toBeLessThan(250);
    expect(Math.max(...found.map(({ size }) => size))).toBeGreaterThan(3000);
  });

  it('sees the ground of a gorge far below the height the city lies near', () => {
    const eye = eyeOver(rome, view({ height: 300, tilt: 0 }));
    const under = (found: { x: number; y: number; size: number }[]) => found.some(({ x, y, size }) => x <= 0 && 0 < x + size && y <= 0 && 0 < y + size);
    expect(under(patches(eye, index.half, 200, 1200))).toBe(false);
    expect(under(patches(eye, index.half, 200, 1200, () => 0))).toBe(true);
  });
});

describe('ramparts', () => {
  it('move a ring out or in by the same distance on every side, mitred at the corners', () => {
    const square: [number, number][] = [[0, 0], [10, 0], [10, 10], [0, 10]];
    expect(pushed(square, 2).map(([x, y]) => [x, y].map((v) => Math.round(v * 10) / 10))).toEqual([[-2, -2], [12, -2], [12, 12], [-2, 12]]);
    expect(pushed(square, -2).map(([x, y]) => [x, y].map((v) => Math.round(v * 10) / 10))).toEqual([[2, 2], [8, 2], [8, 8], [2, 8]]);
  });
});

describe('years', () => {
  it('choose a landmark’s phase and its name', () => {
    expect([79, 80, 1348, 1349, 2026].map((year) => phaseAt(arena, year)?.look ?? null)).toEqual([null, 'whole', 'whole', 'ruin', 'ruin']);
    expect([199, 200].map((year) => nameIn(arena, year))).toEqual(['First Arena', 'Great Arena']);
  });

  it('choose the stage', () => {
    expect([-100, -99, 79, 80, 2026].map((year) => stageAt(index.stages, year))).toEqual([-1, 0, 0, 1, 2]);
  });

  it('give the people: what the list says, between its years a range, and nothing before it', () => {
    expect(populationAt(index.population, -100)).toBeNull();
    expect(populationAt(index.population, 1950)).toMatchObject({ low: 5000, given: { kind: 'count' } });
    expect(populationAt(index.population, 2026)).toMatchObject({ low: 5000 });
    const between = populationAt([{ year: 0, low: 100, high: 100, kind: 'estimate' }, { year: 100, low: 10_000, high: 10_000, kind: 'estimate' }], 50)!;
    expect(between.low).toBeCloseTo(1000);
    expect(between.given).toBeNull();
  });

  it('choose the names, and the chosen landmark comes first at any height', () => {
    expect(cityNames(index, 50, null).map(({ text }) => text)).toEqual(['Flat Hill']);
    const names = cityNames(index, 100, 'arena');
    expect(names.map(({ text }) => text)).toEqual(['First Arena', 'Flat Hill']);
    expect(names[0]).toMatchObject({ id: 'arena', furthest: Infinity });
  });
});

describe('a city by the sea', () => {
  it('changes its name', () => {
    expect([-500, 329, 330, 1929, 1930].map((year) => cityNameIn(port, year))).toEqual(['Byzantium', 'Byzantium', 'Constantinople', 'Constantinople', 'Istanbul']);
    expect(cityNameIn(index, 100)).toBe('Rome');
  });

  it('draws a mosque under its dome, its minarets higher, and lesser ones without a name', () => {
    const city = new CitySolids(port);
    expect(city.runs.map(({ landmark, from }) => [landmark, from])).toEqual([['mosque', 1470], [null, 1600]]);
    const made = city.make(city.groups.map(({ key }) => key));
    const heights = (run: number) => made.flatMap(({ solids, pieces }) => pieces.filter((piece) => piece.run === run)
      .flatMap((piece) => Array.from({ length: piece.count }, (_, i) => new DataView(solids).getFloat32((piece.first + i) * SOLID_STRIDE + 8, true))));
    expect(Math.max(...heights(0))).toBeGreaterThan(10 + 70);
    expect(Math.max(...heights(0))).toBeLessThan(10 + 74);
    expect(Math.max(...heights(1))).toBeLessThan(10 + 31);
  });

  it('keeps the landmarks in groups by age, and makes a group again as it was', () => {
    const both: CityIndex = { ...port, landmarks: [...port.landmarks, ...index.landmarks] };
    const city = new CitySolids(both);
    const keys = city.groups.map(({ key }) => key);
    const once = city.make(keys);
    // Made again from the index, since the first making is let go.
    const again = city.make([...keys].reverse());
    expect(again.map(({ key, solids }) => [key, new Uint8Array(solids)])).toEqual(once.map(({ key, solids }) => [key, new Uint8Array(solids)]));
    const corners = once.flatMap((group) => Array.from({ length: group.solids.byteLength / SOLID_STRIDE }, (_, i) => {
      const view = new DataView(group.solids, i * SOLID_STRIDE + 32);
      return { group, from: view.getInt16(0, true), to: view.getInt16(2, true) };
    }));
    expect(corners.every(({ group, from, to }) => from >= group.from && to <= group.to)).toBe(true);
    // The arena whole and as a ruin lie in groups of their own, and the mosque in another.
    const groupOf = (year: number) => new Set(corners.filter((corner) => standsIn(year, corner)).map(({ group }) => group.key));
    expect(groupOf(100).size).toBe(1);
    expect([...groupOf(100)].some((key) => groupOf(1500).has(key))).toBe(false);
    for (const year of [100, 1400, 1500, 1700]) {
      const standing = corners.filter((corner) => standsIn(year, corner));
      expect(standing.length).toBeGreaterThan(0);
      // What stands in a year lies in the groups of that year.
      expect(standing.every(({ group }) => standsIn(year, group))).toBe(true);
    }
  });

  it('rounds heights to half floats as the GPU does', () => {
    const round = (Math as { f16round?: (value: number) => number }).f16round;
    const values = [0, -0, 1, -2.5, 0.1, 65504, 65520, 70000, 1e-5, 6.1e-5, 5.96e-8, 2e-8, 3000.7, -12.34, ...Array.from({ length: 2000 }, (_, i) => Math.sin(i) * 4000)];
    const halves = halfFloats(new Float32Array(values));
    const back = (h: number) => {
      const [sign, exponent, mantissa] = [h & 0x8000 ? -1 : 1, (h >> 10) & 31, h & 1023];
      if (exponent === 31) return mantissa ? NaN : sign * Infinity;
      return sign * (exponent === 0 ? mantissa * 2 ** -24 : (1 + mantissa / 1024) * 2 ** (exponent - 15));
    };
    expect([...halves.slice(0, 6)].map(back)).toEqual([0, -0, 1, -2.5, expect.closeTo(0.1, 4), 65504]);
    if (round) expect([...halves].map(back)).toEqual(values.map((value) => round(Math.fround(value))));
  });

  it('reads the number of houses of a tile beyond what one number holds', () => {
    const house = [1, 3, 0, 5, 0, 10, 50, 0, 0, 100, 500, 0, 0, 100, 0, 0, 100];
    const many = new Int16Array([1, 1, 0, 1, ...Array.from({ length: 32_769 }, () => house).flat()]);
    const { groups } = readTile(many.buffer);
    expect(groups.reduce((sum, g) => sum + g.walls.byteLength / WALL_STRIDE, 0)).toBe(32_769 * 3);
    // Three roof corners a house: more than 16-bit indices reach, so in two groups of the same age.
    expect(groups.map((g) => [g.roofs.byteLength / ROOF_STRIDE, g.from, g.to])).toEqual([[MOST_CORNERS - 1, 100, 500], [32_769 * 3 - MOST_CORNERS + 1, 100, 500]]);
    expect(readBlocks(many.buffer).groups[0]!.blocks.byteLength / BLOCK_STRIDE).toBe(32_769);
  });
});

describe('shapes', () => {
  const all = index.tiles.map(({ path }) => {
    const bytes = gunzipSync(file(path));
    return readTile(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer);
  });

  it('moves every side of a ring inwards', () => {
    expect(inset([[0, 0], [20, 0], [20, 10], [0, 10]], 2)).toEqual([[2, 2], [18, 2], [18, 8], [2, 8]]);
  });

  it('reads the houses of both ages from the pipeline’s tiles', () => {
    const groups = all.flatMap((tile) => tile.groups);
    const walls = (to: number) => groups.filter((g) => g.to === to).reduce((sum, g) => sum + g.walls.byteLength / WALL_STRIDE, 0);
    // 49 houses with four walls each, until the year 500 and from 1950 until now.
    expect([walls(500), walls(9999)]).toEqual([196, 196]);
    for (const { roofs, corners } of groups) expect(Math.max(...corners)).toBeLessThan(roofs.byteLength / ROOF_STRIDE);
    expect(all.reduce((sum, tile) => sum + tile.trees.byteLength / TREE_STRIDE, 0)).toBe(1);
  });

  it('gives the three corners of every roof triangle the same values: seed, colour, material and normal', () => {
    // The shaders interpolate them, so they must not differ between corners (HEADER in gl/shaders.ts).
    const flat = (roofs: ArrayBuffer, corner: number) => {
      const bytes = new Uint8Array(roofs, corner * ROOF_STRIDE, ROOF_STRIDE);
      return [bytes[6], bytes[7], ...bytes.subarray(12, 19)].join();
    };
    let triangles = 0;
    for (const { roofs, corners } of all.flatMap((tile) => tile.groups)) {
      for (let i = 0; i < corners.length; i += 3, triangles++) {
        expect(new Set([0, 1, 2].map((k) => flat(roofs, corners[i + k]!))).size).toBe(1);
      }
    }
    expect(triangles).toBeGreaterThan(100);
  });

  it('slopes a steep roof of zinc around the house and its yard, with a flat top at one height', () => {
    const ring = (low: number, high: number) => [low, low, high, low, high, high, low, high];
    // 20 by 20 metres with a yard of 4 by 4, eaves at 15 metres, and a roof 3.6 metres high.
    const hole = [80, 80, 80, 120, 120, 120, 120, 80];
    const tile = new Int16Array([1, 1, 0, 0, 22 + (3 << 8), 4, 1, 3, -15, 0, 150, 36, 20, 1870, 9999, 4, ...ring(0, 200), ...hole]);
    const { walls, roofs } = readTile(tile.buffer).groups[0]!;
    expect(walls.byteLength / WALL_STRIDE).toBe(8);
    const view = new DataView(roofs);
    const corners = Array.from({ length: roofs.byteLength / ROOF_STRIDE }, (_, i) => ({ z: view.getInt16(i * ROOF_STRIDE + 4, true), material: view.getUint8(i * ROOF_STRIDE + 15), over: view.getInt8(i * ROOF_STRIDE + 19) }));
    // Eight slopes of four corners each, and the top.
    expect(corners).toHaveLength(8 * 4 + 8);
    expect(new Set(corners.map(({ z }) => z))).toEqual(new Set([150, 186]));
    expect(corners.every(({ z, material, over }) => material === MATERIAL.zinc && over === z - 150)).toBe(true);
  });

  it('draws a gable along the longer sides for the gabled styles, and a hip for the others', () => {
    // 8 by 16 metres, longer from south to north, eaves at 4 metres, and a roof 3.5 metres high and 3.9 deep.
    const ring = [0, 0, 80, 0, 80, 160, 0, 160];
    const house = (style: number) => new Int16Array([1, 1, 0, 0, style + (1 << 8), 4, 0, 5, -15, 0, 40, 35, 39, 1600, 9999, ...ring]).buffer;
    // The numbers of swedish_red and falu in buildings.KINDS.
    const [gabled, hipped] = [71, 62];
    const { walls, roofs } = readTile(house(gabled)).groups[0]!;
    const view = new DataView(roofs);
    const corners = Array.from({ length: roofs.byteLength / ROOF_STRIDE }, (_, i) => [0, 2, 4].map((k) => view.getInt16(i * ROOF_STRIDE + k, true)));
    // Two slopes, whose ridge runs from the middle of the south side to the middle of the north side at 7.5 metres.
    expect(corners).toHaveLength(8);
    expect(corners.filter(([, , z]) => z === 75).map(([x, y]) => [x, y]).sort()).toEqual([[40, 0], [40, 0], [40, 160], [40, 160]]);
    // Four walls up to the eaves, and the two gables over the shorter sides, which carry the rise in their last byte.
    const wallView = new DataView(walls);
    const gables = Array.from({ length: walls.byteLength / WALL_STRIDE }, (_, i) => i).filter((i) => wallView.getUint8(i * WALL_STRIDE + 23) > 0);
    expect([walls.byteLength / WALL_STRIDE, gables.length]).toEqual([6, 2]);
    for (const i of gables) {
      expect(wallView.getUint8(i * WALL_STRIDE + 23)).toBe(35);
      expect(wallView.getInt16(i * WALL_STRIDE + 2, true)).toBe(wallView.getInt16(i * WALL_STRIDE + 6, true));
    }
    // Far away the block marks the gable with a negative slope.
    const slopeOf = (file: ArrayBuffer) => new DataView(readBlocks(file).groups[0]!.blocks).getInt16(14, true);
    expect(slopeOf(house(gabled))).toBe(-39);
    // The same house of an older style keeps its hip: four slopes and no gables.
    const hip = readTile(house(hipped)).groups[0]!;
    expect([hip.walls.byteLength / WALL_STRIDE, hip.roofs.byteLength / ROOF_STRIDE]).toEqual([4, 16]);
    expect(slopeOf(house(hipped))).toBe(39);
  });

  it('ends the gables of some Flemish houses in steps, each narrower than the one below', () => {
    // The same house as above, in the style flemish of buildings.KINDS. The seed decides whether it has steps.
    const house = (seed: number) => new Int16Array([1, 1, 0, 0, 77 + (1 << 8), 4, 0, seed, -15, 0, 40, 35, 39, 1600, 9999, 0, 0, 80, 0, 80, 160, 0, 160]).buffer;
    const count = (seed: number) => readTile(house(seed)).groups[0]!.walls.byteLength / WALL_STRIDE;
    expect([count(3), count(0)]).toEqual([6, 14]);
    const view = new DataView(readTile(house(0)).groups[0]!.walls);
    const steps = Array.from({ length: 5 }, (_, i) => (4 + i) * WALL_STRIDE).map((at) => [Math.abs(view.getInt16(at, true) - view.getInt16(at + 4, true)), view.getInt16(at + 8, true), view.getInt16(at + 10, true)]);
    expect(steps).toEqual([[80, 40, 47], [64, 47, 54], [48, 54, 61], [32, 61, 68], [16, 68, 80]]);
  });

  const highest = (shape: CityIndex['landmarks'][number]['shape'], look: Look = 'whole') => {
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 30], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
    const view = new DataView(out.done());
    return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 30;
  };

  it('builds every landmark of a city’s content in every phase, about as high as the pipeline says', () => {
    // The pipeline passes the recipes on unread, so one that is written wrong would stop the whole city here. The pipeline's
    // tests write these files (pipeline/tests/test_thebes.py).
    const folder = new URL('../../../shared/city-shapes/', import.meta.url);
    const wrong: string[] = [];
    for (const name of readdirSync(folder)) {
      for (const landmark of JSON.parse(readFileSync(new URL(name, folder)).toString()) as (Parameters<typeof addLandmark>[1] & { id: string; top: number })[]) {
        for (const phase of landmark.phases) {
          const out = new Solids();
          addLandmark(out, { ...landmark, at: [0, 0, 0], phases: [phase] });
          const view = new DataView(out.done());
          const corners = Array.from({ length: out.count }, (_, i) => [0, 1, 2].map((k) => view.getFloat32(i * SOLID_STRIDE + 4 * k, true)));
          const high = Math.max(...corners.map((corner) => corner[2]!));
          const sound = corners.length > 0 && corners.every((corner) => corner.every((v) => Math.abs(v) < 1500));
          if (!sound || high > landmark.top * 1.35 + 4) wrong.push(`${name} ${landmark.id} from ${phase.from}: ${corners.length} corners, ${high.toFixed(1)} m high, not ${landmark.top}`);
        }
      }
    }
    expect(wrong).toEqual([]);
  });

  it('builds a cathedral up to its spire, and a tower of iron on four legs', () => {
    const church: Parameters<typeof highest>[0] = { kind: 'cathedral', width: 41, depth: 128, height: 43, transept: 48, towers: [69, 69], spire: 96 };
    expect(highest(church)).toBeCloseTo(96, 0);
    expect(highest({ ...church, burned: true } as typeof church)).toBeLessThan(80);
    expect(highest({ kind: 'lattice', side: 125, height: 330 })).toBeCloseTo(330, 0);
  });

  it('builds the belfry of Bruges as high as it was in each age, and a church up to its tower', () => {
    const belfry = { kind: 'halletoren', width: 43, depth: 86, height: 19, side: 14 } as const;
    expect(highest({ ...belfry, top: 83 })).toBeCloseTo(83, 0);
    expect(highest({ ...belfry, top: 60, built: 'wood' })).toBeCloseTo(60, 0);
    const church = { kind: 'kerk', width: 20, depth: 60, height: 14 } as const;
    expect(highest(church)).toBeLessThan(40);
    expect(highest({ kind: 'staakmolen', width: 5, depth: 6, height: 14 })).toBeGreaterThan(13);
  });

  it('builds the monuments of Bukhara as high as their recipes say, and the walls of the Ark down to the city below', () => {
    expect(highest({ kind: 'kalon', diameter: 9, narrow: 6, height: 45.6 })).toBeCloseTo(45.6, 1);
    expect(highest({ kind: 'samanid', width: 10.8, depth: 10.8, wall: 8.2, height: 11.5 })).toBeCloseTo(11.5, 1);
    expect(highest({ kind: 'chorminor', width: 13, depth: 11, wall: 9, height: 17 })).toBeCloseTo(17, 1);
    const dome = { kind: 'toqi', width: 48, depth: 44, height: 7, dome: 15, top: 19 } as const;
    expect(highest(dome)).toBeGreaterThan(18.9);
    expect(highest(dome)).toBeLessThan(21);
    const wall: Shape = { kind: 'ark', drop: 19, height: 2.5, trace: [[-60, -40], [60, -40], [60, 40], [-60, 40]] };
    expect(highest(wall)).toBeCloseTo(3.8, 1);
    const out = new Solids();
    // The trace runs east and north of its place whatever the turn.
    addLandmark(out, { at: [0, 0, 30], turn: 90, shape: wall, phases: [{ from: 0, to: 1, look: 'whole' }] });
    const view = new DataView(out.done());
    const at = (i: number, k: number) => view.getFloat32(i * SOLID_STRIDE + 4 * k, true);
    const all = Array.from({ length: out.count }, (_, i) => i);
    expect(Math.min(...all.map((i) => at(i, 2)))).toBeCloseTo(11, 1);
    expect(Math.max(...all.map((i) => Math.abs(at(i, 1))))).toBeLessThan(50);
  });

  it('lets the sides of a joined bank meet at its bends, and leaves other banks as they were', () => {
    const line = { kind: 'wall', name: 'Rampart', from: 0, to: 1, width: 60, height: 20, surface: 'loess', points: [[0, 0, -1.5, 20], [0, 200, -1.5, 20], [200, 200, -1.5, 20]] } as const;
    const outer = (joined?: boolean) => {
      const out = new Solids();
      addLine(out, { ...line, points: line.points.map((p) => [...p] as [number, number, number, number]), ...(joined ? { joined } : {}) });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => [0, 1].map((k) => view.getFloat32(i * SOLID_STRIDE + 4 * k, true)));
    };
    const corner = ([x, y]: number[]) => Math.hypot(x! + 30, y! - 230) < 0.1;
    expect(outer(true).some(corner)).toBe(true);
    expect(outer().some(corner)).toBe(false);
  });

  it('builds the manors, the tomb of Sanjar, the ice houses and the tents of Merv as high as their recipes say', () => {
    const koshk: Shape = { kind: 'koshk', width: 36, depth: 46, height: 16, base: 2, ribs: [18, 22] };
    expect(highest(koshk)).toBeGreaterThan(15.9);
    expect(highest(koshk)).toBeLessThan(18);
    expect(highest(koshk, 'ruin')).toBeLessThan(16);
    const tomb = { kind: 'sanjar', side: 27, wall: 14, height: 38, dome: 18 } as const;
    expect(highest(tomb)).toBeCloseTo(38, 0);
    expect(highest({ kind: 'icehouse', diameter: 20, height: 11 })).toBeCloseTo(11, 0);
    expect(highest({ kind: 'portals', width: 22, depth: 5, height: 12, count: 2 })).toBeCloseTo(12, 0);
    expect(highest({ kind: 'yurts', radius: 100, count: 9, height: 3 })).toBeCloseTo(3, 0);
  });

  it('builds the citadel of Herat down to the street and its minarets as high as they stood, whole or as stumps', () => {
    expect(highest({ kind: 'manar', diameter: 9.5, narrow: 6, height: 70 })).toBeCloseTo(70, 1);
    const stump: Shape = { kind: 'manar', diameter: 8.5, narrow: 7.7, height: 12 };
    const top = (shape: Shape, look: 'whole' | 'ruin') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 90, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      const rows = Array.from({ length: out.count }, (_, i) => [0, 1, 2].map((k) => view.getFloat32(i * SOLID_STRIDE + 4 * k, true)));
      return { high: Math.max(...rows.map((r) => r[2]!)) - 30, low: Math.min(...rows.map((r) => r[2]!)) - 30, north: Math.max(...rows.map((r) => Math.abs(r[1]!))) };
    };
    expect(top(stump, 'ruin').high).toBeLessThan(15);
    const arg: Shape = { kind: 'arg', drop: 14, height: 5, trace: [[-60, -40], [60, -40], [60, 40], [-60, 40]], towers: [[-60, -40, 12, 9], [60, 40, 12, 9]] };
    const whole = top(arg, 'whole');
    expect(whole.high).toBeCloseTo(10.2, 1);
    expect(whole.low).toBeCloseTo(-14, 1);
    // The trace runs east and north of its place whatever the turn.
    expect(whole.north).toBeLessThan(50);
    expect(top(arg, 'ruin').high).toBeLessThan(whole.high);
  });

  it("builds Aleppo's citadel gate from the moat to the hall over it, its storeyed minaret, and its markets, whole or fallen", () => {
    const heights = (shape: Shape, look: 'whole' | 'early' | 'ruin') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 180, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      const rows = Array.from({ length: out.count }, (_, i) => [0, 1, 2].map((k) => view.getFloat32(i * SOLID_STRIDE + 4 * k, true)));
      return { high: Math.max(...rows.map((r) => r[2]!)) - 30, low: Math.min(...rows.map((r) => r[2]!)) - 30, far: Math.max(...rows.map((r) => r[1]!)) };
    };
    const gate: Shape = { kind: 'citadelgate', width: 17, depth: 13, height: 20, bridge: [62, 7, 24], block: [32, 24, 57] };
    const whole = heights(gate, 'whole');
    expect(whole.high).toBeCloseTo(58.5, 1);
    // The bridge stands in the moat, and its front looks south, so the gate block lies to the north of the tower.
    expect(whole.low).toBeLessThan(-10);
    expect(whole.far).toBeGreaterThan(85);
    expect(heights(gate, 'ruin').high).toBeLessThan(45);
    const minaret: Shape = { kind: 'storeyed', side: 5, height: 45 };
    expect(heights(minaret, 'whole').high).toBeCloseTo(46.4, 1);
    expect(heights({ ...minaret, built: 0.5 }, 'early').high).toBeLessThan(27);
    expect(heights(minaret, 'ruin').high).toBeLessThan(6);
    const lane: Shape = { kind: 'bazaar', stone: true, width: 8, height: 8, path: [[-40, 0], [0, 0], [40, 5]] };
    expect(heights(lane, 'ruin').high).toBeLessThan(heights(lane, 'whole').high - 2);
  });

  it('puts the spire of Mandalay over its hall, and leaves a floor or walls where it burned', () => {
    const hall: Shape = { kind: 'pyatthat', width: 40, depth: 30, height: 44, tiers: 7, base: 2, wall: 6, roofs: 3, side: 12, colour: 'teak' };
    expect(highest(hall)).toBeCloseTo(44, 0);
    expect(highest(hall, 'floor')).toBeLessThan(3);
    expect(highest({ ...hall, colour: 'white', flat: true }, 'ruin')).toBeLessThan(12);
  });

  it('draws the basilica, the arch, the gates and the mound of Volubilis at their heights, and leaves less of them as ruins', () => {
    const basilica: Shape = { kind: 'volubilitan', form: 'basilica', width: 42, depth: 22, height: 15 };
    expect(highest(basilica)).toBeGreaterThan(14.5);
    expect(highest(basilica)).toBeLessThan(18);
    expect(highest(basilica, 'floor')).toBeLessThan(highest(basilica) - 1);
    const arch: Shape = { kind: 'volubilitan', form: 'arch', width: 19, depth: 4.4, height: 9.5 };
    expect(highest(arch)).toBeGreaterThan(highest(arch, 'ruin'));
    for (const form of ['gate', 'yard', 'arcade'] as const) {
      const shape: Shape = { kind: 'volubilitan', form, width: 20, depth: 12, height: 6 };
      expect(highest(shape), form).toBeGreaterThan(5.5);
      expect(highest(shape), form).toBeLessThan(9);
      expect(highest(shape, 'floor'), form).toBeLessThan(highest(shape));
    }
    expect(highest({ kind: 'volubilitan', form: 'mound', width: 52, depth: 40, height: 6 })).toBeCloseTo(6, 0);
  });

  it('draws the slabs, the great pagodas, the lions and the teak bridge at their heights', () => {
    expect(highest({ kind: 'stelae', width: 100, depth: 100, height: 4, pitch: 6, hole: 40 })).toBeCloseTo(4, 1);
    expect(highest({ kind: 'kaunghmu', diameter: 87, height: 46 })).toBeCloseTo(46, 0);
    expect(highest({ kind: 'meru', diameter: 60, height: 30 })).toBeCloseTo(30, 0);
    expect(highest({ kind: 'pahto', side: 72, height: 50 })).toBeCloseTo(50, 0);
    expect(highest({ kind: 'turrets', towers: [[0, 0, 8, 20], [100, 0, 10, 28]], foot: 7 })).toBeCloseTo(28, 0);
    // The roofs of its pavilions are the highest part of the bridge.
    expect(highest({ kind: 'teak', path: [[0, 0], [600, 0], [900, 100]], width: 2.4, height: 5.5 })).toBeCloseTo(9.5, 0);
    expect(highest({ kind: 'chinthe', height: 29, gap: 60 }, 'ruin')).toBeLessThan(20);
  });

  it('cuts the fronts of Petra into cliffs that are higher than they are, and leaves the walls of its temples as high as they stand', () => {
    const front = (style: 'treasury' | 'monastery' | 'steps', width: number, height: number): Shape => ({ kind: 'rockcut', width: width + 30, depth: 24, height: height + 12, facade: [width, height], style });
    for (const shape of [front('treasury', 25, 39), front('monastery', 48, 47), front('steps', 9, 14)]) {
      const high = highest(shape);
      expect(high).toBeGreaterThan(shape.kind === 'rockcut' ? shape.facade[1] : 0);
      expect(high).toBeLessThan(75);
    }
    const temple: Shape = { kind: 'nabtemple', width: 32, depth: 32, height: 23, podium: 3, columns: 4 };
    expect(highest(temple)).toBeGreaterThan(22);
    expect(highest({ ...temple, stands: 0.9 }, 'ruin')).toBeGreaterThan(highest({ ...temple, stands: 0.2 }, 'ruin'));
    const street: Shape = { kind: 'colonnades', length: 220, width: 6, height: 6.5, spacing: 5, shops: 6, standing: 0.2 };
    expect(highest(street)).toBeGreaterThan(6);
  });

  it('draws the baked brick buildings, wells and stupa of Mohenjo-daro at their heights, and low walls where they are dug', () => {
    const house: Shape = { kind: 'harappan', width: 26, depth: 30, height: 7, court: [10, 10], upper: 1 };
    const bath: Shape = { kind: 'harappan', width: 32, depth: 54, height: 7.5, plinth: 2, court: [15, 23], pool: [7, 12, 2.4] };
    for (const shape of [house, bath, { ...house, court: undefined }, { kind: 'harappan', width: 27, depth: 27, height: 7, piers: [5, 4] }, { kind: 'harappan', width: 50, depth: 27, height: 7, blocks: [9, 3] }, { kind: 'harappan', width: 20, depth: 8, height: 7, gate: 5 }] as Shape[]) {
      expect(highest(shape)).toBeGreaterThanOrEqual(7);
      expect(highest(shape)).toBeLessThan(7.6);
      if (!('gate' in shape)) expect(highest(shape, 'floor')).toBeLessThan(4.6);
      expect(highest(shape, 'grass')).toBeCloseTo(1, 1);
    }
    expect(highest({ kind: 'khuhi', diameter: 1.7, height: 5 })).toBeCloseTo(5, 1);
    const stupa: Shape = { kind: 'thul', width: 15, depth: 22.5, plinth: 6, diameter: 10.2, height: 17 };
    expect(highest(stupa)).toBeCloseTo(17, 0);
    // Only a stump of its drum is left on the plinth.
    expect(highest(stupa, 'floor')).toBeCloseTo(8.5, 1);
    expect(highest(stupa, 'grass')).toBeLessThan(8.5);
  });

  it('builds the temples and palaces of Tikal as high as they were, and leaves mounds under the forest', () => {
    const temple: Shape = { kind: 'peten', width: 34, depth: 30, height: 30.5, tiers: 9, top: 0.44, shrine: 6.5, comb: 10, stair: 9 };
    expect(highest(temple)).toBeCloseTo(47, 0);
    expect(highest(temple, 'ruin')).toBeGreaterThan(40);
    expect(highest(temple, 'ruin')).toBeLessThan(47);
    // Without a shrine a mound is lower than the pyramid was.
    const bare: Shape = { kind: 'peten', width: 60, depth: 60, height: 18, radial: true };
    expect(highest(bare)).toBeCloseTo(18, 0);
    expect(highest(bare, 'grass')).toBeLessThan(17);
    expect(highest({ kind: 'vaulted', width: 38, depth: 11, height: 9, storeys: 2, base: 1.5 })).toBeCloseTo(10.5, 0);
    expect(highest({ kind: 'vaulted', width: 38, depth: 11, height: 9, storeys: 2, base: 1.5 }, 'ruin')).toBeLessThan(10);
    expect(highest({ kind: 'twins', width: 140, depth: 118, side: 25, height: 11 })).toBeCloseTo(11.6, 0);
    expect(highest({ kind: 'ballcourt', length: 38, width: 26, height: 4 }, 'grass')).toBeLessThan(3.5);
    expect(highest({ kind: 'platform', width: 46, depth: 40, height: 2.5 })).toBeCloseTo(2.5, 0);
    expect(highest({ kind: 'estelas', width: 3, depth: 4, count: 1, spacing: 3, height: 3 })).toBeLessThan(4);
  });

  it('builds the broad temples, the galleries and the tower of Palenque as high as they were', () => {
    const temple: Shape = { kind: 'mansard', width: 56, depth: 42.5, height: 27.2, tiers: 8, top: [29, 15], back: 8, temple: [25.5, 10.5, 8.4], doors: 5, comb: 3, stair: 9.5, kept: true };
    expect(highest(temple)).toBeCloseTo(38.6, 0);
    // Its vaults never fell, so it stands as high under the forest and as a ruin.
    expect(highest(temple, 'grass')).toBeCloseTo(38.6, 0);
    expect(highest(temple, 'ruin')).toBeCloseTo(38.6, 0);
    // Another temple has only the feet of its walls left, and is a mound under the trees.
    const fallen: Shape = { kind: 'mansard', width: 24, depth: 20, height: 9, temple: [15, 7, 6], comb: 1.8 };
    expect(highest(fallen)).toBeCloseTo(16.8, 0);
    expect(highest(fallen, 'ruin')).toBeLessThan(12.5);
    expect(highest(fallen, 'grass')).toBeLessThan(13);
    expect(highest({ kind: 'casa', width: 28, depth: 8.5, height: 6, lift: 8, base: 0.6, colour: 'white', kept: true })).toBeCloseTo(14.6, 0);
    expect(highest({ kind: 'casa', width: 34, depth: 26, height: 4.6, base: 1.5, court: true })).toBeCloseTo(6.1, 0);
    expect(highest({ kind: 'basamento', width: 73, depth: 97, height: 8, stair: 40, left: 44 })).toBeCloseTo(8, 0);
    const tower: Shape = { kind: 'torre', side: 7.2, height: 16, storeys: 3, lift: 8 };
    expect(highest(tower)).toBeCloseTo(24, 0);
    expect(highest({ ...tower, open: true }, 'grass')).toBeLessThan(23);
    expect(highest({ kind: 'conduit', length: 58, width: 4.4, height: 1.1, fallen: 1 }, 'ruin')).toBeLessThan(1.1);
    expect(highest({ kind: 'corbel', width: 10, length: 10, height: 3, span: 2.4 })).toBeCloseTo(3, 0);
  });

  it('turns every sloping face of Palenque to the outside', () => {
    const shapes: Shape[] = [
      { kind: 'mansard', width: 30, depth: 24, height: 12, tiers: 5, back: 4, temple: [20, 8, 6.5], comb: 2 },
      { kind: 'basamento', width: 73, depth: 97, height: 8, stair: 40, left: 44, right: 16, rear: 12 },
      { kind: 'casa', width: 27, depth: 9, height: 6, base: 2, both: true },
      { kind: 'casa', width: 34, depth: 26, height: 4.6, base: 1.5, court: true },
    ];
    for (const shape of shapes) {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      const view = new DataView(out.done());
      const corner = (i: number) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)) as [number, number, number];
      let slopes = 0;
      for (let i = 0; i + 2 < out.count; i += 3) {
        const [a, b, c] = [corner(i), corner(i + 1), corner(i + 2)];
        const [u, v] = [b.map((n, k) => n - a[k]!), c.map((n, k) => n - a[k]!)] as [number[], number[]];
        const up = u[0]! * v[1]! - u[1]! * v[0]!;
        const size = Math.hypot(u[1]! * v[2]! - u[2]! * v[1]!, u[2]! * v[0]! - u[0]! * v[2]!, up);
        if (size > 1 && Math.abs(up) / size > 0.05 && Math.abs(up) / size < 0.99) {
          slopes += 1;
          expect(up, shape.kind).toBeGreaterThan(0);
        }
      }
      expect(slopes, shape.kind).toBeGreaterThan(4);
    }
  });

  it('builds the pyramids, halls and courts of El Tajín as high as they were', () => {
    const niches: Shape = { kind: 'tajin', form: 'pyramid', width: 35.5, depth: 35.5, height: 15, tiers: 6, summit: [7.8, 7.8], niches: 1.57, stair: 7.4, blocks: 5, temple: [7, 7, 3.6], kept: true };
    expect(highest(niches)).toBeGreaterThan(18);
    expect(highest(niches)).toBeLessThan(20);
    // Its temple is gone, and so are the walls of the halls of Tajín Chico.
    expect(highest(niches, 'ruin')).toBeLessThan(highest(niches) - 1);
    const hall: Shape = { kind: 'tajin', form: 'pyramid', width: 29, depth: 23.4, height: 4.5, tiers: 3, summit: [23, 17], niches: 1.9, stair: 15, hall: [21, 13, 4.4], piers: 5, colour: 'fret' };
    expect(highest(hall)).toBeGreaterThan(8.5);
    expect(highest(hall, 'ruin')).toBeLessThan(highest(hall));
    expect(highest({ kind: 'tajin', form: 'court', width: 18, depth: 60, height: 2.2, alley: 10.5, panels: 6 })).toBeCloseTo(2.2, 0);
    expect(highest({ kind: 'tajin', form: 'volador', width: 16, depth: 16, height: 30 })).toBeGreaterThan(30);
  });

  it('builds Chichen Itza as high as it was, and leaves bare stone and mounds after it', () => {
    const castillo: Shape = { kind: 'kukulkan', width: 55.3, height: 24, tiers: 9, top: 0.36, temple: 6, stair: 9 };
    expect(highest(castillo)).toBeCloseTo(30.9, 0);
    expect(highest(castillo, 'grass')).toBeLessThan(30);
    // The first form has no temple yet.
    expect(highest(castillo, 'early')).toBeLessThan(26);
    const court: Shape = { kind: 'pelota', length: 168, width: 70, height: 8, wall: 95, alley: 36 };
    for (const look of ['whole', 'ruin'] as const) expect(highest(court, look)).toBeCloseTo(8, 1);
    const hall: Shape = { kind: 'hypostyle', width: 76, depth: 9, height: 5.5, rows: 2, base: 2, patio: [28, 28] };
    expect(highest(hall, 'ruin')).toBeLessThan(highest(hall));
    expect(highest({ kind: 'dais', width: 14, depth: 56, height: 1.5, flights: 1, skulls: true })).toBeCloseTo(4.7, 0);
    // The rack is of wood and is gone from the ruin.
    expect(highest({ kind: 'dais', width: 14, depth: 56, height: 1.5, flights: 1, skulls: true }, 'ruin')).toBeCloseTo(1.5, 0);
    expect(highest({ kind: 'caracol', width: 67, depth: 52, base: 6, upper: [28, 25, 3.8], diameter: 12, height: 22 })).toBeCloseTo(22, 0);
    expect(highest({ kind: 'puuc', width: 8, depth: 4.6, height: 6, doors: 1, base: 0.5, masks: true, comb: 3 })).toBeCloseTo(9.5, 0);
    const warriors: Shape = { kind: 'guerreros', width: 40, depth: 38, height: 11.5, temple: [25, 21, 6], porch: [44, 13] };
    expect(highest(warriors)).toBeGreaterThan(17);
    expect(highest(warriors, 'ruin')).toBeLessThan(16);
  });

  it('gives the temples and pagodas of Bagan their heights, and breaks the points of ruins', () => {
    const temple: Shape = { kind: 'gu', width: 50, depth: 50, height: 61.3, storeys: 2, porches: 4, porch: 12, even: false, surface: 'white' };
    expect(highest(temple)).toBeCloseTo(61.3, 0);
    expect(highest(temple, 'ruin')).toBeLessThan(55);
    expect(highest({ ...temple, tower: 'stupa', gilded: true })).toBeCloseTo(61.3, 0);
    // Without a tower only the walls are left of its height.
    expect(highest({ kind: 'gu', width: 20, depth: 16, height: 8, body: 6, terraces: 1, tower: 'none' })).toBeLessThan(8.1);
    // A ruin without a tower has no roof, and a gate leaves its road open.
    const monastery: Shape = { kind: 'gu', width: 24, depth: 20, height: 8, body: 6, terraces: 1, tower: 'none' };
    expect(highest(monastery, 'ruin')).toBeLessThan(6);
    const gate: Shape = { kind: 'gu', width: 18, depth: 9, height: 9, passage: 5 };
    expect(highest(gate)).toBeCloseTo(9, 0);
    expect(highest(gate, 'ruin')).toBeLessThan(8.5);
    const pagoda: Shape = { kind: 'zedi', base: 54, height: 38, sides: 5, surface: 'gold' };
    expect(highest(pagoda)).toBeCloseTo(38, 0);
    expect(highest(pagoda, 'ruin')).toBeLessThan(32);
    for (const form of ['bell', 'bulb', 'dome', 'gourd'] as const) expect(highest({ kind: 'zedi', base: 9, height: 14, terraces: 1, form, round: 0.85 })).toBeCloseTo(14, 0);
    expect(highest(pagoda, 'floor')).toBeLessThan(21);
  });

  it('builds Monte Albán with stairs, sunken courts and a sail', () => {
    const temple: Shape = { kind: 'zapotec', width: 40, depth: 30, height: 8, tiers: 2, temple: [16, 10, 5] };
    expect(highest(temple)).toBeGreaterThan(12.5);
    expect(highest(temple, 'ruin')).toBeLessThan(highest(temple));
    // A building on a great platform stands as much higher as the platform is high.
    expect(highest({ ...temple, lift: 12 })).toBeCloseTo(highest(temple) + 12, 1);
    const north: Shape = { kind: 'sunkcourt', width: 180, depth: 190, height: 12, patio: [54, 54], deep: 4, stair: 38, columns: 6 };
    expect(highest(north)).toBeGreaterThan(12);
    expect(highest(north, 'ruin')).toBeLessThan(highest(north));
    expect(highest({ kind: 'arrowhead', width: 40, depth: 34, height: 9, temple: [14, 9, 4] })).toBeGreaterThan(12);
    const theatre: Shape = { kind: 'velaria', diameter: 110, height: 14, stage: [30, 20, 3] };
    expect(highest({ ...theatre, sail: 30 })).toBeGreaterThan(highest(theatre));
    expect(highest({ kind: 'ahuehuete', diameter: 44, height: 35, trunk: 12 })).toBeCloseTo(35, -1);
  });

  it('builds the great pyramid of Calakmul as high as its highest temple in every age', () => {
    const tops: Extract<Shape, { kind: 'triada' }>['tops'] = [{ at: [0, -22], size: [52, 40, 15], shrine: 5 }, { at: [-28, 20], size: [20, 20, 7], turn: 90, shrine: 3.5 }];
    const pyramid: Shape = { kind: 'triada', width: 122, depth: 130, height: 30, tiers: 5, flights: 3, tops };
    expect(highest(pyramid)).toBeCloseTo(50, 0);
    expect(highest(pyramid, 'ruin')).toBeLessThan(50);
    expect(highest(pyramid, 'grass')).toBeGreaterThan(40);
    // The masks lean on its front and do not rise over it.
    expect(highest({ ...pyramid, masks: 3 })).toBeCloseTo(50, 0);
    // A house on a wide terrace stands as high as one on a narrow one.
    const house: Shape = { kind: 'vaulted', width: 24, depth: 8, height: 5, base: 5 };
    expect(highest({ ...house, terrace: [40, 22] })).toBeCloseTo(highest(house), 1);
  });

  it('builds Uxmal as high as it was, and lets its roofs and towers of masks fall', () => {
    const magician: Shape = { kind: 'adivino', width: 69, depth: 49, height: 28, temple: 6 };
    expect(highest(magician)).toBeCloseTo(34, 0);
    // The temple on its top still stood when it was a mound under trees.
    expect(highest(magician, 'grass')).toBeLessThan(highest(magician));
    const nunnery: Shape = { kind: 'range', width: 81, depth: 9, height: 7.6, doors: 11, base: 6, terrace: [92, 22], stair: 29, frieze: 'lattice', masks: true, stacks: [7, 5] };
    expect(highest(nunnery)).toBeCloseTo(18.6, 0);
    expect(highest(nunnery, 'grass')).toBeLessThan(highest(nunnery, 'ruin'));
    const plain: Shape = { kind: 'range', width: 30, depth: 8, height: 5 };
    expect(highest(plain)).toBeCloseTo(6, 0);
    expect(highest(plain, 'ruin')).toBeLessThan(highest(plain) + 0.1);
    expect(highest({ kind: 'portal', width: 9, depth: 4, height: 6, span: 4.3, base: 2 })).toBeCloseTo(8, 0);
    expect(highest({ kind: 'chultun', diameter: 7 })).toBeLessThan(1);
  });

  it('builds Cologne Cathedral as far as it had come, and its churches, gates and houses to their heights', () => {
    const cathedral = { kind: 'dom', width: 86, depth: 145, height: 61, tower: 157 } as const;
    expect(highest(cathedral)).toBeCloseTo(157, 0);
    const [choir, crane, nave] = (['choir', 'crane', 'nave'] as const).map((built) => highest({ ...cathedral, built }));
    // The bell turret of the choir, the beak of the crane on the south tower, and the tower over the crossing.
    expect([choir, crane, nave].map((z) => Math.round(z ?? 0))).toEqual([76, 82, 109]);
    const martin = { kind: 'romanik', width: 24, depth: 56, height: 30, choir: 'trefoil', crossing: [15, 52, 75], corners: true } as const;
    expect(highest({ ...martin, crossing: [...martin.crossing] })).toBeCloseTo(75, 0);
    expect(highest({ kind: 'romanik', width: 24, depth: 56, height: 30 })).toBeCloseTo(30, 0);
    expect(highest({ kind: 'romanik', width: 20, depth: 84, height: 24, decagon: [28, 34, 48] })).toBeCloseTo(48, 0);
    for (const form of ['twin', 'keep', 'watch'] as const) {
      const gate = { kind: 'torburg', width: 26, depth: 16, height: 24, form } as const;
      expect(highest(gate)).toBeCloseTo(25.6, 0);
      expect(highest(gate, 'ruin')).toBeLessThan(highest(gate));
    }
    expect(highest({ kind: 'ratsturm', side: 14, height: 46, top: 61 })).toBeCloseTo(61, 0);
    expect(highest({ kind: 'schraegseil', length: 691, width: 30, deck: 14, high: 77, at: 150 })).toBeCloseTo(77, 0);
    expect(highest({ kind: 'kranhaus', width: 34, depth: 70, height: 62, arm: 22 })).toBeCloseTo(62, 0);
  });

  it('builds the buildings of Trier to their heights, whole and in ruins', () => {
    const gate = { kind: 'nigra', width: 36, depth: 21.5, height: 29.3 } as const;
    expect(highest(gate)).toBeCloseTo(29.3, 0);
    // The bell tower over the western tower of the gate that was a church.
    expect(highest({ ...gate, form: 'church' })).toBeCloseTo(51.3, 0);
    const cathedral = { kind: 'trierdom', width: 41, depth: 112, height: 39 } as const;
    const stages = (['twin', 'quadrat', 'west', 'choir', 'gothic', 'baroque', 'today'] as const).map((built) => Math.round(highest({ ...cathedral, built }) ?? 0));
    expect(stages).toEqual([22, 43, 43, 44, 76, 60, 74]);
    expect(highest({ kind: 'liebfrauen', width: 43, depth: 50, height: 34, tower: 50 })).toBeCloseTo(50, 0);
    const hall = { kind: 'aula', width: 32, depth: 71, height: 33 } as const;
    expect(highest(hall)).toBeCloseTo(33, 0);
    // Fire took the roof and left the walls.
    expect(highest(hall, 'ruin')).toBeLessThan(28);
    const baths = { kind: 'caldarium', width: 66, depth: 32, height: 19 } as const;
    expect(highest(baths)).toBeLessThanOrEqual(19);
    expect(highest(baths)).toBeGreaterThan(14);
    expect(highest({ kind: 'krahnen', diameter: 9, height: 7, top: 12, arms: 2 })).toBeCloseTo(13.6, 0);
    expect(highest({ kind: 'shrine', side: 5.3, foot: 4.5, height: 23, square: true, solid: true })).toBeCloseTo(23, 1);
  });

  it('builds the colleges, spires and the Camera of Oxford to their heights', () => {
    const church = { kind: 'quad', width: 50, depth: 16, height: 14, windows: 'tracery', buttresses: 5, edge: 'battlements', roof: { kind: 'gable', rise: 2 } } as const;
    expect(highest(church)).toBeCloseTo(16, 0);
    for (const tip of ['spire', 'ogee', 'cupola', 'rotunda', 'octagon', 'saddle', 'pyramid'] as const) {
      expect(highest({ ...church, towers: [{ at: [0, 0], side: 9, height: 30, top: 55, tip }] }), tip).toBeCloseTo(55, 0);
    }
    expect(highest({ kind: 'camera', diameter: 31, height: 41.7 })).toBeCloseTo(41.7, 0);
  });

  it('lays grass in a court of Oxford, and leaves one open that reaches past the side', () => {
    const grass = (court: [number, number, number, number]) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 0, shape: { kind: 'quad', width: 60, depth: 60, height: 10, courts: [court] }, phases: [{ from: 0, to: 1, look: 'whole' }] });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => view.getUint8(i * SOLID_STRIDE + 28)).includes(MATERIAL.grass);
    };
    expect([grass([0, 0, 40, 40]), grass([0, 0, 8, 8]), grass([10, 0, 45, 40])]).toEqual([true, false, false]);
    expect(highest({ kind: 'quad', width: 60, depth: 60, height: 10, courts: [[10, 0, 45, 40]] })).toBeCloseTo(10, 0);
  });

  it.each<Shape>([
    { kind: 'peten', width: 60, depth: 60, height: 18, radial: true, top: 0.4, stair: 14 },
    { kind: 'kukulkan', width: 55.3, height: 24 },
  ])('turns every stair of a temple of Tikal and Chichen Itza to the outside', (shape) => {
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 0], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
    const view = new DataView(out.done());
    const corner = (i: number) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)) as [number, number, number];
    let slopes = 0;
    for (let i = 0; i + 2 < out.count; i += 3) {
      const [a, b, c] = [corner(i), corner(i + 1), corner(i + 2)];
      const [u, v] = [b.map((n, k) => n - a[k]!), c.map((n, k) => n - a[k]!)] as [number[], number[]];
      const up = u[0]! * v[1]! - u[1]! * v[0]!;
      const size = Math.hypot(u[1]! * v[2]! - u[2]! * v[1]!, u[2]! * v[0]! - u[0]! * v[2]!, up);
      // Sloping faces look up, never down into the pyramid.
      if (size > 1 && Math.abs(up) / size > 0.05) {
        slopes += 1;
        expect(up).toBeGreaterThan(0);
      }
    }
    expect(slopes).toBeGreaterThan(8);
  });

  it('puts flat blocks on an outline, and bell towers with pointed roofs', () => {
    const roof = (flat: boolean) => {
      const out = new Solids();
      const shape = { kind: 'outline', height: 10, wall: 'glass', roof: 'flat', towers: [{ at: [0, 0], side: 20, height: 100, flat }] } satisfies Shape;
      addLandmark(out, { at: [0, 0, 0], turn: 0, outline: [[[[-30, -30], [30, -30], [30, 30], [-30, 30]]]], shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      const view = new DataView(out.done());
      const corners = Array.from({ length: out.count }, (_, i) => [0, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)));
      return Math.max(...corners.filter(([, z]) => z! > 99.9).map(([x]) => x!));
    };
    expect(roof(true)).toBeCloseTo(10);
    expect(roof(false)).toBeLessThan(5);
  });

  it('builds an Art Deco hotel up to its fin', () => {
    const hotel = { kind: 'deco', width: 20, depth: 40, height: 14, storeys: 4 } as const;
    expect(highest(hotel)).toBeCloseTo(15.2, 1);
    expect(highest({ ...hotel, top: 22, colour: 'pink', trim: 'green' })).toBeCloseTo(22, 1);
  });

  it('raises the arches of Trường Tiền over its road, and lays a fallen span in the river', () => {
    const bridge: Shape = { kind: 'bowstring', length: 402, spans: 6, width: 6.2, deck: 7, height: 13.5 };
    expect(highest(bridge)).toBeGreaterThan(13);
    expect(highest(bridge)).toBeLessThan(14.5);
    // With every span down no arch is left at its height.
    expect(highest({ ...bridge, down: [1, 2, 3, 4, 5, 6] })).toBeLessThan(highest(bridge) - 1);
    expect(highest({ kind: 'urns', count: 9, spacing: 5.6, height: 2.6 })).toBeCloseTo(2.6, 1);
  });

  it('builds the temple tower of Babylon in steps, and leaves a stump and low walls where it was dug', () => {
    const tower: Shape = { kind: 'babylonian', width: 91, depth: 91, height: 66, tiers: [[91, 25], [78, 35], [60, 41], [51, 47], [42, 53], [30, 66]], stair: [9, 52, 35] };
    // The battlements of the temple on top rise a little higher.
    expect(highest(tower)).toBeGreaterThan(66);
    expect(highest(tower)).toBeLessThan(69);
    expect(highest(tower, 'ruin')).toBeLessThan(27);
    expect(highest(tower, 'floor')).toBeLessThan(3);
    const temple: Shape = { kind: 'babylonian', width: 33, depth: 52, height: 10, courts: [[0, 6, 14, 20]] };
    expect(highest(temple)).toBeGreaterThan(12);
    expect(highest(temple, 'floor')).toBeLessThan(3.1);
    expect(highest(temple, 'grass')).toBeLessThan(1);
    expect(highest({ kind: 'babylonian', width: 30, depth: 48, height: 24, gate: true, glazed: 'beasts' })).toBeLessThan(27);
    expect(highest({ kind: 'babylonian', width: 120, depth: 84, height: 24, terraces: 5 })).toBeGreaterThan(26);
  });

  it('sets the gates of Nineveh on dressed stone with bulls, leans the minaret of Mosul and roofs its tombs', () => {
    const gate: Shape = { kind: 'assyrian', width: 40, depth: 28, height: 16, gate: true, foot: 5, bulls: 4.5 };
    expect(highest(gate)).toBeGreaterThan(16);
    expect(highest(gate)).toBeLessThan(20);
    expect(highest(gate, 'floor')).toBeLessThan(3.1);
    const hadba: Shape = { kind: 'hadba', width: 8.8, depth: 8.8, base: 15, diameter: 6.4, height: 45, lean: 2.6 };
    expect(highest(hadba)).toBeCloseTo(45, 0);
    expect(highest(hadba, 'ruin')).toBeLessThan(16);
    const tomb: Shape = { kind: 'mawsili', width: 14, depth: 14, wall: 9.5, height: 21, sides: 8, tiles: true };
    expect(highest(tomb)).toBeGreaterThan(20.5);
    expect(highest(tomb)).toBeLessThan(23);
    expect(highest(tomb, 'ruin')).toBeLessThan(9.5);
  });

  it('builds the halls of Persepolis with their columns, the terrace down to the plain, and the tombs in the cliff', () => {
    const hall: Shape = { kind: 'apadana', width: 68, depth: 68, height: 22, wall: 4, columns: [6, 6], column: 20, plinth: 2.6, towers: 3, porches: [{ side: 'front', rows: 2, count: 6, deep: 19, wide: 60 }], standing: 14 };
    const span = (shape: Shape, look: 'whole' | 'ruin' | 'early' | 'floor' = 'whole', turn = 0) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      const rows = Array.from({ length: out.count }, (_, i) => [0, 1, 2].map((k) => view.getFloat32(i * SOLID_STRIDE + 4 * k, true)));
      return { count: out.count, high: Math.max(...rows.map((r) => r[2]!)), low: Math.min(...rows.map((r) => r[2]!)), north: Math.max(...rows.map((r) => r[1]!)), south: -Math.min(...rows.map((r) => r[1]!)) };
    };
    // The walls stand on the plinth, and the towers over the roof.
    expect(span(hall).high).toBeGreaterThan(27.6);
    expect(span(hall).high).toBeLessThan(30);
    // The porch stands on the side that the front faces.
    expect(span(hall).north).toBeGreaterThan(52);
    expect(span(hall).south).toBeLessThan(40);
    // A ruin has the height of its columns, and without any of them only heaps.
    expect(span(hall, 'floor').high).toBeCloseTo(22.6, 1);
    expect(span({ ...hall, standing: 0 }, 'ruin').high).toBeLessThan(9);
    // Those that fell first are the same in every year.
    expect(span({ ...hall, standing: 40 }, 'ruin').count).toBeGreaterThan(span(hall, 'ruin').count);

    const terrace: Shape = { kind: 'takht', drop: 13, trace: [[-100, -60], [100, -60], [100, 60], [-100, 60]], steps: [{ height: 4, trace: [[-100, 0], [100, 0], [100, 60], [-100, 60]] }], stair: { at: [-100, 30], turn: 270, width: 7, height: 12, top: 4 } };
    // The parapet of the higher part, and the foot of the walls, whatever the turn.
    expect(span(terrace, 'whole', 251).high).toBeCloseTo(6.3, 1);
    expect(span(terrace, 'whole', 251).low).toBeCloseTo(-13, 0);
    expect(span(terrace, 'ruin').high).toBeCloseTo(4, 1);

    expect(span({ kind: 'cruciform', width: 18, height: 22, lift: 10 }).high).toBeCloseTo(32.5, 1);
    // One that was given up has nothing below its middle.
    expect(span({ kind: 'cruciform', width: 18, height: 22, lift: 10 }, 'early').low).toBeGreaterThan(15);
    expect(highest({ kind: 'kaba', side: 7.3, height: 12.6, stair: 9 })).toBeCloseTo(12.6, 0);
    const tents: Shape = { kind: 'tentcity', radius: 118, rows: 5, tents: 50 };
    expect(span(tents, 'ruin').count).toBeGreaterThan(0);
    expect(span(tents).high).toBeCloseTo(7.6, 1);
  });

  it('raises the mounds, the Arch and the bridges of Cahokia and St. Louis to their heights', () => {
    expect(highest({ kind: 'earthwork', width: 95, depth: 90, height: 14, form: 'platform' })).toBeCloseTo(14, 1);
    expect(highest({ kind: 'earthwork', width: 95, depth: 90, height: 14, form: 'platform', hall: [18, 9, 9] })).toBeGreaterThan(22);
    expect(highest({ kind: 'earthwork', width: 82, depth: 82, height: 14, form: 'cone' })).toBeCloseTo(14, 1);
    // An arch that is half built is two legs.
    const [whole, half] = [highest({ kind: 'catenary', width: 192, height: 192, foot: 16.5 }), highest({ kind: 'catenary', width: 192, height: 192, foot: 16.5, built: 0.5 })];
    expect(Math.abs(whole - 192)).toBeLessThan(4);
    expect(half).toBeLessThan(192 * 0.8);
    expect(highest({ kind: 'henge', diameter: 125, posts: 48, height: 6 })).toBeGreaterThan(5.5);
    expect(highest({ kind: 'bottle', diameter: 7.6, height: 52, legs: 30 })).toBeGreaterThan(48);
  });

  it('raises round houses, standing stones and a solid tower to their full height, and leaves the floor of a lost house', () => {
    const house: Shape = { kind: 'daga', diameter: 7, height: 5.5, veranda: true };
    expect(highest(house)).toBeCloseTo(5.5, 1);
    expect(highest({ kind: 'stonecone', diameter: 5.5, height: 9.1, crown: 2.2 })).toBeCloseTo(9.1, 1);
    expect(highest({ kind: 'monoliths', count: 6, spacing: 1.6, height: 1.7, birds: true })).toBeCloseTo(1.7, 1);
    expect(highest({ kind: 'boulders', width: 30, depth: 16, height: 8 })).toBeCloseTo(8, 1);
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 1100], turn: 0, shape: house, phases: [{ from: 0, to: 1, look: 'floor' }] });
    expect(out.heights(0)[1] - 1100).toBeLessThan(0.5);
  });

  it('builds the shapes of Memphis: six steps for Djoser, a bend for Sneferu, and heaps for the pyramids without their stone', () => {
    const step: Shape = { kind: 'steppyramid', width: 109, depth: 121, height: 62.5, steps: 6 };
    expect(highest(step)).toBeCloseTo(62.5, 0);
    // While it is built, only the lower steps stand.
    expect(highest({ ...step, done: 2 })).toBeLessThan(30);
    const bent: Shape = { kind: 'bentpyramid', side: 189, height: 105, bend: 0.45, neck: 0.65 };
    expect(highest(bent)).toBeCloseTo(105, 0);
    expect(highest({ kind: 'heap', side: 78, height: 12 })).toBeLessThan(16);
    const sun: Shape = { kind: 'suntemple', width: 80, depth: 110, height: 56, base: 20 };
    expect(highest(sun)).toBeCloseTo(56, 0);
    expect(highest(sun, 'ruin')).toBeLessThan(20);
    const niched: Shape = { kind: 'niched', width: 57, depth: 26, height: 8 };
    expect(highest(niched)).toBeGreaterThan(7);
    expect(highest(niched, 'ruin')).toBeLessThan(6);
    // The colossus lies on its back.
    expect(highest({ kind: 'lying', length: 10 })).toBeLessThan(4);
  });

  it('builds the shapes of Amarna: temples without a roof, their tables, and low walls where the city stood', () => {
    const corners = (shape: Shape) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      return out.count;
    };
    const temple: Shape = { kind: 'akhet', form: 'sunlit', width: 32, depth: 205, height: 6.5, courts: 7, porch: true, masts: 5 };
    // The poles before the first gate stand higher than the gate, and the gate higher than the walls.
    expect(highest(temple)).toBeGreaterThan(12);
    expect(highest(temple)).toBeLessThan(6.5 * 2.1);
    expect(highest(temple, 'ruin')).toBeLessThan(1);
    // New blocks show the plan today, and columns that were put up again stand over them.
    expect(highest(temple, 'floor')).toBeLessThan(1);
    expect(highest({ ...temple, courts: 2, height: 8.5, columns: 2 }, 'floor')).toBeGreaterThan(7);
    for (const shape of [
      { kind: 'akhet', form: 'altars', width: 80, depth: 52, height: 1, gap: 5, stair: true }, { kind: 'akhet', form: 'bridge', width: 62, depth: 9, height: 11 },
      { kind: 'akhet', form: 'estate', width: 58, depth: 52, height: 5.8, house: [19, 18], silos: 4, shrine: true }, { kind: 'akhet', form: 'village', width: 69, depth: 69, height: 4.4, rows: 6 },
      { kind: 'akhet', form: 'dais', width: 34, depth: 34, height: 1.8, ramps: 2, kiosk: true }, { kind: 'akhet', form: 'stores', width: 74, depth: 62, height: 3.6, rows: 3 },
      { kind: 'akhet', form: 'offices', width: 62, depth: 148, height: 4, rows: 4 },
    ] as Extract<Shape, { kind: 'akhet' }>[]) {
      const whole = highest(shape);
      expect(whole, shape.form).toBeGreaterThan(shape.height * 0.9);
      expect(highest(shape, 'ruin'), shape.form).toBeLessThan(whole * 0.75);
    }
    // Graves lie on the slope under them.
    const field: Shape = { kind: 'akhet', form: 'graves', width: 40, depth: 200, height: 0.6, count: 200 };
    expect(highest({ ...field, relief: [[0, 0], [5, 5], [10, 10]] })).toBeGreaterThan(9);
    expect(highest(field)).toBeLessThan(2);
    // Powder took a stela, but not the cliff around it.
    const stela: Shape = { kind: 'akhet', form: 'stela', width: 3, depth: 6, height: 4.4, statues: 1 };
    expect(corners({ ...stela, lost: true })).toBeLessThan(corners(stela));
    expect(highest({ ...stela, lost: true })).toBeGreaterThan(4);
    expect(corners({ kind: 'akhet', form: 'graves', width: 80, depth: 330, height: 0.6, count: 600 })).toBeGreaterThan(600 * 20);
  });

  it('builds the shapes of Abydos: mounds with graves around them, high walls that stay for ages, and the Osireion in its pit', () => {
    const corners = (shape: Shape) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      return out.count;
    };
    const tomb: Shape = { kind: 'abydene', form: 'royal', width: 19, depth: 18, height: 2.2, rooms: [3, 2], graves: 318 };
    expect(highest(tomb)).toBeGreaterThan(1);
    // Every one of the people around the king has a grave.
    expect(corners(tomb) - corners({ ...tomb, graves: 0 })).toBeGreaterThan(318 * 12);
    const fort: Shape = { kind: 'abydene', form: 'fort', width: 77, depth: 137, height: 12, thick: 5.5, outer: true, chapel: true };
    expect(highest(fort)).toBeGreaterThan(11);
    expect(highest({ ...fort, left: 0.9 }, 'ruin')).toBeGreaterThan(8);
    expect(highest({ ...fort, left: 0.1 }, 'ruin')).toBeLessThan(4);
    // The hall lies under a mound until it is dug out, and then its pillars stay below the ground around it.
    const hall: Shape = { kind: 'abydene', form: 'osireion', width: 31, depth: 39, height: 2, sunk: 9, reach: 70 };
    expect(highest(hall)).toBeGreaterThan(1);
    expect(highest(hall, 'floor')).toBeLessThan(2.5);
    const chapels: Shape = { kind: 'abydene', form: 'chapels', width: 60, depth: 40, height: 3, count: 90 };
    expect(highest({ ...chapels, relief: [[0, 0], [5, 5], [10, 10]] })).toBeGreaterThan(9);
    expect(highest(chapels)).toBeLessThan(5);
    for (const shape of [
      { kind: 'abydene', form: 'boats', width: 60, depth: 23, height: 0.8, count: 14 }, { kind: 'abydene', form: 'brewery', width: 34, depth: 20, height: 1.6, count: 8 },
      { kind: 'abydene', form: 'deir', width: 32, depth: 27, height: 5.5, rooms: [5, 4] },
    ] as Extract<Shape, { kind: 'abydene' }>[]) {
      for (const look of ['whole', 'ruin', 'floor'] as const) expect(highest(shape, look), `${shape.form} ${look}`).toBeLessThan(shape.height * 2 + 1);
    }
  });

  it('sets the gifts of Delphi on their shafts, and leaves a stump of them', () => {
    expect(highest({ kind: 'votive', height: 12.45, foot: [2.2, 2.2], shaft: 'column', gift: 'sphinx', crown: 2.3 })).toBeCloseTo(12.45, 0);
    expect(highest({ kind: 'votive', height: 12.45, foot: [2.2, 2.2], shaft: 'column', gift: 'sphinx', crown: 2.3, stump: 1.1 }, 'ruin')).toBeLessThan(2);
    for (const shape of [
      { kind: 'treasury', width: 6.6, depth: 9.7, height: 6.4, order: 'doric', stone: 'marble', painted: true }, { kind: 'peripteros', diameter: 14.8, height: 13.5, columns: 20, room: 8.6, step: 1, stone: 'marble', standing: 3 },
      { kind: 'exvoto', width: 18.6, depth: 5, height: 1, figures: 37, tall: 1.9 }, { kind: 'stadion', track: [25.5, 178], rows: [12, 6], height: 5.4, uphill: -1, arch: true },
      { kind: 'castalia', width: 10, depth: 10, height: 0.4, form: 'pool' }, { kind: 'castalia', width: 13, depth: 6, height: 9, form: 'rock' }, { kind: 'grotto', width: 14, depth: 18, height: 12 },
    ] as Shape[]) {
      const whole = highest(shape);
      expect(whole, shape.kind).toBeGreaterThan(0.3);
      for (const look of ['ruin', 'floor'] as const) expect(highest(shape, look), `${shape.kind} ${look}`).toBeLessThanOrEqual(whole + 0.01);
    }
  });

  it('builds the shapes of Meroe: steep pyramids that break off in ruin, and a temple, a basin and mounds lower than them', () => {
    const pyramid: Shape = { kind: 'kushite', side: 17.7, height: 23.4 };
    expect(highest(pyramid)).toBeGreaterThan(23);
    expect(highest(pyramid)).toBeLessThan(25);
    // Its chapel does not reach half its height, and a ruin keeps the share it is given.
    expect(highest({ ...pyramid, left: 0.16 }, 'ruin')).toBeLessThan(8);
    expect(highest({ ...pyramid, left: 0.9 }, 'ruin')).toBeGreaterThan(19);
    expect(highest({ ...pyramid, chapel: null, finish: 'brick' })).toBeGreaterThan(23);
    const sun: Shape = { kind: 'meroitic', form: 'podium', width: 25, depth: 34.5, height: 9 };
    expect(highest(sun)).toBeGreaterThan(8.5);
    expect(highest(sun, 'ruin')).toBeLessThan(6);
    expect(highest({ kind: 'meroitic', form: 'basin', width: 30, depth: 34, height: 5.5 })).toBeLessThan(7);
    expect(highest({ kind: 'meroitic', form: 'tumuli', width: 190, depth: 330, height: 1.5, count: 60 })).toBeLessThan(2);
  });

  it('buries a tomb of Mycenae under its mound, and opens the vault of a fallen one', () => {
    const tomb: Shape = { kind: 'beehive', diameter: 14.5, height: 13.2, dromos: [6, 36], door: [2.7, 5.4], columns: true };
    expect(highest(tomb)).toBeGreaterThan(5);
    expect(highest(tomb, 'ruin')).toBeGreaterThan(3);
    for (const shape of [
      tomb, { kind: 'liongate', width: 3, depth: 14, height: 7 }, { kind: 'shaftgraves', diameter: 27, height: 1.5, stelae: 9, slabs: true },
      { kind: 'palatial', width: 13, depth: 23, height: 7, court: [12, 15] }, { kind: 'postern', width: 1.8, depth: 20, height: 4, bays: 5 }, { kind: 'rundbau', diameter: 28, height: 12 },
    ] as Shape[]) {
      for (const look of ['whole', 'ruin', 'floor', 'grass'] as const) expect(Number.isFinite(highest(shape, look)), `${shape.kind} ${look}`).toBe(true);
    }
    expect(highest({ kind: 'rundbau', diameter: 28, height: 12 })).toBeGreaterThan(11);
  });

  it('raises Herod\'s enclosure at Hebron, with the minarets and the hall of later ages in it, and leaves its lowest stones as a ruin', () => {
    const walls: Shape = { kind: 'haram', width: 34.5, depth: 59, height: 16, thick: 2.65, floor: 6.5 };
    expect(highest(walls)).toBeGreaterThan(15.9);
    expect(highest(walls)).toBeLessThan(18);
    expect(highest({ ...walls, hall: [21.5, 10, 16.5] })).toBeGreaterThan(22);
    const mosque: Shape = { ...walls, parapet: 3, hall: [21.5, 10, 16.5], rooms: true, minaret: { height: 34, count: 2 }, cover: true };
    expect(highest(mosque)).toBeGreaterThan(33);
    expect(highest(mosque)).toBeLessThan(38);
    const mamre: Shape = { kind: 'haram', width: 49, depth: 65, height: 7, thick: 2, floor: 0.6, basilica: [28, 20, 11] };
    expect(highest(mamre)).toBeGreaterThan(10);
    for (const look of ['ruin', 'floor'] as const) expect(highest(mamre, look)).toBeLessThan(8);
    // An old tree in a low fence, as the oak of Mamre.
    expect(highest({ kind: 'haram', width: 13, depth: 13, height: 1.3, thick: 0.4, floor: 0.2, tree: 11 })).toBeCloseTo(11.2, 1);
  });

  it('leaves the porch of a megaron open, and lifts a ramp to its back', () => {
    const hall: Shape = { kind: 'megaron', width: 14, depth: 30, height: 8, porch: 9 };
    expect(highest(hall)).toBeCloseTo(8, 1);
    const left = (look: 'floor' | 'ruin') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 90, shape: hall, phases: [{ from: 0, to: 1, look }] });
      return out.heights(0)[1] - 30;
    };
    expect(left('floor')).toBeLessThan(1);
    expect(left('ruin')).toBeLessThan(6);
    expect(highest({ kind: 'ramp', width: 5.5, depth: 21, height: 3.5 })).toBeCloseTo(4.1, 1);
    expect(highest({ kind: 'trench', width: 26, depth: 78, height: 4 })).toBeCloseTo(4, 1);
    expect(highest({ kind: 'horse', width: 4.5, depth: 11, height: 12.5 })).toBeCloseTo(12.5, 1);
  });

  it('stacks the bodies of a platform of Teotihuacan under its temple, and leaves a mound of the same height under grass', () => {
    const platform: Shape = { kind: 'talud', width: 65, depth: 60, height: 19, tiers: 6, top: [20, 18], tablero: true, shrine: 7, heads: 'all', front: [50, 32, 13] };
    expect(highest(platform, 'whole')).toBeCloseTo(26, 0);
    // The sides of its stair stand a little over the top.
    expect(highest(platform, 'ruin')).toBeCloseTo(19.9, 1);
    expect(highest(platform, 'grass')).toBeCloseTo(19, 0);
    const steps = bodies(platform);
    expect(steps).toHaveLength(6);
    expect(steps.at(-1)!.head[0]).toBeCloseTo(20, 5);
    for (const [i, step] of steps.entries()) if (i) expect(step.foot[0]).toBeLessThan(steps[i - 1]!.head[0] + 0.001);
  });

  it('builds a compound around its patios and leaves low walls of it, some under roofs', () => {
    const compound: Shape = { kind: 'compound', width: 73, depth: 67, height: 5, patios: [3, 3] };
    expect(highest(compound, 'whole')).toBeGreaterThan(5);
    expect(highest(compound, 'whole')).toBeLessThan(9);
    expect(highest(compound, 'ruin')).toBeLessThan(2.5);
    expect(highest({ ...compound, cover: true }, 'ruin')).toBeGreaterThan(3.5);
    // Balloons hang at their heights.
    expect(highest({ kind: 'balloons', at: [[0, 0, 60, 16]] }, 'whole')).toBeCloseTo(60 + 16 * 1.25, 0);
  });

  /** Every corner of a shape at the origin with its front to the north, as x, y and height. */
  const spots = (shape: Shape, look: 'whole' | 'ruin' = 'whole') => {
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 0], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
    const view = new DataView(out.done());
    return Array.from({ length: out.count }, (_, i) => [0, 1, 2].map((k) => view.getFloat32(i * SOLID_STRIDE + 4 * k, true)) as [number, number, number]);
  };

  it('leads the steps of a ghat from the lane down into the river, and stands a palace on its blank wall', () => {
    const ghat: Shape = { kind: 'ghat', width: 80, depth: 38, height: 12 };
    const highestBetween = (from: number, to: number) => Math.max(...spots(ghat).filter(([, y]) => y >= from && y <= to).map(([, , z]) => z));
    expect(highest(ghat)).toBeCloseTo(12, 1);
    expect(highestBetween(12, 19)).toBeLessThan(3.5);
    expect(highestBetween(-16, -10)).toBeGreaterThan(8);
    const palace: Shape = { kind: 'mahal', width: 60, depth: 40, height: 24, base: 12, towers: 9 };
    const high = (look: 'whole' | 'ruin') => Math.max(...spots(palace, look).map(([, , z]) => z));
    expect(high('whole')).toBeCloseTo(24, 0);
    expect(high('ruin')).toBeLessThan(18);
  });

  it('leans the spire of Ratneshwar, and breaks the pillar of Sarnath to a stump', () => {
    const temple: Shape = { kind: 'nagara', width: 9, depth: 13, height: 13 };
    const tip = (shape: Shape) => spots(shape).reduce((a, b) => (b[2] > a[2] ? b : a));
    expect(tip(temple)[2]).toBeCloseTo(13, 1);
    expect(tip({ ...temple, lean: 9 })[0] - tip(temple)[0]).toBeCloseTo(13 * Math.tan(Math.PI / 20), 0);
    const pillar: Shape = { kind: 'lat', height: 15, diameter: 0.7, lions: true };
    expect(highest(pillar)).toBeCloseTo(15, 0);
    expect(Math.max(...spots(pillar, 'ruin').map(([, , z]) => z))).toBeLessThan(3);
    expect(highest({ kind: 'dhamek', diameter: 28, height: 39, ring: 13 })).toBeCloseTo(39, 1);
    expect(highest({ kind: 'chaukhandi', side: 60, height: 20, tiers: 3 })).toBeCloseTo(20, 1);
  });

  it('builds the spiral minaret of Samarra to its height, and leaves walls, heaps and low banks of the palaces', () => {
    expect(highest({ kind: 'malwiya', base: 33, podium: 3, diameter: 26, height: 52, turns: 5, ramp: [25, 9] })).toBeCloseTo(52, 1);
    const mosque: Shape = { kind: 'samarran', width: 156, depth: 239, height: 10.5, wall: 2.7, towers: 15, doors: 3, brick: true, aisles: [110, 162, 12] };
    expect(highest(mosque)).toBeGreaterThan(10);
    expect(highest(mosque)).toBeLessThan(12.5);
    expect(highest(mosque, 'floor')).toBeCloseTo(highest(mosque), 0);
    const palace: Shape = { kind: 'samarran', width: 120, depth: 200, height: 7, blocks: [[0, 0, 60, 60, 11]], courts: [[0, 60, 50, 40]], domes: [[0, 0, 16, 20]] };
    // The knob of the dome rises a little higher.
    expect(highest(palace)).toBeGreaterThan(19.9);
    expect(highest(palace)).toBeLessThan(22.5);
    expect(highest(palace, 'ruin')).toBeLessThan(12);
    expect(highest(palace, 'grass')).toBeLessThan(2);
    expect(highest({ kind: 'amma', width: 56, depth: 21, height: 12.5 })).toBeLessThan(14);
    expect(highest({ kind: 'sulaybiyya', diameter: 19, height: 7, dome: { diameter: 7.4, top: 13 } })).toBeGreaterThan(12.5);
    expect(highest({ kind: 'viewmound', diameter: 130, height: 21.6, top: 32, moat: 30, pavilion: 20 })).toBeCloseTo(28.6, 0);
  });

  it('raises the temple tower of Ur in stages, wears it down to its stump, and puts new brick around that', () => {
    const tower: Shape = { kind: 'ziggurat', width: 62.5, depth: 43, height: 25, tiers: [[62.5, 43, 11], [36, 26, 17], [12, 8, 25]], stair: [7, 28, 11], temple: 'white', stump: 17 };
    const high = (shape: Shape, look: Look) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 90, shape, phases: [{ from: 0, to: 1, look }] });
      return out.heights(0)[1] - 30;
    };
    expect(high(tower, 'whole')).toBeCloseTo(25, 1);
    for (const look of ['ruin', 'floor'] as const) expect(high(tower, look)).toBeCloseTo(17, 1);
    expect(high({ ...tower, rebuilt: true }, 'whole')).toBeCloseTo(17, 1);
    expect(high({ kind: 'shaftgrave', width: 12, depth: 9, height: 2, ramp: [3, 8], chamber: [4, 3] }, 'whole')).toBeLessThan(2.5);
    expect(high({ kind: 'reedhall', width: 6, depth: 16, height: 5 }, 'whole')).toBeCloseTo(5.6, 1);
    expect(high({ kind: 'reedboat', width: 3, depth: 14, height: 7 }, 'whole')).toBeCloseTo(7, 1);
    expect(high({ kind: 'shelter', width: 26, depth: 38, height: 9 }, 'ruin')).toBeLessThan(10.5);
  });

  it('builds the halls, courts and terrace of Uruk, and leaves the mound of the White Temple with its walls', () => {
    const hall: Shape = { kind: 'tripartite', width: 30, depth: 78, height: 13, podium: 2, skin: 'stone' };
    expect(highest(hall)).toBeCloseTo(15, 1);
    expect(highest(hall, 'floor')).toBeLessThan(5);
    expect(highest(hall, 'grass')).toBeLessThan(2);
    // A sunken court has benches on a bank, and no walls.
    expect(highest({ kind: 'conecourt', width: 53, depth: 54, height: 2, benches: 1.2 })).toBeCloseTo(1.2, 1);
    expect(highest({ kind: 'conecourt', width: 18, depth: 12, height: 6, pillars: [2, 3, 1.8], roofed: true, square: true })).toBeCloseTo(6.7, 1);
    const terrace: Shape = { kind: 'anu', width: 66, depth: 60, height: 13, top: [46, 42], temple: [22.3, 17.5, 7] };
    expect(highest(terrace)).toBeCloseTo(20.5, 1);
    expect(highest(terrace, 'ruin')).toBeCloseTo(12, 0);
    // The walls of the temple still stand up to 3 metres.
    expect(highest(terrace, 'floor')).toBeGreaterThan(13);
    expect(highest(terrace, 'floor')).toBeLessThan(15);
    expect(highest({ kind: 'karaindash', width: 14, depth: 18, height: 8 })).toBeCloseTo(9, 1);
    expect(highest({ kind: 'gareus', width: 10.7, depth: 13.7, height: 11 })).toBeCloseTo(11, 1);
    // Its ruin still stands more than 8 metres high.
    expect(highest({ kind: 'gareus', width: 10.7, depth: 13.7, height: 11 }, 'floor')).toBeCloseTo(8.4, 0);
  });

  it('builds the temples, tombs and streets of Palmyra, and leaves rubble where they were blown up', () => {
    const bel: Shape = { kind: 'palmyrene', form: 'bel', width: 55, depth: 30, height: 18 };
    expect(highest(bel)).toBeGreaterThan(18);
    // Only the frame of its door stands.
    expect(highest(bel, 'floor')).toBeLessThan(16);
    const tower: Shape = { kind: 'palmyrene', form: 'tower', width: 12, depth: 12, height: 22 };
    expect(highest(tower)).toBeCloseTo(22, 0);
    expect(highest(tower, 'ruin')).toBeLessThan(21);
    expect(highest(tower, 'floor')).toBeLessThan(6);
    const street: Shape = { kind: 'palmyrene', form: 'street', width: 26, depth: 100, height: 9.5, street: 11.7, walk: 7, slope: 4, standing: 0 };
    // Its back lies two metres above its middle.
    expect(highest(street)).toBeCloseTo(2 + 9.5 * 1.13, 0);
    expect(highest(street, 'ruin')).toBeLessThan(6);
    const four: Shape = { kind: 'palmyrene', form: 'tetrapylon', width: 18, depth: 18, height: 15, standing: 0.25 };
    expect(highest(four)).toBeCloseTo(15, 0);
    const arch: Shape = { kind: 'palmyrene', form: 'arch', width: 28, depth: 7, height: 20 };
    expect(highest(arch)).toBeCloseTo(20, 0);
    expect(highest(arch, 'floor')).toBeLessThan(11);
  });

  it('builds the temples of Thebes: pylons that keep a share of each tower, halls that keep a share of their columns, and giants', () => {
    const ridge = (shape: Shape, look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      const rows = Array.from({ length: out.count }, (_, i) => [0, 1, 2].map((k) => view.getFloat32(i * SOLID_STRIDE + 4 * k, true)));
      const top = (side: number) => Math.max(...rows.filter((r) => r[0]! * side > 8).map((r) => r[2]!));
      return { count: out.count, east: top(1), west: top(-1) };
    };
    const pylon: Shape = { kind: 'bekhen', width: 65, depth: 9, height: 24, gate: [5, 14] };
    expect(highest(pylon)).toBeCloseTo(24, 0);
    // The masts with their flags stand over the towers.
    expect(highest({ ...pylon, masts: 2 })).toBeCloseTo(24 * 1.22, 0);
    // One who comes from the north to a gate that faces north has the east on the left.
    const broken = ridge({ ...pylon, left: 0.9, right: 0.4 }, 'ruin');
    expect(broken.east).toBeGreaterThan(broken.west + 8);

    const hall: Shape = { kind: 'papyrus', width: 103, depth: 52, height: 16, columns: [16, 9], nave: [2, 24] };
    expect(highest(hall)).toBeGreaterThanOrEqual(24);
    expect(ridge({ ...hall, standing: 0.9 }, 'ruin').count).toBeGreaterThan(ridge({ ...hall, standing: 0.2 }, 'ruin').count);
    expect(highest({ ...hall, standing: 0, walls: 0.1 }, 'ruin')).toBeLessThan(8);

    expect(highest({ kind: 'colossi', count: 2, spacing: 15, height: 18 })).toBeCloseTo(18, 0);
    expect(highest({ kind: 'colossi', count: 2, spacing: 15, height: 18, left: 0.4 }, 'ruin')).toBeLessThan(12);
    expect(highest({ kind: 'djeser', width: 110, terraces: [[130, 5], [80, 5]], top: 60, ramp: 10 })).toBeCloseTo(17, 0);
    expect(highest({ kind: 'naos', width: 13, depth: 10, height: 21, gate: [5.6, 14] })).toBeGreaterThan(20);
    expect(highest({ kind: 'vaults', width: 72, depth: 39, height: 6.5, count: 14 })).toBeCloseTo(6.5, 1);
    expect(highest({ kind: 'hypogeum', width: 2, height: 3, court: 10 })).toBeLessThan(5);
    const way: Shape = { kind: 'sphinxes', path: [[0, 0], [0, 100]], gap: 12, spacing: 5 };
    expect(ridge(way).count).toBeGreaterThan(ridge({ ...way, left: 0.3 }, 'ruin').count);
  });

  it('builds a palace of Chan Chan, takes its roofs off where it was dug and wears its walls down as a ruin', () => {
    const palace: Shape = { kind: 'ciudadela', width: 210, depth: 460, height: 9, platform: [50, -20, 50, 60, 7], well: [-40, -150, 50, 30], covers: true };
    const made = (look: Look, shape = palace) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 17, shape, phases: [{ from: 0, to: 1, look }] });
      return { count: out.count, high: out.heights(0)[1] - 30 };
    };
    expect(made('whole').high).toBeCloseTo(9, 1);
    // Without its burial platform while the king lived.
    expect(made('early').count).toBeLessThan(made('whole').count);
    expect(made('floor').high).toBeLessThan(9);
    expect(made('ruin').high).toBeLessThan(9);
    expect(made('ruin', { ...palace, rest: 0.2 }).high).toBeLessThan(made('ruin', { ...palace, rest: 0.8 }).high);
    // The outer walls reach the outline that the pipeline keeps free of houses, and no farther than the width of their foot.
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 0], turn: 0, shape: palace, phases: [{ from: 0, to: 1, look: 'whole' }] });
    expect(out.bounds(0).map(Math.abs)).toEqual([expect.closeTo(107.25, 1), expect.closeTo(232.25, 1), expect.closeTo(107.25, 1), expect.closeTo(232.25, 1)]);
  });

  it('stacks the platforms of a huaca, and keeps most of their height in a ruin', () => {
    const sun: Shape = { kind: 'huaca', width: 340, depth: 160, height: 45, parts: [[0, 0, 340, 160, 18, 4], [30, 0, 100, 100, 40, 5]], ramps: [[-100, 80, 8, 60, 0, 18]], paint: 'moche' };
    // The walls and the hall on the topmost platform stand above it.
    expect(highest(sun)).toBeGreaterThan(40);
    expect(highest(sun)).toBeLessThan(44);
    expect(highest(sun, 'ruin')).toBeCloseTo(40 * 0.92, 0);
    expect(highest({ ...sun, roof: [30, 0, 40, 40, 46] }, 'ruin')).toBeCloseTo(46, 0);
    expect(highest({ kind: 'huaca', width: 60, depth: 40, height: 8 })).toBeLessThan(12);
    expect(highest({ kind: 'caballitos', width: 20, depth: 4, height: 4, count: 9 })).toBeLessThan(4.3);
  });

  it('builds a stepped platform of Caral with its stair and sunken plaza, and leaves a hill of its size', () => {
    const shape: Shape = { kind: 'supe', width: 60, depth: 50, height: 12, parts: [[0, 0, 40, 50, 12, 5], [25, 0, 20, 30, 6, 2]], stairs: [[0, 10, 6, 12]], plaza: [0, 50, 30, 18, 1.5, 1.2] };
    // The rooms stand on the highest part.
    expect(highest(shape)).toBeGreaterThan(13.5);
    expect(highest(shape)).toBeLessThan(15);
    expect(highest(shape, 'early')).toBeLessThan(highest(shape));
    // Where it was dug out, only the feet of the rooms stand, and a ruin is as high as its platform nearly was.
    expect(highest(shape, 'floor')).toBeCloseTo(12.9, 0);
    expect(Math.abs(highest(shape, 'ruin') - 11.4)).toBeLessThan(0.7);
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 30], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
    // The plaza's ring ends 65 metres in front of the building's middle, and its ways down do not go farther.
    expect(out.bounds(0)[3]).toBeCloseTo(65, 0);
    expect(highest({ ...shape, parts: [], stairs: [] })).toBeCloseTo(1.2, 1);
  });

  it('draws a front in storeys, tombs along a way, and a church under six domes', () => {
    expect(highest({ kind: 'aedicula', width: 21, depth: 6, height: 16, storeys: 2, pairs: 4, podium: 2 })).toBeGreaterThan(14);
    expect(highest({ kind: 'aedicula', width: 21, depth: 6, height: 16, storeys: 2, pairs: 4, podium: 2 })).toBeLessThan(18);
    expect(highest({ kind: 'necropolis', length: 200, gap: 20, height: 5, rows: 2 })).toBeLessThan(8);
    const church: Shape = { kind: 'crossdomes', width: 62, depth: 124, nave: 40, height: 17, dome: 13.5, top: 27, atrium: 34 };
    expect(highest(church)).toBeCloseTo(27, 0);
    const left = (look: 'early' | 'ruin' | 'floor') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 90, shape: church, phases: [{ from: 0, to: 1, look }] });
      return out.heights(0)[1] - 30;
    };
    expect(left('early')).toBeLessThan(19);
    expect(left('ruin')).toBeLessThan(9);
    expect(left('floor')).toBeLessThan(1);
  });

  it('builds the palace of Knossos room by room, in concrete where Evans rebuilt it, and sinks the pits of its west court', () => {
    const pieces = (shape: Shape, look: Look) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
      return out.count;
    };
    const wing: Shape = { kind: 'minoan', width: 22, depth: 11, height: 7, blocks: [[0, 0, 22, 11, 7]], restored: [[0, 0, 22, 11, 7]], wells: [[7, 0, 4.5, 5]], columns: [{ at: [-2, -5], length: 8, count: 3, height: 4.2 }] };
    const court: Shape = { kind: 'minoan', width: 28, depth: 53, height: 0.4, blocks: [], court: [0, 0, 28, 53] };
    const north: Shape = { kind: 'minoan', width: 24, depth: 17, height: 8, relief: true, blocks: [[-9, 0, 6, 17, 8], [9, 0, 6, 17, 8]], restored: [[-9, 0, 6, 17, 8]] };
    // The rim around the light well stands a little over the roof.
    expect(highest(wing)).toBeGreaterThan(7);
    expect(highest(wing)).toBeLessThan(8);
    expect(highest(wing, 'early')).toBeLessThan(highest(wing));
    expect(highest(wing, 'floor')).toBeLessThan(2);
    // What Evans rebuilt stands again from the year he did it, and what he did not keeps its footings.
    expect(highest(wing, 'castle')).toBeCloseTo(7, 1);
    expect(highest({ ...wing, restored: undefined, columns: undefined }, 'castle')).toBeLessThan(2);
    expect(highest(wing, 'ruin')).toBeLessThan(5.5);
    // A court is paving alone, and grass over a building is a low mound.
    expect(highest(court)).toBeLessThan(1);
    expect(highest(wing, 'grass')).toBeLessThan(1);
    expect(highest(north)).toBeCloseTo(8, 0);
    const pit: Shape = { kind: 'kouloura', diameter: 5.2, height: 0.8 };
    expect(highest(pit)).toBeCloseTo(0.8, 1);
    expect(pieces(pit, 'grass')).toBe(0);
    expect(highest({ kind: 'theatral', width: 28, depth: 17, height: 4 })).toBeGreaterThan(4);
    expect(highest({ kind: 'horns', width: 3.4, height: 2.2 })).toBeCloseTo(2.5, 1);
    const fountain: Shape = { kind: 'lobed', diameter: 12, height: 4.2 };
    expect(highest(fountain)).toBeCloseTo(4.2, 1);
    expect(highest({ ...fountain, statue: true })).toBeGreaterThan(6);
  });

  it('builds the landmarks of Marseille to their heights, and half of the transporter bridge after 1944', () => {
    const of = (form: Extract<Shape, { kind: 'marseillais' }>['form'], width: number, depth: number, height: number): Shape => ({ kind: 'marseillais', form, width, depth, height });
    const bridge = of('transporter', 24, 239, 86.6);
    expect(highest(bridge)).toBeCloseTo(86.6, 0);
    const pieces = (look: Look) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 0, shape: bridge, phases: [{ from: 0, to: 1, look }] });
      return out.count;
    };
    expect(pieces('ruin')).toBeLessThan(pieces('whole'));
    for (const [form, width, depth, height] of [['garde', 17, 52, 65], ['major', 72, 142, 70], ['unite', 24, 137, 56], ['mucem', 72, 72, 19], ['longchamp', 76, 44, 34]] as const) {
      expect(Math.abs(highest(of(form, width, depth, height)) - height)).toBeLessThan(12);
    }
  });

  it('builds the churches and the gate of Antioch, and what an earthquake leaves of a house', () => {
    const church: Shape = { kind: 'antiochene', form: 'octagon', width: 56, depth: 78, height: 44 };
    expect(highest(church)).toBeCloseTo(44, 0);
    expect(highest(church, 'ruin')).toBeLessThan(12);
    const cross: Shape = { kind: 'antiochene', form: 'cross', width: 78, depth: 78, height: 20, nave: 11 };
    expect(highest(cross)).toBeCloseTo(20, 0);
    expect(highest(cross, 'floor')).toBeLessThan(1);
    const dam: Shape = { kind: 'antiochene', form: 'dam', width: 26, depth: 3.5, height: 18 };
    expect(highest(dam)).toBeGreaterThan(18);
    expect(highest(dam, 'ruin')).toBeLessThanOrEqual(18);
    const cave: Shape = { kind: 'antiochene', form: 'cave', width: 16, depth: 16, height: 12 };
    expect(highest(cave)).toBeGreaterThan(12);
    const flats: Shape = { kind: 'antiochene', form: 'fallen', width: 134, depth: 20, height: 9 };
    expect(highest(flats, 'ruin')).toBeLessThan(14);
    expect(highest(flats, 'ruin')).toBeGreaterThan(4);
  });

  it('builds the temple, the siege tower and the cisterns of Tyre, and leaves low walls of a temple in a ruin', () => {
    const temple: Shape = { kind: 'tyrian', form: 'temple', width: 46, depth: 62, height: 17, pillars: true };
    expect(highest(temple)).toBeCloseTo(17, 0);
    expect(highest(temple, 'ruin')).toBeLessThan(10);
    expect(highest({ kind: 'tyrian', form: 'engine', width: 20, depth: 20, height: 50 })).toBeCloseTo(50, 0);
    expect(highest({ kind: 'tyrian', form: 'engine', width: 20, depth: 20, height: 50 }, 'ruin')).toBeLessThan(4);
    expect(highest({ kind: 'tyrian', form: 'tomb', width: 4, depth: 3, height: 7 })).toBeCloseTo(7, 0);
    expect(highest({ kind: 'tyrian', form: 'cistern', width: 20, depth: 20, height: 6 })).toBeCloseTo(6, 0);
    expect(highest({ kind: 'tyrian', form: 'dyeworks', width: 40, depth: 26, height: 4 })).toBeGreaterThan(2.5);
    expect(highest({ kind: 'tyrian', form: 'urnfield', width: 60, depth: 40, height: 1.2 })).toBeLessThan(1.6);
    const arena: Shape = { kind: 'tyrian', form: 'arena', width: 32, depth: 45, height: 8 };
    expect(highest(arena)).toBeCloseTo(9, 0);
    expect(highest(arena, 'ruin')).toBeLessThan(6);
  });

  it('builds the towers, palaces, churches and ships of Dubrovnik to their heights, and leaves low walls in 1667', () => {
    const minceta: Shape = { kind: 'ragusan', form: 'rondel', width: 25, depth: 25, height: 27, turret: true };
    expect(highest(minceta)).toBeCloseTo(28.3, 0);
    expect(highest({ kind: 'ragusan', form: 'lovrijenac', width: 52, depth: 40, height: 21 })).toBeCloseTo(22.7, 0);
    for (const form of ['sponza', 'rector'] as const) {
      expect(highest({ kind: 'ragusan', form, width: 30, depth: 36, height: 13 })).toBeLessThan(17);
      expect(highest({ kind: 'ragusan', form, width: 30, depth: 36, height: 13 }, 'ruin')).toBeLessThan(10);
    }
    expect(highest({ kind: 'ragusan', form: 'church', width: 24, depth: 40, height: 19, transept: 31, dome: 40 })).toBeCloseTo(40, 0);
    expect(highest({ kind: 'ragusan', form: 'church', width: 14, depth: 24, height: 13, towers: 21 })).toBeLessThan(22);
    expect(highest({ kind: 'ragusan', form: 'house', width: 14, depth: 12, height: 9 })).toBeCloseTo(9, 0);
    expect(highest({ kind: 'ragusan', form: 'chapel', width: 7, depth: 12, height: 8, bells: 3 })).toBeLessThan(12);
    expect(highest({ kind: 'ragusan', form: 'liner', width: 34, depth: 270, height: 50 })).toBeCloseTo(50, 0);
    expect(highest({ kind: 'ragusan', form: 'boats', width: 46, depth: 44, height: 2 })).toBeLessThan(2.1);
  });

  it('raises the stelae, mansions, churches and tombs of Aksum, and lays the fallen stelae down', () => {
    const stela: Shape = { kind: 'aksumite', form: 'stela', width: 2.65, depth: 1.2, height: 21, storeys: 10 };
    expect(highest(stela)).toBeCloseTo(21, 0);
    expect(highest({ kind: 'aksumite', form: 'stela', width: 1.2, depth: 0.4, height: 2.2 })).toBeCloseTo(2.2, 1);
    expect(highest({ kind: 'aksumite', form: 'fallen', width: 3, depth: 32, height: 2, storeys: 13 })).toBeLessThan(2.5);
    expect(highest({ kind: 'aksumite', form: 'field', width: 30, depth: 20, height: 5, count: 12 })).toBeCloseTo(5, 0);
    const palace: Shape = { kind: 'aksumite', form: 'palace', width: 80, depth: 120, height: 17, side: 24 };
    expect(highest(palace)).toBeCloseTo(17, 0);
    expect(highest(palace, 'ruin')).toBeLessThan(5);
    expect(highest(palace, 'floor')).toBeLessThan(1);
    const basilica: Shape = { kind: 'aksumite', form: 'basilica', width: 41, depth: 66, height: 21 };
    expect(highest(basilica)).toBeCloseTo(21, 0);
    expect(highest(basilica, 'ruin')).toBeLessThan(11);
    for (const thatch of [true, false]) expect(highest({ kind: 'aksumite', form: 'zion', width: 41, depth: 66, height: 15, thatch })).toBeCloseTo(15, 0);
    const tombs: Shape = { kind: 'aksumite', form: 'tombs', width: 40, depth: 36, height: 8 };
    expect(highest(tombs)).toBeCloseTo(8, 0);
    expect(highest(tombs, 'ruin')).toBeLessThan(5);
    expect(highest({ kind: 'aksumite', form: 'slab', width: 17, depth: 7, height: 1.8 })).toBeLessThan(2.4);
    expect(highest({ kind: 'aksumite', form: 'door', width: 12, depth: 14, height: 2.6 })).toBeCloseTo(2.6, 0);
    expect(highest({ kind: 'aksumite', form: 'thrones', width: 34, depth: 2.6, height: 4, count: 12 })).toBeCloseTo(4, 0);
    const rooms: Shape = { kind: 'aksumite', form: 'rooms', width: 20, depth: 15, height: 3.4 };
    expect(highest(rooms)).toBeCloseTo(3.4, 0);
    expect(highest(rooms, 'ruin')).toBeLessThan(1.8);
  });

  it('shows a camp in the years of games only, and everything else in every year', () => {
    const games = { from: -775, to: 65, look: 'whole', every: 4 } as const;
    expect([-776, -775, -774, -771, 61, 64, 65].filter((year) => shownIn(year, games))).toEqual([-775, -771, 61]);
    expect(shownIn(-774, { from: -775, to: 65 })).toBe(true);
    expect(runShows(-774, { phases: [games] })).toBe(false);
    expect(runShows(67, { phases: [games, { from: 67, to: 68, look: 'whole' }] })).toBe(true);
    expect(runShows(-774, {})).toBe(true);
  });

  it('builds the forms of Olympia, and leaves little of them as ruins', () => {
    const forms: [Extract<Shape, { kind: 'olympian' }>, number][] = [
      [{ kind: 'olympian', form: 'council', width: 44, depth: 38, height: 8, porch: true }, 3],
      [{ kind: 'olympian', form: 'guesthouse', width: 74.8, depth: 81.1, height: 9, pool: true }, 3],
      [{ kind: 'olympian', form: 'nymphaeum', width: 33, depth: 18, height: 13 }, 6],
      [{ kind: 'olympian', form: 'victory', width: 2.6, depth: 2.6, height: 10.4 }, 3],
      [{ kind: 'olympian', form: 'apsidal', width: 5, depth: 10, height: 4 }, 2],
    ];
    for (const [shape, left] of forms) {
      expect(highest(shape)).toBeGreaterThan(shape.height * 0.95);
      expect(highest(shape)).toBeLessThan(shape.height * 1.25);
      expect(highest(shape, 'ruin')).toBeLessThan(left);
    }
    expect(highest({ kind: 'olympian', form: 'ashaltar', width: 12.2, depth: 12.2, height: 6.7 })).toBeCloseTo(6.7, 1);
    expect(highest({ kind: 'olympian', form: 'track', width: 30, depth: 212, height: 4.6, bank: 19, banks: 'rlbf' })).toBeCloseTo(5.05, 1);
    // One tent of 4 metres, on ground that lies 2 metres above the camp's place.
    expect(highest({ kind: 'olympian', form: 'camp', width: 3, depth: 3, height: 3, tents: [[10, 5, 2, 4, 30, 0]] })).toBeCloseTo(4.2, 1);
  });

  it('builds the forms of Sparta, and Apollo stands before his throne was built around him', () => {
    const seat: Shape = { kind: 'lakonian', form: 'throne', width: 22, depth: 20, height: 8, statue: 15 };
    expect(highest(seat)).toBeCloseTo(15, 0);
    expect(highest(seat, 'early')).toBeCloseTo(15, 0);
    expect(highest(seat, 'ruin')).toBeLessThan(5);
    expect(highest(seat, 'floor')).toBeLessThan(2);
    const shrine: Shape = { kind: 'lakonian', form: 'heroon', width: 23, depth: 16, height: 5, shrine: 4.5 };
    expect(highest(shrine)).toBeGreaterThan(8);
    expect(highest(shrine, 'ruin')).toBeLessThan(6);
    expect(highest({ kind: 'lakonian', form: 'altar', width: 8, depth: 8, height: 4 })).toBeCloseTo(4, 0);
    const round: Shape = { kind: 'lakonian', form: 'round', width: 43, depth: 43, height: 4 };
    expect(highest(round)).toBeLessThan(5.5);
    expect(highest(round, 'ruin')).toBeLessThan(highest(round));
  });

  it('builds the forms of Jericho as high as their recipe says, and leaves little of them as ruins', () => {
    const forms: [Extract<Shape, { kind: 'ariha' }>, number][] = [
      [{ kind: 'ariha', form: 'garden', width: 130, depth: 40, height: 5 }, 2.5],
      [{ kind: 'ariha', form: 'bath', width: 29, depth: 29, height: 16 }, 3],
      [{ kind: 'ariha', form: 'mill', width: 40, depth: 34, height: 12 }, 9],
      [{ kind: 'ariha', form: 'cliff', width: 100, depth: 9, height: 14 }, 6],
    ];
    for (const [shape, left] of forms) {
      expect(highest(shape)).toBeGreaterThan(shape.height * 0.75);
      expect(highest(shape)).toBeLessThan(shape.height * 1.25);
      expect(highest(shape, 'ruin')).toBeLessThan(left);
    }
    // The tower stands to this day as high as it was found.
    expect(highest({ kind: 'ariha', form: 'tower', width: 9, depth: 7, height: 8.5 })).toBeCloseTo(8.7, 1);
    expect(highest({ kind: 'ariha', form: 'rooms', width: 9, depth: 11, height: 1.4 })).toBeCloseTo(1.4, 1);
    expect(highest({ kind: 'ariha', form: 'cover', width: 48, depth: 40, height: 13 })).toBeCloseTo(13, 1);
  });

  it('builds the Great Altar and the Red Hall of Pergamon, and leaves the walls of the hall without a roof', () => {
    const altar: Shape = { kind: 'pergamene', form: 'altar', width: 35.6, depth: 33.4, height: 9.7 };
    expect(highest(altar)).toBeGreaterThan(9);
    expect(highest(altar)).toBeLessThan(12);
    expect(highest(altar, 'ruin')).toBeLessThan(6);
    expect(highest(altar, 'floor')).toBeLessThan(3);
    const hall: Shape = { kind: 'pergamene', form: 'redhall', width: 26, depth: 60, height: 19.5 };
    expect(highest(hall)).toBeGreaterThan(20);
    expect(highest(hall, 'early')).toBeGreaterThan(15);
    expect(highest(hall, 'ruin')).toBeLessThanOrEqual(19.6);
    expect(highest(hall, 'ruin')).toBeGreaterThan(12);
  });

  it('builds the minster, mounds, bars and Roman tower of York, and opens the roof over the part of the minster that burned', () => {
    const minster: Shape = { kind: 'eboracan', form: 'minster', width: 33, depth: 160, height: 36, transept: 76, crossing: 71.6, towers: 60, chapter: true };
    expect(highest(minster)).toBeGreaterThan(70);
    expect(highest(minster)).toBeLessThan(80);
    const triangles = (shape: Shape) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 269, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      return out.count;
    };
    for (const burned of ['nave', 'choir', 'transept'] as const) expect(triangles({ ...minster, burned })).not.toBe(triangles(minster));
    const mound: Shape = { kind: 'eboracan', form: 'motte', width: 60, height: 14 };
    expect(highest(mound)).toBeCloseTo(14, 0);
    for (const keep of ['timber', 'stone', 'shell', 'deck'] as const) expect(highest({ ...mound, keep, tall: 14 })).toBeGreaterThan(26);
    const bar: Shape = { kind: 'eboracan', form: 'bar', width: 10, depth: 8, height: 15 };
    expect(highest(bar)).toBeGreaterThan(14);
    expect(triangles({ ...bar, barbican: 15 })).toBeGreaterThan(triangles(bar));
    const tower: Shape = { kind: 'eboracan', form: 'multangular', width: 14.8, height: 9 };
    // Rome's tower has a roof of tiles, and the one that was raised in the Middle Ages lies open.
    expect(highest(tower)).toBeCloseTo(13.5, 1);
    expect(highest({ ...tower, raised: 3.4 })).toBeCloseTo(9, 1);
  });

  it('stands the towers of a turned castle east and north of its place, where the pipeline put them, with square ones along the walls', () => {
    const fort: Shape = { kind: 'fort', wall: 8, towers: [[100, 0, 10, 20], [100, 40, 10, 20], [140, 40, 10, 20]] };
    const corners = (shape: Shape, turn: number) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => [0, 4].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)) as [number, number]);
    };
    const round = corners(fort, 90);
    expect(Math.min(...round.map(([x]) => x))).toBeGreaterThan(90);
    expect(Math.min(...round.map(([, y]) => y))).toBeGreaterThan(-10);
    // Walls that run north-east and north-west turn a square tower 10 m across by 45 degrees, so it reaches 7.07 m west of its
    // middle instead of 5, whatever the landmark's turn.
    const side = 40 / 2 ** 0.5;
    const diamond: Shape = { kind: 'fort', wall: 8, square: true, towers: [[100, 0, 10, 20], [100 + side, side, 10, 20], [100, 2 * side, 10, 20], [100 - side, side, 10, 20]] };
    const first = corners(diamond, 0).filter(([x, y]) => Math.hypot(x - 100, y) < 12);
    expect(Math.min(...first.map(([x]) => x))).toBeCloseTo(100 - 50 ** 0.5, 1);
    expect(Math.min(...first.map(([, y]) => y))).toBeCloseTo(-(50 ** 0.5), 1);
  });

  it('builds a keyhole tomb as high as its round mound, and trees on it once it is grown over', () => {
    const tomb = { kind: 'kofun', length: 207, diameter: 131, width: 87, height: 20, front: 12, tiers: 3 } as const;
    expect(highest(tomb)).toBeCloseTo(20, 0);
    expect(highest({ kind: 'kofun', length: 50, diameter: 50, height: 9 })).toBeCloseTo(9, 0);
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 30], turn: 0, shape: tomb, phases: [{ from: 0, to: 1, look: 'grass' }] });
    const view = new DataView(out.done());
    const corners = Array.from({ length: out.count }, (_, i) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)));
    expect(corners.flat().every(Number.isFinite)).toBe(true);
    // The crowns of the trees stand above the mound, and all lie on its foot.
    expect(Math.max(...corners.map(([, , z]) => z!)) - 30).toBeGreaterThan(22);
    expect(corners.every(([x, y]) => Math.abs(x!) < 70 && Math.abs(y!) < 110)).toBe(true);
  });

  it('builds what Athens has, whole and in ruins, with every corner at a place', () => {
    const corners = (shape: CityIndex['landmarks'][number]['shape'], look: 'whole' | 'early' | 'ruin' | 'grass') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 30, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)));
    };
    const parthenon = { kind: 'greek', width: 30.9, depth: 69.5, step: 1.6, column: 10.4, front: 8, side: 17 } as const;
    const all: [Parameters<typeof corners>[0], number, number][] = [
      // The shape, and between which heights its highest point lies.
      [parthenon, 16, 23], [{ ...parthenon, minaret: 27 }, 26, 29], [{ ...parthenon, gap: [0.3, 0.7], inside: [14, 15, 7] }, 12, 23],
      [{ kind: 'greek', width: 41, depth: 108, step: 2.4, column: 17, front: 8, side: 20, order: 'corinthian', rows: 2, standing: 16 }, 22, 33],
      [{ kind: 'erechtheion' }, 8, 13], [{ kind: 'propylaia' }, 9, 18], [{ kind: 'stoa', width: 115, depth: 20, height: 12, storeys: 2 }, 11, 17],
      [{ kind: 'cavea', diameter: 106, height: 23, orchestra: 22, angle: 190, stage: [46, 7, 8] }, 20, 27], [{ kind: 'stade', length: 255, width: 128, height: 20, track: [33, 205] }, 17, 24],
      [{ kind: 'portico', width: 52, depth: 50, height: 11, columns: 4, porch: [14, 6], court: 14 }, 10, 17], [{ kind: 'octagon', diameter: 8, height: 12 }, 11, 15],
      [{ kind: 'shrine', side: 3, foot: 4, height: 10 }, 9, 12], [{ kind: 'sheds', width: 130, depth: 40, height: 7, count: 20 }, 6, 10], [{ kind: 'tower', side: 8, height: 26, stone: true }, 25, 29],
    ];
    for (const [shape, low, high] of all) {
      for (const look of ['whole', 'early', 'ruin', 'grass'] as const) expect(corners(shape, look).flat().every(Number.isFinite), `${shape.kind} ${look}`).toBe(true);
      const top = Math.max(...corners(shape, 'whole').map(([, , z]) => z!));
      expect(top, shape.kind).toBeGreaterThan(low);
      expect(top, shape.kind).toBeLessThan(high);
    }
    // Without its roof and its middle a temple is lower and has fewer sides.
    expect(corners({ ...parthenon, gap: [0.3, 0.7] }, 'ruin').length).toBeLessThan(corners(parthenon, 'whole').length * 1.2);
  });

  it('builds London’s landmarks as high as their recipes say', () => {
    const [width, depth] = [40, 60];
    const high: Parameters<typeof highest>[0][] = [
      ...(['spire', 'lantern', 'stages'] as const).map((tip) => ({ kind: 'steeple', width: 20, depth: 40, height: 14, side: 8, top: 60, tip }) as const),
      { kind: 'stpauls', width: 37, depth: 157, height: 33, transept: 75, dome: 43, top: 111 }, { kind: 'clock', side: 12, height: 60 }, { kind: 'longhall', width, depth, height: 60 },
      { kind: 'pinnacled', side: 11, height: 60, slim: true }, { kind: 'crystal', width: 560, depth: 120, height: 60 }, { kind: 'shed', width, depth, height: 60, spans: 2 },
      { kind: 'power', width: 120, depth: 160, height: 30, top: 60, chimneys: [[-50, 70], [50, 70]] }, { kind: 'skylon', height: 60 }, { kind: 'mast', diameter: 16, height: 60 },
      { kind: 'barrier', length: 500, height: 60, piers: 9 }, { kind: 'mandir', width, depth, height: 60 }, { kind: 'bascule', length: 244, gap: 61, side: 17, width: 18, deck: 9, height: 60 },
      ...(['bullet', 'spike', 'wedge', 'blade', 'flared', 'peaked', 'stepped', 'vault', 'twisted'] as const).map((form) => ({ kind: 'skyscraper', width, depth, height: 60, form }) as const),
    ];
    for (const shape of high) expect([shape.kind, Math.round(highest(shape))]).toEqual([shape.kind, shape.kind === 'stpauls' ? 111 : 60]);
    // The capsules of the wheel and the masts of the tent stand out.
    expect(highest({ kind: 'wheel', diameter: 50, height: 60 })).toBeLessThan(66);
    expect(highest({ kind: 'tent', diameter: 300, height: 30, masts: 12 })).toBeCloseTo(57.6, 0);
    // The cone of ribs of Syracuse ends at its height.
    expect(Math.abs(highest({ kind: 'tent', diameter: 72, height: 94, cone: true }) - 94)).toBeLessThan(2);
    expect(highest({ kind: 'playhouse', diameter: 30, height: 11 })).toBeLessThan(18);
  });

  it('builds Siena’s cathedral, town hall, tower, gates and fountains as their recipes say', () => {
    const duomo = { kind: 'assunta', width: 56, depth: 92, height: 29, body: 28, along: -0.09, across: 20, drum: 36, top: 52 } as const;
    for (const [shape, top] of [
      [duomo, 52], [{ ...duomo, tower: { at: [-15, 7], side: 7, height: 66, top: 77 } }, 77], [{ kind: 'nuovo', width: 45, depth: 58, height: 40, aisle: 10, bays: 5, closed: true }, 40],
      [{ kind: 'mangia', side: 7, height: 70, top: 88 }, 88], [{ kind: 'mangia', side: 7, height: 36, top: 36, bare: true }, 36],
    ] as const) expect(Math.abs(highest(shape as Parameters<typeof highest>[0]) - top), shape.kind).toBeLessThan(3);
    // Merlons and a small belfry stand above the walls.
    const merloned: Extract<Parameters<typeof highest>[0], { height: number }>[] = [
      { kind: 'pubblico', width: 59, depth: 38, height: 31, centre: 20, wings: 24 }, { kind: 'portone', width: 22, depth: 11, height: 24, way: 5, fore: [20, 13] }, { kind: 'fonte', width: 24, depth: 11, height: 10, arches: 3, merlons: true },
    ];
    for (const shape of merloned) expect([shape.kind, highest(shape) >= shape.height && highest(shape) < shape.height * 1.3]).toEqual([shape.kind, true]);
    // The floor of the Campo lies where its rays say, just above the ground.
    const ray = (x: number): [number, number, number][] => [[0, 0, 0], [x, 50, 6]];
    expect(highest({ kind: 'conca', rays: [ray(-40), ray(0), ray(40)] })).toBeCloseTo(6, 0);
  });

  it('builds the temples, palaces, baths and tanks of Vijayanagara as high as their recipes say', () => {
    for (const [shape, top] of [
      [{ kind: 'gopura', width: 27, depth: 19, height: 50 }, 50], [{ kind: 'mandapa', width: 20, depth: 20, height: 6 }, 6],
      [{ kind: 'koil', width: 84, depth: 176, height: 6, cloister: 6, gates: [{ side: 'front', width: 27, depth: 19, height: 50 }], parts: [{ as: 'shrine', at: [0, -72], size: [13, 13, 7], top: 17 }, { as: 'hall', at: [0, -28], size: [26, 26, 7] }] }, 50],
      [{ kind: 'salu', length: 300, width: 30, deep: 8, height: 4.6 }, 4.6], [{ kind: 'dibba', tiers: [[40, 40, 5], [31, 31, 4]], pavilion: 14 }, 23],
      [{ kind: 'aramane', width: 40, depth: 36, height: 27, plinth: 2.6, storeys: 3 }, 27], [{ kind: 'kamal', width: 17, height: 14 }, 14],
      [{ kind: 'gajashala', width: 85, depth: 11, height: 14, bays: 11 }, 14], [{ kind: 'snana', width: 27, height: 7 }, 7], [{ kind: 'kaval', width: 10, height: 15 }, 15],
      [{ kind: 'ratha', width: 4.6, depth: 6.6, height: 6, tower: 10 }, 10], [{ kind: 'murti', height: 6.7, of: 'narasimha' }, 6.7],
      [{ kind: 'kalyani', width: 60, depth: 34, deep: 4.5 }, 0],
    ] as const) expect([shape.kind, Math.abs(highest(shape as unknown as Parameters<typeof highest>[0]) - top) < 3]).toEqual([shape.kind, true]);
    // The palaces of wood are gone, and only their platforms of stone stand.
    expect(highest({ kind: 'aramane', width: 40, depth: 36, height: 27, plinth: 2.6, storeys: 3 }, 'floor')).toBeLessThan(4);
  });

  it('builds Genoa’s lighthouse, cathedral, gates, bridges and port as high as their recipes say', () => {
    for (const [shape, top] of [
      [{ kind: 'lanterna', side: 9, lower: 40, height: 77 }, 77], [{ kind: 'lanterna', side: 8, lower: 24, height: 40, merlons: true }, 40],
      [{ kind: 'sanlorenzo', width: 38, depth: 95, height: 28, tower: 60, dome: { diameter: 13, top: 50 }, front: true }, 60],
      [{ kind: 'ligure', width: 16, depth: 34, height: 16, stripes: true, tower: { x: 4, y: -8, side: 6, height: 26, top: 33, sides: 8 } }, 33],
      [{ kind: 'bigo', height: 60, reach: 40 }, 60], [{ kind: 'bolla', diameter: 20 }, 20], [{ kind: 'matitone', diameter: 40, height: 109 }, 109],
      [{ kind: 'morandi', length: 1182, width: 18, deck: 45, height: 90, towers: [-200, 0, 200] }, 90],
      [{ kind: 'scafo', length: 1067, width: 30, deck: 45, pitch: 50 }, 71],
      [{ kind: 'ferraris', width: 170, depth: 130, height: 28, tower: 44 }, 44], [{ kind: 'gantries', count: 3, spacing: 60, height: 70 }, 70],
      [{ kind: 'flyover', path: [[0, 0], [80, 0], [160, 30]], width: 16, height: 8 }, 9],
    ] as const) expect(Math.abs(highest(shape as Parameters<typeof highest>[0]) - top), shape.kind).toBeLessThan(4);
    const gate = highest({ kind: 'soprana', width: 28, depth: 12, height: 20, tower: 9, way: 5 });
    expect(gate).toBeGreaterThanOrEqual(20);
    expect(gate).toBeLessThan(28);
  });

  it('builds Ravenna’s basilicas, San Vitale, Theoderic’s tomb, galleys and cooling towers as high as their recipes say', () => {
    for (const [shape, top] of [
      [{ kind: 'ravennate', width: 31, depth: 66, height: 21, narthex: 7, tower: { x: 18, y: 10, diameter: 7.4, height: 37.5 } }, 37.5],
      [{ kind: 'ravennate', width: 35, depth: 64, height: 19, five: true }, 19], [{ kind: 'vitale', width: 35, depth: 48, height: 28.7, narthex: 5 }, 28.7],
      [{ kind: 'vitale', width: 35, depth: 48, height: 28.7, narthex: 5, belfry: 33 }, 33], [{ kind: 'teodorico', diameter: 14, height: 16 }, 16],
      [{ kind: 'sacello', width: 10.3, depth: 12.8, height: 7.4, arm: 4.9, tower: 10.6 }, 10.6], [{ kind: 'cilindro', diameter: 9, height: 38 }, 38],
      [{ kind: 'liburna', length: 30, count: 6, spacing: 13 }, 12.6], [{ kind: 'refrigerante', diameter: 44, height: 55 }, 55],
    ] as const) expect(Math.abs(highest(shape as Parameters<typeof highest>[0]) - top), shape.kind).toBeLessThan(3);
  });

  it('builds the banks, the hills and the junks of Hong Kong as high as their recipes say', () => {
    for (const [shape, top] of [
      [{ kind: 'prisms', width: 52, depth: 52, roof: 315, height: 367 }, 367], [{ kind: 'hangers', width: 55, depth: 70, height: 179 }, 179],
      [{ kind: 'gull', width: 200, depth: 150, height: 42 }, 42],
      [{ kind: 'knoll', width: 200, depth: 150, height: 30 }, 30], [{ kind: 'knoll', width: 60, depth: 60, height: 18, stone: 14 }, 27.8],
      [{ kind: 'junk', length: 24, height: 20 }, 19.6], [{ kind: 'junk', length: 24, height: 20, furled: true, count: 5, spread: 200 }, 20],
      [{ kind: 'pans', width: 90, depth: 60, across: 5, along: 3 }, 0.42],
    ] as const) expect(Math.abs(highest(shape as Parameters<typeof highest>[0]) - top), JSON.stringify(shape)).toBeLessThan(1);
  });

  it('builds the towers of Lujiazui and the red crown of the Expo as high as they are, on the ground they take', () => {
    for (const shape of [
      { kind: 'pearl', diameter: 50, height: 468 }, { kind: 'jinmao', width: 53, depth: 53, height: 420.5 }, { kind: 'aperture', width: 58, depth: 58, height: 492 },
      { kind: 'helix', diameter: 90, height: 632 }, { kind: 'dougong', width: 138, depth: 138, height: 63 },
    ] as const) {
      expect(Math.abs(highest(shape) - shape.height), shape.kind).toBeLessThan(1);
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      const [west, , east] = out.bounds(0);
      const wide = shape.kind === 'pearl' || shape.kind === 'helix' ? shape.diameter : shape.width;
      // The square of the World Financial Center stands on its corner, and the legs of the Pearl reach out beyond its ball.
      expect((east - west) / wide, shape.kind).toBeGreaterThan(0.8);
      expect((east - west) / wide, shape.kind).toBeLessThan(shape.kind === 'pearl' ? 2.4 : 1.5);
    }
  });

  it('builds Seville’s towers, cathedral, half-oval palace and parasols as high as their recipes say', () => {
    for (const [shape, top] of [
      [{ kind: 'giralda', side: 13.6, height: 82, crown: 'orbs' }, 82], [{ kind: 'giralda', side: 13.6, height: 70, crown: 'cross' }, 70], [{ kind: 'giralda', side: 13.6, height: 98, crown: 'belfry' }, 98],
      [{ kind: 'torreoro', diameter: 15.2, height: 30 }, 30], [{ kind: 'torreoro', diameter: 15.2, height: 36.8, lantern: true }, 36.8],
      [{ kind: 'hispalense', width: 82, depth: 118, height: 37 }, 46], [{ kind: 'hispalense', width: 82, depth: 118, height: 37, works: true }, 24],
      [{ kind: 'hemiciclo', width: 262, reach: 158, depth: 17, height: 16, towers: 72 }, 72], [{ kind: 'setas', width: 72, depth: 150, height: 26 }, 26],
    ] as const) expect(Math.abs(highest(shape as Parameters<typeof highest>[0]) - top), shape.kind).toBeLessThan(3);
  });

  it('builds San Francisco’s ships, houses, towers and cathedral as high as their recipes say', () => {
    for (const [shape, top] of [
      [{ kind: 'transamerica', side: 53, height: 260 }, 260], [{ kind: 'sutro', side: 45, height: 298 }, 298], [{ kind: 'saddles', side: 60, base: 12, height: 58 }, 62],
      [{ kind: 'ladies', count: 7, width: 7.6, depth: 18, height: 13 }, 13], [{ kind: 'ladies', count: 7, width: 7.6, depth: 18, height: 13, step: -1 }, 16],
    ] as const) expect(Math.abs(highest(shape as Parameters<typeof highest>[0]) - top), shape.kind).toBeLessThan(5);
    const fleet: Parameters<typeof highest>[0] = { kind: 'fleet', path: [[0, 0], [60, 20], [130, -10]], depth: 36, heading: 40, spread: 20 };
    expect(highest(fleet)).toBeGreaterThan(20);
    expect(highest(fleet)).toBeLessThan(45);
    // A merchant ship of antiquity is lower than one with three masts.
    expect(highest({ ...fleet, single: true })).toBeGreaterThan(15);
    expect(highest({ ...fleet, single: true })).toBeLessThan(highest(fleet));
  });

  it('builds Barcelona’s churches, Gaudí’s houses, the towers of 1992 and the hotel as high as their recipes say', () => {
    const church = { kind: 'catalana', width: 40, depth: 93, height: 28, aisles: 0.84, bays: 8 } as const;
    for (const [shape, top] of [
      [church, 28], [{ ...church, bells: [{ x: 24, y: -14, side: 8, height: 53 }] }, 53], [{ ...church, front: 'gothic', spire: 80 }, 80],
      [{ kind: 'sagrada', width: 76, depth: 96, height: 5, built: 'crypt' }, 5], [{ kind: 'sagrada', width: 76, depth: 96, height: 107, built: 'nativity' }, 107],
      [{ kind: 'sagrada', width: 76, depth: 96, height: 172.5, built: 'whole' }, 172.5],
      [{ kind: 'gaudi', form: 'batllo', width: 14.5, depth: 30, height: 32 }, 32], [{ kind: 'gaudi', form: 'mila', width: 35, depth: 58, height: 26 }, 31],
      [{ kind: 'gaudi', form: 'hall', width: 44, depth: 42, height: 8 }, 8], [{ kind: 'gaudi', form: 'lodge', width: 12, depth: 16, height: 29 }, 29],
      [{ kind: 'calatrava', width: 33, depth: 33, height: 136 }, 136], [{ kind: 'collserola', width: 150, depth: 150, height: 288 }, 288], [{ kind: 'vela', width: 110, depth: 62, height: 99 }, 99],
    ] as const) expect([shape.kind, Math.abs(highest(shape as Parameters<typeof highest>[0]) - top) < 3.5 || highest(shape as Parameters<typeof highest>[0])]).toEqual([shape.kind, true]);
  });

  it('builds the pyramids, the Sphinx and the mosques of Cairo as high as they are', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 30;
    };
    const khufu = { kind: 'cased', side: 230.3, height: 146.6 } as const;
    expect(top(khufu)).toBeCloseTo(146.6, 0);
    expect(top({ ...khufu, casing: 'none' })).toBeLessThan(141);
    expect(top({ ...khufu, built: 0.5 })).toBeCloseTo(73.3, 0);
    expect(top({ kind: 'sphinx', length: 73, height: 20 })).toBeCloseTo(20, 0);
    expect(top({ kind: 'sphinx', length: 73, height: 20, sand: 10 })).toBeCloseTo(10, 0);
    const mosque = { kind: 'cairene', width: 68, depth: 150, height: 34, court: [35, 32], plan: 'iwans' } as const;
    expect(top({ ...mosque, court: [35, 32], minarets: [{ at: [32, -74], height: 81 }] })).toBeGreaterThan(80);
    expect(top({ ...mosque, court: [35, 32], domes: [{ at: [0, -62], diameter: 21, top: 52 }] })).toBeGreaterThan(51);
  });

  it('builds the tombs, minarets and monuments of Baghdad as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape']) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 30;
    };
    expect(top({ kind: 'muqarnas', diameter: 13, height: 24, drum: 7 })).toBeCloseTo(24, 0);
    expect(top({ kind: 'shaheed', diameter: 190, height: 43, width: 30, gap: 8 })).toBeCloseTo(43, 0);
    expect(top({ kind: 'swords', width: 80, depth: 16, height: 40 })).toBeGreaterThan(40);
    expect(top({ kind: 'swords', width: 80, depth: 16, height: 40 })).toBeLessThan(48);
    expect(top({ kind: 'shield', width: 150, depth: 150, height: 44 })).toBeGreaterThan(38);
    expect(top({ kind: 'shield', width: 150, depth: 150, height: 44 })).toBeLessThan(50);
    expect(top({ kind: 'pod', diameter: 14, height: 204, at: 0.72 })).toBeCloseTo(204, 0);
    for (const style of ['iraqi', 'golden'] as const) {
      expect(top({ kind: 'cairene', width: 49, depth: 54, height: 16, minarets: [{ at: [-21, 24], height: 60, style }] })).toBeCloseTo(60, 0);
    }
    // A dome's finial stands over its top.
    expect(top({ kind: 'bab', width: 24, depth: 30, height: 16, dome: { diameter: 14, top: 27, style: 'green' } })).toBeGreaterThan(27);
    expect(top({ kind: 'bab', width: 24, depth: 30, height: 16, dome: { diameter: 14, top: 27, style: 'green' } })).toBeLessThan(30);
  });

  it('builds the temples, ball courts and churches of Mexico City as high as they are', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 2230], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 2230;
    };
    const templo = { kind: 'teocalli', width: 80, depth: 100, height: 30, twin: true } as const;
    expect(top(templo)).toBeGreaterThan(30);
    expect(top(templo)).toBeLessThan(40);
    // Without shrines only the balustrades of the stairs stand higher than the top.
    expect(top({ ...templo, shrine: 0 })).toBeCloseTo(30.9, 0);
    expect(top(templo, 'ruin')).toBeLessThan(6);
    expect(top({ kind: 'ballcourt', length: 60, width: 30, height: 5 })).toBeCloseTo(5, 0);
    expect(top({ kind: 'baroque', width: 50, depth: 110, height: 25, towers: 67 })).toBeGreaterThan(66);
  });

  it('builds the minar, tombs, mosques, gates and the Lotus Temple of Delhi as high as their recipes say', () => {
    const corners = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 20, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)));
    };
    const top = (shape: Parameters<typeof corners>[0], look: 'whole' | 'ruin' = 'whole') => Math.max(...corners(shape, look).map(([, , z]) => z!)) - 30;
    const all: [Parameters<typeof corners>[0], number, number][] = [
      [{ kind: 'minar', diameter: 14.3, height: 72.5, top: 2.7, storeys: 5, marble: 2 }, 72, 74], [{ kind: 'minar', diameter: 25, height: 24.5, top: 24, storeys: 1, rubble: true }, 24, 25],
      [{ kind: 'mausoleum', side: 47, height: 21, plan: 'chamfered', plinth: [91, 7], chhatris: 5, dome: { diameter: 26, top: 42 } }, 42, 50],
      [{ kind: 'mausoleum', side: 15, height: 9, plan: 'octagon', verandah: true, dome: { diameter: 12, top: 22 } }, 21, 25],
      [{ kind: 'mausoleum', side: 28, height: 17, plinth: [50, 3], towers: 27, dome: { diameter: 17, top: 31, bulb: true } }, 30, 36],
      [{ kind: 'masjid', width: 96, depth: 96, height: 7, plinth: 9, hall: [61, 27, 13], domes: 3, dome: { diameter: 18, top: 44, bulb: true, striped: true }, minarets: 49, gates: 22 }, 48, 53],
      [{ kind: 'masjid', width: 20, depth: 14, height: 8, hall: [20, 14, 8], court: false }, 7, 13], [{ kind: 'pavilion', width: 30, depth: 20, height: 8, chhatris: true, domes: 2 }, 8, 24],
      [{ kind: 'darwaza', width: 40, depth: 28, height: 23, towers: 30 }, 35, 42], [{ kind: 'petals', diameter: 70, height: 34 }, 33, 35],
    ];
    for (const [shape, low, high] of all) {
      for (const look of ['whole', 'ruin'] as const) expect(corners(shape, look).flat().every(Number.isFinite), `${shape.kind} ${look}`).toBe(true);
      expect(top(shape), shape.kind).toBeGreaterThan(low);
      expect(top(shape), shape.kind).toBeLessThan(high);
    }
    // A ruined mosque keeps its screen of arches but loses its hall and domes.
    const quwwat: Parameters<typeof corners>[0] = { kind: 'masjid', width: 90, depth: 100, height: 6, hall: [90, 18, 9], screen: 16 };
    expect(top(quwwat, 'ruin')).toBeLessThan(17);
  });

  it('opens the atria and gardens of a Roman house to the sky, and leaves only its columns where the map has its walls', () => {
    const solids = (shape: Parameters<typeof addLandmark>[1]['shape'], look: Look = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 20], turn: 30, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      const zs = Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true));
      expect(zs.every(Number.isFinite)).toBe(true);
      return { top: Math.max(...zs) - 20, count: out.count };
    };
    const house: Parameters<typeof solids>[0] = { kind: 'domus', width: 20, depth: 40, height: 6, atria: [[0, 10, 7, 8]], gardens: [[0, -9, 12, 14]] };
    const whole = solids(house);
    expect(whole.top).toBeGreaterThan(6);
    expect(whole.top).toBeLessThan(12);
    const ruin = solids(house, 'ruin'), floor = solids(house, 'floor');
    expect(ruin.top).toBeLessThan(5);
    expect(floor.count).toBeGreaterThan(0);
    expect(floor.count).toBeLessThan(ruin.count);
  });

  it('builds the temples, theatres, baths and ships of Corinth, and leaves its ruins lower than they were', () => {
    const top = (shape: Shape, look: Look = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 70], turn: 71, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      const zs = Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true));
      expect(zs.length).toBeGreaterThan(0);
      expect(zs.every(Number.isFinite)).toBe(true);
      return Math.max(...zs) - 70;
    };
    const temple = { kind: 'greek', width: 21.5, depth: 53.8, step: 1.6, column: 7.2, front: 6, side: 15, stone: 'poros' } as const;
    expect(top(temple)).toBeGreaterThan(9);
    expect(top({ ...temple, standing: 7 }, 'ruin')).toBeLessThan(top(temple));
    const theatre: Shape = { kind: 'cavea', diameter: 124, height: 20, orchestra: 27, angle: 200, stage: [60, 14, 17] };
    expect(top(theatre)).toBeGreaterThanOrEqual(17);
    expect(top(theatre, 'ruin')).toBeLessThan(top(theatre));
    const others: Shape[] = [
      { kind: 'stade', length: 200, width: 60, height: 7, track: [27, 181] }, { kind: 'circus', length: 390, width: 58, height: 5, obelisks: 1 },
      { kind: 'sheds', width: 90, depth: 28, height: 6, count: 6 }, { kind: 'ship', width: 7, depth: 24, height: 4, masts: 1 },
      { kind: 'cairene', width: 5.4, depth: 13, height: 4.5, domes: [{ at: [0, 1], diameter: 4, top: 7 }] }, { kind: 'rock', width: 14, depth: 15, height: 7.5 },
      { kind: 'spire', diameter: 4, height: 16, cap: 'dome', stone: 'white' },
    ];
    for (const shape of others) expect(top(shape)).toBeGreaterThan(3);
  });

  it('builds the compounds, towers and carved rocks of Cusco as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 3400], turn: 30, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      const zs = Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true));
      expect(zs.every(Number.isFinite), shape.kind).toBe(true);
      return Math.max(...zs) - 3400;
    };
    const kancha = { kind: 'kancha', width: 60, depth: 50, height: 4.5, rooms: 2 } as const;
    // Steep thatch rises over the rooms, and a ruin keeps only the foot of its walls.
    expect(top(kancha)).toBeGreaterThan(7);
    expect(top(kancha)).toBeLessThan(11);
    expect(top(kancha, 'ruin')).toBeLessThan(3);
    expect(top({ ...kancha, curve: true })).toBeGreaterThan(7);
    expect(top({ kind: 'kancha', width: 80, depth: 16, height: 5.5, hall: true })).toBeGreaterThan(10);
    expect(top({ kind: 'torreon', diameter: 22, height: 20, rings: 3 })).toBeGreaterThan(25);
    expect(top({ kind: 'torreon', diameter: 22, height: 20, rings: 3 }, 'ruin')).toBeLessThan(2);
    expect(top({ kind: 'rock', width: 22, depth: 16, height: 7 })).toBeCloseTo(7, 0);
    expect(top({ kind: 'baroque', width: 46, depth: 85, height: 21, towers: 33, colour: 'andesite' })).toBeGreaterThan(32);
  });

  it('builds the churches and towers of Moscow as high as they are', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape']) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 30;
    };
    expect(top({ kind: 'onion', width: 25, depth: 33, height: 20, top: 45, domes: 5, dome: 9 })).toBeCloseTo(45, -1);
    expect(top({ kind: 'tented', width: 11, height: 22, top: 62 })).toBeCloseTo(62, -1);
    // The oldest churches, of Novgorod: domes like helmets, two by the front, and one over a tower for the stairs.
    expect(top({ kind: 'onion', width: 27, depth: 35, height: 22, top: 38, domes: 5, dome: 7, helm: true, stair: { at: [16, 14], side: 8, dome: 4, top: 30 } })).toBeCloseTo(38, -1);
    expect(top({ kind: 'onion', width: 18, depth: 26, height: 20, top: 32, domes: 3, helm: true })).toBeCloseTo(32, -1);
    expect(top({ kind: 'millennium', diameter: 9, height: 15.7 })).toBeCloseTo(15.7, 0);
    expect(top({ kind: 'zvonnitsa', width: 19, depth: 5, height: 20, arches: 5 })).toBeGreaterThan(19);
    expect(top({ kind: 'logchurch', width: 9, depth: 9, height: 7, top: 26, tented: true })).toBeCloseTo(26, 0);
    expect(top({ kind: 'logchurch', width: 20, depth: 20, height: 12, top: 30, domes: 13 })).toBeCloseTo(30, -1);
    // Riga: a brick church with two galleries in its spire, the TV tower on three legs and the National Library.
    expect(top({ kind: 'riga', width: 36, depth: 86, height: 35, side: 15, square: 50, top: 90, tiers: 2, low: 13 })).toBeCloseTo(90, 0);
    expect(top({ kind: 'riga', width: 40, depth: 86, height: 32, side: 14, square: 62, top: 123, tiers: 3, low: 15 })).toBeCloseTo(123, 0);
    expect(top({ kind: 'tripod', diameter: 80, height: 368 })).toBeCloseTo(368, 0);
    expect(top({ kind: 'gaisma', width: 44, depth: 172, height: 68 })).toBeCloseTo(68, 0);
    expect(top({ kind: 'kremlin', side: 13, height: 40, top: 80, tiers: 3, star: true })).toBeCloseTo(80, 0);
    expect(top({ kind: 'kremlin', side: 18, height: 13.5, round: true })).toBeLessThan(17);
    expect(top({ kind: 'kremlin', side: 8, height: 15, top: 32, tiers: 1, pair: 18 })).toBeCloseTo(32, 0);
    expect(top({ kind: 'belfry', side: 21, height: 81, tiers: 3 })).toBeCloseTo(81, 0);
    expect(top({ kind: 'vysotka', width: 75, depth: 55, height: 120, top: 240, wings: [160, 80, 55] })).toBeCloseTo(240, 0);
    expect(top({ kind: 'hyperboloid', diameter: 40, height: 160, sections: 6 })).toBeCloseTo(160, 0);
    expect(top({ kind: 'stepped', width: 24, depth: 24, height: 12, steps: 5 })).toBeCloseTo(12, 0);
    expect(top({ kind: 'telecom', diameter: 60, height: 540, pod: 328 })).toBeCloseTo(540, 0);
  });

  it('draws the Canton Tower in to a waist two thirds up, and the memorial hall of Guangzhou to its point', () => {
    const corners = (shape: Parameters<typeof addLandmark>[1]['shape']) => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 0], turn: 0, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)));
    };
    const tower = corners({ kind: 'canton', width: 80, depth: 60, height: 454, top: 604 });
    const reach = (low: number, high: number) => Math.max(...tower.filter(([, , z]) => z! >= low && z! <= high).map(([x, y]) => Math.hypot(x!, y!)));
    expect(Math.max(...tower.map(([, , z]) => z!))).toBeCloseTo(604, 0);
    expect(reach(270, 305)).toBeLessThan(reach(0, 10) * 0.6);
    expect(reach(270, 305)).toBeLessThan(reach(440, 454) * 0.85);
    expect(Math.max(...corners({ kind: 'zhongshan', width: 71, height: 52 }).map(([, , z]) => z!))).toBeCloseTo(52, 0);
  });

  it('builds the lighthouse of Alexandria, whole and in ruins, and the tilted roof of its library, as high as their recipes say', () => {
    const corners = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 20, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)));
    };
    const top = (shape: Parameters<typeof corners>[0], look: 'whole' | 'ruin') => Math.max(...corners(shape, look).map(([, , z]) => z!)) - 30;
    const pharos = { kind: 'pharos', width: 30, depth: 30, height: 103 } as const;
    const tilted = { kind: 'tilted', width: 160, depth: 160, height: 32, low: 2 } as const;
    for (const shape of [pharos, tilted]) for (const look of ['whole', 'ruin'] as const) expect(corners(shape, look).flat().every(Number.isFinite)).toBe(true);
    expect(top(pharos, 'whole')).toBeGreaterThan(100);
    expect(top(pharos, 'whole')).toBeLessThan(106);
    expect(top(pharos, 'ruin')).toBeLessThan(35);
    expect(top(tilted, 'whole')).toBeCloseTo(32, 0);
  });

  it('builds the Umayyad Mosque, the minarets of Damascus and a fort of square towers as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 690], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 690;
    };
    const mosque: Shape = { kind: 'umayyad', width: 157, depth: 100, height: 15, court: [122, 50], hall: 37, dome: { diameter: 16, top: 36 } };
    expect(top(mosque)).toBeCloseTo(36, 0);
    // Only the Roman walls and their corner towers stand in a ruin.
    expect(top(mosque, 'ruin')).toBeCloseTo(18, 0);
    for (const style of ['syrian', 'needle'] as const) {
      const spire = { ...mosque, minarets: [{ at: [60, -45] as [number, number], height: 77, style }] };
      expect(top(spire)).toBeGreaterThan(77);
      expect(top(spire)).toBeLessThan(79.5);
    }
    expect(top({ kind: 'fort', wall: 9, square: true, towers: [[0, 0, 12, 15], [80, 0, 12, 16], [80, 60, 12, 15]] })).toBeCloseTo(16, 0);
  });

  it('builds the mosques, shrines, riads and tanneries of Fez as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 300], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 300;
    };
    const mosque: Shape = { kind: 'jamaa', width: 88, depth: 74, height: 9, court: [46, 20], aisles: 10, nave: 7, minaret: { at: [-26, 28], height: 26.75, side: 5.5 } };
    // The finial stands a little above the minaret's height.
    expect(top(mosque)).toBeGreaterThan(26.75);
    expect(top(mosque)).toBeLessThan(27.8);
    expect(top({ kind: 'jamaa', width: 38, depth: 34, height: 9, pyramid: { at: [0, -8], side: 12, top: 24 } })).toBeCloseTo(24, 0);
    expect(top({ kind: 'jamaa', width: 30, depth: 30, height: 8, roofs: 'flat' })).toBeCloseTo(8, 0);
    expect(top({ ...mosque, minaret: undefined }, 'ruin')).toBeLessThan(9);
    expect(top({ kind: 'riad', width: 80, depth: 56, height: 9, court: [46, 32] })).toBeCloseTo(9, 0);
    expect(top({ kind: 'tannery', width: 80, depth: 46, rows: 9, columns: 16 })).toBeLessThan(1);
  });

  it('builds the platforms and pagodas of Xi\'an as high as they are', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 400], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 400;
    };
    const hall: Shape = { kind: 'tai', width: 80, depth: 45, height: 15.6, tiers: 3, faced: true, hall: [67, 30, 20] };
    expect(top(hall)).toBeGreaterThan(34);
    expect(top(hall)).toBeLessThan(38);
    // A ruin is a worn mound, about half the platform's height.
    expect(top(hall, 'ruin')).toBeCloseTo(15.6 * 0.55, 0);
    expect(top({ kind: 'tai', width: 175, depth: 175, height: 29, top: 0.3 })).toBeCloseTo(29, 0);
    const pagoda = { kind: 'ta', width: 45, depth: 45, height: 64.1, body: 25, storeys: 7, base: 4.2 } as const;
    expect(top(pagoda)).toBeCloseTo(64.1, 0);
    expect(top({ kind: 'ta', width: 20, depth: 20, height: 43.4, body: 11.4, storeys: 13, base: 3, style: 'dense', broken: true })).toBeCloseTo(43.4, 0);
  });

  it('builds the mosques, palaces, minarets, bazaar and pigeon towers of Isfahan as high as their recipes say', () => {
    const corners = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 46, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)));
    };
    const top = (shape: Parameters<typeof corners>[0], look: 'whole' | 'ruin' = 'whole') => Math.max(...corners(shape, look).map(([, , z]) => z!)) - 30;
    const all: [Parameters<typeof corners>[0], number, number][] = [
      [{ kind: 'iwan', width: 100, depth: 126, height: 13, court: [60, 66], iwans: 4, iwan: 33, colour: 'tiled', dome: { diameter: 25, top: 52, glaze: 'blue' },
         minarets: [{ at: [-16, -28], height: 48 }, { at: [16, -28], height: 48 }] }, 51, 56],
      [{ kind: 'iwan', width: 26, depth: 26, height: 14, dome: { diameter: 13, top: 32, glaze: 'cream' } }, 31, 35],
      [{ kind: 'iwan', width: 32, depth: 14, height: 14, portal: [22, 27.5] }, 26, 30],
      [{ kind: 'talar', width: 28, depth: 36, height: 38, porch: [15, 6], base: 13, colour: 'brick' }, 37, 40],
      [{ kind: 'talar', width: 30, depth: 30, height: 14, plan: 'octagon', lantern: 7 }, 18, 22],
      [{ kind: 'menar', diameter: 6.5, height: 54, glaze: 'turquoise' }, 53, 55],
      [{ kind: 'dovecote', diameter: 12, height: 13, turrets: 8 }, 12, 16],
      [{ kind: 'bazaar', width: 8, height: 7, path: [[0, 0], [100, 40], [180, 120]] }, 8, 11],
    ];
    for (const [shape, low, high] of all) {
      for (const look of ['whole', 'ruin'] as const) expect(corners(shape, look).flat().every(Number.isFinite), `${shape.kind} ${look}`).toBe(true);
      expect(top(shape), shape.kind).toBeGreaterThan(low);
      expect(top(shape), shape.kind).toBeLessThan(high);
    }
    // A ruined court keeps only broken walls of mud brick.
    expect(top({ kind: 'iwan', width: 100, depth: 40, height: 6, colour: 'mud' }, 'ruin')).toBeLessThan(6);
  });

  it('builds the Tower of Belém, the Monument to the Discoveries and Cristo Rei as high as their recipes say', () => {
    const corners = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 30], turn: 200, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Array.from({ length: out.count }, (_, i) => [0, 4, 8].map((at) => view.getFloat32(i * SOLID_STRIDE + at, true)));
    };
    const all: [Parameters<typeof corners>[0], number, number][] = [
      [{ kind: 'belem', width: 12, depth: 50, height: 30, bastion: [24, 30, 9] }, 29, 32],
      [{ kind: 'padrao', width: 20, depth: 46, height: 52 }, 51, 53],
      [{ kind: 'cristo', height: 110, foot: 82 }, 108, 112],
    ];
    for (const [shape, low, high] of all) {
      for (const look of ['whole', 'ruin'] as const) expect(corners(shape, look).flat().every(Number.isFinite), `${shape.kind} ${look}`).toBe(true);
      const top = Math.max(...corners(shape).map(([, , z]) => z!)) - 30;
      expect(top, shape.kind).toBeGreaterThan(low);
      expect(top, shape.kind).toBeLessThan(high);
    }
    // A cable-stayed bridge has no main cables sagging between its towers, so nothing hangs low over the middle of its span.
    const bridge = { kind: 'hanging', length: 420, side: 203, width: 31, deck: 50, height: 150 } as const;
    const middle = (shape: Parameters<typeof corners>[0]) => corners(shape).filter(([, y, z]) => Math.abs(y!) < 20 && z! - 30 > 52).length;
    expect(middle(bridge)).toBeGreaterThan(0);
    expect(middle({ ...bridge, stayed: true })).toBe(0);
  });

  it('builds the ribbed domes and the observatory of Samarkand as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' | 'floor' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 700], turn: 343, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 700;
    };
    const tomb: Shape = { kind: 'iwan', width: 30, depth: 30, height: 15, dome: { diameter: 15, top: 36, ribs: 32 } };
    // The finial stands a little over the dome's top.
    expect(top(tomb)).toBeGreaterThan(36);
    expect(top(tomb)).toBeLessThan(38.5);
    const observatory: Shape = { kind: 'observatory', diameter: 46, height: 31, arc: 80 };
    expect(top(observatory)).toBeCloseTo(34.5, 0);
    // Its foundations, and since 1908 the vault over the arc.
    expect(top(observatory, 'floor')).toBeLessThan(1.6);
    expect(top(observatory, 'ruin')).toBeCloseTo(8.5, 0);
  });

  it('builds the shrines, mansions, gate and poets’ tombs of Shiraz as high as their recipes say', () => {
    const high = (shape: Shape, look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 1500], turn: 30, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 1500;
    };
    const cases: [Shape, number, number][] = [
      // The spike on a dome stands a little above its top.
      [{ kind: 'gonbad', width: 50, depth: 68, height: 12, porch: [7, 10], dome: { diameter: 17, top: 37, at: [0, -8] }, minarets: [{ at: [-22, 24], height: 11 }] }, 37, 40],
      [{ kind: 'hafezieh', diameter: 13, column: 10, height: 15.5 }, 15.5, 17.5],
      [{ kind: 'hafezieh', diameter: 8, column: 4.5, height: 9.5, columns: 4 }, 9.5, 11.5],
      [{ kind: 'khoda', width: 12, depth: 14, height: 6.5, tower: 3.4 }, 6.4, 7.5],
      [{ kind: 'emarat', width: 36, depth: 14, height: 14, porch: [12, 6, 2], crest: 6 }, 19.5, 21],
      [{ kind: 'emarat', width: 26, depth: 11, height: 9, porch: [9, 4, 2] }, 9, 10],
      [{ kind: 'taq', width: 22.5, depth: 7, height: 17, arch: [9.5, 11.5], room: 5 }, 17, 19],
      [{ kind: 'saadieh', width: 30, depth: 17, height: 17, span: 8, porch: 5 }, 16.5, 19],
    ];
    for (const [shape, least, most] of cases) {
      expect(high(shape), shape.kind).toBeGreaterThanOrEqual(least);
      expect(high(shape), shape.kind).toBeLessThanOrEqual(most);
      expect(high(shape, 'ruin'), shape.kind).toBeLessThanOrEqual(high(shape));
    }
  });

  it('builds the stone pagodas and Cheomseongdae of Gyeongju as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 40], turn: 180, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 40;
    };
    const seokgatap: Shape = { kind: 'seoktap', base: 4.4, height: 10.75, storeys: 3 };
    expect(top(seokgatap)).toBeCloseTo(10.75, 0);
    // Bunhwangsa keeps three of its storeys, without the finial.
    const bunhwangsa: Shape = { kind: 'seoktap', base: 13, height: 9.3, storeys: 9, brick: true, standing: 3 };
    expect(top(bunhwangsa)).toBeLessThan(9.4);
    expect(top(bunhwangsa)).toBeGreaterThan(6);
    const cheomseongdae: Shape = { kind: 'cheomseong', base: 5.35, diameter: 4.93, top: 2.85, height: 9.17 };
    expect(top(cheomseongdae)).toBeCloseTo(9.17, 0);
  });

  it('builds the Dome of the Rock, the Holy Sepulchre and the Temple of Jerusalem as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 740], turn: 0, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 740;
    };
    const dome: Shape = { kind: 'qubba', width: 44, depth: 44, height: 11.5, drum: [23.5, 22.5], dome: { diameter: 23, top: 35.5 } };
    // The crescent's finial stands a little over the dome.
    expect(top(dome)).toBeGreaterThan(35.5);
    expect(top(dome)).toBeLessThan(38);
    expect(top({ ...dome, dome: { diameter: 23, top: 35.5, surface: 'lead' } })).toBeLessThan(38);
    expect(top(dome, 'ruin')).toBeCloseTo(12.5, 0);
    const church: Shape = { kind: 'sepulchre', width: 40, depth: 95, height: 22, rotunda: 36, top: 36, dome: { diameter: 12, top: 32 }, tower: { at: [-24, -4], side: 9, height: 32 } };
    expect(top(church)).toBeCloseTo(36, 0);
    expect(top({ kind: 'sepulchre', width: 40, depth: 150, height: 18, rotunda: 34, top: 30, basilica: [40, 58, 20], atrium: 26 })).toBeCloseTo(30, 0);
    expect(top({ kind: 'hekhal', width: 52, depth: 52, height: 50, body: [36, 46] })).toBeCloseTo(53.6, 0);
  });

  it('builds the temples, stupas and stone towers of Kathmandu as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 1300], turn: 90, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 1300;
    };
    const nyatapola: Shape = { kind: 'degah', width: 26, depth: 26, height: 30, roofs: 5, plinth: [9, 5], body: 9 };
    expect(top(nyatapola)).toBeCloseTo(30, 0);
    expect(top({ kind: 'degah', width: 18.7, depth: 18.7, height: 17.3, roofs: 3, plinth: [1, 1], body: 18, open: true })).toBeCloseTo(17.3, 0);
    expect(top({ kind: 'degah', width: 10, depth: 10, height: 15, roofs: 3, plinth: [1.2, 2], body: 6, sides: 8, gilt: 3 })).toBeCloseTo(15, 0);
    // A fallen temple is its plinth and a heap of bricks on it.
    expect(top(nyatapola, 'ruin')).toBeLessThan(13);
    const boudha: Shape = { kind: 'stupa', diameter: 37, height: 36, base: [82, 6, 3] };
    expect(top(boudha)).toBeCloseTo(36, 0);
    expect(top({ kind: 'stupa', diameter: 18, height: 8, grass: true })).toBeCloseTo(8, 0);
    expect(top({ kind: 'shikhara', width: 13, depth: 13, height: 21, storeys: 3 })).toBeCloseTo(21, 0);
    expect(top({ kind: 'shikhara', width: 9, depth: 9, height: 20, brick: true })).toBeCloseTo(20, 0);
    expect(top({ kind: 'shikhara', width: 9, depth: 9, height: 20, brick: true }, 'ruin')).toBeLessThan(4);
  });

  it('builds the mosques and tombs of banco of Timbuktu as high as their recipes say', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 260], turn: 90, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 260;
    };
    const sankore: Shape = { kind: 'sahel', width: 30, depth: 30, height: 6, court: [12, 12], towers: [{ at: [0, -9], side: 7, height: 15 }] };
    expect(top(sankore)).toBeCloseTo(15, 0);
    // Without a tower the pinnacles of the buttresses stand a little above the walls.
    const tomb: Shape = { kind: 'sahel', width: 6, depth: 6, height: 3.5, tomb: true };
    expect(top(tomb)).toBeGreaterThan(3.5);
    expect(top(tomb)).toBeLessThan(5.5);
    // A tomb pulled down is a ring of low walls.
    expect(top(tomb, 'ruin')).toBeLessThan(2.5);
  });

  it('builds the houses, gates and fountains of Machu Picchu with gables that stand when the thatch is gone', () => {
    const top = (shape: Parameters<typeof addLandmark>[1]['shape'], look: 'whole' | 'ruin' = 'whole') => {
      const out = new Solids();
      addLandmark(out, { at: [0, 0, 2430], turn: 30, shape, phases: [{ from: 0, to: 1, look }] });
      const view = new DataView(out.done());
      return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 2430;
    };
    const house: Shape = { kind: 'wasi', width: 8, depth: 5, height: 3, rooms: 2 };
    // The gables rise 1.2 m for each metre in from the eaves, and the thatch a little higher.
    expect(top(house, 'ruin')).toBeCloseTo(3 + 2.5 * 1.2 * (1 - 0.75 / 5), 1);
    expect(top(house)).toBeGreaterThan(top(house, 'ruin'));
    expect(top({ kind: 'wasi', width: 14, depth: 4, height: 3.6, gate: true })).toBeCloseTo(3.6, 1);
    expect(top({ kind: 'wasi', width: 14, depth: 1.8, height: 6, gate: true, open: true })).toBeCloseTo(6, 1);
    expect(top({ kind: 'wasi', width: 2, depth: 1.5, height: 1.2, fountain: true })).toBeCloseTo(1.2, 1);
    expect(top({ kind: 'wasi', width: 10, depth: 8, height: 4, curve: true, plinth: 2.5 }, 'ruin')).toBeCloseTo(6.5, 1);
  });

  it('makes a block of each house far away, as large as the house, turned as it is, in its years', () => {
    // A house of 20 by 10 metres turned by 30 degrees, with a hipped roof 3 metres high and 4 metres deep.
    const [c, s] = [Math.cos(Math.PI / 6), Math.sin(Math.PI / 6)];
    const ring = [[-100, -50], [100, -50], [100, 50], [-100, 50]].flatMap(([x, y]) => [Math.round(300 + x! * c - y! * s), Math.round(-200 + x! * s + y! * c)]);
    const tile = new Int16Array([1, 1, 0, 0, 3 + (1 << 8), 4, 0, 7, -15, 20, 90, 30, 40, 1650, 1900, ...ring]);
    const view = new DataView(readBlocks(tile.buffer).groups[0]!.blocks);
    const shorts = Array.from({ length: 10 }, (_, i) => view.getInt16(i * 2, true));
    expect(shorts.slice(0, 2)).toEqual([300, -200]);
    expect(shorts.slice(4)).toEqual([-15, 110, 30, 40, 1650, 1900]);
    // The turn in 256ths of a right angle, with the halves along and across it.
    const turn = (view.getUint8(27) / 256) * 90;
    const halves = shorts.slice(2, 4);
    expect(turn === 30 || halves[0]! > halves[1]! ? [turn, halves] : [turn + 90, halves.reverse()]).toEqual([expect.closeTo(30, 0), [100, 50]]);
  });

  it('shrinks the block of a house with a yard or a bend to the house’s own area', () => {
    // An L of 20 by 20 metres without a corner of 10 by 10 has three quarters of its box's area.
    const ell = [0, 0, 200, 0, 200, 100, 100, 100, 100, 200, 0, 200];
    const tile = new Int16Array([1, 1, 0, 0, 3, 6, 0, 7, 0, 0, 90, 0, 0, 0, 9999, ...ell]);
    const view = new DataView(readBlocks(tile.buffer).groups[0]!.blocks);
    expect([view.getInt16(4, true), view.getInt16(6, true)]).toEqual([87, 87]);
    expect(boxAround([[0, 0], [4, 0], [4, 2], [0, 2], [2, 1]])).toMatchObject({ middle: [2, 1], halves: [2, 1] });
  });

  it('keeps the shape of a house far away whose block would fill a large yard', () => {
    // 40 by 40 metres around a yard of 30 by 30.
    const ring = (low: number, high: number) => [low, low, high, low, high, high, low, high];
    const tile = new Int16Array([1, 1, 0, 0, 3, 4, 1, 7, 0, 0, 90, 0, 0, 0, 9999, 4, ...ring(-200, 200), ...[-150, -150, -150, 150, 150, 150, 150, -150]]);
    const { groups, kept } = readBlocks(tile.buffer);
    expect(groups).toHaveLength(0);
    expect(kept[0]!.walls.byteLength / WALL_STRIDE).toBe(8);
  });

  it('builds the block far houses are drawn from: the two walls one sees and a top, then four slopes', () => {
    const { corners, triangles, flat } = blockShape();
    expect([corners.length / 4, flat, triangles.length]).toEqual([28, 18, 42]);
    expect(Math.max(...triangles.subarray(0, flat))).toBe(11);
    // The shaders interpolate the face, so the three corners of a triangle must agree on it (HEADER in gl/shaders.ts).
    for (let i = 0; i < triangles.length; i += 3) expect(new Set([0, 1, 2].map((k) => corners[triangles[i + k]! * 4 + 3])).size).toBe(1);
  });

  it('puts the blocks with sloping roofs first', () => {
    const square = [0, 0, 100, 0, 100, 100, 0, 100];
    const house = (roof: number, rise: number, slope: number) => [3 + (roof << 8), 4, 0, 7, 0, 0, 90, rise, slope, 0, 9999, ...square];
    const tile = new Int16Array([1, 3, 0, 0, ...house(0, 0, 0), ...house(1, 30, 40), ...house(1, 0, 40)]);
    const [group] = readBlocks(tile.buffer).groups;
    expect(group!.sloped).toBe(1);
    expect(new DataView(group!.blocks).getInt16(12, true)).toBe(30);
  });

  it('cuts the streets into parts that 16-bit indices reach', () => {
    const ways = Array.from({ length: 5 }, (_, i) => ({ from: 0, to: 10, width: 6, surface: 'stone' as const, points: [[i * 10, 0], [i * 10, 90]] as [number, number][] }));
    const { corners, triangles, parts } = strips(ways, 30, 20);
    // Each street has eight corners, so two fit in a part of at most 20.
    expect(parts).toEqual([{ first: 0, start: 0, count: 36 }, { first: 16, start: 36, count: 36 }, { first: 32, start: 72, count: 18 }]);
    expect(corners.byteLength / WAY_STRIDE).toBe(40);
    for (const { first, start, count } of parts) expect(Math.max(...triangles.subarray(start, start + count)) + first).toBeLessThan(40);
  });

  it('refuses a tile of another version', () => {
    expect(() => readTile(new Int16Array([3, 0, 0, 0]).buffer)).toThrow('version 3');
  });

  it('reads the stands of closed woods after the trees of a tile of version 2', () => {
    const tree = [10, 20, 125, 7, 1000, 2000];
    const stand = [30, 40, 200, 253, -32_765, 253, -1100, 1700];
    const { trees, stands } = readTile(new Int16Array([2, 0, 1, 0, 1, ...tree, ...stand]).buffer);
    expect([...new Int16Array(trees)]).toEqual(tree);
    expect(stands.byteLength).toBe(STAND_STRIDE);
    expect([...new Int16Array(stands)]).toEqual(stand);
    expect(readTile(new Int16Array([1, 0, 1, 0, ...tree]).buffer).stands.byteLength).toBe(0);
  });

  it('builds the landmarks, as large as they are', () => {
    const city = new CitySolids(index);
    const { runs } = city;
    expect(runs).toHaveLength(1);
    expect(runs[0]).toMatchObject({ landmark: 'arena', from: 80, to: 9999 });
    const made = city.make(city.groups.map(({ key }) => key));
    expect(made.flatMap(({ pieces }) => pieces).reduce((sum, { count }) => sum + count, 0) * SOLID_STRIDE).toBe(made.reduce((sum, { bytes }) => sum + bytes, 0));
    expect(runs[0]!.reach).toBeGreaterThan(110);
    expect(runs[0]!.reach).toBeLessThan(135);
  });

  it('makes a street of pieces that follow the ground, as wide as it is', () => {
    const { corners, triangles } = strips([{ from: 0, to: 10, width: 6, surface: 'stone', points: [[0, 0], [0, 90]] }]);
    expect(corners.byteLength / WAY_STRIDE).toBe(8);
    expect(triangles).toHaveLength(18);
    const at = new DataView(corners);
    expect([at.getFloat32(0, true), at.getFloat32(WAY_STRIDE, true)].sort()).toEqual([-3, 3]);
  });
});

describe('khmer temples', () => {
  const highest = (shape: Shape, look: 'whole' | 'ruin' | 'early' = 'whole') => {
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 30], turn: 90, shape, phases: [{ from: 0, to: 1, look }] });
    const view = new DataView(out.done());
    return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 30;
  };
  const wat: Shape = {
    kind: 'khmer', width: 215, depth: 187, height: 65, tiers: [[215, 187, 3.5], [115, 100, 10.5], [66, 66, 23]],
    galleries: [[215, 187, 3.5, 9, 10], [115, 100, 10.5, 16, 6]], towers: [[0, 0, 16, 65], [-25, -25, 10, 54]],
  };

  it('builds terraces, galleries and towers up to the top of the highest tower', () => {
    expect(highest(wat)).toBeCloseTo(65, 0);
  });

  it('leaves a ruin lower and draws no towers on a temple still being built', () => {
    expect(highest(wat, 'ruin')).toBeLessThan(55);
    expect(highest(wat, 'early')).toBeLessThan(30);
  });
});

describe('the caves of Longmen and the Axis of Heaven', () => {
  const highest = (shape: Shape) => {
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 30], turn: 90, shape, phases: [{ from: 0, to: 1, look: 'whole' }] });
    const view = new DataView(out.done());
    return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 30;
  };

  it('frames a niche in rock that rises above it, and seats its Buddha inside it', () => {
    expect(highest({ kind: 'niche', width: 36, depth: 39, height: 30, figure: 17 })).toBeCloseTo(32.5, 0);
    expect(highest({ kind: 'niche', width: 11, depth: 12, height: 8, figure: 0 })).toBeCloseTo(10.5, 0);
  });

  it('raises the pillar on its mountain of iron to its full height', () => {
    expect(highest({ kind: 'tianshu', width: 20, depth: 20, base: 6, diameter: 3.6, height: 31 })).toBeCloseTo(31, 0);
  });
});

describe('pitched roofs over outlines', () => {
  type Ring = [number, number][];
  // A ring that runs anticlockwise around corners, turned `turn` degrees anticlockwise.
  const turned = (ring: Ring, turn = 0): Ring => ring.map(([x, y]) => {
    const [c, s] = [Math.cos((turn * Math.PI) / 180), Math.sin((turn * Math.PI) / 180)];
    return [x * c - y * s, x * s + y * c];
  });
  const box = (x0: number, y0: number, x1: number, y1: number): Ring => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  const ell: Ring = [[0, 0], [80, 0], [80, 12], [12, 12], [12, 60], [0, 60]];
  const corners = (outline: Ring[][], shape: Shape, look: 'whole' | 'ruin' = 'whole') => {
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 30], turn: 0, shape, phases: [{ from: 0, to: 1, look }], outline });
    const view = new DataView(out.done());
    return Array.from({ length: out.count }, (_, i) => ({
      at: [0, 4, 8].map((o) => view.getFloat32(i * SOLID_STRIDE + o, true)) as [number, number, number],
      up: view.getInt8(i * SOLID_STRIDE + 22), material: view.getUint8(i * SOLID_STRIDE + 28),
    }));
  };
  const top = (outline: Ring[][], shape: Shape, look: 'whole' | 'ruin' = 'whole') => Math.max(...corners(outline, shape, look).map(({ at }) => at[2])) - 30;
  const facade = (roof?: Extract<Shape, { kind: 'facade' }>['roof']): Shape => ({ kind: 'facade', height: 20, colour: 'brick', ...(roof ? { roof } : {}) });

  it('cut an L into a long wing and one that runs into its roof, on whatever axes the walls follow', () => {
    for (const turn of [0, 30, -62]) {
      const { angle, wings: found } = wings([turned(ell, turn)]);
      expect(found).toHaveLength(2);
      const [long, short] = found as [(typeof found)[number], (typeof found)[number]];
      expect(Math.max(long.u1 - long.u0, long.v1 - long.v0)).toBeCloseTo(80, 0);
      expect(Math.max(short.u1 - short.u0, short.v1 - short.v0)).toBeCloseTo(48, 0);
      expect(long.alongU).not.toBe(short.alongU);
      // The short wing reaches on to the long one's ridge and ends inside its roof; its far end and both of the long one's are free.
      expect([...short.reach].map((x) => Math.round(x * 1e6) / 1e6).sort()).toEqual([0, 6]);
      expect(short.inside.filter(Boolean)).toHaveLength(1);
      expect(long.inside).toEqual([false, false]);
      expect((((angle * 180) / Math.PI - turn) % 90 + 90) % 90).toBeCloseTo(0, 3);
    }
  });

  it('cut a castle around a court into four wings, the two shorter ending in the longer ones, and leave a round tower flat', () => {
    const court = box(-40, -30, 40, 30).concat();
    const yard = box(-28, -18, 28, 18).reverse();
    expect(wings([court, yard]).wings.map((w) => w.inside.filter(Boolean).length).sort()).toEqual([0, 0, 2, 2]);
    const round = Array.from({ length: 24 }, (_, i): [number, number] => [12 * Math.cos((i / 24) * Math.PI * 2), 12 * Math.sin((i / 24) * Math.PI * 2)]);
    expect(wings([round]).wings).toHaveLength(0);
    expect(wings([[[0, 0], [60, 0], [0, 40]]]).wings).toHaveLength(0);
  });

  it('leave a facade or an outline without one as flat as before, and raise one with it to its ridge', () => {
    const outline = [[turned(box(-40, -6, 40, 6), 20)]];
    expect(top(outline, facade())).toBeCloseTo(20.7, 1);
    expect(top(outline, facade('gable'))).toBeCloseTo(20.7, 1);
    expect(corners(outline, facade('iron'))).toEqual(corners(outline, facade()));
    // A wing 12 metres deep at 45 degrees rises 6 metres, at 60 degrees 6 times the root of 3, and no higher than its rise.
    expect(top(outline, facade({ kind: 'hipped' }))).toBeCloseTo(26.7, 1);
    expect(top(outline, facade({ kind: 'gable', pitch: 60 }))).toBeCloseTo(20.7 + 6 * Math.sqrt(3), 1);
    expect(top(outline, facade({ kind: 'hipped', rise: 2 }))).toBeCloseTo(22.7, 1);
    expect(top(outline, { kind: 'outline', height: 15, roof: { kind: 'hipped' } })).toBeCloseTo(21, 1);
    expect(top(outline, { kind: 'outline', height: 15 })).toBeCloseTo(15, 1);
    // A ruin has no roof.
    expect(top(outline, facade({ kind: 'hipped' }), 'ruin')).toBeLessThan(10);
    // On a rectangle where the building is gone, too.
    expect(top([], { ...facade({ kind: 'hipped' }), width: 30, depth: 10 } as Shape)).toBeCloseTo(20.7 + 5.4, 1);
  });

  it('turns the slopes of the roof to the sky, and steps a gable up above them', () => {
    const outline = [[ell]];
    for (const roof of [{ kind: 'gable', pitch: 50 }, { kind: 'hipped', rise: 3 }, { kind: 'gable', gables: 'stepped' }] as const) {
      const roofed = corners(outline, facade(roof)).filter(({ at }) => at[2] > 30 + 20.7 + 0.01);
      expect(roofed.length).toBeGreaterThan(0);
      expect(roofed.every(({ up }) => up >= 0)).toBe(true);
      expect(roofed.some(({ up }) => up > 60)).toBe(true);
    }
    const high = 20.7 + 6 * Math.tan((50 * Math.PI) / 180);
    expect(top(outline, facade({ kind: 'gable', pitch: 50 }))).toBeCloseTo(high, 1);
    // Stepped gables stand above the ridge, with a pinnacle on top.
    expect(top(outline, facade({ kind: 'gable', pitch: 50, gables: 'stepped' }))).toBeCloseTo(high + 1.2, 1);
    expect(corners(outline, facade({ kind: 'hipped', dormers: true })).some(({ material }) => material === MATERIAL.zinc)).toBe(true);
  });
});

describe('the temples of Sukhothai', () => {
  const highest = (shape: Shape, look: Look = 'whole') => {
    const out = new Solids();
    addLandmark(out, { at: [0, 0, 30], turn: 90, shape, phases: [{ from: 0, to: 1, look }] });
    const view = new DataView(out.done());
    return Math.max(...Array.from({ length: out.count }, (_, i) => view.getFloat32(i * SOLID_STRIDE + 8, true))) - 30;
  };

  it('stand as high as their recipes say, and lower as ruins', () => {
    const shapes: Shape[] = [
      { kind: 'phum', side: 13, height: 25 },
      { kind: 'lankan', side: 18, height: 22, elephants: 32 },
      { kind: 'mondop', width: 22, depth: 22, height: 24, wall: 3, buddha: 15 },
      { kind: 'prangs', side: 8, height: 15, count: 3, gap: 4 },
      { kind: 'pratu', width: 14, depth: 9, height: 8 },
    ];
    for (const shape of shapes) {
      expect(highest(shape), shape.kind).toBeCloseTo((shape as { height: number }).height, 0);
      expect(highest(shape, 'ruin'), shape.kind).toBeLessThan((shape as { height: number }).height * 0.97);
    }
    // The finials of a hall rise a metre above its ridge.
    const hall: Shape = { kind: 'wihan', width: 18, depth: 36, height: 13 };
    expect(highest(hall)).toBeGreaterThan(13);
    expect(highest(hall)).toBeLessThan(14.3);
    expect(highest(hall, 'ruin')).toBeLessThan(9);
    expect(highest({ kind: 'phra', height: 9, posture: 'standing' })).toBeCloseTo(9, 0);
    expect(highest({ kind: 'phra', height: 9, posture: 'seated' })).toBeCloseTo(9, 0);
  });

  it('keep the towers of a row that lasted, and break the others', () => {
    const three: Shape = { kind: 'prangs', side: 10, height: 18, count: 3, gap: 5, left: [2], stump: 4 };
    expect(highest(three, 'ruin')).toBeGreaterThan(14);
    expect(highest({ ...three, left: [] }, 'ruin')).toBeLessThan(8);
  });
});
