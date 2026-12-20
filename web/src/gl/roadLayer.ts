// Draws the roads of a year over the landscape. Their lines stay on the GPU, so another year only changes a number.

import { json } from '../data/files';
import { type FarRoad, PIECE, pieces, type RoadIndex, touches } from '../roads/roads';
import { compile, type Device, type Program } from './device';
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
}

interface Pieces {
  array: WebGLVertexArrayObject;
  buffer: WebGLBuffer;
  count: number;
}

const FLOAT = 4;
/** Where the simple lines of the far file would leave the roads by more than about a pixel, the near ones take over. */
const NEAR_FROM = 1_200;
/** Metres per pixel where secondary roads begin to show, and where they show in full. */
const SECONDARY: [number, number] = [3_200, 1_500];
/** The light edge that sets a road apart from dark woods and from the colours of states. */
const EDGE_COLOUR = '#f6ead2';
const EDGE = 0.7;
/** In CSS pixels, for hypothetical roads. */
const DASHES = [5, 4] as const;

export class RoadLayer {
  private scene: RoadScene | null = null;
  private index: RoadIndex | null = null;
  private far: (Pieces | null)[] = [];
  private near: (Pieces | 'loading' | 'failed' | null)[] = [];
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

  show(scene: RoadScene | null): void {
    this.scene = scene;
    if (!scene || scene.index === this.index) return;
    for (const held of [...this.far, ...this.near]) if (held !== null && typeof held === 'object') this.drop(held);
    const { index } = scene;
    this.index = index;
    this.far = [];
    this.near = index.boxes.map(() => null);
    void this.load<FarRoad[][]>(scene.url(index.far), index, (boxes) => {
      this.far = boxes.map((roads) => this.upload(roads, index.parts.far));
    });
  }

  private async load<T>(url: string, index: RoadIndex, use: (value: T) => void, lost?: () => void): Promise<void> {
    this.loading++;
    try {
      const value = await json<T>(url);
      // Another release, or a lost context, has made this one useless.
      if (this.index === index && !this.device.gl.isContextLost()) use(value);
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
    if (perPixel > NEAR_FROM) return this.far.filter((held) => held !== null);
    // A leaning camera sees further than one that looks straight down.
    const reach = (Math.hypot(viewport.width, viewport.height) / 2) * perPixel / 1_000 * (camera.tilt ? 4 : 1.2);
    return scene.index.boxes.flatMap(({ box, path }, i) => {
      if (!touches(box, camera, reach)) return [];
      if (this.near[i] === null) {
        this.near[i] = 'loading';
        void this.load<FarRoad[]>(scene.url(path), scene.index, (roads) => {
          this.near[i] = this.upload(roads, scene.index.parts.near);
        }, () => (this.near[i] = 'failed'));
      }
      const near = this.near[i];
      return (typeof near === 'object' ? near : this.far[i]) ?? [];
    });
  }

  /** `place` starts a program for the view, and `quiet` is how strongly lines show: less close to a city. */
  draw(view: View, ratio: number, place: (program: Program) => void, quiet: number): void {
    const { scene } = this;
    if (!scene || scene.year < scene.index.first_year || scene.year > scene.index.last_year) return;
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
    const secondary = Math.min(1, Math.max(0, (SECONDARY[0] - perPixel) / (SECONDARY[0] - SECONDARY[1])));
    gl.uniform2f(at('widths'), 1.1 * widen * ratio, 0.65 * widen * ratio);
    gl.uniform2f(at('strengths'), 1, 0.85 * secondary);
    gl.uniform1f(at('edge'), EDGE * Math.min(1, widen) * ratio);
    // Dashes grow in whole steps of two, so they stay put on the ground while the map zooms.
    const perRadian = (focal(view.viewport) * EARTH_RADIUS_M) / view.camera.height;
    gl.uniform1f(at('scale'), 2 ** Math.round(Math.log2(perRadian)) * ratio);
    gl.uniform2f(at('pattern'), DASHES[0] * ratio, DASHES[1] * ratio);
    for (const { array, count } of held) {
      gl.bindVertexArray(array);
      turns(gl, view, this.road, () => gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count));
    }
    gl.blendEquation(gl.FUNC_ADD);

    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(this.overlay.program);
    this.device.bind('drawn', target.texture);
    gl.uniform4f(this.overlay.at('ink'), ...rgb(scene.colour), 0.95 * quiet);
    gl.uniform4f(this.overlay.at('edgeInk'), ...rgb(EDGE_COLOUR), 0.55 * quiet);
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
    return { array, buffer, count: data.length / PIECE };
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
