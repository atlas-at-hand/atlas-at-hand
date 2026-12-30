// Where a point on the Earth lands on screen, and back, for the globe and the
// flat map. shaders.ts does the same per pixel; keep the two in step.
//
// Both projections look straight down at the camera's longitude and latitude with
// north up, and share one scale: at the centre of the view a pixel covers
// height / focal metres. So switching between them keeps the place and the size.
// Close to the ground of a city the globe's camera can also lean back and turn. It
// then circles the place in the middle of the view, always as far from it.
//
// Screen points are CSS pixels from the top left corner.

import { CITIES } from '../city/cities';
import type { Camera } from '../state/mapState';

export const EARTH_RADIUS_M = 6_371_008.8;
const RAD = Math.PI / 180;
/** The shorter side of the view spans 40 degrees. */
const FOCAL = 0.5 / Math.tan(20 * RAD);
/** Closer than this, 30 arc-second terrain has nothing more to show, except where the atlas has a city. */
export const MIN_VIEW_HEIGHT = 60_000;
/** The closest to a city. */
export const MIN_CITY_HEIGHT = 120;
/** The camera leans at most this far from straight down, in degrees, and that only below `LEANING` metres. */
const MAX_TILT = 80;
const LEANING = 15_000;
export const MAX_VIEW_HEIGHT = 50_000_000;

export type Projection = 'globe' | 'flat';

export interface Viewport {
  width: number;
  height: number;
}

export interface Place {
  lat: number;
  lon: number;
  /** Metres above the sea, for what stands on the ground of a city. */
  altitude?: number;
}

export interface View {
  camera: Camera;
  projection: Projection;
  viewport: Viewport;
  /** How far the place in the middle lies above the sea, in metres, where the camera is close to the ground of a city. */
  lift?: number;
}

type Vector = [number, number, number];

/** Pixel ratios above 2 cost time and memory and show little. */
const MAX_PIXEL_RATIO = 2;

/** Device pixels per CSS pixel on the map and the names over it. */
export function pixelRatio(): number {
  return Math.min(MAX_PIXEL_RATIO, window.devicePixelRatio);
}

export function focal({ width, height }: Viewport): number {
  return Math.min(width, height) * FOCAL;
}

/** How many kilometres from its middle a view shows ground, close up, where the Earth looks flat. */
export function sightKm(view: View): number {
  const { camera, viewport } = view;
  // A leaning camera sees further than one that looks straight down.
  return (Math.hypot(viewport.width, viewport.height) / 2) * metresPerPixel(view) / 1_000 * (camera.tilt ? 4 : 1.2);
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

/**
 * The camera's axes at the place it looks at: to the right and up on the screen, and out of it.
 * x points east there, y north and z away from the Earth. The flat map always looks straight down.
 */
export function look({ tilt = 0, heading = 0 }: Camera, projection: Projection = 'globe'): [Vector, Vector, Vector] {
  if (projection === 'flat' || (tilt === 0 && heading === 0)) return [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  const [sinT, cosT] = [Math.sin(tilt * RAD), Math.cos(tilt * RAD)];
  const [sinH, cosH] = [Math.sin(heading * RAD), Math.cos(heading * RAD)];
  return [
    [cosH, -sinH, 0],
    [cosT * sinH, cosT * cosH, sinT],
    [-sinT * sinH, -sinT * cosH, cosT],
  ];
}

const dot = (a: Vector, b: Vector) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** The place under a screen point, or null beside the globe or the map. */
export function unproject({ camera, projection, viewport }: View, x: number, y: number): Place | null {
  const f = focal(viewport);
  const [px, py] = [(x - viewport.width / 2) / f, (viewport.height / 2 - y) / f];
  const h = camera.height / EARTH_RADIUS_M;
  if (projection === 'flat') {
    const [dLon, lat] = [(px * h) / RAD, camera.lat + (py * h) / RAD];
    return Math.abs(dLon) > 180 || Math.abs(lat) > 90 ? null : { lat, lon: wrapLongitude(camera.lon + dLon) };
  }
  const [right, up, back] = look(camera);
  const ray = [0, 1, 2].map((i) => right[i]! * px + up[i]! * py - back[i]!) as Vector;
  const eye = back.map((b) => b * h) as Vector;
  // Along the ray to the near side. This form keeps its precision close to the ground.
  const [a, b, c] = [dot(ray, ray), dot(eye, ray) + ray[2], dot(eye, eye) + 2 * eye[2]];
  const inside = b * b - a * c;
  if (inside < 0 || b >= 0) return null;
  const t = c / (Math.sqrt(inside) - b);
  const [east, north, out] = basis(camera);
  const [p, q, r] = [eye[0] + ray[0] * t, eye[1] + ray[1] * t, 1 + eye[2] + ray[2] * t];
  const at = [0, 1, 2].map((i) => east[i]! * p + north[i]! * q + out[i]! * r) as Vector;
  return { lat: Math.atan2(at[2], Math.hypot(at[0], at[1])) / RAD, lon: wrapLongitude(Math.atan2(at[1], at[0]) / RAD) };
}

/** The screen point of a place, or null on the far side of the globe. */
export function project(view: View, place: Place): { x: number; y: number } | null {
  return projector(view)(place);
}

/** `project` for many places in one view. */
export function projector({ camera, projection, viewport, lift = 0 }: View): (place: Place) => { x: number; y: number } | null {
  const f = focal(viewport);
  const h = camera.height / EARTH_RADIUS_M;
  const axes = basis(camera);
  const [right, up, back] = look(camera);
  return ({ lat, lon, altitude = 0 }) => {
    let [px, py] = [(wrapLongitude(lon - camera.lon) * RAD) / h, ((lat - camera.lat) * RAD) / h];
    if (projection === 'globe') {
      const out = basis({ lon, lat })[2];
      const at = axes.map((axis) => dot(axis, out)) as Vector;
      // Beyond the horizon of the camera, which is at `back` times `h` from the middle of the view.
      if (dot(at, back) * h + at[2] < 1) return null;
      const high = 1 + (altitude - lift) / EARTH_RADIUS_M;
      const from: Vector = [at[0] * high - back[0] * h, at[1] * high - back[1] * h, at[2] * high - 1 - back[2] * h];
      const ahead = -dot(from, back);
      if (ahead <= 0) return null;
      [px, py] = [dot(from, right) / ahead, dot(from, up) / ahead];
    }
    return { x: viewport.width / 2 + px * f, y: viewport.height / 2 - py * f };
  };
}

/** The farthest from the middle of a box, in radians, that fitting it on the globe brings into view. */
const HORIZON = 80 * RAD;

/** The camera that shows a box around a place, given in kilometres on the ground, over the lowest `covered` pixels and under the highest `above`. */
export function fitBox(viewport: Viewport, projection: Projection, { lat, lon }: Place, width: number, height: number, covered = 0, above = 0): Camera {
  // The flat map widens everything away from the equator.
  const across = projection === 'flat' ? width / Math.max(0.1, Math.cos(lat * RAD)) : width;
  const perPixel = Math.max(across / viewport.width, height / Math.max(1, viewport.height - covered - above)) * 1000;
  const south = (((covered - above) / 2) * perPixel) / EARTH_RADIUS_M / RAD;
  // From close by, the horizon of the globe hides the sides of a box nearly as wide as half the Earth, such as a war
  // fought on several continents: go up until the horizon takes in the whole box. Beyond 80 degrees from the middle the
  // globe's edge is too steep to read, and going higher would only make the globe smaller.
  const reach = Math.min((Math.max(width, height) * 1000) / 2 / EARTH_RADIUS_M, HORIZON);
  const horizon = projection === 'flat' ? 0 : EARTH_RADIUS_M * (1 / Math.cos(reach) - 1);
  return limitCamera({ lon, lat: lat - south, height: Math.max(perPixel * focal(viewport), horizon) });
}

/** A camera part of the way from one to another, turning the shorter way. Heights change by a factor, as zooming does. */
export function between(from: Camera, to: Camera, part: number): Camera {
  const mix = (a = 0, b = 0) => a + (b - a) * part;
  const way = Math.hypot(wrapLongitude(to.lon - from.lon) * Math.cos(to.lat * RAD), to.lat - from.lat) * RAD * EARTH_RADIUS_M;
  const moved = arrival(from.height, to.height, way, part);
  return limitCamera({
    lon: from.lon + wrapLongitude(to.lon - from.lon) * moved,
    lat: from.lat + (to.lat - from.lat) * moved,
    height: from.height * (to.height / from.height) ** part,
    tilt: mix(from.tilt, to.tilt),
    heading: (from.heading ?? 0) + wrapLongitude((to.heading ?? 0) - (from.heading ?? 0)) * part,
  });
}

/** How much of the way over the ground is behind at a part of a flight, so that the place flown to comes closer on the screen at an even pace. */
function arrival(from: number, to: number, way: number, part: number): number {
  const fall = Math.log(to / from);
  // Flights that stay high up, level ones and short ones go at one speed.
  if (Math.min(from, to) >= MIN_VIEW_HEIGHT || Math.abs(fall) < 1 || way < Math.min(from, to)) return part;
  return (Math.exp(fall * part) - 1) / (Math.exp(fall) - 1);
}

/** How far a height is down from `MIN_VIEW_HEIGHT`, where the camera looks straight down, to where it may lean all the way. */
function freedom(height: number): number {
  const part = Math.log(MIN_VIEW_HEIGHT / height) / Math.log(MIN_VIEW_HEIGHT / LEANING);
  return Math.min(1, Math.max(0, part));
}

/** Ground that the atlas has drawn close up, for as long as a story takes place on it: a battlefield. */
export interface OpenGround extends Place {
  /** Metres from its middle to its corners. */
  reach: number;
}
let openGround: OpenGround | null = null;
/** Let the camera close to a battlefield, or to none again. */
export function setOpenGround(ground: OpenGround | null): void {
  openGround = ground;
}
/** The closest to a battlefield, which is drawn from its map and has little to show closer by. */
const MIN_FIELD_HEIGHT = 300;

const awayFrom = (place: Place, { lat, lon }: Place) =>
  Math.hypot(wrapLongitude(lon - place.lon) * Math.cos(place.lat * RAD), lat - place.lat) * RAD * EARTH_RADIUS_M;
/** Close to the ground within its reach, and higher the further out. */
const floorBy = (place: Place & { reach: number }, lowest: number, at: Place) => lowest * (MIN_VIEW_HEIGHT / lowest) ** Math.max(0, awayFrom(place, at) / place.reach - 1);
/** Whether a place lies on the battlefield on show, which is a map and is looked at from straight above. */
export const onOpenGround = (at: Place) => openGround !== null && awayFrom(openGround, at) < openGround.reach * 2;

/** The lowest that the camera goes over a place: close to the ground in a city, and higher the further out it is. */
export function floorAt(at: Place): number {
  return Math.min(MIN_VIEW_HEIGHT, ...CITIES.map((city) => floorBy(city, MIN_CITY_HEIGHT, at)), openGround ? floorBy(openGround, MIN_FIELD_HEIGHT, at) : Infinity);
}

/** Keep the camera over the Earth and within the heights the renderer can draw. */
export function limitCamera({ lon, lat, height, tilt = 0, heading = 0 }: Camera): Camera {
  const place = { lon: wrapLongitude(lon), lat: Math.min(90, Math.max(-90, lat)) };
  const high = Math.min(MAX_VIEW_HEIGHT, Math.max(floorAt(place), height));
  const free = onOpenGround(place) ? 0 : freedom(high);
  // From far away north is up again, as the rest of the atlas expects.
  const [leaning, turned] = [Math.min(MAX_TILT * free, Math.max(0, tilt)), free === 1 ? wrapLongitude(heading) : wrapLongitude(heading) * free];
  return { ...place, height: high, ...(leaning > 0 && { tilt: leaning }), ...(turned !== 0 && { heading: turned }) };
}

/** Move the map by a drag in pixels, so the place under the pointer follows it near the centre. */
export function pan(view: View, dx: number, dy: number): Camera {
  const { camera, projection } = view;
  const degrees = metresPerPixel(view) / EARTH_RADIUS_M / RAD;
  const [right, up] = look(camera, projection);
  // Up the screen goes further over the ground the more the camera leans, but not without end.
  const reach = dy / Math.max(0.35, Math.hypot(up[0], up[1]) || 1) / (Math.hypot(up[0], up[1]) || 1);
  const [east, north] = [-dx * right[0] + reach * up[0], -dx * right[1] + reach * up[1]];
  // Meridians converge, so the same distance takes more longitude near a pole.
  const stretch = projection === 'globe' ? Math.max(0.2, Math.cos(camera.lat * RAD)) : 1;
  return limitCamera({ ...camera, lon: camera.lon + (east * degrees) / stretch, lat: camera.lat + north * degrees });
}

/** Lean and turn the camera around the place in the middle, in degrees. */
export function orbit({ camera }: View, lean: number, turn: number): Camera {
  return limitCamera({ ...camera, tilt: (camera.tilt ?? 0) + lean, heading: (camera.heading ?? 0) + turn });
}

/** Change the height by a factor, keeping the place under a screen point roughly where it is. */
export function zoom(view: View, factor: number, at?: { x: number; y: number }): Camera {
  const next = limitCamera({ ...view.camera, height: view.camera.height * factor });
  if (!at || !unproject(view, at.x, at.y)) return next;
  const share = 1 - next.height / view.camera.height;
  const [dx, dy] = [at.x - view.viewport.width / 2, at.y - view.viewport.height / 2];
  const { tilt, heading, height } = next;
  return limitCamera({ ...pan(view, -dx * share, -dy * share), tilt, heading, height });
}
