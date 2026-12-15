// Where a point on the Earth lands on screen, and back, for the globe and the
// flat map. shaders.ts does the same per pixel; keep the two in step.
//
// Both projections look straight down at the camera's longitude and latitude with
// north up, and share one scale: at the centre of the view a pixel covers
// height / focal metres. So switching between them keeps the place and the size.
//
// Screen points are CSS pixels from the top left corner.

import type { Camera } from '../state/mapState';

export const EARTH_RADIUS_M = 6_371_008.8;
const RAD = Math.PI / 180;
/** The shorter side of the view spans 40 degrees. */
const FOCAL = 0.5 / Math.tan(20 * RAD);
/** Closer than this, 30 arc-second terrain has nothing more to show. */
export const MIN_VIEW_HEIGHT = 60_000;
export const MAX_VIEW_HEIGHT = 50_000_000;

export type Projection = 'globe' | 'flat';

export interface Viewport {
  width: number;
  height: number;
}

export interface Place {
  lat: number;
  lon: number;
}

export interface View {
  camera: Camera;
  projection: Projection;
  viewport: Viewport;
}

type Vector = [number, number, number];

export function focal({ width, height }: Viewport): number {
  return Math.min(width, height) * FOCAL;
}

export function metresPerPixel({ camera, viewport }: View): number {
  return camera.height / focal(viewport);
}

export function wrapLongitude(lon: number): number {
  return ((((lon + 180) % 360) + 360) % 360) - 180;
}

/** Unit vectors to the right, up and out of the screen. x points to 0°E, y to 90°E, z to the North Pole. */
export function basis({ lon, lat }: Place): [Vector, Vector, Vector] {
  const [sinLon, cosLon] = [Math.sin(lon * RAD), Math.cos(lon * RAD)];
  const [sinLat, cosLat] = [Math.sin(lat * RAD), Math.cos(lat * RAD)];
  return [
    [-sinLon, cosLon, 0],
    [-sinLat * cosLon, -sinLat * sinLon, cosLat],
    [cosLat * cosLon, cosLat * sinLon, sinLat],
  ];
}

/** The place under a screen point, or null beside the globe or the map. */
export function unproject({ camera, projection, viewport }: View, x: number, y: number): Place | null {
  const f = focal(viewport);
  const [px, py] = [(x - viewport.width / 2) / f, (viewport.height / 2 - y) / f];
  const h = camera.height / EARTH_RADIUS_M;
  if (projection === 'flat') {
    const [dLon, lat] = [(px * h) / RAD, camera.lat + (py * h) / RAD];
    return Math.abs(dLon) > 180 || Math.abs(lat) > 90 ? null : { lat, lon: wrapLongitude(camera.lon + dLon) };
  }
  const length = Math.hypot(px, py, 1);
  const away = (1 + h) / length;
  const c = h * (2 + h);
  const inside = away * away - c;
  if (inside < 0) return null;
  // Along the ray to the near side. This form keeps its precision close to the ground.
  const t = c / (away + Math.sqrt(inside)) / length;
  const [right, up, out] = basis(camera);
  const [a, b, d] = [px * t, py * t, 1 + h - t];
  const at = [0, 1, 2].map((i) => right[i]! * a + up[i]! * b + out[i]! * d) as Vector;
  return { lat: Math.atan2(at[2], Math.hypot(at[0], at[1])) / RAD, lon: wrapLongitude(Math.atan2(at[1], at[0]) / RAD) };
}

/** The screen point of a place, or null on the far side of the globe. */
export function project(view: View, place: Place): { x: number; y: number } | null {
  return projector(view)(place);
}

/** `project` for many places in one view. */
export function projector({ camera, projection, viewport }: View): (place: Place) => { x: number; y: number } | null {
  const f = focal(viewport);
  const h = camera.height / EARTH_RADIUS_M;
  const axes = basis(camera);
  return ({ lat, lon }) => {
    let [px, py] = [(wrapLongitude(lon - camera.lon) * RAD) / h, ((lat - camera.lat) * RAD) / h];
    if (projection === 'globe') {
      const out = basis({ lon, lat })[2];
      const [x, y, z] = axes.map((axis) => axis[0] * out[0] + axis[1] * out[1] + axis[2] * out[2]) as Vector;
      if (z * (1 + h) < 1) return null;
      [px, py] = [x / (1 + h - z), y / (1 + h - z)];
    }
    return { x: viewport.width / 2 + px * f, y: viewport.height / 2 - py * f };
  };
}

/** The camera that shows a box around a place, given in kilometres on the ground, above the lowest `covered` pixels. */
export function fitBox(viewport: Viewport, projection: Projection, { lat, lon }: Place, width: number, height: number, covered = 0): Camera {
  // The flat map widens everything away from the equator.
  const across = projection === 'flat' ? width / Math.max(0.1, Math.cos(lat * RAD)) : width;
  const perPixel = Math.max(across / viewport.width, height / Math.max(1, viewport.height - covered)) * 1000;
  const south = ((covered / 2) * perPixel) / EARTH_RADIUS_M / RAD;
  return limitCamera({ lon, lat: lat - south, height: perPixel * focal(viewport) });
}

/** A camera part of the way from one to another, turning the shorter way. Heights change by a factor, as zooming does. */
export function between(from: Camera, to: Camera, part: number): Camera {
  return limitCamera({
    lon: from.lon + wrapLongitude(to.lon - from.lon) * part,
    lat: from.lat + (to.lat - from.lat) * part,
    height: from.height * (to.height / from.height) ** part,
  });
}

/** Keep the camera over the Earth and within the heights the renderer can draw. */
export function limitCamera({ lon, lat, height }: Camera): Camera {
  return {
    lon: wrapLongitude(lon),
    lat: Math.min(90, Math.max(-90, lat)),
    height: Math.min(MAX_VIEW_HEIGHT, Math.max(MIN_VIEW_HEIGHT, height)),
  };
}

/** Move the map by a drag in pixels, so the place under the pointer follows it near the centre. */
export function pan(view: View, dx: number, dy: number): Camera {
  const { camera, projection } = view;
  const degrees = metresPerPixel(view) / EARTH_RADIUS_M / RAD;
  // Meridians converge, so the same distance takes more longitude near a pole.
  const stretch = projection === 'globe' ? Math.max(0.2, Math.cos(camera.lat * RAD)) : 1;
  return limitCamera({ ...camera, lon: camera.lon - (dx * degrees) / stretch, lat: camera.lat + dy * degrees });
}

/** Change the height by a factor, keeping the place under a screen point roughly where it is. */
export function zoom(view: View, factor: number, at?: { x: number; y: number }): Camera {
  const next = limitCamera({ ...view.camera, height: view.camera.height * factor });
  if (!at || !unproject(view, at.x, at.y)) return next;
  const share = 1 - next.height / view.camera.height;
  const [dx, dy] = [at.x - view.viewport.width / 2, at.y - view.viewport.height / 2];
  return { ...pan(view, -dx * share, -dy * share), height: next.height };
}
