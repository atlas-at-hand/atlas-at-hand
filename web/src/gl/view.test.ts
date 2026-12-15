import { describe, expect, test } from 'vitest';
import { between, fitBox, limitCamera, MIN_VIEW_HEIGHT, pan, project, type Projection, unproject, type View, zoom } from './view';

const view = (projection: Projection, lat = 40, lon = 170, height = 9_000_000): View => ({
  camera: { lat, lon, height },
  projection,
  viewport: { width: 900, height: 600 },
});

describe.each(['globe', 'flat'] as const)('%s', (projection) => {
  test.each([[40, 170], [89.5, -20], [-90, 0], [0, -180]])('a place comes back from its screen point (camera at %d, %d)', (lat, lon) => {
    const v = view(projection, lat, lon);
    for (const [x, y] of [[450, 300], [500, 260], [380, 340], [455, 420]]) {
      const place = unproject(v, x!, y!);
      if (!place) continue;
      const back = project(v, place)!;
      expect(back.x).toBeCloseTo(x!, 4);
      expect(back.y).toBeCloseTo(y!, 4);
    }
  });

  test('the centre shows the place under the camera', () => {
    const place = unproject(view(projection), 450, 300)!;
    expect(place.lat).toBeCloseTo(40, 9);
    expect(place.lon).toBeCloseTo(170, 9);
  });

  test('north is up, and east is right across 180 degrees', () => {
    const v = view(projection);
    expect(unproject(v, 450, 200)!.lat).toBeGreaterThan(40);
    expect(unproject(v, 650, 300)!.lon).toBeLessThan(-140);
  });

  test('a small drag keeps the place under the pointer', () => {
    const v = view(projection);
    const before = unproject(v, 460, 290)!;
    const after = unproject({ ...v, camera: pan(v, 8, -6) }, 468, 284)!;
    expect(after.lat).toBeCloseTo(before.lat, 1);
    expect(after.lon).toBeCloseTo(before.lon, 1);
  });

  test('zooming in keeps the place under the pointer near it', () => {
    const v = view(projection);
    const at = { x: 520, y: 250 };
    const before = unproject(v, at.x, at.y)!;
    const next = { ...v, camera: zoom(v, 0.8, at) };
    const after = project(next, before)!;
    expect(Math.hypot(after.x - at.x, after.y - at.y)).toBeLessThan(4);
  });
});

test('both projections share a scale at the centre', () => {
  const [globe, flat] = [unproject(view('globe', 0), 450, 290)!, unproject(view('flat', 0), 450, 290)!];
  expect(globe.lat / flat.lat).toBeCloseTo(1, 3);
});

test('nothing lies beside the globe, beyond the poles of the flat map, or on the far side', () => {
  expect(unproject(view('globe', 0, 0, 40_000_000), 10, 10)).toBeNull();
  expect(unproject(view('flat', 80, 0, 40_000_000), 450, 10)).toBeNull();
  expect(project(view('globe', 0, 0), { lat: 0, lon: 170 })).toBeNull();
});

test('the camera stays over the Earth and above the closest height', () => {
  expect(limitCamera({ lat: 95, lon: 190, height: 1 })).toEqual({ lat: 90, lon: -170, height: MIN_VIEW_HEIGHT });
});

test.each([['globe', 60], ['flat', 60], ['globe', 0], ['flat', -45]] as const)('a box fits the %s at %d degrees north', (projection, lat) => {
  const viewport = { width: 900, height: 600 };
  const [width, height] = [2000, 800];
  const camera = fitBox(viewport, projection, { lat, lon: 10 }, width, height);
  const km = 111.2;
  const east = project({ camera, projection, viewport }, { lat, lon: 10 + width / 2 / km / Math.cos((lat * Math.PI) / 180) })!;
  const north = project({ camera, projection, viewport }, { lat: lat + height / 2 / km, lon: 10 })!;
  expect(east.x).toBeLessThanOrEqual(901);
  expect(east.x).toBeGreaterThan(800);
  expect(north.y).toBeGreaterThan(0);
});

test('a flight turns the shorter way and ends where it should', () => {
  const [from, to] = [{ lat: 0, lon: 170, height: 1e6 }, { lat: 10, lon: -170, height: 4e6 }];
  expect(between(from, to, 0.5)).toEqual({ lat: 5, lon: -180, height: 2e6 });
  expect(between(from, to, 1)).toEqual(to);
});

test('a box stays clear of what covers the bottom of the map', () => {
  const viewport = { width: 400, height: 500 };
  const view = { camera: fitBox(viewport, 'flat', { lat: 50, lon: 10 }, 100, 1000, 100), projection: 'flat', viewport } as const;
  const [top, bottom] = [1, -1].map((side) => project(view, { lat: 50 + (side * 500) / 111.2, lon: 10 })!.y);
  expect(top).toBeCloseTo(0, 0);
  expect(bottom).toBeCloseTo(400, 0);
});
