// Draws a city close up: its ground, streets, houses, trees and landmarks of a year, with shadows, haze and a sky.
// It paints into a picture of its own with smooth edges, which then goes over the map. The houses of all years stay on
// the GPU, and the shaders leave out those that do not stand in the year shown, so a new date needs no new files.

import type { City } from '../city/cities';
import { LIGHT, PHONE } from './phone';
import { roadAges, WETLAND, YARDS_AROUND } from '../city/ages';
import { GROUNDS } from '../city/grounds';
import { CityClient } from '../city/client';
import {
  AIR_FRAGMENT, BLOCK_VERTEX, DEPTH_FRAGMENT, GROUND_FRAGMENT, GROUND_VERTEX, OVER_FRAGMENT, ROOF_VERTEX, SOLID_VERTEX, STAND_VERTEX, SURFACE_FRAGMENT,
  TREE_FRAGMENT, TREE_VERTEX, WALL_VERTEX, WAY_FRAGMENT, WAY_VERTEX,
} from '../city/cityShaders';
import { type Eye, eyeOver, patches, sees, toPlane, type Vector } from '../city/eye';
import { type CityIndex, shownIn, type TileEntry } from '../city/model';
import { type CityShapes, type MadeGroup, type Piece, type Run, type SolidGroup, runShows, standsIn, WAY_STRIDE } from '../city/shapes';
import { SOLID_STRIDE } from '../city/solids';
import { BLOCK_STRIDE, blockShape, type Houses, ROOF_STRIDE, STAND_STRIDE, type TileBlocks, type TileMesh, TREE_STRIDE, WALL_STRIDE } from '../city/tiles';
import { compile, type Device, decodeImage, loadBlob, type Program } from './device';
import { halfFloats } from './half';
import type { CityScene } from './map';
import { FULL_VERTEX } from './shaders';
import { unproject, type View } from './view';

/** The city fades in while the camera comes down between these heights, in metres. */
const [FAR, NEAR] = [48_000, 24_000];
/** Houses are drawn from below this height. They rise out of the ground over the last part. */
const HOUSES_BELOW = 17_000;
/** Below this the sun throws shadows. */
const SHADOWS_BELOW = 9_000;
const TREES_WITHIN = 5_000;
/** A stand of a closed wood has all its 16 trees closer than the first distance, four of them closer than the second, and one beyond. */
const THIN = PHONE ? [450, 1_100] : [700, 1_800];
/** Trees in a stand. */
const STAND = 16;
/** Between these heights the atlas's own landscape takes over from the country around the city. */
const COUNTRY_GOES = [9_000, 26_000] as const;
const COVER_ROWS = 24;
const SHADE_CELLS = PHONE ? 1024 : 2048;
/** Thrown when the layer is gone or the GPU lost while pictures load. */
const GONE = new Error('gone');
/** Samples per pixel. Their buffers are allocated in full, so a phone takes fewer: 10 MB instead of 20. */
const SAMPLES = PHONE ? 2 : 4;
/** While the map moves the city's picture has at most this many pixels, and once it rests as many as the canvas. */
const MOVING_PIXELS = 2.0e6;
/** The map rests after this many milliseconds. */
const REST = 130;
/** Files asked for at the same time. */
const AT_ONCE = 4;
/** Loaded houses may take this much more than the room for houses still to load. */
const KEEP = 1.2;
/** Landmarks and shores of other years go after this many milliseconds, and sooner where they take more than the room kept for them. */
const LINGER = 5_000;
/** Bytes of landmarks of other years kept on the GPU, so that a date going back and forth does not load them again and again. */
const SPARE_SOLIDS = (PHONE ? 6 : 24) * 2 ** 20;
/**
 * Metres per pixel from which a tile's houses are drawn as blocks. A block lies within a few metres of the house, so
 * from there on the change is about a pixel. A tile changes back only 25% further away, so that a camera that moves
 * a little does not change it back and forth.
 */
const BLOCKS_FROM = 4;
/** From the west-south-west, as on a late afternoon in summer. */
const SUN: Vector = (() => {
  const [azimuth, altitude] = [(248 * Math.PI) / 180, (41 * Math.PI) / 180];
  return [Math.sin(azimuth) * Math.cos(altitude), Math.cos(azimuth) * Math.cos(altitude), Math.sin(altitude)];
})();
const HAZE = [0.80, 0.86, 0.91] as const;
const PATCH_CELLS = 32;
/** The years of the ground's cover, as atlas/derivations/city/ground.py writes them: for the ancient city, and for the later one. */
const yearCodes = (year: number, [first, step]: readonly [number, number] = [-1010, 10]) => [(year - first) / step, (year - 890) / 5].map((code) => Math.min(255, Math.max(0, Math.floor(code))));
/** The code of a year in the fields of each age, as atlas/derivations/city/fields.py writes them: 12 bits in steps of two years from 4002 BCE. */
const fieldCode = (year: number) => Math.min(4094, Math.max(1, Math.floor((year + 4002) / 2)));
/** On phones a picture with half the cells each way, where the release has one. */
const sized = (full: string, half?: string): string => (PHONE && half) || full;

const PROGRAMS = {
  ground: [GROUND_VERTEX, GROUND_FRAGMENT],
  way: [WAY_VERTEX, WAY_FRAGMENT],
  wall: [WALL_VERTEX, SURFACE_FRAGMENT],
  roof: [ROOF_VERTEX, SURFACE_FRAGMENT],
  block: [BLOCK_VERTEX, SURFACE_FRAGMENT],
  solid: [SOLID_VERTEX, SURFACE_FRAGMENT],
  tree: [TREE_VERTEX, TREE_FRAGMENT],
  stand: [STAND_VERTEX, TREE_FRAGMENT],
  wallDepth: [WALL_VERTEX, DEPTH_FRAGMENT],
  roofDepth: [ROOF_VERTEX, DEPTH_FRAGMENT],
  blockDepth: [BLOCK_VERTEX, DEPTH_FRAGMENT],
  solidDepth: [SOLID_VERTEX, DEPTH_FRAGMENT],
  treeDepth: [TREE_VERTEX, DEPTH_FRAGMENT],
  standDepth: [STAND_VERTEX, DEPTH_FRAGMENT],
  over: [FULL_VERTEX, OVER_FRAGMENT],
  air: [FULL_VERTEX, AIR_FRAGMENT],
} as const;
type Name = keyof typeof PROGRAMS;

interface Group {
  from: number;
  to: number;
  walls: WebGLVertexArrayObject;
  wallCount: number;
  roofs: WebGLVertexArrayObject;
  corners: number;
}

interface Tile {
  entry: TileEntry;
  groups: Group[];
  trees: WebGLVertexArrayObject;
  treeCount: number;
  /** Stands of closed woods, or none. */
  stands: WebGLVertexArrayObject | null;
  standCount: number;
  bytes: number;
  buffers: WebGLBuffer[];
  used: number;
}

/** The houses of a tile far away, as blocks: for each group, an array for those with sloping roofs and one for the others, and the triangle corners each needs. */
interface Blocks {
  entry: TileEntry;
  groups: { from: number; to: number; array: WebGLVertexArrayObject; count: number; corners: number }[];
  /** Houses that keep their shapes, since a block would not fit them. */
  kept: Group[];
  bytes: number;
  buffers: WebGLBuffer[];
  used: number;
}

/** The tiles drawn in a frame: those with their houses, and those with blocks. */
interface Drawn {
  near: Tile[];
  far: Blocks[];
}

interface Made {
  index: CityIndex;
  textures: Record<'ground' | 'innerGround' | 'cover' | 'land', WebGLTexture> & { fields?: WebGLTexture };
  /** The same heights for the page itself. */
  heights: { all: Heights; inner: Heights };
  /** The whole ground before the land changed, each until its year, the first of them first. */
  before: { until: number; texture: WebGLTexture; heights: Heights; inner?: { texture: WebGLTexture; heights: Heights } }[];
  runs: Run[];
  /** The groups of landmarks of all years, of which the layer holds those of the year shown. */
  groups: SolidGroup[];
  /** The streets in parts that 16-bit indices reach: an array each, and its triangle corners in the shared index buffer. */
  ways: { array: WebGLVertexArrayObject; start: number; count: number }[];
  buffers: WebGLBuffer[];
}

/** Something on the GPU that stays while it is shown and a while after: its bytes, and when it was last needed. */
interface Kept {
  bytes: number;
  seen: number;
}

interface HeldSolids extends Kept {
  group: SolidGroup;
  pieces: Piece[];
  array: WebGLVertexArrayObject;
  buffer: WebGLBuffer;
}

interface HeldShore extends Kept {
  texture: WebGLTexture;
}

/** Heights as stored: a code a cell, so that a cell's metres are `code * step + low`. Two bytes a cell, not four. */
interface Heights {
  /** Cells in a row. */
  cells: number;
  codes: Uint16Array;
  step: number;
  low: number;
}

interface Target {
  width: number;
  height: number;
  sampled: WebGLFramebuffer;
  resolved: WebGLFramebuffer;
  texture: WebGLTexture;
  buffers: WebGLRenderbuffer[];
}

/** One camera's view as the shaders want it: the eye, its axes, and the parts of the view. */
interface Seen {
  eye: Eye;
  scale: [number, number];
  nearFar: [number, number];
}

const smooth = (from: number, to: number, value: number) => {
  const part = Math.min(1, Math.max(0, (value - from) / (to - from)));
  return part * part * (3 - 2 * part);
};

/** How much of the city shows over the map, from 0 to 1. */
export const presence = (height: number): number => smooth(Math.log(FAR), Math.log(NEAR), Math.log(height));

export class CityLayer {
  private made: Made | null = null;
  private readonly client = new CityClient();
  private readonly tiles = new Map<string, Tile>();
  private readonly blocks = new Map<string, Blocks>();
  /** The paths of the tiles last drawn with their houses, so that shadows are drawn again when one changes. */
  private nearPaths = '';
  private readonly asked = new Set<string>();
  private readonly failedTiles = new Set<string>();
  private readonly targets = new Map<'still' | 'moving', Target>();
  private last = { view: '', at: -Infinity };
  /** True while the picture shown has fewer pixels than the canvas. */
  private coarse = false;
  private rest = 0;
  private readonly patch: { array: WebGLVertexArrayObject; instances: WebGLBuffer; buffers: WebGLBuffer[]; corners: number };
  /** One tree, and STAND trees one after the other for the stands of closed woods. */
  private readonly crown: { shape: WebGLBuffer; stand: WebGLBuffer; corners: number };
  private readonly box: { shape: WebGLBuffer; order: WebGLBuffer; corners: number; flat: number };
  private readonly shadow: { texture: WebGLTexture; framebuffer: WebGLFramebuffer };
  private shade: { key: string; matrix: Float32Array; cell: number } | null = null;
  private frame = 0;
  private year = 2000;
  /** Whether snow and ice lie on it. */
  private frozen = false;
  /** The landmark to light up. */
  private lit: string | null = null;
  private started = false;
  private gone = false;
  /** The groups of landmarks on the GPU, by key. */
  private readonly solids = new Map<number, HeldSolids>();
  /** Groups asked of the worker, or waiting for a frame to be uploaded in. */
  private readonly solidsComing = new Set<number>();
  private solidsAsked = false;
  private solidsFailed = false;
  /** The pictures of earlier shores on the GPU, and the files of all of them, which are small. */
  private readonly shores = new Map<string, HeldShore>();
  private shoreFiles = new Map<string, Blob>();
  private shoreLoading: string | null = null;
  private readonly shoresFailed = new Set<string>();
  /** Uploads waiting for a frame, one to each, so that loading makes no peak of memory. */
  private readonly jobs: { run: () => void; fail: (error: unknown) => void }[] = [];
  private tidyLater = 0;

  static async create(device: Device, city: City, url: string, files: (path: string) => string, changed: () => void, failed: (error: unknown) => void): Promise<CityLayer> {
    const names = Object.keys(PROGRAMS) as Name[];
    const built = await Promise.all(names.map((name) => compile(device.gl, PROGRAMS[name][0], PROGRAMS[name][1])));
    return new CityLayer(device, city, url, files, Object.fromEntries(names.map((name, i) => [name, built[i]!])) as Record<Name, Program>, changed, failed);
  }

  private constructor(
    private readonly device: Device,
    readonly city: City,
    private readonly indexUrl: string,
    private readonly files: (path: string) => string,
    private readonly programs: Record<Name, Program>,
    private readonly changed: () => void,
    private readonly failed: (error: unknown) => void,
  ) {
    this.patch = this.makePatch();
    this.crown = this.makeCrown();
    this.box = this.makeBox();
    this.shadow = this.makeShadow();
  }

  /** Stop, and give back what it holds on the GPU. */
  destroy(): void {
    window.clearTimeout(this.rest);
    window.clearTimeout(this.tidyLater);
    this.client.stop();
    this.gone = true;
    for (const job of this.jobs.splice(0)) job.fail(GONE);
    const { gl } = this.device;
    for (const tile of [...this.tiles.values(), ...this.blocks.values()]) this.dropTile(tile);
    for (const target of this.targets.values()) this.dropTarget(target);
    this.targets.clear();
    for (const texture of [...Object.values(this.made?.textures ?? {}), ...(this.made?.before ?? []).flatMap(({ texture, inner }) => inner ? [texture, inner.texture] : [texture]), ...[...this.shores.values()].map((shore) => shore.texture)]) gl.deleteTexture(texture);
    this.shores.clear();
    for (const { array, buffer } of this.solids.values()) {
      gl.deleteVertexArray(array);
      gl.deleteBuffer(buffer);
    }
    this.solids.clear();
    for (const buffer of this.made?.buffers ?? []) gl.deleteBuffer(buffer);
    for (const { array } of this.made?.ways ?? []) gl.deleteVertexArray(array);
    this.made = null;
    gl.deleteTexture(this.shadow.texture);
    gl.deleteFramebuffer(this.shadow.framebuffer);
    for (const buffer of [...this.patch.buffers, this.crown.shape, this.crown.stand, this.box.shape, this.box.order]) gl.deleteBuffer(buffer);
    gl.deleteVertexArray(this.patch.array);
    for (const { program } of Object.values(this.programs)) gl.deleteProgram(program);
  }

  show({ year, landmark, frozen = false }: Pick<CityScene, 'year' | 'landmark' | 'frozen'>): void {
    this.year = year;
    this.frozen = frozen;
    this.lit = landmark;
    this.changed();
  }

  get index(): CityIndex | null {
    return this.made?.index ?? null;
  }

  /** True while something that the view needs is on its way. */
  get busy(): boolean {
    return this.coarse || (this.started && (this.made === null || this.asked.size > 0 || this.solidsAsked || this.shoreLoading !== null || this.jobs.length > 0));
  }

  /** Metres above the sea at a place in the city's metres. */
  heightAt(x: number, y: number): number {
    if (!this.made) return 0;
    const { index: { half, inner, inner_at: [east, north] = [0, 0] }, heights } = this.made;
    const near = Math.max(Math.abs(x - east), Math.abs(y - north)) / inner;
    const all = sample(this.earlierGround()?.heights ?? heights.all, half, x, y);
    if (near >= 1) return all;
    const part = smooth(0.92, 1, near);
    return sample(this.earlierGround()?.inner?.heights ?? heights.inner, inner, x - east, y - north) * (1 - part) + all * part;
  }

  /** The ground before the land changed, if that is what the year shows. */
  private earlierGround(): Made['before'][number] | null {
    return this.made?.before.find(({ until }) => this.year < until) ?? null;
  }

  /** How far to lift the camera's middle above the sea, so that it circles the ground and never goes below it. */
  lift(view: View): number {
    if (!this.made || presence(view.camera.height) === 0) return 0;
    const flat = eyeOver(this.city, { ...view, lift: 0 });
    const { half } = this.made.index;
    const outside = Math.max(Math.abs(flat.target[0]), Math.abs(flat.target[1])) / half;
    if (outside > 1.3) return 0;
    const ground = this.heightAt(...flat.target);
    const under = this.heightAt(flat.at[0] / flat.wide, flat.at[1]);
    const room = Math.max(6, Math.min(40, view.camera.height * 0.05));
    return Math.max(ground, under + room - flat.at[2]) * (1 - smooth(0.95, 1.3, outside));
  }

  /** Draw the city over the canvas. `flat` is true for the flat map, which has no horizon. */
  draw(view: View, width: number, height: number): void {
    const job = this.jobs.shift();
    if (job) {
      job.run();
      if (this.jobs.length > 0) this.changed();
    }
    const strength = presence(view.camera.height);
    if (strength === 0) return;
    const eye = eyeOver(this.city, view);
    const reach = this.city.reach * 1.1;
    const away = Math.max(Math.abs(eye.target[0]), Math.abs(eye.target[1]));
    if (away > reach + view.camera.height * 3) return;
    if (!this.started) {
      this.started = true;
      void this.load();
    }
    const { gl } = this.device;
    const lean = view.camera.tilt ?? 0;
    const haze = smooth(8, 45, lean) * (1 - smooth(5_000, 17_000, view.camera.height)) / 42_000;
    this.drawAir(view, eye, haze, width, height);
    if (!this.made || !sees(eye, 0, 0, 0, reach * Math.SQRT2)) return;
    this.frame++;
    const now = performance.now();
    this.wantSolids(now);
    this.wantShore(now);
    const far = Math.max(view.camera.height * 1.6, 1.2 * Math.hypot(eye.at[0] / eye.wide, eye.at[1], eye.at[2]) + reach * 1.5);
    const seen: Seen = { eye, scale: [1 / eye.half[0], 1 / eye.half[1]], nearFar: [Math.max(1, eye.height * 0.012), far] };
    const drawn = this.wantTiles(eye, height / 2 / eye.half[1]);
    const grow = 1 - smooth(Math.log(11_000), Math.log(HOUSES_BELOW), Math.log(eye.height));
    const shaded = eye.height < SHADOWS_BELOW && grow > 0;
    if (shaded) this.drawShadows(eye);
    else this.shade = null;

    const [wide, high] = this.size(view, width, height);
    const target = this.canvasTarget(this.coarse ? 'moving' : 'still', wide, high);
    gl.bindFramebuffer(gl.FRAMEBUFFER, target.sampled);
    gl.viewport(0, 0, wide, high);
    gl.clearColor(0, 0, 0, 0);
    gl.clearDepth(1);
    gl.depthMask(true);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.bindGround();
    if (grow > 0) {
      const set = (program: Program) => {
        this.use(program, seen, haze);
        gl.uniform1f(program.at('glow'), 0);
        gl.uniform1f(program.at('grow'), grow);
      };
      gl.enable(gl.CULL_FACE);
      this.drawHouses([...drawn.near, ...drawn.far.map(({ entry, kept }) => ({ entry, groups: kept }))], set, 'wall', 'roof');
      this.drawBlocks(drawn.far, set, 'block');
      this.drawSolids(eye, set, 'solid', true);
      this.drawTrees(drawn.near, eye, eye, set, 'tree', 'stand');
      gl.disable(gl.CULL_FACE);
    }
    // After the houses, which hide most of it. It lies a little behind its place, since from far away its coarse
    // squares would rise through floors that lie on it.
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gl.polygonOffset(1, 160);
    this.drawGround(seen, haze);
    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.disable(gl.DEPTH_TEST);

    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, target.sampled);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, target.resolved);
    gl.blitFramebuffer(0, 0, wide, high, 0, 0, wide, high, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, width, height);
    gl.useProgram(this.programs.over.program);
    this.device.bind('picture', target.texture);
    gl.uniform2f(this.programs.over.at('viewport'), width, height);
    gl.uniform1f(this.programs.over.at('strength'), strength);
    this.device.fill();
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  }

  /** The pixels of the picture: fewer while the view or the year changes, and a frame with all of them once it rests. */
  private size(view: View, width: number, height: number): [number, number] {
    const now = performance.now();
    const key = JSON.stringify([view.camera, view.projection, width, height, this.year, this.frozen]);
    if (key !== this.last.view) this.last = { view: key, at: now };
    const scale = Math.sqrt(MOVING_PIXELS / (width * height));
    this.coarse = scale < 1 && now - this.last.at < REST;
    if (!this.coarse) return [width, height];
    window.clearTimeout(this.rest);
    this.rest = window.setTimeout(this.changed, REST + 20);
    return [Math.round(width * scale), Math.round(height * scale)];
  }

  /** How much of the canvas, from its lower edge, shows nothing but the city, so that the map below can be left out. */
  covered(view: View): number {
    if (!this.made || presence(view.camera.height) < 1 || view.camera.height > COUNTRY_GOES[0]) return 0;
    const { viewport } = view;
    const limit = this.made.index.half * 0.78;
    for (let row = 0; row <= COVER_ROWS; row++) {
      for (let column = 0; column <= 4; column++) {
        const place = unproject(view, (viewport.width * column) / 4, viewport.height * (1 - row / COVER_ROWS));
        const at = place && toPlane(this.city, place.lat, place.lon);
        if (!at || Math.max(Math.abs(at[0]), Math.abs(at[1])) > limit) return Math.max(0, row - 1) / COVER_ROWS;
      }
    }
    return 1;
  }

  /** The landmark under a place on the screen, or null. */
  landmarkAt(view: View, x: number, y: number): string | null {
    if (!this.made || view.camera.height > HOUSES_BELOW) return null;
    const { eye } = { eye: eyeOver(this.city, view) };
    const [px, py] = [(x / view.viewport.width) * 2 - 1, 1 - (y / view.viewport.height) * 2];
    const ray = [0, 1, 2].map((i) => eye.axes[0][i]! * px * eye.half[0] + eye.axes[1][i]! * py * eye.half[1] - eye.axes[2][i]!) as Vector;
    const length = Math.hypot(...ray);
    let best: { id: string; along: number } | null = null;
    // Walk along the ray until it meets the ground, and look what stands where it passes.
    for (let along = eye.height * 0.02; along < eye.height * 12; along += Math.max(2, eye.height * 0.006)) {
      const at = eye.at.map((v, i) => v + (ray[i]! / length) * along) as Vector;
      const ground = this.heightAt(at[0] / eye.wide, at[1]);
      for (const landmark of this.made.index.landmarks) {
        if (!landmark.phases.some((phase) => shownIn(this.year, phase))) continue;
        const run = this.made.runs.find((r) => r.landmark === landmark.id);
        if (!run || at[2] > landmark.at[2] + landmark.top) continue;
        const aside = Math.hypot(at[0] / eye.wide - run.x, at[1] - run.y);
        if (aside < run.reach * 0.75 && (!best || run.reach < this.made.runs.find((r) => r.landmark === best!.id)!.reach)) best = { id: landmark.id, along };
      }
      if (best && along > best.along + eye.height * 0.02) break;
      if (at[2] <= ground) break;
    }
    return best?.id ?? null;
  }

  private async load(): Promise<void> {
    const textures: WebGLTexture[] = [];
    const buffers: WebGLBuffer[] = [];
    const kept = (texture: WebGLTexture) => {
      textures.push(texture);
      return texture;
    };
    try {
      const shapes = await this.client.index(this.indexUrl, this.year);
      const { index } = shapes;
      const shores = [...new Set((index.shores ?? []).map(({ path, half }) => sized(path, half)))];
      const changes = [index.ground_before ?? []].flat();
      const [ground, inner, cover, land, fields, ...earlier] = await Promise.all(
        [index.ground, index.inner_ground, sized(index.cover, index.cover_half), sized(index.land, index.land_half), index.fields && sized(index.fields, index.fields_half), ...shores, ...changes.flatMap(({ path, inner, patch }) => [path, inner ?? patch?.path])]
          .map((path) => path === undefined ? undefined : loadBlob(this.files(path))),
      );
      // Their files are small. A picture is decoded and sent to the GPU only while its years are shown.
      this.shoreFiles = new Map(shores.map((path, i) => [path, earlier[i]!]));
      const heights = { all: await this.opened(ground!, (image) => decode(image, index)), inner: await this.opened(inner!, (image) => decode(image, index)) };
      const { gl } = this.device;
      const [all, middle] = [halfFloats(metresOf(heights.all)), halfFloats(metresOf(heights.inner))];
      const made = {
        ground: kept(await this.inFrame(() => this.numbers(heights.all.cells, all))),
        innerGround: kept(await this.inFrame(() => this.numbers(heights.inner.cells, middle))),
        cover: kept(await this.opened(cover!, (image) => this.inFrame(() => this.picture(image, gl.NEAREST)))),
        land: kept(await this.opened(land!, (image) => this.inFrame(() => this.picture(image, gl.LINEAR)))),
        ...(fields && { fields: kept(await this.opened(fields, (image) => this.inFrame(() => this.picture(image, gl.NEAREST)))) }),
      };
      const upload = async (file: Blob, at?: [column: number, row: number]) => {
        const piece = await this.opened(file, (image) => decode(image, index));
        const read = at ? patched(heights.inner, piece, at) : piece;
        const halves = halfFloats(metresOf(read));
        return { heights: read, texture: kept(await this.inFrame(() => this.numbers(read.cells, halves))) };
      };
      const before: Made['before'] = [];
      for (const [i, { until, patch }] of changes.entries()) {
        const [whole, finer] = earlier.slice(shores.length + i * 2);
        before.push({ until, ...(whole ? await upload(whole) : { heights: heights.all, texture: made.ground }), ...(finer && { inner: await upload(finer, patch?.at) }) });
      }
      const ways = await this.inFrame(() => this.uploadWays(shapes.ways, buffers));
      for (const group of shapes.made) await this.inFrame(() => this.uploadSolids(group));
      const shore = this.shoreShown(index);
      if (shore !== null) await this.loadShore(shore);
      this.made = { index, textures: made, heights, before, runs: shapes.runs, groups: shapes.groups, ways, buffers };
    } catch (error) {
      if (!this.device.gl.isContextLost()) {
        for (const texture of textures) this.device.gl.deleteTexture(texture);
        for (const buffer of buffers) this.device.gl.deleteBuffer(buffer);
      }
      if (!this.gone && error !== GONE) this.failed(error);
    }
    this.changed();
  }

  /** Runs `work` in a later frame, one such work to a frame, so that uploads to the GPU do not pile up into one peak of memory. */
  private inFrame<T>(work: () => T): Promise<T> {
    return new Promise<T>((done, fail) => {
      this.jobs.push({
        run: () => {
          try {
            if (this.gone || this.device.gl.isContextLost()) throw GONE;
            done(work());
          } catch (error) {
            fail(error);
          }
        },
        fail,
      });
      this.changed();
    });
  }

  /** Decodes a picture for `use` and closes it after, so that a phone holds one decoded picture at a time. */
  private async opened<T>(blob: Blob, use: (image: ImageBitmap) => T | Promise<T>): Promise<T> {
    const image = await decodeImage(blob);
    try {
      if (this.gone || this.device.gl.isContextLost()) throw GONE;
      return await use(image);
    } finally {
      image.close();
    }
  }

  /**
   * A texture with its filter, clamped at its edges. Its room is made at once and then filled, since ANGLE may build a
   * texture of texImage2D level by level and copy it, which on an iPhone briefly takes twice its size.
   */
  private stored(width: number, height: number, format: number, filter: number, fill: () => void): WebGLTexture {
    const { gl } = this.device;
    const texture = gl.createTexture();
    this.device.bind('stored', texture);
    gl.texStorage2D(gl.TEXTURE_2D, 1, format, width, height);
    fill();
    for (const name of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, name, filter);
    for (const name of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, name, gl.CLAMP_TO_EDGE);
    return texture;
  }

  private picture(image: ImageBitmap, filter: number): WebGLTexture {
    const { gl } = this.device;
    return this.stored(image.width, image.height, gl.RGBA8, filter, () => gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, image));
  }

  /** Heights as half floats, which is what the texture holds: sent as floats, they would cross to the GPU process at twice the size. */
  private numbers(cells: number, halves: Uint16Array<ArrayBuffer>): WebGLTexture {
    const { gl } = this.device;
    return this.stored(cells, cells, gl.R16F, gl.LINEAR, () => {
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 2);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, cells, cells, gl.RED, gl.HALF_FLOAT, halves);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    });
  }

  /** One buffer of corners and one of triangles for all streets, and an array for each part that starts at its first corner. */
  private uploadWays(ways: CityShapes['ways'], buffers: WebGLBuffer[]): Made['ways'] {
    const { gl } = this.device;
    const [corners, triangles] = [gl.createBuffer(), gl.createBuffer()];
    buffers.push(corners, triangles);
    // Another layer's array may still be bound, and would take the triangles.
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ARRAY_BUFFER, corners);
    gl.bufferData(gl.ARRAY_BUFFER, ways.corners, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, triangles);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ways.triangles, gl.STATIC_DRAW);
    return ways.parts.map(({ first, start, count }) => {
      const array = gl.createVertexArray();
      gl.bindVertexArray(array);
      gl.bindBuffer(gl.ARRAY_BUFFER, corners);
      const at = first * WAY_STRIDE;
      attribute(gl, 0, 2, gl.FLOAT, false, WAY_STRIDE, at);
      attribute(gl, 1, 2, gl.FLOAT, false, WAY_STRIDE, at + 8);
      attribute(gl, 2, 2, gl.SHORT, false, WAY_STRIDE, at + 16);
      attribute(gl, 3, 2, gl.SHORT, false, WAY_STRIDE, at + 20);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, triangles);
      gl.bindVertexArray(null);
      return { array, start, count };
    });
  }

  private uploadSolids({ solids, pieces, ...group }: MadeGroup): void {
    if (this.solids.has(group.key)) return;
    const { gl } = this.device;
    const array = gl.createVertexArray();
    gl.bindVertexArray(array);
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, solids, gl.STATIC_DRAW);
    attribute(gl, 0, 3, gl.FLOAT, false, SOLID_STRIDE, 0);
    attribute(gl, 1, 2, gl.FLOAT, false, SOLID_STRIDE, 12);
    attribute(gl, 2, 4, gl.BYTE, true, SOLID_STRIDE, 20);
    attribute(gl, 3, 4, gl.UNSIGNED_BYTE, true, SOLID_STRIDE, 24);
    attribute(gl, 4, 4, gl.UNSIGNED_BYTE, true, SOLID_STRIDE, 28);
    attribute(gl, 5, 2, gl.SHORT, false, SOLID_STRIDE, 32);
    gl.bindVertexArray(null);
    this.solids.set(group.key, { group, pieces, array, buffer, bytes: solids.byteLength, seen: performance.now() });
    this.shade = null;
  }

  /** Asks for the groups of landmarks of the year shown that are missing, and drops those of other years after a while. */
  private wantSolids(now: number): void {
    const missing: number[] = [];
    for (const group of this.made!.groups) {
      if (!standsIn(this.year, group)) continue;
      const held = this.solids.get(group.key);
      if (held) held.seen = now;
      else if (!this.solidsComing.has(group.key)) missing.push(group.key);
    }
    // One question at a time: while the date runs, the worker answers for the latest year it was asked about.
    if (missing.length > 0 && !this.solidsAsked && !this.solidsFailed) void this.fetchSolids(missing);
    this.tidy(this.solids, now, SPARE_SOLIDS, (key, { array, buffer }) => {
      this.device.gl.deleteVertexArray(array);
      this.device.gl.deleteBuffer(buffer);
      this.solids.delete(key);
      this.shade = null;
    });
  }

  private async fetchSolids(keys: number[]): Promise<void> {
    this.solidsAsked = true;
    for (const key of keys) this.solidsComing.add(key);
    try {
      const made = await this.client.solids(this.indexUrl, keys);
      // A group that the date has left meanwhile is not sent to the GPU.
      await Promise.all(made.map((group) => this.inFrame(() => standsIn(this.year, group) && this.uploadSolids(group))));
    } catch (error) {
      if (!this.gone && error !== GONE) {
        // Asking again for every frame would not help.
        this.solidsFailed = true;
        this.failed(error);
      }
    } finally {
      for (const key of keys) this.solidsComing.delete(key);
      this.solidsAsked = false;
      this.changed();
    }
  }

  /** The picture of the earlier shore of the year shown, if the water then was not today's. */
  private shoreShown({ shores }: CityIndex): string | null {
    const entry = shores?.find(({ until }) => this.year < until);
    return entry ? sized(entry.path, entry.half) : null;
  }

  private wantShore(now: number): void {
    const path = this.shoreShown(this.made!.index);
    const held = path === null ? undefined : this.shores.get(path);
    if (held) held.seen = now;
    else if (path !== null && this.shoreLoading === null && !this.shoresFailed.has(path)) {
      this.loadShore(path).catch((error: unknown) => {
        if (this.gone || error === GONE) return;
        this.shoresFailed.add(path);
        this.failed(error);
      });
    }
    // Besides the one shown, at most one other: a date going back and forth over the change of two shores keeps both.
    this.tidy(this.shores, now, Math.max(0, ...[...this.shores.values()].map((shore) => shore.bytes)), (key, { texture }) => {
      this.device.gl.deleteTexture(texture);
      this.shores.delete(key);
    });
  }

  private async loadShore(path: string): Promise<void> {
    const file = this.shoreFiles.get(path);
    if (!file) return;
    this.shoreLoading = path;
    try {
      await this.opened(file, async (image) => {
        // The date may have moved on while it was decoded.
        if (this.made && this.shoreShown(this.made.index) !== path) return;
        const texture = await this.inFrame(() => this.picture(image, this.device.gl.LINEAR));
        this.shores.set(path, { texture, bytes: image.width * image.height * 4, seen: performance.now() });
      });
    } finally {
      this.shoreLoading = null;
      this.changed();
    }
  }

  /**
   * Drops what was not needed in this frame once LINGER has passed, and at once where it would take more than `spare`
   * bytes together with what was needed more lately.
   */
  private tidy<K, T extends Kept>(held: Map<K, T>, now: number, spare: number, drop: (key: K, item: T) => void): void {
    let kept = 0;
    for (const [key, item] of [...held].filter(([, item]) => item.seen < now).sort(([, a], [, b]) => b.seen - a.seen)) {
      kept += item.bytes;
      if (kept > spare || now - item.seen > LINGER) drop(key, item);
      else if (!this.tidyLater) {
        this.tidyLater = window.setTimeout(() => {
          this.tidyLater = 0;
          this.changed();
        }, LINGER + 100);
      }
    }
  }

  /**
   * The tiles to draw, nearest first, after asking for those that are missing and dropping what is long unused. Tiles
   * nearer than BLOCKS_FROM metres per pixel have their houses, and the others blocks. `pixels` is the canvas's focal
   * length in pixels.
   */
  private wantTiles(eye: Eye, pixels: number): Drawn {
    const drawn: Drawn = { near: [], far: [] };
    if (eye.height > HOUSES_BELOW * 1.3) return drawn;
    const { index } = this.made!;
    const reach = Math.max(3_500, eye.height * 3.2);
    const wanted = index.tiles
      .map((entry) => ({ entry, away: Math.max(0, Math.hypot(entry.x * eye.wide - eye.at[0], entry.y - eye.at[1], (entry.low + entry.high) / 2 - eye.at[2]) - index.tile * 0.7) }))
      .filter(({ entry, away }) => away < reach && sees(eye, entry.x, entry.y, (entry.low + entry.high) / 2, index.tile * 0.75 + (entry.high - entry.low) / 2))
      .sort((a, b) => a.away - b.away);
    // The nearest tiles that fit in the room, those not yet loaded by the size of tiles loaded so far. A loaded tile
    // keeps a little more room, so that one larger than expected is not dropped and asked for again. Once houses no
    // longer fit, the tiles further away have blocks.
    const room = (LIGHT ? 48 : PHONE ? 96 : 420) * 2 ** 20;
    const loaded = [...this.tiles.values()];
    const perBuilding = loaded.reduce((sum, t) => sum + t.bytes, 0) / Math.max(1, loaded.reduce((sum, t) => sum + t.entry.buildings, 0));
    const ask = (entry: TileEntry, far: boolean) => {
      if (this.asked.size < AT_ONCE && !this.asked.has(entry.path) && !this.failedTiles.has(entry.path)) void this.fetchTile(entry, far);
    };
    const use = <T extends { used: number }>(list: T[], tile: T) => {
      tile.used = this.frame;
      list.push(tile);
    };
    // Trees stand only on tiles with their houses, so those reach as far as trees are drawn.
    const switchAt = Math.max(BLOCKS_FROM * pixels, TREES_WITHIN * (PHONE ? 0.6 : 1));
    let held = 0;
    let houses = true;
    for (const { entry, away } of wanted) {
      const [tile, blocks] = [this.tiles.get(entry.path), this.blocks.get(entry.path)];
      const near = away < switchAt * (tile && tile.used >= this.frame - 1 ? 1.25 : 1);
      if (near && houses) {
        const size = tile?.bytes ?? entry.buildings * perBuilding;
        if (held + size <= (tile ? room * KEEP : room)) {
          held += size;
          if (tile) use(drawn.near, tile);
          else {
            ask(entry, false);
            // Until its houses come.
            if (blocks) use(drawn.far, blocks);
          }
          continue;
        }
        houses = false;
      }
      held += blocks?.bytes ?? entry.buildings * BLOCK_STRIDE;
      if (held > (blocks ? room * KEEP : room)) break;
      if (blocks) use(drawn.far, blocks);
      else {
        ask(entry, true);
        // Until its blocks come.
        if (tile) use(drawn.near, tile);
      }
    }
    const all = [...this.tiles.values(), ...this.blocks.values()];
    let total = all.reduce((sum, tile) => sum + tile.bytes, 0);
    for (const tile of all.sort((a, b) => a.used - b.used)) {
      if (total <= room * KEEP || tile.used === this.frame) break;
      total -= tile.bytes;
      this.dropTile(tile);
    }
    const paths = drawn.near.map((t) => t.entry.path).sort().join();
    if (paths !== this.nearPaths) this.shade = null;
    this.nearPaths = paths;
    return drawn;
  }

  private async fetchTile(entry: TileEntry, far: boolean): Promise<void> {
    this.asked.add(entry.path);
    try {
      const url = this.files(entry.path);
      if (far) {
        const blocks = await this.client.blocks(url);
        if (this.gone) return;
        this.blocks.set(entry.path, await this.inFrame(() => this.uploadBlocks(entry, blocks)));
      } else {
        const mesh = await this.client.tile(url);
        if (this.gone) return;
        this.tiles.set(entry.path, await this.inFrame(() => this.uploadTile(entry, mesh)));
      }
      this.shade = null;
    } catch (error) {
      if (this.gone) return;
      if (error !== GONE) {
        // Asking again for every frame would not help.
        this.failedTiles.add(entry.path);
        this.failed(error);
      }
    }
    this.asked.delete(entry.path);
    this.changed();
  }

  /** Each group's blocks as instances of the shared block. */
  private uploadBlocks(entry: TileEntry, { groups, kept }: TileBlocks): Blocks {
    const { gl } = this.device;
    const buffers: WebGLBuffer[] = [];
    let bytes = 0;
    const shapes = this.houseArrays(kept, buffers);
    const made = groups.flatMap(({ from, to, blocks, sloped }) => {
      const buffer = gl.createBuffer();
      gl.bindVertexArray(null);
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, blocks, gl.STATIC_DRAW);
      buffers.push(buffer);
      bytes += blocks.byteLength;
      const all = blocks.byteLength / BLOCK_STRIDE;
      return [[0, sloped, this.box.corners], [sloped, all - sloped, this.box.flat]].filter(([, count]) => count! > 0).map(([first, count, corners]) => {
        const array = gl.createVertexArray();
        gl.bindVertexArray(array);
        gl.bindBuffer(gl.ARRAY_BUFFER, this.box.shape);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 4, gl.BYTE, false, 0, 0);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.box.order);
        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
        ([[1, 4, gl.SHORT, false, 0], [2, 4, gl.SHORT, false, 8], [3, 2, gl.SHORT, false, 16], [4, 4, gl.UNSIGNED_BYTE, true, 20], [5, 4, gl.UNSIGNED_BYTE, true, 24], [6, 4, gl.UNSIGNED_BYTE, true, 28]] as const)
          .forEach(([at, size, type, normalized, offset]) => attribute(gl, at, size, type, normalized, BLOCK_STRIDE, first! * BLOCK_STRIDE + offset, 1));
        return { from, to, array, count: count!, corners: corners! };
      });
    });
    gl.bindVertexArray(null);
    return { entry, groups: made, kept: shapes.groups, bytes: bytes + shapes.bytes, buffers, used: this.frame };
  }

  /** Arrays for the walls and roofs of each group of houses, with their buffers added to `buffers`. */
  private houseArrays(houses: Houses[], buffers: WebGLBuffer[]): { groups: Group[]; bytes: number } {
    const { gl } = this.device;
    let bytes = 0;
    const fill = (kind: number, data: ArrayBuffer | Uint16Array<ArrayBuffer>) => {
      const buffer = gl.createBuffer();
      gl.bindBuffer(kind, buffer);
      gl.bufferData(kind, data, gl.STATIC_DRAW);
      buffers.push(buffer);
      bytes += data.byteLength;
    };
    const groups = houses.map(({ from, to, walls, roofs, corners }) => {
      const group = { from, to, walls: gl.createVertexArray(), wallCount: walls.byteLength / WALL_STRIDE, roofs: gl.createVertexArray(), corners: corners.length };
      gl.bindVertexArray(group.walls);
      fill(gl.ARRAY_BUFFER, walls);
      attribute(gl, 0, 4, gl.SHORT, false, WALL_STRIDE, 0, 1);
      attribute(gl, 1, 2, gl.SHORT, false, WALL_STRIDE, 8, 1);
      attribute(gl, 2, 2, gl.SHORT, false, WALL_STRIDE, 12, 1);
      attribute(gl, 3, 4, gl.UNSIGNED_BYTE, true, WALL_STRIDE, 16, 1);
      attribute(gl, 4, 4, gl.UNSIGNED_BYTE, true, WALL_STRIDE, 20, 1);
      gl.bindVertexArray(group.roofs);
      fill(gl.ARRAY_BUFFER, roofs);
      attribute(gl, 0, 4, gl.SHORT, false, ROOF_STRIDE, 0, 0);
      attribute(gl, 2, 2, gl.SHORT, false, ROOF_STRIDE, 8, 0);
      attribute(gl, 3, 4, gl.UNSIGNED_BYTE, true, ROOF_STRIDE, 12, 0);
      attribute(gl, 4, 4, gl.BYTE, true, ROOF_STRIDE, 16, 0);
      fill(gl.ELEMENT_ARRAY_BUFFER, corners);
      return group;
    });
    gl.bindVertexArray(null);
    return { groups, bytes };
  }

  private uploadTile(entry: TileEntry, { groups, trees, stands }: TileMesh): Tile {
    const { gl } = this.device;
    const buffers: WebGLBuffer[] = [];
    const houses = this.houseArrays(groups, buffers);
    const tile: Tile = {
      entry, used: this.frame, buffers, bytes: houses.bytes + trees.byteLength + stands.byteLength, treeCount: trees.byteLength / TREE_STRIDE, trees: gl.createVertexArray(),
      standCount: stands.byteLength / STAND_STRIDE, stands: stands.byteLength ? gl.createVertexArray() : null, groups: houses.groups,
    };
    gl.bindVertexArray(tile.trees);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.crown.shape);
    attribute(gl, 0, 4, gl.FLOAT, false, 16, 0, 0);
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, trees, gl.STATIC_DRAW);
    buffers.push(buffer);
    attribute(gl, 1, 4, gl.SHORT, false, TREE_STRIDE, 0, 1);
    attribute(gl, 2, 2, gl.SHORT, false, TREE_STRIDE, 8, 1);
    if (tile.stands) {
      gl.bindVertexArray(tile.stands);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.crown.stand);
      attribute(gl, 0, 4, gl.FLOAT, false, 16, 0, 0);
      const buffer = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, stands, gl.STATIC_DRAW);
      buffers.push(buffer);
      attribute(gl, 1, 4, gl.SHORT, false, STAND_STRIDE, 0, 1);
      attribute(gl, 2, 4, gl.SHORT, false, STAND_STRIDE, 8, 1);
    }
    gl.bindVertexArray(null);
    return tile;
  }

  private dropTile(tile: Tile | Blocks): void {
    const { gl } = this.device;
    for (const buffer of tile.buffers) gl.deleteBuffer(buffer);
    if ('trees' in tile) {
      for (const array of [tile.trees, ...(tile.stands ? [tile.stands] : []), ...tile.groups.flatMap((g) => [g.walls, g.roofs])]) gl.deleteVertexArray(array);
      this.tiles.delete(tile.entry.path);
    } else {
      for (const array of [...tile.groups.map((g) => g.array), ...tile.kept.flatMap((g) => [g.walls, g.roofs])]) gl.deleteVertexArray(array);
      this.blocks.delete(tile.entry.path);
    }
  }

  private bindGround(): void {
    for (const [name, texture] of Object.entries(this.made!.textures)) this.device.bind(name as keyof Made['textures'], texture);
    // A city without fields of its own never reads them, but its unit still needs a picture.
    if (!this.made!.textures.fields) this.device.bind('fields', this.made!.textures.cover);
    const before = this.earlierGround();
    if (before) this.device.bind('ground', before.texture);
    if (before?.inner) this.device.bind('innerGround', before.inner.texture);
    this.device.bind('shade', this.shadow.texture);
  }

  /** Start a program and tell it about the camera, the light and the air. */
  private use(program: Program, { eye, scale, nearFar }: Seen, haze: number): void {
    const { gl } = this.device;
    const { index } = this.made!;
    gl.useProgram(program.program);
    gl.uniform3fv(program.at('eye'), eye.at);
    gl.uniformMatrix3fv(program.at('look'), false, eye.axes.flat());
    gl.uniform2fv(program.at('scale'), scale);
    gl.uniform2fv(program.at('nearFar'), nearFar);
    gl.uniform1f(program.at('wide'), eye.wide);
    gl.uniform1f(program.at('year'), this.year);
    gl.uniform2f(program.at('halves'), index.half, index.inner);
    gl.uniform2fv(program.at('innerAt'), index.inner_at ?? [0, 0]);
    gl.uniform3fv(program.at('sun'), SUN);
    gl.uniform3fv(program.at('hazeColour'), HAZE);
    gl.uniform1f(program.at('haze'), haze);
    gl.uniform1f(program.at('frozen'), this.frozen ? 1 : 0);
    gl.uniform1f(program.at('shadeCell'), this.shade?.cell ?? 0);
    if (this.shade) gl.uniformMatrix4fv(program.at('toShade'), false, this.shade.matrix);
  }

  private drawGround(seen: Seen, haze: number): void {
    const { gl } = this.device;
    const { index, ways } = this.made!;
    const squares = patches(seen.eye, index.half, undefined, index.base ?? 0, (x, y) => this.heightAt(x, y));
    if (squares.length === 0) return;
    const { ground, way } = this.programs;
    this.use(ground, seen, haze);
    gl.uniform2fv(ground.at('yearCode'), yearCodes(this.year, index.old_years));
    const { ages, paved, green, roofs, dry = 0, oasis = 0, slopes = 0, wetland = WETLAND, waysBelow = HOUSES_BELOW, yardsAround = YARDS_AROUND, banks = 1, canals = 0, quaysWithin = 4_500, denseAround = [0, 0], paddies = 0, silt = 0, lawns = 0, closedWoods = 0, paddyGrid, fields = 0, rock, crags = [0, 0] } = GROUNDS[this.city.id];
    const { stone, asphalt, wild, ...rest } = ages(this.year);
    const ownFields = this.made!.textures.fields ? fields : 0;
    for (const [name, value] of Object.entries({ yards: 0, strips: 0, withered: 0, ...rest, ownFields, fieldCode: fieldCode(this.year), wildness: wild, stoned: stone, asphalted: asphalt, green, dry, oasis, slopes, banks, canals, quaysWithin, paddies, siltAlpha: silt, lawns, closedWoods, sea: index.sea ? 1 : 0, tide: index.tide ?? 0, tideBelow: index.tide_below ?? 10, seaBelow: index.sea_below ?? 1e6, lowland: index.lowland ? 1 : 0 })) gl.uniform1f(ground.at(name), value);
    gl.uniform4fv(ground.at('keeps'), paved);
    gl.uniform4fv(ground.at('yardsAround'), yardsAround);
    gl.uniform2fv(ground.at('denseAround'), denseAround);
    gl.uniform4fv(ground.at('wetland'), wetland);
    gl.uniform4fv(ground.at('paddyGrid'), paddyGrid ? [...paddyGrid.at, paddyGrid.side, paddyGrid.turn] : [0, 0, 0, 0]);
    gl.uniform4fv(ground.at('paddyBox'), paddyGrid?.box ?? [0, 0, 0, 0]);
    gl.uniform1f(ground.at('paddyGridInside'), paddyGrid?.inside ?? 0);
    gl.uniform2fv(ground.at('crags'), crags);
    gl.uniform3fv(ground.at('rockPale'), rock?.pale ?? [0, 0, 0]);
    gl.uniform3fv(ground.at('rockDark'), rock?.dark ?? [0, 0, 0]);
    gl.uniform3fv(ground.at('rockBelt'), rock?.belt ?? [0, 0, 1]);
    gl.uniform3fv(ground.at('oldRoofs'), roofs[0]);
    gl.uniform3fv(ground.at('newRoofs'), roofs[1]);
    const entry = index.shores?.find(({ until }) => this.year < until);
    const shore = entry && this.shores.get(sized(entry.path, entry.half));
    // Until the picture of an earlier shore has loaded, today's stands in for it.
    const channel = entry && shore ? entry.channel : 0;
    this.device.bind('shore', shore?.texture ?? this.made!.textures.land);
    gl.uniform3fv(ground.at('shorePart'), [0, 1, 2].map((i) => (i === channel ? 1 : 0)));
    gl.uniform1f(ground.at('country'), 1 - 0.85 * smooth(Math.log(COUNTRY_GOES[0]), Math.log(COUNTRY_GOES[1]), Math.log(seen.eye.height)));
    gl.uniform1f(ground.at('roofs'), smooth(Math.log(11_000), Math.log(HOUSES_BELOW), Math.log(seen.eye.height)));
    for (const name of ['lake', 'park'] as const) {
      const oval = index[name];
      gl.uniform4fv(ground.at(name), oval && shownIn(this.year, oval) ? [...oval.at, ...oval.size] : [0, 0, 0, 0]);
    }
    gl.bindVertexArray(this.patch.array);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.patch.instances);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(squares.flatMap((p) => [p.x, p.y, p.size])), gl.DYNAMIC_DRAW);
    gl.drawElementsInstanced(gl.TRIANGLES, this.patch.corners, gl.UNSIGNED_SHORT, 0, squares.length);
    if (seen.eye.height > Math.min(waysBelow, HOUSES_BELOW)) return;
    this.use(way, seen, haze);
    for (const [name, value] of Object.entries(roadAges(stone, asphalt, this.year))) gl.uniform1f(way.at(name), value);
    gl.depthMask(false);
    for (const { array, start, count } of ways) {
      gl.bindVertexArray(array);
      gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_SHORT, start * 2);
    }
    gl.depthMask(true);
  }

  private drawHouses(tiles: readonly Pick<Tile, 'entry' | 'groups'>[], set: (program: Program) => void, wall: 'wall' | 'wallDepth', roof: 'roof' | 'roofDepth'): void {
    const { gl } = this.device;
    for (const name of [wall, roof]) {
      const program = this.programs[name];
      set(program);
      gl.uniform1f(program.at('datum'), this.made?.index.datum ?? 0);
      for (const { entry, groups } of tiles) {
        gl.uniform2f(program.at('tile'), entry.x, entry.y);
        for (const group of groups) {
          if (this.year < group.from || this.year >= group.to) continue;
          gl.bindVertexArray(name === wall ? group.walls : group.roofs);
          if (name === wall) gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, group.wallCount);
          else gl.drawElements(gl.TRIANGLES, group.corners, gl.UNSIGNED_SHORT, 0);
        }
      }
    }
  }

  private drawBlocks(tiles: readonly Blocks[], set: (program: Program) => void, name: 'block' | 'blockDepth'): void {
    const { gl } = this.device;
    const program = this.programs[name];
    set(program);
    gl.uniform1f(program.at('datum'), this.made?.index.datum ?? 0);
    for (const { entry, groups } of tiles) {
      gl.uniform2f(program.at('tile'), entry.x, entry.y);
      for (const group of groups) {
        if (this.year < group.from || this.year >= group.to) continue;
        gl.bindVertexArray(group.array);
        gl.drawElementsInstanced(gl.TRIANGLES, group.corners, gl.UNSIGNED_SHORT, 0, group.count);
      }
    }
  }

  private drawSolids(eye: Eye, set: (program: Program) => void, name: 'solid' | 'solidDepth', culled: boolean): void {
    const { gl } = this.device;
    const program = this.programs[name];
    set(program);
    // Arches one can look through show their far side.
    gl.disable(gl.CULL_FACE);
    const linesBelow = GROUNDS[this.city.id].linesBelow ?? Infinity;
    const { runs } = this.made!;
    for (const { group, array, pieces } of this.solids.values()) {
      if (!standsIn(this.year, group)) continue;
      gl.bindVertexArray(array);
      for (const piece of pieces) {
        const run = runs[piece.run]!;
        if (!standsIn(this.year, piece) || !runShows(this.year, run)) continue;
        if (run.along && eye.height > linesBelow) continue;
        if (culled && !sees(eye, run.x, run.y, run.z, run.reach + 90)) continue;
        gl.uniform1f(program.at('glow'), run.landmark !== null && run.landmark === this.lit ? 1 : 0);
        gl.drawArrays(gl.TRIANGLES, piece.first, piece.count);
      }
    }
    gl.enable(gl.CULL_FACE);
  }

  /**
   * The trees of tiles within reach of `eye`, and the stands of closed woods, thinned by their distance from the camera
   * `viewer`. The two differ while the sun's depths are drawn.
   */
  private drawTrees(tiles: readonly Tile[], eye: Eye, viewer: Eye, set: (program: Program) => void, name: 'tree' | 'treeDepth', stands: 'stand' | 'standDepth'): void {
    const { gl } = this.device;
    const { tile: side, base = 0 } = this.made!.index;
    const reached = tiles.filter(({ entry }) => Math.hypot(entry.x * eye.wide - eye.at[0], entry.y - eye.at[1], eye.at[2] - base) <= TREES_WITHIN * (PHONE ? 0.6 : 1) + side * 0.7);
    const program = this.programs[name];
    set(program);
    for (const { entry, trees, treeCount } of reached) {
      if (treeCount === 0) continue;
      gl.uniform2f(program.at('tile'), entry.x, entry.y);
      gl.bindVertexArray(trees);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, this.crown.corners, treeCount);
    }
    const wooded = reached.filter((tile) => tile.stands);
    if (wooded.length === 0) return;
    const at: Vector = [viewer.at[0] / viewer.wide, viewer.at[1], viewer.at[2]];
    const thin = this.programs[stands];
    set(thin);
    gl.uniform3fv(thin.at('viewer'), at);
    gl.uniform2fv(thin.at('thin'), THIN);
    gl.uniform1i(thin.at('corners'), this.crown.corners);
    for (const { entry, stands, standCount } of wooded) {
      // As many trees of each stand as its nearest ones need.
      const near = Math.hypot(Math.max(0, Math.abs(entry.x - at[0]) - side / 2), Math.max(0, Math.abs(entry.y - at[1]) - side / 2), Math.max(0, at[2] - entry.high));
      const each = near < THIN[0]! ? STAND : near < THIN[1]! ? 4 : 1;
      gl.uniform2f(thin.at('tile'), entry.x, entry.y);
      gl.uniform1f(thin.at('low'), entry.low);
      gl.bindVertexArray(stands);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, this.crown.corners * each, standCount);
    }
  }

  /** Depths seen from the sun, over a square around the middle of the view. They stay until the square moves or the year changes. */
  private drawShadows(eye: Eye): void {
    const { gl } = this.device;
    // Steps of size and place keep the shadows still while the map moves.
    const half = 250 * 2 ** (Math.ceil(Math.log2(Math.max(1, (eye.height * 1.25) / 250)) * 2) / 2);
    const step = half / 4;
    const ahead = [-eye.axes[2][0], -eye.axes[2][1]] as const;
    const [cx, cy] = [0, 1].map((i) => Math.round((eye.target[i]! + ahead[i]! * half * 0.25) / step) * step) as [number, number];
    const key = [half, cx, cy, this.year].join();
    if (this.shade?.key === key) return;
    const cz = this.heightAt(cx, cy);
    // The sun's axes: along the ground, up its sky, and towards it.
    const right: Vector = [-SUN[1] / Math.hypot(SUN[0], SUN[1]), SUN[0] / Math.hypot(SUN[0], SUN[1]), 0];
    const up: Vector = [-right[1] * SUN[2], right[0] * SUN[2], right[1] * SUN[0] - right[0] * SUN[1]];
    const flip = up[2] < 0 ? -1 : 1;
    const deep = half * 1.6 + 400;
    const row = (axis: Vector, size: number) => [...axis.map((v) => v / size), -(axis[0] * cx + axis[1] * cy + axis[2] * cz) / size];
    const rows = [row(right, half), row(up.map((v) => v * flip) as Vector, half), row(SUN.map((v) => -v) as Vector, deep), [0, 0, 0, 1]];
    const matrix = new Float32Array(16);
    rows.forEach((r, i) => r.forEach((v, j) => (matrix[j * 4 + i] = v)));
    this.shade = { key, matrix, cell: (2 * half) / SHADE_CELLS };
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadow.framebuffer);
    gl.viewport(0, 0, SHADE_CELLS, SHADE_CELLS);
    gl.depthMask(true);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.CULL_FACE);
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gl.polygonOffset(1.5, 3);
    this.bindGroundHeights();
    const reach = half * Math.SQRT2 + this.made!.index.tile;
    const inside = ({ entry }: Tile | Blocks) => Math.hypot(entry.x - cx, entry.y - cy) < reach;
    // Each tile as it is drawn: with its houses if it was last drawn so, else with its blocks if it has them.
    const shown = new Set(this.nearPaths.split(','));
    const near = [...this.tiles.values()].filter((tile) => inside(tile) && (shown.has(tile.entry.path) || !this.blocks.has(tile.entry.path)));
    const withHouses = new Set(near.map((tile) => tile.entry.path));
    const far = [...this.blocks.values()].filter((tile) => inside(tile) && !withHouses.has(tile.entry.path));
    const set = (program: Program) => {
      gl.useProgram(program.program);
      gl.uniform1i(program.at('fromSun'), 1);
      gl.uniformMatrix4fv(program.at('toSun'), false, matrix);
      gl.uniform1f(program.at('year'), this.year);
      gl.uniform1f(program.at('wide'), 1);
      gl.uniform1f(program.at('grow'), 1);
      gl.uniform2f(program.at('halves'), this.made!.index.half, this.made!.index.inner);
      gl.uniform2fv(program.at('innerAt'), this.made!.index.inner_at ?? [0, 0]);
      // Blocks turn their walls towards the eye, here the sun. The shaders take it out again from where they place things.
      gl.uniform3fv(program.at('eye'), [cx + SUN[0] * 20_000, cy + SUN[1] * 20_000, cz + SUN[2] * 20_000]);
    };
    this.drawHouses([...near, ...far.map(({ entry, kept }) => ({ entry, groups: kept }))], set, 'wallDepth', 'roofDepth');
    this.drawBlocks(far, set, 'blockDepth');
    this.drawSolids(eye, set, 'solidDepth', false);
    gl.disable(gl.CULL_FACE);
    if (eye.height < TREES_WITHIN) this.drawTrees(near, { ...eye, at: [cx, cy, 0], wide: 1 }, eye, set, 'treeDepth', 'standDepth');
    gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.disable(gl.DEPTH_TEST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  private bindGroundHeights(): void {
    this.device.bind('ground', this.earlierGround()?.texture ?? this.made!.textures.ground);
    this.device.bind('innerGround', this.earlierGround()?.inner?.texture ?? this.made!.textures.innerGround);
  }

  /** The sky above the horizon and haze over the map, while the camera leans. */
  private drawAir(view: View, eye: Eye, haze: number, width: number, height: number): void {
    if (haze === 0 || view.projection === 'flat') return;
    const { gl } = this.device;
    const { air } = this.programs;
    gl.useProgram(air.program);
    gl.uniformMatrix3fv(air.at('look'), false, eye.axes.flat());
    gl.uniform2f(air.at('scale'), 1 / eye.half[0], 1 / eye.half[1]);
    gl.uniform2f(air.at('viewport'), width, height);
    gl.uniform3fv(air.at('hazeColour'), HAZE);
    gl.uniform1f(air.at('haze'), haze);
    gl.uniform1f(air.at('eyeHeight'), Math.max(1, eye.at[2] - (this.made?.index.base ?? 0) + (eye.at[0] ** 2 + eye.at[1] ** 2) / 12_742_017.6));
    gl.uniform1f(air.at('strength'), 1);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.device.fill();
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  }

  private dropTarget({ sampled, resolved, texture, buffers }: Target): void {
    const { gl } = this.device;
    for (const framebuffer of [sampled, resolved]) gl.deleteFramebuffer(framebuffer);
    gl.deleteTexture(texture);
    for (const buffer of buffers) gl.deleteRenderbuffer(buffer);
  }

  private canvasTarget(kind: 'still' | 'moving', width: number, height: number): Target {
    const { gl } = this.device;
    const known = this.targets.get(kind);
    if (known?.width === width && known.height === height) return known;
    if (known) this.dropTarget(known);
    const samples = Math.min(SAMPLES, gl.getParameter(gl.MAX_SAMPLES) as number);
    const sampled = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, sampled);
    const buffers = ([[gl.RGBA8, gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]] as const).map(([format, at]) => {
      const buffer = gl.createRenderbuffer();
      gl.bindRenderbuffer(gl.RENDERBUFFER, buffer);
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, format, width, height);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, at, gl.RENDERBUFFER, buffer);
      return buffer;
    });
    const texture = gl.createTexture();
    this.device.bind('picture', texture);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, width, height);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    const resolved = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, resolved);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0);
    const made = { width, height, sampled, resolved, texture, buffers };
    this.targets.set(kind, made);
    return made;
  }

  private makeShadow(): CityLayer['shadow'] {
    const { gl } = this.device;
    const texture = gl.createTexture();
    this.device.bind('shade', texture);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SHADE_CELLS, SHADE_CELLS);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
    for (const name of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, name, gl.LINEAR);
    const framebuffer = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, texture, 0);
    gl.drawBuffers([gl.NONE]);
    gl.readBuffer(gl.NONE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return { texture, framebuffer };
  }

  /** A grid of PATCH_CELLS squares each way, and a skirt around it. */
  private makePatch(): CityLayer['patch'] {
    const { gl } = this.device;
    const n = PATCH_CELLS + 3;
    const spots: number[] = [];
    const corners: number[] = [];
    for (let j = 0; j < n; j++) {
      for (let i = 0; i < n; i++) {
        const [x, y] = [i, j].map((k) => Math.min(1, Math.max(0, (k - 1) / PATCH_CELLS)));
        const edge = i === 0 || j === 0 || i === n - 1 || j === n - 1;
        spots.push(x!, y!, edge ? 1 : 0);
        if (i + 1 < n && j + 1 < n) {
          const a = j * n + i;
          corners.push(a, a + 1, a + n + 1, a, a + n + 1, a + n);
        }
      }
    }
    const array = gl.createVertexArray();
    gl.bindVertexArray(array);
    const [shape, order, instances] = [gl.createBuffer(), gl.createBuffer(), gl.createBuffer()];
    gl.bindBuffer(gl.ARRAY_BUFFER, shape);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(spots), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, instances);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
    gl.vertexAttribDivisor(1, 1);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, order);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(corners), gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    return { array, instances, buffers: [shape, order, instances], corners: corners.length };
  }

  /** The shared block that the houses of tiles far away are drawn from. */
  private makeBox(): CityLayer['box'] {
    const { gl } = this.device;
    const { corners, triangles, flat } = blockShape();
    const [shape, order] = [gl.createBuffer(), gl.createBuffer()];
    gl.bindBuffer(gl.ARRAY_BUFFER, shape);
    gl.bufferData(gl.ARRAY_BUFFER, corners, gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, order);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, triangles, gl.STATIC_DRAW);
    return { shape, order, corners: triangles.length, flat };
  }

  /** A crown as a ball with few corners, and a trunk with three sides. The fourth number is 1 for the crown. */
  private makeCrown(): CityLayer['crown'] {
    const { gl } = this.device;
    const numbers: number[] = [];
    const [sides, rings] = [6, 3];
    const spot = (i: number, j: number) => {
      const [a, b] = [((i + (j % 2) / 2) / sides) * 2 * Math.PI, (j / rings - 0.5) * Math.PI];
      return [Math.cos(a) * Math.cos(b), Math.sin(a) * Math.cos(b), Math.sin(b), 1];
    };
    for (let j = 0; j < rings; j++) {
      for (let i = 0; i < sides; i++) {
        numbers.push(...spot(i, j), ...spot(i + 1, j), ...spot(i + 1, j + 1), ...spot(i, j), ...spot(i + 1, j + 1), ...spot(i, j + 1));
      }
    }
    for (let i = 0; i < 3; i++) {
      const [a, b] = [i, i + 1].map((k) => [Math.cos((k * 2 * Math.PI) / 3), Math.sin((k * 2 * Math.PI) / 3)]) as [number[], number[]];
      numbers.push(...a, -1, 0, ...b, -1, 0, ...b, 1, 0, ...a, -1, 0, ...b, 1, 0, ...a, 1, 0);
    }
    const shape = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, shape);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(numbers), gl.STATIC_DRAW);
    const stand = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, stand);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(Array.from({ length: STAND }, () => numbers).flat()), gl.STATIC_DRAW);
    return { shape, stand, corners: numbers.length / 4 };
  }
}

/** The stored heights in metres (atlas/derivations/city/ground.py). */
function decode(image: ImageBitmap, { step, low }: CityIndex): Heights {
  const canvas = new OffscreenCanvas(image.width, image.height);
  const context = canvas.getContext('2d', { willReadFrequently: true })!;
  context.drawImage(image, 0, 0);
  const { data } = context.getImageData(0, 0, image.width, image.height);
  const codes = new Uint16Array(image.width * image.height);
  for (let i = 0; i < codes.length; i++) codes[i] = data[i * 4]! * 256 + data[i * 4 + 1]!;
  return { cells: image.width, codes, step, low };
}

/** Heights with a small piece of them replaced, whose north-west cell lies at a column and row. */
export function patched(whole: Heights, piece: Heights, [column, row]: [number, number]): Heights {
  const codes = whole.codes.slice();
  for (let i = 0; i * piece.cells < piece.codes.length; i++) codes.set(piece.codes.subarray(i * piece.cells, (i + 1) * piece.cells), (row + i) * whole.cells + column);
  return { ...whole, codes };
}

/** The heights in metres, for the GPU, which keeps them as half floats. A plain loop is many times faster than `Float32Array.from` with a function. */
function metresOf({ codes, step, low }: Heights): Float32Array {
  const metres = new Float32Array(codes.length);
  for (let i = 0; i < codes.length; i++) metres[i] = codes[i]! * step + low;
  return metres;
}

function sample({ cells, codes, step, low }: Heights, half: number, x: number, y: number): number {
  const [u, v] = [((x + half) / (2 * half)) * cells - 0.5, ((half - y) / (2 * half)) * cells - 0.5].map((c) => Math.min(cells - 1.001, Math.max(0, c))) as [number, number];
  const [i, j] = [Math.floor(u), Math.floor(v)];
  const at = (a: number, b: number) => codes[b * cells + a]! * step + low;
  const [p, q] = [u - i, v - j];
  return (at(i, j) * (1 - p) + at(i + 1, j) * p) * (1 - q) + (at(i, j + 1) * (1 - p) + at(i + 1, j + 1) * p) * q;
}

function attribute(gl: WebGL2RenderingContext, at: number, size: number, type: number, normalized: boolean, stride: number, offset: number, each = 0): void {
  gl.enableVertexAttribArray(at);
  gl.vertexAttribPointer(at, size, type, normalized, stride, offset);
  gl.vertexAttribDivisor(at, each);
}
