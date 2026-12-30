import { describe, expect, test } from 'vitest';
import { between, EARTH_RADIUS_M, fitBox, floorAt, limitCamera, MIN_CITY_HEIGHT, MIN_VIEW_HEIGHT, orbit, pan, project, type Projection, setOpenGround, unproject, type View, zoom } from './view';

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

test('a box as wide as half the Earth shows its far sides on the globe', () => {
  // The First World War's second step: from Togo to New Guinea, with its middle in the Indian Ocean.
  const viewport = { width: 980, height: 715 };
  const camera = fitBox(viewport, 'globe', { lat: 8.67, lon: 80.29 }, 20645, 9833);
  const view = { camera, projection: 'globe', viewport } as const;
  for (const place of [{ lat: 7.03, lon: 1.21 }, { lat: -4.2, lon: 152.2 }, { lat: -22.56, lon: 17.08 }]) {
    const at = project(view, place)!;
    expect(at).not.toBeNull();
    expect(at.x).toBeGreaterThan(0);
    expect(at.x).toBeLessThan(viewport.width);
  }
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
  const under = { ...view, camera: fitBox(viewport, 'flat', { lat: 50, lon: 10 }, 100, 1000, 100, 60) };
  const [below, above] = [1, -1].map((side) => project(under, { lat: 50 + (side * 500) / 111.2, lon: 10 })!.y);
  expect(below).toBeCloseTo(60, 0);
  expect(above).toBeCloseTo(400, 0);
});

describe('leaning and turning over a city', () => {
  const rome = { lat: 41.8925, lon: 12.4853 };
  const leaning = (tilt: number, heading: number, height = 2000): View => ({
    camera: { ...rome, height, tilt, heading }, projection: 'globe', viewport: { width: 900, height: 600 },
  });

  test.each([[0, 0], [50, 0], [70, 130], [30, -90]])('a place comes back from its screen point (tilt %d, heading %d)', (tilt, heading) => {
    const v = leaning(tilt, heading);
    for (const [x, y] of [[450, 300], [100, 560], [700, 420], [455, 260]]) {
      const back = project(v, unproject(v, x!, y!)!)!;
      expect(back.x).toBeCloseTo(x!, 3);
      expect(back.y).toBeCloseTo(y!, 3);
    }
  });

  test('the place in the middle stays there', () => {
    const place = unproject(leaning(65, 40), 450, 300)!;
    expect(place.lat).toBeCloseTo(rome.lat, 8);
    expect(place.lon).toBeCloseTo(rome.lon, 8);
  });

  test('the heading is up on the screen', () => {
    const east = unproject(leaning(40, 90), 450, 200)!;
    expect(east.lon).toBeGreaterThan(rome.lon);
    expect(east.lat).toBeCloseTo(rome.lat, 4);
  });

  test('leaning back shows the sky, and what stands up goes up on the screen', () => {
    const v = leaning(80, 0);
    expect(unproject(v, 450, 1)).toBeNull();
    expect(project(v, { ...rome, altitude: 100 })!.y).toBeLessThan(280);
    expect(project(leaning(0, 0), { ...rome, altitude: 100 })!.y).toBeCloseTo(300, 6);
  });

  test('a small drag keeps the place under the pointer', () => {
    const v = leaning(45, 60);
    const before = unproject(v, 450, 300)!;
    const after = project({ ...v, camera: pan(v, 12, -9) }, before)!;
    expect(after.x).toBeCloseTo(462, 0);
    expect(after.y).toBeCloseTo(291, 0);
  });

  test('only a city lets the camera down to the ground', () => {
    expect(limitCamera({ ...rome, height: 1 }).height).toBe(MIN_CITY_HEIGHT);
    expect(limitCamera({ lat: 0, lon: 0, height: 1 }).height).toBe(MIN_VIEW_HEIGHT);
    const beside = floorAt({ lat: rome.lat + ((16_000 / EARTH_RADIUS_M) * 180) / Math.PI, lon: rome.lon });
    expect(beside).toBeGreaterThan(MIN_CITY_HEIGHT);
    expect(beside).toBeLessThan(MIN_VIEW_HEIGHT);
  });

  test('far from the ground the map looks straight down with north up', () => {
    const far = limitCamera({ ...rome, height: 100_000, tilt: 50, heading: 70 });
    expect([far.tilt, far.heading]).toEqual([undefined, undefined]);
    expect(orbit(leaning(79, 170), 30, 20)).toMatchObject({ height: 2000, tilt: 80, heading: -170 });
  });
});

test('lets the camera close to a battlefield while it is on show, from straight above', () => {
  const waterloo = { lat: 50.68, lon: 4.41 };
  setOpenGround({ ...waterloo, reach: 5_000 });
  const near = limitCamera({ ...waterloo, height: 1, tilt: 50, heading: 20 });
  expect([near.height, near.tilt ?? 0, near.heading ?? 0]).toEqual([300, 0, 0]);
  expect(limitCamera({ lat: 52, lon: 4.41, height: 1 }).height).toBe(MIN_VIEW_HEIGHT);
  // Vienna is a city in 3D, and the ground of the battle of 1683.
  setOpenGround({ lat: 48.23, lon: 16.33, reach: 9_000 });
  expect(limitCamera({ lat: 48.21, lon: 16.36, height: 2_000, tilt: 50 }).tilt ?? 0).toBe(0);
  setOpenGround(null);
  expect(limitCamera({ ...waterloo, height: 1 }).height).toBe(MIN_VIEW_HEIGHT);
});
