// Draws the roads of a year over the landscape. Their lines stay on the GPU, so another year only changes a number.

import { json } from '../data/files';
import { type FarRoad, PIECE, pieces, type RoadIndex, touches } from '../roads/roads';
import { compile, type Device, type Program } from './device';
import { PHONE } from './phone';
import { rgb } from './ramp';
import { ROAD_FRAGMENT, ROAD_OVERLAY_FRAGMENT, ROAD_VERTEX } from './roadShaders';
import { FULL_VERTEX } from './shaders';
import { turns } from './strips';
import { EARTH_RADIUS_M, focal, metresPerPixel, type View } from './view';

export interface RoadScene {
  /** The release's index of roads. */
  index: RoadIndex;
  /** Turns a path in the index into a URL. */
  url: (path: string) => string;
  year: number;
  colour: string;
  /** Trade routes, which are few and show in full from any distance. */
  routes: boolean;
  /** Rivers, which have no edge. */
  water?: boolean;
  /** The number of the route that matters. The others are paler. */
  focus: number | null;
}

/** What the GPU has of an index: the lines for the map from afar, and those close up, one for each box. */
interface Held {
  far: (Pieces | null)[];
  near: (Pieces | 'loading' | 'failed' | null)[];
}

interface Pieces {
  array: WebGLVertexArrayObject;
  buffer: WebGLBuffer;
  count: number;
  /** When the map last drew them, in milliseconds. */
  used: number;
}

const FLOAT = 4;
/** Indexes kept on the GPU: as many as a release has. */
const KEPT = 7;
/** Where the simple lines of the far file would leave the roads by more than about a pixel, the near ones take over. */
const NEAR_FROM = 1_200;
/** The near files of a dense set are large, so they load for a smaller part of the world. */
const DENSE_NEAR_FROM = 800;
/** Pieces of near lines to keep, 36 bytes each, and the milliseconds that those beyond it stay after they were last drawn. */
const KEPT_NEAR = PHONE ? 600_000 : 2_000_000;
const STAY = 10_000;
/** Metres per pixel where secondary roads begin to show, and where they show in full. */
const SECONDARY: [number, number] = [3_200, 1_500];
/** The same for the primary roads of a dense set. */
const PRIMARY: [number, number] = [6_500, 3_500];
/** The secondary roads of a dense set are only in its near files. */
const DENSE_SECONDARY: [number, number] = [DENSE_NEAR_FROM, 500];
/** The light edge that sets a road apart from dark woods and from the colours of states. */
const EDGE_COLOUR = '#f6ead2';
/** Trade routes are light lines on a dark edge, so that they stand out from the roads. */
const ROUTE_EDGE = '#2a1b0a';
const EDGE = 0.7;
/** In CSS pixels, for hypothetical roads. */
const DASHES = [5, 4] as const;

export class RoadLayer {
  private scenes: readonly RoadScene[] = [];
  private readonly held = new Map<RoadIndex, Held>();
  private loading = 0;
  private target: { width: number; height: number; texture: WebGLTexture; framebuffer: WebGLFramebuffer } | null = null;

  static async create(device: Device, changed: () => void, failed: (error: unknown) => void): Promise<RoadLayer> {
    const [road, overlay] = await Promise.all([
      compile(device.gl, ROAD_VERTEX, ROAD_FRAGMENT), compile(device.gl, FULL_VERTEX, ROAD_OVERLAY_FRAGMENT),
    ]);
    return new RoadLayer(device, road, overlay, changed, failed);
  }

  private constructor(
    private readonly device: Device,
    private readonly road: Program,
    private readonly overlay: Program,
    private readonly changed: () => void,
    private readonly failed: (error: unknown) => void,
  ) {}

  get busy(): boolean {
    return this.loading > 0;
  }

  /** The first scene lies at the bottom. */
  show(scenes: readonly RoadScene[]): void {
    this.scenes = scenes;
    for (const { index, url } of scenes) {
      if (this.held.has(index)) continue;
      const held: Held = { far: [], near: index.boxes.map(() => null) };
      this.held.set(index, held);
      void this.load<FarRoad[][]>(url(index.far), index, (boxes) => {
        held.far = boxes.map((roads) => this.upload(roads, index.parts.far));
      });
    }
    // Lines out of their years stay for when the date comes back, but not those of another release.
    for (const [index, { far, near }] of this.held) {
      if (this.held.size <= KEPT) break;
      if (scenes.some((scene) => scene.index === index)) continue;
      for (const pieces of [...far, ...near]) if (pieces !== null && typeof pieces === 'object') this.drop(pieces);
      this.held.delete(index);
    }
  }

  private async load<T>(url: string, index: RoadIndex, use: (value: T) => void, lost?: () => void): Promise<void> {
    this.loading++;
    try {
      const value = await json<T>(url);
      // Another release, or a lost context, has made this one useless.
      if (this.held.has(index) && !this.device.gl.isContextLost()) use(value);
    } catch (error) {
      lost?.();
      this.failed(error);
    } finally {
      this.loading--;
      this.changed();
    }
  }

  /** The pieces to draw. Close up, boxes in view load, and their simple lines stand in until they have. */
  private wanted(view: View, scene: RoadScene): Pieces[] {
    const { camera, viewport } = view;
    const perPixel = metresPerPixel(view);
    const held = this.held.get(scene.index)!;
    if (perPixel > (scene.index.dense ? DENSE_NEAR_FROM : NEAR_FROM)) return held.far.filter((pieces) => pieces !== null);
    // A leaning camera sees further than one that looks straight down.
    const reach = (Math.hypot(viewport.width, viewport.height) / 2) * perPixel / 1_000 * (camera.tilt ? 4 : 1.2);
    return scene.index.boxes.flatMap(({ box, path }, i) => {
      if (!touches(box, camera, reach)) return [];
      if (held.near[i] === null) {
        held.near[i] = 'loading';
        void this.load<FarRoad[]>(scene.url(path), scene.index, (roads) => {
          this.forget();
          held.near[i] = this.upload(roads, scene.index.parts.near);
        }, () => (held.near[i] = 'failed'));
      }
      const near = held.near[i];
      if (near !== null && typeof near === 'object') near.used = performance.now();
      return (typeof near === 'object' ? near : held.far[i]) ?? [];
    });
  }

  /** `place` starts a program for the view, and `quiet` is how strongly lines show: less close to a city. */
  draw(view: View, ratio: number, place: (program: Program) => void, quiet: number): void {
    for (const scene of this.scenes) this.drawScene(scene, view, ratio, place, quiet);
  }

  private drawScene(scene: RoadScene, view: View, ratio: number, place: (program: Program) => void, quiet: number): void {
    if (scene.year < scene.index.first_year || scene.year > scene.index.last_year) return;
    const held = this.wanted(view, scene);
    if (held.length === 0) return;
    const { gl } = this.device;
    const { canvas: { width, height } } = gl;
    const target = this.sized(width, height);
    const perPixel = metresPerPixel(view);
    gl.bindFramebuffer(gl.FRAMEBUFFER, target.framebuffer);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendEquation(gl.MAX);
    place(this.road);
    const at = (name: string) => this.road.at(name);
    gl.uniform1f(at('year'), scene.year);
    // Roads widen as the map comes closer, from a hair's breadth on the whole globe.
    const widen = Math.min(2.2, Math.max(0.6, (3_000 / perPixel) ** 0.35));
    const shown = ([from, full]: [number, number]) => Math.min(1, Math.max(0, (from - perPixel) / (from - full)));
    const secondary = shown(scene.index.dense ? DENSE_SECONDARY : SECONDARY);
    // Trade routes are wide enough to follow on the whole globe, and their tracks and rivers show there too.
    const wide = scene.routes ? 1.1 * Math.max(1, widen) : widen;
    gl.uniform2f(at('widths'), (scene.routes ? 1.25 : 1.1) * wide * ratio, (scene.routes ? 1 : 0.65) * wide * ratio);
    gl.uniform2f(at('strengths'), 1, scene.routes ? 1 : 0.85 * secondary);
    gl.uniform1f(at('lesser'), scene.index.dense ? shown(PRIMARY) : 1);
    gl.uniform1f(at('focus'), scene.focus === null ? -1 : scene.focus + 1);
    gl.uniform1f(at('edge'), scene.water ? 0 : EDGE * Math.min(1, widen) * ratio);
    // Dashes grow in whole steps of two, so they stay put on the ground while the map zooms.
    const perRadian = (focal(view.viewport) * EARTH_RADIUS_M) / view.camera.height;
    gl.uniform1f(at('scale'), 2 ** Math.round(Math.log2(perRadian)) * ratio);
    gl.uniform2f(at('pattern'), DASHES[0] * ratio, DASHES[1] * ratio);
    for (const { array, count } of held) {
      gl.bindVertexArray(array);
      turns(gl, view, this.road, () => gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count), scene.routes);
    }
    gl.blendEquation(gl.FUNC_ADD);

    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(this.overlay.program);
    this.device.bind('drawn', target.texture);
    gl.uniform4f(this.overlay.at('ink'), ...rgb(scene.colour), 0.95 * quiet);
    gl.uniform4f(this.overlay.at('edgeInk'), ...rgb(scene.routes ? ROUTE_EDGE : EDGE_COLOUR), (scene.water ? 0 : scene.routes ? 0.75 : scene.index.dense ? 0.3 : 0.55) * quiet);
    this.device.fill();
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  }

  private upload(roads: readonly FarRoad[], parts: number): Pieces {
    const { gl } = this.device;
    const data = pieces(roads, parts);
    const [array, buffer] = [gl.createVertexArray(), gl.createBuffer()];
    gl.bindVertexArray(array);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    for (const [location, size, offset] of [[0, 2, 0], [1, 2, 2], [2, 2, 4], [3, 3, 6]] as const) {
      gl.enableVertexAttribArray(location);
      gl.vertexAttribPointer(location, size, gl.FLOAT, false, PIECE * FLOAT, offset * FLOAT);
      gl.vertexAttribDivisor(location, 1);
    }
    gl.bindVertexArray(null);
    return { array, buffer, count: data.length / PIECE, used: performance.now() };
  }

  /** Lets go of near lines that have been out of view for a while, the longest first, once there are many. */
  private forget(): void {
    const all = [...this.held.values()].flatMap(({ near }) => near.flatMap((pieces, i) =>
      pieces !== null && typeof pieces === 'object' ? [{ near, i, pieces }] : []));
    let many = all.reduce((sum, { pieces }) => sum + pieces.count, 0);
    for (const { near, i, pieces } of all.sort((a, b) => a.pieces.used - b.pieces.used)) {
      if (many <= KEPT_NEAR || performance.now() - pieces.used < STAY) return;
      this.drop(pieces);
      near[i] = null;
      many -= pieces.count;
    }
  }

  private drop({ array, buffer }: Pieces): void {
    this.device.gl.deleteVertexArray(array);
    this.device.gl.deleteBuffer(buffer);
  }

  /** Two bytes a pixel, where the shares of the roads are gathered before they are drawn. */
  private sized(width: number, height: number) {
    const { gl } = this.device;
    if (this.target?.width === width && this.target.height === height) return this.target;
    if (this.target) {
      gl.deleteTexture(this.target.texture);
      gl.deleteFramebuffer(this.target.framebuffer);
    }
    const [texture, framebuffer] = [gl.createTexture(), gl.createFramebuffer()];
    this.device.bind('drawn', texture);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RG8, width, height);
    gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0);
    return (this.target = { width, height, texture, framebuffer });
  }
}
