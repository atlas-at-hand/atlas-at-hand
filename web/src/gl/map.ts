// The globe and flat map: what to draw, the camera, input, and recovery when the
// browser drops the graphics context. React stays outside; views/GlView.tsx wraps this.

import { CITIES } from '../city/cities';
import { toPlane } from '../city/eye';
import type { Camera } from '../state/mapState';
import { CityLayer, presence } from './cityLayer';
import { holdCity, LIGHT, PHONE } from './phone';
import { compile, Device, type Heights, loadImage, type Program } from './device';
import { RegionLayer, type RegionScene } from './regionLayer';
import { RoadLayer, type RoadScene } from './roadLayer';
import { touches } from '../roads/roads';
import { type ColourStop, linearPixels, reliefPixels, rgb } from './ramp';
import {
  BASE_FRAGMENT, COAST_FRAGMENT, EXTENT_FRAGMENT, FULL_VERTEX, MASK_FRAGMENT, POINT_FRAGMENT, POINT_VERTEX,
  LANDSCAPE_FRAGMENT, RELIEF_FRAGMENT, SEA_ICE_FRAGMENT, THICKNESS_FRAGMENT,
} from './shaders';
import { ease } from './fade';
import { HEIGHTS, levelFor, PICTURE, Terrain, type TerrainIndex, TileStore } from './terrain';
import {
  basis, between, EARTH_RADIUS_M, floorAt, focal, limitCamera, look, metresPerPixel, MIN_VIEW_HEIGHT, orbit, pan, pixelRatio, type Place, type Projection, sightKm, unproject, type View, zoom,
} from './view';

/** A layer at one date. URLs are complete. */
export type GridLayer = { grid: string } & (
  | { kind: 'relief'; terrain: string; ramp: ColourStop[]; floatingIsSea: boolean }
  /** `grid` is the change in height. `present` is the same model's grid for today. `change` is the change in colour,
   *  `wild` what grew where the picture shows later farmland, and `dams` how far the picture's opacity falls short
   *  of full where the date's reservoirs begin and where they are whole, or zeros for none. */
  | { kind: 'landscape'; terrain: string; picture: string; change: string; wild: string; dams: [number, number]; present: string; iced: boolean; todays: number }
  | { kind: 'coast'; terrain: string; colour: string; floatingIsSea: boolean }
  | { kind: 'seaIce'; colour: string }
  | { kind: 'extent'; grounded: string; floating: string }
  | { kind: 'thickness'; ramp: ColourStop[] }
);

export interface Dot extends Place {
  colour: string;
  /** Diameter in CSS pixels. */
  size: number;
  edge: string;
}

/** A city to show close up, in a year. */
export interface CityScene {
  /** One of city/cities.ts. */
  id: string;
  /** Its index.json, as a complete URL. */
  url: string;
  year: number;
  /** The landmark to light up. */
  landmark: string | null;
}

export interface MapEvents {
  onCamera: (camera: Camera) => void;
  /** A click, and the landmark of a city under it. */
  onPick: (place: Place, landmark: string | null) => void;
  onError: (error: unknown) => void;
}

const FRAGMENTS = {
  base: BASE_FRAGMENT,
  relief: RELIEF_FRAGMENT,
  landscape: LANDSCAPE_FRAGMENT,
  coast: COAST_FRAGMENT,
  seaIce: SEA_ICE_FRAGMENT,
  extent: EXTENT_FRAGMENT,
  thickness: THICKNESS_FRAGMENT,
  mask: MASK_FRAGMENT,
};
type Pass = keyof typeof FRAGMENTS;

/** Grids kept on the GPU, so going back to a date is instant. Each takes up to 12 MB. */
const GRIDS = LIGHT ? 4 : PHONE ? 6 : 15;
/** A press that moves less than this, in CSS pixels, is a click. */
const CLICK_DISTANCE = 5;
const COAST_WIDTH = 1.3;
/** A city gets ready below this height, in metres, a little before it shows. */
const CITY_NEAR = 90_000;
/** Dragging this many pixels turns the camera by one degree. */
const PER_DEGREE = 3;
/** Flying to another place takes this long, in milliseconds. */
const FLIGHT = 700;
const KEYS: Record<string, [number, number]> = {
  ArrowLeft: [60, 0], ArrowRight: [-60, 0], ArrowUp: [0, 60], ArrowDown: [0, -60],
};
const BACKGROUND = [11 / 255, 15 / 255, 20 / 255] as const;

/** Every grid that a layer needs, and every tiled set, the terrain first. */
/** The shores of a region around a date: its box in degrees, the images of the years before and after it, and how far it lies between them. */
export interface ShoreScene {
  box: readonly [west: number, south: number, east: number, north: number];
  before: string;
  after: string;
  turn: number;
}
/** Images of shores to keep, and the height in metres above which a region is too small to see them. */
const SHORES = PHONE ? 4 : 12;
const SHORES_BELOW = 12_000_000;
/** Below this height in metres, shores load only once their region comes into view. From higher up most of a side of the Earth shows. */
const SHORES_SOUGHT_BELOW = 2_000_000;

const gridsOf = (layer: GridLayer) => (layer.kind === 'landscape' ? [layer.grid, layer.change, layer.wild, layer.present] : [layer.grid]);
const terrainsOf = (layer: GridLayer) => ('terrain' in layer ? [layer.terrain, ...(layer.kind === 'landscape' ? [layer.picture] : [])] : []);

/** Everything that lives on the GPU. It is built again after a lost context. */
interface Gpu {
  device: Device;
  passes: Record<Pass, Program>;
  points: Program;
  dots: { array: WebGLVertexArrayObject; buffer: WebGLBuffer; count: number };
  store: TileStore | null;
  /** Tiles of the satellite picture. */
  pictures: TileStore | null;
  terrains: Map<string, Promise<Terrain>>;
  ready: Map<string, Terrain>;
  grids: Map<string, Heights>;
  gridRequests: Map<string, Promise<Heights>>;
  shores: Map<string, Heights>;
  ramps: Map<string, WebGLTexture>;
  /** Made when a map first shows regions. */
  regions: RegionLayer | null;
  /** Made when a map first shows roads. */
  roads: RoadLayer | null;
  /** Made when the camera first comes close to it. */
  city: CityLayer | null;
}

export class GlobeMap {
  private readonly gl: WebGL2RenderingContext;
  private gpu: Gpu | null = null;
  private wanted: GridLayer[] = [];
  /** The layers on screen. They lag the wanted ones until those have loaded. */
  private shown: GridLayer[] = [];
  private dots: Dot[] = [];
  private scene: RegionScene | null = null;
  private roads: readonly RoadScene[] = [];
  private shores: ShoreScene | null = null;
  /** The shores on screen. They lag the wanted ones until those have loaded. */
  private shownShores: ShoreScene | null = null;
  private city: CityScene | null = null;
  private camera: Camera = { lon: 0, lat: 30, height: 20_000_000 };
  private projection: Projection = 'globe';
  private frame = 0;
  private flight: { from: Camera; to: Camera; start: number; takes: number } | null = null;
  private readonly followers = new Set<(view: View) => void>();
  /** Counts loads that are running, so tests can wait for the last one. */
  private loading = 0;
  /** True from the start, as the map draws before the page first says what to show. */
  private waiting = true;
  private destroyed = false;
  /** The tile readMask works on, which frames drawn meanwhile must keep. */
  private pinned: string | null = null;
  private readonly release = new AbortController();
  private readonly resized: ResizeObserver;

  constructor(
    readonly canvas: HTMLCanvasElement,
    /** Turns a path in a terrain index into a URL. */
    private readonly url: (path: string) => string,
    private readonly events: MapEvents,
  ) {
    const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' });
    if (!gl) throw new Error('This browser has no WebGL2.');
    this.gl = gl;
    this.resized = new ResizeObserver(() => this.redraw());
    this.resized.observe(canvas);
    this.listen();
    void this.start();
  }

  destroy(): void {
    this.destroyed = true;
    this.gpu?.city?.destroy();
    holdCity(this, false);
    this.release.abort();
    this.resized.disconnect();
    cancelAnimationFrame(this.frame);
    // Browsers keep only a few contexts, and free a canvas's one late.
    this.gl.getExtension('WEBGL_lose_context')?.loseContext();
  }

  get view(): View {
    const view: View = {
      camera: this.camera,
      projection: this.projection,
      viewport: { width: this.canvas.clientWidth, height: this.canvas.clientHeight },
    };
    const lift = this.gpu?.city?.lift(view);
    return lift ? { ...view, lift } : view;
  }

  /** Metres above the sea of the ground at a place in the city on show, or 0 elsewhere. */
  groundAt({ lat, lon }: { lat: number; lon: number }): number {
    const city = this.gpu?.city;
    if (!city?.index) return 0;
    const [x, y] = toPlane(city.city, lat, lon);
    return Math.max(Math.abs(x), Math.abs(y)) > city.index.half ? 0 : city.heightAt(x, y);
  }

  setCamera(camera: Camera): void {
    this.flight = null;
    this.place(camera);
  }

  private place(camera: Camera): void {
    this.camera = limitCamera(camera);
    this.redraw();
  }

  /** Move the camera there smoothly, or at once if asked to or for a reader who wants less motion. Touching the map stops it. */
  fly(to: Camera, atOnce = false): void {
    const still = atOnce || matchMedia('(prefers-reduced-motion: reduce)').matches;
    // Down to a city there is far to go, and the eye wants to see where.
    const deep = Math.min(to.height, this.camera.height) < MIN_VIEW_HEIGHT ? Math.abs(Math.log(to.height / this.camera.height)) * 260 : 0;
    this.flight = { from: this.camera, to: limitCamera(to), start: still ? -Infinity : performance.now(), takes: FLIGHT + Math.min(2_000, deep) };
    this.redraw();
  }

  /** True until a smooth move has arrived. */
  get flying(): boolean {
    return this.flight !== null;
  }

  /** Call back with every frame drawn, to keep the page's own elements in place over the map. Returns how to stop. */
  follow(drawn: (view: View) => void): () => void {
    this.followers.add(drawn);
    this.redraw();
    return () => this.followers.delete(drawn);
  }

  setProjection(projection: Projection): void {
    this.projection = projection;
    this.redraw();
  }

  setDots(dots: Dot[]): void {
    this.dots = dots;
    if (this.gpu) this.fillDots(this.gpu);
    this.redraw();
  }

  /** Say whether the page still waits for something to show, so `data-idle` does not come too early. */
  setWaiting(waiting: boolean): void {
    this.waiting = waiting;
    this.redraw();
  }

  /** Show who held what, and the rivers and lakes, above the terrain. Null shows none. */
  setRegions(scene: RegionScene | null): void {
    this.scene = scene;
    if (this.gpu) void this.showRegions(this.gpu);
  }

  /** Show the roads and trade routes of a year, the first at the bottom. */
  setRoads(roads: readonly RoadScene[]): void {
    this.roads = roads;
    if (this.gpu) void this.showRoads(this.gpu);
  }

  /** Show the shores of a region as they were, or those of the terrain alone. */
  setShores(shores: ShoreScene | null): void {
    this.shores = shores;
    if (!shores) this.shownShores = null;
    this.redraw();
  }

  /** Loads the images of the wanted shores once the camera is close enough, and shows them when both are there. */
  private approachShores(gpu: Gpu): void {
    const wanted = this.shores;
    const { camera } = this.view;
    if (!wanted || wanted === this.shownShores || camera.height > SHORES_BELOW) return;
    if (camera.height < SHORES_SOUGHT_BELOW && !touches(wanted.box, camera, sightKm(this.view))) return;
    const missing = [...new Set([wanted.before, wanted.after])].filter((url) => !gpu.shores.has(url));
    if (missing.length === 0) {
      this.shownShores = wanted;
      const kept = new Set([wanted.before, wanted.after]);
      for (const [url, { texture }] of gpu.shores) {
        if (gpu.shores.size <= SHORES) break;
        if (kept.has(url)) continue;
        this.gl.deleteTexture(texture);
        gpu.shores.delete(url);
      }
      return;
    }
    for (const url of missing) {
      if (!this.shoresLoading.has(url)) void this.loadShore(gpu, url);
    }
  }

  private async loadShore(gpu: Gpu, url: string): Promise<void> {
    this.shoresLoading.add(url);
    this.loading++;
    try {
      const image = await loadImage(url);
      const heights = await gpu.device.heights(image, false);
      image.close();
      gpu.shores.set(url, heights);
    } catch (error) {
      if (this.gpu !== gpu || this.destroyed) return;
      // The terrain's own shores stay, and another date tries again.
      if (this.shores && [this.shores.before, this.shores.after].includes(url)) this.shores = null;
      this.events.onError(error);
    } finally {
      this.loading--;
      this.shoresLoading.delete(url);
      this.redraw();
    }
  }

  /** The images of shores on their way. */
  private readonly shoresLoading = new Set<string>();

  /** Show a city close up, or none. */
  setCity(city: CityScene | null): void {
    this.city = city;
    if (this.gpu?.city && this.gpu.city.city.id !== city?.id) {
      // Far from the first one by now. Its houses take room that the next needs.
      this.gpu.city.destroy();
      this.gpu.city = null;
      this.cityMade = null;
      holdCity(this, false);
    }
    if (!city) holdCity(this, false);
    if (city) this.gpu?.city?.show(city.year, city.landmark);
    this.redraw();
  }

  /** Show these layers, bottom first, once all that they need has loaded. Until then the old ones stay. */
  setLayers(layers: GridLayer[]): void {
    this.wanted = layers;
    void this.load();
  }

  /**
   * Land and surface class at the cell centres of one terrain tile, as two bytes
   * per cell from the north-west, computed by the same shader code as the map.
   */
  async readMask(layer: GridLayer & { kind: 'coast' }, level: number, row: number, column: number): Promise<Uint8Array> {
    const gpu = this.gpu!;
    const { gl } = this;
    const [terrain, grid] = [await this.terrain(gpu, layer.terrain), await this.grid(gpu, layer.grid)];
    await terrain.finer;
    const tile = terrain.tileUrl({ level, row, column });
    this.pinned = tile;
    gpu.store!.want([tile]);
    while (!gpu.store!.has(tile)) {
      if (!gpu.store!.busy) throw new Error(`${tile} did not load`);
      gpu.store!.upload();
      await new Promise((resolve) => setTimeout(resolve, 5));
    }
    const size = terrain.index.tile;
    const target = gl.createFramebuffer();
    const buffer = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, buffer);
    gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, size, size);
    gl.bindFramebuffer(gl.FRAMEBUFFER, target);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, buffer);
    gl.viewport(0, 0, size, size);
    gl.disable(gl.BLEND);
    const mask = gpu.passes.mask;
    gl.useProgram(mask.program);
    this.bindTerrain(gpu, mask, terrain, grid, level);
    const rows = terrain.index.rows * 2 ** level;
    gl.uniform1i(mask.at('floatingIsSea'), layer.floatingIsSea ? 1 : 0);
    gl.uniform2f(mask.at('origin'), column / (2 * rows), row / rows);
    gl.uniform2f(mask.at('perCell'), 1 / (2 * rows * size), 1 / (rows * size));
    gpu.device.fill();
    const pixels = new Uint8Array(size * size * 4);
    gl.readPixels(0, 0, size, size, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(target);
    gl.deleteRenderbuffer(buffer);
    const out = new Uint8Array(size * size * 2);
    for (let i = 0; i < size * size; i++) out.set([pixels[i * 4]!, pixels[i * 4 + 1]!], i * 2);
    this.pinned = null;
    return out;
  }

  private async start(): Promise<void> {
    const { gl } = this;
    this.gpu = null;
    this.shown = [];
    try {
      const device = await Device.create(gl);
      const names = Object.keys(FRAGMENTS) as Pass[];
      const [points, ...built] = await Promise.all([
        compile(gl, POINT_VERTEX, POINT_FRAGMENT),
        ...names.map((name) => compile(gl, FULL_VERTEX, FRAGMENTS[name])),
      ]);
      if (this.destroyed || gl.isContextLost()) return;
      this.gpu = {
        device,
        passes: Object.fromEntries(names.map((name, i) => [name, built[i]!])) as Record<Pass, Program>,
        points: points!,
        dots: this.dotArray(),
        store: null,
        pictures: null,
        terrains: new Map(),
        ready: new Map(),
        grids: new Map(),
        gridRequests: new Map(),
        shores: new Map(),
        ramps: new Map(),
        regions: null,
        roads: null,
        city: null,
      };
      this.fillDots(this.gpu);
      this.redraw();
      await Promise.all([this.load(), this.showRegions(this.gpu), this.showRoads(this.gpu)]);
    } catch (error) {
      if (!this.destroyed && !gl.isContextLost()) this.events.onError(error);
    }
  }

  private async load(): Promise<void> {
    const { gpu, wanted } = this;
    if (!gpu) return;
    this.loading++;
    const results = await Promise.allSettled(
      wanted.flatMap((layer) => [
        ...gridsOf(layer).map((url) => this.grid(gpu, url, layer.kind === 'landscape' && (url === layer.change || url === layer.wild))),
        ...terrainsOf(layer).map((url, i) => this.terrain(gpu, url, i > 0)),
      ]),
    );
    this.loading--;
    // The date may have moved on, or the context may have gone, while this loaded.
    if (this.wanted !== wanted || this.gpu !== gpu || this.destroyed) return;
    const failure = results.find((r) => r.status === 'rejected');
    if (failure) this.events.onError(failure.reason);
    this.shown = wanted.filter((l) => gridsOf(l).every((url) => gpu.grids.has(url)) && terrainsOf(l).every((url) => gpu.ready.get(url)?.ready));
    this.redraw();
  }

  private regionsMade: { gpu: Gpu; layer: Promise<RegionLayer> } | null = null;

  private async showRegions(gpu: Gpu): Promise<void> {
    if (!gpu.regions) {
      if (!this.scene) return;
      const fail = (error: unknown) => {
        if (this.gpu === gpu && !this.destroyed) this.events.onError(error);
      };
      if (this.regionsMade?.gpu !== gpu) {
        this.regionsMade = { gpu, layer: RegionLayer.create(gpu.device, () => this.redraw(), fail) };
      }
      this.loading++;
      try {
        gpu.regions = await this.regionsMade.layer;
      } catch (error) {
        fail(error);
        return;
      } finally {
        this.loading--;
      }
      if (this.gpu !== gpu || this.destroyed) return;
    }
    gpu.regions.show(this.scene);
    this.redraw();
  }

  private roadsMade: { gpu: Gpu; layer: Promise<RoadLayer> } | null = null;

  private async showRoads(gpu: Gpu): Promise<void> {
    if (!gpu.roads) {
      if (this.roads.length === 0) return;
      const fail = (error: unknown) => {
        if (this.gpu === gpu && !this.destroyed) this.events.onError(error);
      };
      if (this.roadsMade?.gpu !== gpu) this.roadsMade = { gpu, layer: RoadLayer.create(gpu.device, () => this.redraw(), fail) };
      this.loading++;
      try {
        gpu.roads = await this.roadsMade.layer;
      } catch (error) {
        fail(error);
        return;
      } finally {
        this.loading--;
      }
      if (this.gpu !== gpu || this.destroyed) return;
    }
    gpu.roads.show(this.roads);
    this.redraw();
  }

  private cityMade: { gpu: Gpu; id: string } | null = null;

  /** Prepare the city's layer once the camera comes near it. */
  private async approach(gpu: Gpu, view: View): Promise<void> {
    const scene = this.city;
    const city = scene && CITIES.find(({ id }) => id === scene.id);
    if (!city || gpu.city || (this.cityMade?.gpu === gpu && this.cityMade.id === city.id) || view.camera.height > CITY_NEAR || floorAt(view.camera) === MIN_VIEW_HEIGHT) return;
    const made = (this.cityMade = { gpu, id: city.id });
    holdCity(this, true);
    const fail = (error: unknown) => {
      if (this.gpu === gpu && !this.destroyed) this.events.onError(error);
    };
    this.loading++;
    try {
      const layer = await CityLayer.create(gpu.device, city, scene.url, this.url, () => this.redraw(), fail);
      if (this.gpu !== gpu || this.destroyed || this.city?.id !== city.id || this.cityMade !== made) return layer.destroy();
      gpu.city = layer;
      if (this.city) layer.show(this.city.year, this.city.landmark);
    } catch (error) {
      fail(error);
    } finally {
      this.loading--;
    }
    this.redraw();
  }

  private grid(gpu: Gpu, url: string, colours = false): Promise<Heights> {
    const known = gpu.grids.get(url);
    if (known) {
      // Map order is the order of use.
      gpu.grids.delete(url);
      gpu.grids.set(url, known);
      return Promise.resolve(known);
    }
    let request = gpu.gridRequests.get(url);
    if (!request) {
      request = this.fetchGrid(gpu, url, colours).finally(() => gpu.gridRequests.delete(url));
      gpu.gridRequests.set(url, request);
    }
    return request;
  }

  private async fetchGrid(gpu: Gpu, url: string, colours: boolean): Promise<Heights> {
    const image = await loadImage(url);
    const heights = colours ? gpu.device.picture(image) : await gpu.device.heights(image, false);
    image.close();
    gpu.grids.set(url, heights);
    const used = new Set([...this.wanted, ...this.shown].flatMap(gridsOf));
    for (const [old, { texture, ice }] of gpu.grids) {
      if (gpu.grids.size <= GRIDS) break;
      if (used.has(old) || old === url) continue;
      this.gl.deleteTexture(texture);
      if (ice) this.gl.deleteTexture(ice);
      gpu.grids.delete(old);
    }
    return heights;
  }

  private terrain(gpu: Gpu, url: string, picture = false): Promise<Terrain> {
    let known = gpu.terrains.get(url);
    if (!known) {
      known = this.fetchTerrain(gpu, url, picture);
      // Forget a failure, so a later date can try again.
      known.catch(() => gpu.terrains.delete(url));
      gpu.terrains.set(url, known);
    }
    return known;
  }

  private async fetchTerrain(gpu: Gpu, url: string, picture: boolean): Promise<Terrain> {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`${url} failed with ${response.status}`);
    const index = (await response.json()) as TerrainIndex;
    // On a phone the satellite picture's finer overview, 12 MB, gives way to its tiles, which have their room already.
    if (picture && PHONE) index.overviews = index.overviews.slice(0, 1);
    const store = (gpu[picture ? 'pictures' : 'store'] ??=
      new TileStore(gpu.device, index.tile, index.border, () => this.redraw(), picture ? PICTURE : HEIGHTS, !!index.compressed_tiles));
    if (store.tile !== index.tile || store.border !== index.border) {
      throw new Error('terrain sets must use tiles of one size');
    }
    const terrain = new Terrain(gpu.device, index, store, this.url);
    await terrain.loadOverview(() => this.redraw());
    this.loading++;
    void terrain.finer.then(() => {
      this.loading--;
      this.redraw();
    });
    gpu.ready.set(url, terrain);
    return terrain;
  }

  redraw(): void {
    if (this.destroyed) return;
    this.frame ||= requestAnimationFrame(() => {
      this.frame = 0;
      this.draw();
    });
  }

  private draw(): void {
    const { gl, gpu, canvas, shown } = this;
    if (!gpu || gl.isContextLost()) return;
    const ratio = pixelRatio();
    const [width, height] = [Math.round(canvas.clientWidth * ratio), Math.round(canvas.clientHeight * ratio)];
    if (width === 0 || height === 0) return;
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    this.glide();
    const { view } = this;
    void this.approach(gpu, view);
    this.approachShores(gpu);
    const city = this.city && gpu.city;
    // Close to a city the colours of states would only hide what is there.
    const quiet = city ? 1 - presence(view.camera.height) : 1;
    const sets = [...new Set(shown.flatMap((l) => ('terrain' in l ? [gpu.ready.get(l.terrain)!] : [])))];
    if (gpu.store) {
      gpu.store.want([...new Set([...(this.pinned ? [this.pinned] : []), ...sets.flatMap((set) => set.needs(view))])]);
      if (gpu.store.upload()) this.redraw();
    }
    if (gpu.pictures) {
      gpu.pictures.want(shown.flatMap((l) => (l.kind === 'landscape' ? gpu.ready.get(l.picture)!.needs(view) : [])));
      if (gpu.pictures.upload()) this.redraw();
    }

    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, width, height);
    gl.clearColor(...BACKGROUND, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    // What lies under the city need not be drawn.
    const covered = Math.floor((city?.covered(view) ?? 0) * height);
    const scissor = (on: boolean) => {
      if (on && covered > 0) {
        gl.enable(gl.SCISSOR_TEST);
        gl.scissor(0, covered, width, height - covered);
      } else gl.disable(gl.SCISSOR_TEST);
    };
    scissor(true);
    this.usePlace(gpu.passes.base, ratio);
    gpu.device.fill();
    const place = (program: Program) => this.usePlace(program, ratio);
    const relief = shown.find((layer) => layer.kind === 'relief' || layer.kind === 'landscape');
    if (relief?.kind === 'landscape') {
      scissor(false);
      // Made here, before anything is drawn, since making them uses another target and program.
      for (const url of [relief.grid, relief.present]) gpu.device.ice(gpu.grids.get(url)!);
      gl.viewport(0, 0, width, height);
      gl.enable(gl.BLEND);
      scissor(true);
    }
    if (relief) this.drawLayer(gpu, relief, ratio);
    const ground = relief && gpu.grids.get(relief.grid);
    scissor(false);
    if (quiet > 0) gpu.regions?.drawAreas(view, ratio, place, ground
      ? (program) => {
          this.bindTerrain(gpu, program, gpu.ready.get(relief.terrain)!, ground);
          if (relief.kind !== 'landscape') return;
          this.bindPicture(gpu, program, relief.picture);
          this.bindShares(gpu, program, relief);
        }
      : null, quiet);
    scissor(true);
    for (const layer of shown) if (layer !== relief) this.drawLayer(gpu, layer, ratio);
    scissor(false);
    if (quiet > 0) gpu.roads?.draw(view, ratio, place, quiet);
    if (quiet > 0) gpu.regions?.drawLines(view, ratio, place, quiet);
    if (city) {
      city.draw(view, width, height);
      gl.viewport(0, 0, width, height);
    }
    if (gpu.dots.count > 0) {
      this.usePlace(gpu.points, ratio);
      gl.uniform1f(gpu.points.at('pixelRatio'), ratio);
      gl.bindVertexArray(gpu.dots.array);
      gl.drawArrays(gl.POINTS, 0, gpu.dots.count);
    }

    for (const drawn of this.followers) drawn(view);

    // Over a city the states are not drawn, and then they need not load either.
    const idle = !this.waiting && !this.flight && this.loading === 0 && !gpu.store?.busy && !gpu.pictures?.busy && !(quiet > 0 && (gpu.regions?.busy || gpu.roads?.busy)) && !(this.city && gpu.city?.busy) && this.wanted.length === shown.length;
    canvas.dataset.idle = String(idle);
  }

  private drawLayer(gpu: Gpu, layer: GridLayer, ratio: number): void {
    const { gl } = this;
    const { device } = gpu;
    const pass = gpu.passes[layer.kind];
    const grid = gpu.grids.get(layer.grid);
    if (!grid) return;
    this.usePlace(pass, ratio);
    if ('terrain' in layer) this.bindTerrain(gpu, pass, gpu.ready.get(layer.terrain)!, grid);
    switch (layer.kind) {
      case 'relief':
        device.bind('ramp', this.ramp(gpu, layer.ramp, reliefPixels));
        gl.uniform1i(pass.at('floatingIsSea'), layer.floatingIsSea ? 1 : 0);
        break;
      case 'landscape': {
        this.bindPicture(gpu, pass, layer.picture);
        device.bind('change', gpu.grids.get(layer.change)!.texture);
        device.bind('wild', gpu.grids.get(layer.wild)!.texture);
        device.bind('present', device.ice(gpu.grids.get(layer.present)!));
        this.bindShares(gpu, pass, layer);
        gl.uniform2fv(pass.at('dams'), layer.dams);
        gl.uniform1i(pass.at('iced'), layer.iced ? 1 : 0);
        gl.uniform1f(pass.at('todays'), layer.todays);
        break;
      }
      case 'coast':
        gl.uniform3fv(pass.at('ink'), rgb(layer.colour));
        gl.uniform1i(pass.at('floatingIsSea'), layer.floatingIsSea ? 1 : 0);
        gl.uniform1f(pass.at('lineWidth'), COAST_WIDTH * ratio);
        break;
      case 'seaIce': {
        device.bind('ice', grid.texture);
        // Any layer with heights says where the sea of the date is.
        const ground = this.shown.find((l) => 'terrain' in l && gpu.grids.has(l.grid));
        if (ground && 'terrain' in ground) this.bindTerrain(gpu, pass, gpu.ready.get(ground.terrain)!, gpu.grids.get(ground.grid)!);
        gl.uniform1i(pass.at('onTerrain'), ground ? 1 : 0);
        this.bindShares(gpu, pass, ground?.kind === 'landscape' ? ground : null);
        gl.uniform3fv(pass.at('ink'), rgb(layer.colour));
        break;
      }
      case 'extent': {
        device.bind('ice', grid.texture);
        // Ice lies on the terrain shown beneath it, so it takes that terrain's shading.
        const relief = this.shown.find((l) => l.kind === 'relief');
        const below = relief && gpu.grids.get(relief.grid);
        if (below) this.bindTerrain(gpu, pass, gpu.ready.get(relief.terrain)!, below);
        gl.uniform1i(pass.at('shaded'), below ? 1 : 0);
        gl.uniform3fv(pass.at('groundedIce'), rgb(layer.grounded));
        gl.uniform3fv(pass.at('floatingIce'), rgb(layer.floating));
        break;
      }
      case 'thickness':
        device.bind('ice', grid.texture);
        device.bind('ramp', this.ramp(gpu, layer.ramp, linearPixels));
        gl.uniform1f(pass.at('rampEnd'), layer.ramp.at(-1)![0]);
        break;
    }
    device.fill();
  }

  private bindTerrain(gpu: Gpu, pass: Program, terrain: Terrain, grid: Heights, finest?: number): void {
    const { gl } = this;
    terrain.bind(finest ?? levelFor(terrain.index, metresPerPixel(this.view)));
    gpu.device.bind('grid', grid.texture);
    gl.uniform1f(pass.at('tileCells'), terrain.index.tile);
    gl.uniform1f(pass.at('tileBorder'), terrain.index.border);
    gl.uniform1f(pass.at('tileRows'), terrain.index.rows);
    const shores = finest === undefined ? this.shownShores : null;
    const images = shores && [gpu.shores.get(shores.before), gpu.shores.get(shores.after)];
    // The pipeline compares its own masks with those of the terrain alone.
    if (!shores || !images?.[0] || !images[1]) return gl.uniform4f(pass.at('shoreBox'), 0, 0, 0, 0);
    const [west, south, east, north] = shores.box;
    gpu.device.bind('shoreBefore', images[0].texture);
    gpu.device.bind('shoreAfter', images[1].texture);
    gl.uniform4f(pass.at('shoreBox'), (west + 180) / 360, (90 - north) / 180, (east - west) / 360, (north - south) / 180);
    gl.uniform1f(pass.at('shoreTurn'), shores.turn);
  }

  /** Over the landscape, the ground beside rounded ice takes the height of what lies around it. */
  private bindShares(gpu: Gpu, pass: Program, landscape: GridLayer | null): void {
    if (landscape) gpu.device.bind('shares', gpu.device.ice(gpu.grids.get(landscape.grid)!));
    this.gl.uniform1i(pass.at('rounded'), landscape ? 1 : 0);
  }

  private bindPicture(gpu: Gpu, pass: Program, url: string): void {
    const { gl } = this;
    const picture = gpu.ready.get(url)!;
    picture.bind(levelFor(picture.index, metresPerPixel(this.view)));
    gl.uniform1f(pass.at('pictureCells'), picture.index.tile);
    gl.uniform1f(pass.at('pictureBorder'), picture.index.border);
    gl.uniform1f(pass.at('pictureRows'), picture.index.rows);
    gl.uniform1i(pass.at('pictureApart'), picture.compressed ? 1 : 0);
  }

  /** Start a program and tell it which place each pixel shows. */
  private usePlace(pass: Program, ratio: number): void {
    const { gl, canvas, view } = this;
    const { lon, lat, height } = view.camera;
    gl.useProgram(pass.program);
    gl.uniform1i(pass.at('flatMap'), view.projection === 'flat' ? 1 : 0);
    gl.uniform2f(pass.at('viewport'), canvas.width, canvas.height);
    gl.uniform1f(pass.at('focal'), focal(view.viewport) * ratio);
    gl.uniform1f(pass.at('height'), height / EARTH_RADIUS_M);
    gl.uniform2f(pass.at('centre'), (lon * Math.PI) / 180, (lat * Math.PI) / 180);
    gl.uniformMatrix3fv(pass.at('axes'), false, basis(view.camera).flat());
    gl.uniformMatrix3fv(pass.at('look'), false, look(view.camera, view.projection).flat());
  }

  private ramp(gpu: Gpu, stops: ColourStop[], pixels: (stops: ColourStop[]) => Uint8Array): WebGLTexture {
    const key = JSON.stringify(stops);
    let texture = gpu.ramps.get(key);
    if (!texture) {
      texture = gpu.device.ramp(pixels(stops));
      gpu.ramps.set(key, texture);
    }
    return texture;
  }

  private dotArray(): Gpu['dots'] {
    const { gl } = this;
    const [array, buffer] = [gl.createVertexArray(), gl.createBuffer()];
    gl.bindVertexArray(array);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    let offset = 0;
    for (const [index, size] of [2, 3, 1, 3].entries()) {
      gl.enableVertexAttribArray(index);
      gl.vertexAttribPointer(index, size, gl.FLOAT, false, 36, offset);
      offset += size * 4;
    }
    gl.bindVertexArray(null);
    return { array, buffer, count: 0 };
  }

  private fillDots(gpu: Gpu): void {
    const { gl, dots } = this;
    const numbers = dots.flatMap(({ lat, lon, colour, size, edge }) => [
      (lon * Math.PI) / 180, (lat * Math.PI) / 180, ...rgb(colour), size, ...rgb(edge),
    ]);
    gl.bindBuffer(gl.ARRAY_BUFFER, gpu.dots.buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(numbers), gl.DYNAMIC_DRAW);
    gpu.dots.count = dots.length;
  }

  /** Take the flight one frame further. */
  private glide(): void {
    if (!this.flight) return;
    const { from, to, start, takes } = this.flight;
    const part = Math.min(1, (performance.now() - start) / takes);
    if (part >= 1) this.flight = null;
    this.place(part < 1 ? between(from, to, ease(part)) : to);
    this.events.onCamera(this.camera);
  }

  private move(camera: Camera): void {
    this.setCamera(camera);
    this.events.onCamera(this.camera);
  }

  private listen(): void {
    const { canvas } = this;
    const { signal } = this.release;
    const pointers = new Map<number, { x: number; y: number }>();
    let travelled = 0;
    /** The right button, or a key with the left one, turns the camera instead of moving the map. */
    let turning = false;
    /** Two fingers that move up or down side by side lean the camera. Their first pixels say which it is. */
    let two: { kind: 'unknown' | 'lean' | 'pinch'; from: { x: number; y: number }[] } | null = null;
    const spot = (event: PointerEvent | WheelEvent) => {
      const box = canvas.getBoundingClientRect();
      return { x: event.clientX - box.left, y: event.clientY - box.top };
    };
    const pinch = () => {
      const [a, b] = [...pointers.values()];
      return a && b ? { spread: Math.hypot(a.x - b.x, a.y - b.y), angle: Math.atan2(b.y - a.y, b.x - a.x), x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 } : null;
    };
    canvas.addEventListener('pointerdown', (event) => {
      // A first finger means no other is down. Phones sometimes lose the end of a touch, and a finger kept by mistake
      // would turn every drag into a pinch around it.
      if (event.isPrimary) pointers.clear();
      canvas.setPointerCapture(event.pointerId);
      this.flight = null;
      if (pointers.size === 0) travelled = 0;
      // A second finger makes it a pinch, never a click.
      else travelled = Infinity;
      pointers.set(event.pointerId, spot(event));
      turning = pointers.size === 1 && (event.button === 2 || event.shiftKey || event.ctrlKey);
      two = pointers.size === 2 ? { kind: this.camera.height < MIN_VIEW_HEIGHT ? 'unknown' : 'pinch', from: [...pointers.values()] } : null;
    }, { signal });
    canvas.addEventListener('contextmenu', (event) => event.preventDefault(), { signal });
    canvas.addEventListener('pointermove', (event) => {
      const last = pointers.get(event.pointerId);
      if (!last) return;
      const [before, now] = [pinch(), spot(event)];
      pointers.set(event.pointerId, now);
      const after = pinch();
      if (before && after) {
        if (two?.kind === 'unknown') {
          const [a, b] = [...pointers.values()].map((p, i) => ({ x: p.x - two!.from[i]!.x, y: p.y - two!.from[i]!.y })) as [{ x: number; y: number }, { x: number; y: number }];
          const [least, most] = [Math.min(Math.hypot(a.x, a.y), Math.hypot(b.x, b.y)), Math.max(Math.hypot(a.x, a.y), Math.hypot(b.x, b.y))];
          if (most < 2 * CLICK_DISTANCE) return;
          const level = Math.abs(Math.sin(after.angle)) < 0.6;
          const along = [a, b].every((p) => Math.abs(p.y) >= Math.abs(p.x)) && a.y * b.y > 0;
          // One finger reports before the other, so the second may not have moved yet. A finger held still never
          // moves, though, so the wait ends once the other has gone far.
          if (!along && level && least < 2 && most < 6 * CLICK_DISTANCE) return;
          two.kind = level && along ? 'lean' : 'pinch';
        }
        if (two?.kind === 'lean') {
          this.move(orbit(this.view, (before.y - after.y) / PER_DEGREE, 0));
          return;
        }
        if (before.spread > 0 && after.spread > 0) this.move(zoom(this.view, before.spread / after.spread, after));
        this.move(pan(this.view, after.x - before.x, after.y - before.y));
        const turn = Math.atan2(Math.sin(after.angle - before.angle), Math.cos(after.angle - before.angle));
        if (this.camera.height < MIN_VIEW_HEIGHT) this.move(orbit(this.view, 0, (-turn * 180) / Math.PI));
        return;
      }
      travelled += Math.hypot(now.x - last.x, now.y - last.y);
      if (travelled > CLICK_DISTANCE && turning) this.move(orbit(this.view, (last.y - now.y) / PER_DEGREE, (last.x - now.x) / PER_DEGREE));
      else if (travelled > CLICK_DISTANCE) this.move(pan(this.view, now.x - last.x, now.y - last.y));
    }, { signal });
    canvas.addEventListener('pointerup', (event) => {
      if (!pointers.delete(event.pointerId) || pointers.size > 0 || travelled > CLICK_DISTANCE || turning) return;
      const { x, y } = spot(event);
      const place = unproject(this.view, x, y);
      if (place) this.events.onPick(place, (this.city && this.gpu?.city?.landmarkAt(this.view, x, y)) || null);
    }, { signal });
    canvas.addEventListener('pointercancel', (event) => pointers.delete(event.pointerId), { signal });
    canvas.addEventListener('lostpointercapture', (event) => pointers.delete(event.pointerId), { signal });
    canvas.addEventListener('wheel', (event) => {
      event.preventDefault();
      // Firefox counts lines, other browsers pixels.
      const delta = event.deltaY * (event.deltaMode === WheelEvent.DOM_DELTA_LINE ? 20 : 1);
      this.move(zoom(this.view, Math.exp(Math.min(200, Math.max(-200, delta)) * 0.0015), spot(event)));
    }, { passive: false, signal });
    canvas.addEventListener('keydown', (event) => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const step = KEYS[event.key];
      if (step && event.shiftKey) this.move(orbit(this.view, step[1] / 12, -step[0] / 6));
      else if (step) this.move(pan(this.view, ...step));
      else if (event.key === '+' || event.key === '=') this.move(zoom(this.view, 0.7));
      else if (event.key === '-') this.move(zoom(this.view, 1 / 0.7));
      else return;
      event.preventDefault();
    }, { signal });
    canvas.addEventListener('webglcontextlost', (event) => {
      // Without this the browser never restores the context.
      event.preventDefault();
      this.gpu = null;
      canvas.dataset.idle = 'false';
    }, { signal });
    canvas.addEventListener('webglcontextrestored', () => void this.start(), { signal });
  }
}
