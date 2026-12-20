// Where the camera is in a city's own metres, and what it can see from there.

import type { City } from './cities';
import { basis, EARTH_RADIUS_M, focal, look, type View } from '../gl/view';

export type Vector = [number, number, number];
const RAD = Math.PI / 180;

export interface Eye {
  /** Metres east and north of the city's middle, and above the sea. */
  at: Vector;
  /** To the right and up on the screen, and out of it. */
  axes: [Vector, Vector, Vector];
  /** Half the view's width and height at distance one. */
  half: [number, number];
  /** How much wider than the ground the flat map is. */
  wide: number;
  /** Metres from the place in the middle of the view. */
  height: number;
  /** The place in the middle. */
  target: [number, number];
}

const dot = (a: Vector, b: Vector) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** A place in the city's metres, on the plane that touches the Earth at its middle. atlas/derivations/city/place.py has the same. */
export function toPlane(city: Pick<City, 'lat' | 'lon'>, lat: number, lon: number): [number, number] {
  const [phi, at, away] = [lat * RAD, city.lat * RAD, (lon - city.lon) * RAD];
  return [
    EARTH_RADIUS_M * Math.cos(phi) * Math.sin(away),
    EARTH_RADIUS_M * (Math.sin(phi) * Math.cos(at) - Math.cos(phi) * Math.sin(at) * Math.cos(away)),
  ];
}

export function toGlobe(city: Pick<City, 'lat' | 'lon'>, x: number, y: number): { lat: number; lon: number } {
  const [p, q, at] = [x / EARTH_RADIUS_M, y / EARTH_RADIUS_M, city.lat * RAD];
  const up = Math.sqrt(Math.max(0, 1 - p * p - q * q));
  return {
    lat: Math.asin(q * Math.cos(at) + up * Math.sin(at)) / RAD,
    lon: city.lon + Math.atan2(p, up * Math.cos(at) - q * Math.sin(at)) / RAD,
  };
}

/** `lift` is how far the place in the middle of the view lies above the sea. */
export function eyeOver(city: Pick<City, 'lat' | 'lon'>, { camera, projection, viewport, lift = 0 }: View): Eye {
  const f = focal(viewport);
  const half: [number, number] = [viewport.width / 2 / f, viewport.height / 2 / f];
  const axes = look(camera, projection);
  const target = toPlane(city, camera.lat, camera.lon);
  if (projection === 'flat') {
    const at: Vector = [(camera.lon - city.lon) * RAD * EARTH_RADIUS_M, (camera.lat - city.lat) * RAD * EARTH_RADIUS_M, camera.height + lift];
    return { at, axes, half, wide: 1 / Math.cos(city.lat * RAD), height: camera.height, target };
  }
  const [here, there] = [basis(camera), basis(city)];
  // From the axes at the place in the middle of the view to the Earth's, and on to the city's.
  const turned = (v: Vector): Vector => {
    const earth = [0, 1, 2].map((i) => here[0][i]! * v[0] + here[1][i]! * v[1] + here[2][i]! * v[2]) as Vector;
    return there.map((axis) => dot(axis, earth)) as Vector;
  };
  const own = axes.map(turned) as [Vector, Vector, Vector];
  const up = turned([0, 0, 1]);
  const [x, y] = target;
  const foot = -(x * x + y * y) / (EARTH_RADIUS_M * (1 + Math.sqrt(1 - (x * x + y * y) / EARTH_RADIUS_M ** 2)));
  const at = [x, y, foot].map((v, i) => v + up[i]! * lift + own[2][i]! * camera.height) as Vector;
  return { at, axes: own, half, wide: 1, height: camera.height, target };
}

/** Whether a ball can be on the screen. On the flat map it is `wide` times wider, so it counts as that much larger. */
export function sees({ at, axes, half, wide }: Eye, x: number, y: number, z: number, ball: number): boolean {
  const from: Vector = [x * wide - at[0], y - at[1], z - at[2]];
  const reach = ball * wide;
  const ahead = -dot(from, axes[2]);
  if (ahead < -reach) return false;
  return [0, 1].every((i) => Math.abs(dot(from, axes[i]!)) - Math.max(ahead, 0) * half[i]! < reach * Math.hypot(1, half[i]!));
}

export interface Patch {
  x: number;
  y: number;
  size: number;
}

/**
 * The ground cut into squares, small ones near the eye. `base` is the height that the city's ground lies near, and
 * `heightAt` the ground's own height, so that a square in a gorge far below `base` or on a peak far above it is seen too.
 */
export function patches(eye: Eye, half: number, finest = 200, base = 0, heightAt?: (x: number, y: number) => number): Patch[] {
  const out: Patch[] = [];
  const visit = (x: number, y: number, size: number) => {
    const [cx, cy] = [x + size / 2, y + size / 2];
    const ball = size * 0.75 + 120;
    if (!sees(eye, cx, cy, base + 60, ball) && !(heightAt && sees(eye, cx, cy, heightAt(cx, cy), ball))) return;
    const beside = Math.max(0, Math.hypot(cx * eye.wide - eye.at[0], cy - eye.at[1]) - size * 0.7);
    if (size > finest && Math.hypot(beside, eye.at[2] - base - 40) < size * 1.4) {
      const s = size / 2;
      for (const [dx, dy] of [[0, 0], [s, 0], [0, s], [s, s]] as const) visit(x + dx, y + dy, s);
      return;
    }
    out.push({ x, y, size });
  };
  for (const dx of [-half, 0]) for (const dy of [-half, 0]) visit(dx, dy, half);
  return out;
}
