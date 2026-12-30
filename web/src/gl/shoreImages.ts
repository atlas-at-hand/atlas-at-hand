// The images of shores through time on the GPU, for every region in sight at once. They lie in the layers of one array, since
// the shaders have no room for two textures per region (atlas.derivations.shores describes the images).

import { type Device, loadImage, type Program } from './device';
import { PHONE } from './phone';
import { SHORES } from './shaders';
import { wrapLongitude } from './view';

/** The shores of a region around a date: its box in degrees with the cells of its images to a degree, the images of the years before and after
 *  it, and how far it lies between them. */
export interface ShoreScene {
  box: readonly [west: number, south: number, east: number, north: number];
  cells: number;
  /** Whether it is a sea or a lake far from the ocean, which the terrain has only as it is today. */
  inland: boolean;
  before: string;
  after: string;
  turn: number;
}

/** Layers for the images as they are, where the camera is near, and for those of half the size, further up. */
const NEAR_LAYERS = PHONE ? 4 : 8;
const FAR_LAYERS = PHONE ? 10 : 20;
/** The sides of a layer are a multiple of this, so that its mipmap levels halve without a rest. */
const SIDE = 64;
const LEVELS = 7;
const RAD = Math.PI / 180;

interface Sheet {
  texture: WebGLTexture;
  width: number;
  height: number;
  layers: number;
  /** Which layer holds an image, and how large that is. The one that was wanted longest ago comes first. */
  held: Map<string, { layer: number; width: number; height: number }>;
}

/** The angle in degrees between a place and the nearest corner or side of a box, 0 inside it. */
export function degreesAway([west, south, east, north]: ShoreScene['box'], { lat, lon }: { lat: number; lon: number }): number {
  // How far east or west of the box the place lies, the short way round the Earth.
  const aside = Math.max(0, Math.abs(wrapLongitude(lon - (west + east) / 2)) - (east - west) / 2) * RAD;
  const [a, b] = [lat * RAD, Math.min(north, Math.max(south, lat)) * RAD];
  return (2 * Math.asin(Math.min(1, Math.sqrt(Math.sin((a - b) / 2) ** 2 + Math.cos(a) * Math.cos(b) * Math.sin(aside / 2) ** 2)))) / RAD;
}

/** The regions, the one closest to a place first. */
export function nearest<S extends Pick<ShoreScene, 'box'>>(scenes: readonly S[], place: { lat: number; lon: number }): S[] {
  return scenes.map((scene) => ({ scene, away: degreesAway(scene.box, place) })).sort((a, b) => a.away - b.away).map(({ scene }) => scene);
}

const urlsOf = (scenes: readonly ShoreScene[]) => [...new Set(scenes.flatMap(({ before, after }) => [before, after]))];

/** A layer for one more image: a free one, or that of the image that went unused for longest. Null where `keep` needs them all. */
export function claim(held: Sheet['held'], layers: number, keep: ReadonlySet<string>): number | null {
  const taken = new Set([...held.values()].map(({ layer }) => layer));
  for (let layer = 0; layer < layers; layer++) if (!taken.has(layer)) return layer;
  for (const [url, { layer }] of held) {
    if (keep.has(url)) continue;
    held.delete(url);
    return layer;
  }
  return null;
}

/** How large each layer must be to hold an image of any of these regions, each side divided by `reduce`. */
export function sheetSize(regions: readonly Pick<ShoreScene, 'box' | 'cells'>[], reduce: number): [number, number] {
  const side = (cells: number[]) => Math.ceil((Math.max(...cells) / reduce + 1) / SIDE) * SIDE;
  return [side(regions.map(({ box, cells }) => (box[2] - box[0]) * cells)), side(regions.map(({ box, cells }) => (box[3] - box[1]) * cells))];
}

export class ShoreImages {
  private scenes: readonly ShoreScene[] = [];
  /** The regions on screen. Each keeps its last images until those of a new date have loaded. */
  private shown: ShoreScene[] = [];
  private sheet: Sheet | null = null;
  /** Whether the images on the GPU have half their size, and whether they should. */
  private halved = false;
  private halve = false;
  private readonly loading = new Set<string>();
  private readonly failed = new Set<string>();
  private all: readonly ShoreScene[] = [];

  constructor(private readonly device: Device, private readonly changed: () => void, private readonly onError: (error: unknown) => void) {}

  get busy(): boolean {
    return this.loading.size > 0;
  }

  /** Show these regions, the most important first, from images of half the size or as they are. `all` holds every region of the release. */
  want(scenes: readonly ShoreScene[], all: readonly ShoreScene[], halved: boolean): void {
    // Another date tries again.
    if (this.all !== all) this.failed.clear();
    this.all = all;
    this.halve = halved;
    // Images of the other size stay on screen until one of the new size has come.
    this.scenes = scenes.slice(0, Math.min(SHORES, Math.floor((halved ? FAR_LAYERS : NEAR_LAYERS) / 2)));
    for (const url of urlsOf(this.scenes)) {
      const kept = this.sheet && this.halved === halved && this.sheet.held.get(url);
      if (kept) {
        // Last in the map, so that it goes last.
        this.sheet!.held.delete(url);
        this.sheet!.held.set(url, kept);
      } else if (!this.loading.has(url) && !this.failed.has(url)) void this.load(url, halved);
    }
    this.settle();
  }

  /** Move on to the wanted images of each region that has them. */
  private settle(): void {
    const held = this.sheet?.held;
    const same = (a: ShoreScene, b: ShoreScene) => a.box.every((side, i) => side === b.box[i]);
    this.shown = this.scenes.flatMap((scene) => {
      const ready = (one: ShoreScene | undefined) => one && held?.has(one.before) && held.has(one.after) ? [one] : null;
      return ready(scene) ?? ready(this.shown.find((old) => same(old, scene))) ?? [];
    });
  }

  private async load(url: string, halved: boolean): Promise<void> {
    this.loading.add(url);
    try {
      const image = await loadImage(url);
      const scene = this.scenes.find(({ before, after }) => before === url || after === url);
      // The date or the camera may have moved on.
      if (scene && this.halve === halved) this.keep(url, image, halved);
      image.close();
    } catch (error) {
      // The terrain's own shore stays there.
      this.failed.add(url);
      if (!this.device.gl.isContextLost()) this.onError(error);
    } finally {
      this.loading.delete(url);
      this.settle();
      this.changed();
    }
  }

  private keep(url: string, image: ImageBitmap, halved: boolean): void {
    const reduce = halved ? 2 : 1;
    if (!this.sheet || this.halved !== halved) {
      const { gl } = this.device;
      if (this.sheet) gl.deleteTexture(this.sheet.texture);
      const [width, height] = sheetSize(this.all, reduce);
      // Two images for each region and as many that the next date brings, but no more than there is room for.
      const layers = Math.min(this.all.length * 4, halved ? FAR_LAYERS : NEAR_LAYERS);
      this.sheet = { texture: this.device.sheets(width, height, layers, LEVELS), width, height, layers, held: new Map() };
      this.halved = halved;
    }
    const { sheet } = this;
    const [width, height] = [Math.ceil(image.width / reduce), Math.ceil(image.height / reduce)];
    if (width > sheet.width || height > sheet.height) throw new Error(`${url} has ${image.width} x ${image.height} cells, more than its box says`);
    const wanted = new Set(urlsOf(this.scenes));
    const layer = claim(sheet.held, sheet.layers, new Set([...wanted, ...urlsOf(this.shown)])) ?? claim(sheet.held, sheet.layers, wanted);
    if (layer === null) return;
    this.device.sheet(image, sheet.texture, layer, reduce, sheet.width, sheet.height, LEVELS);
    // As parts of the image, since half of an odd number of cells is not a whole one.
    sheet.held.set(url, { layer, width: image.width / reduce, height: image.height / reduce });
  }

  /** Give a program the regions on screen, or none. */
  bind(pass: Program, any: boolean): void {
    const { gl } = this.device;
    const { sheet } = this;
    const shown = any && sheet ? this.shown : [];
    gl.uniform1i(pass.at('shoreCount'), shown.length);
    if (!sheet || shown.length === 0) return;
    this.device.bind('shores', sheet.texture, gl.TEXTURE_2D_ARRAY);
    const [boxes, parts] = [new Float32Array(shown.length * 4), new Float32Array(shown.length * 4)];
    const turns = new Float32Array(shown.length);
    for (const [i, { box: [west, south, east, north], before, after, turn }] of shown.entries()) {
      const [a, b] = [sheet.held.get(before)!, sheet.held.get(after)!];
      boxes.set([(west + 180) / 360, (90 - north) / 180, (east - west) / 360, (north - south) / 180], i * 4);
      parts.set([a.width / sheet.width, a.height / sheet.height, a.layer, b.layer], i * 4);
      turns[i] = turn;
    }
    gl.uniform4fv(pass.at('shoreBox'), boxes);
    gl.uniform4fv(pass.at('shorePart'), parts);
    gl.uniform1fv(pass.at('shoreTurn'), turns);
  }

  destroy(): void {
    if (this.sheet) this.device.gl.deleteTexture(this.sheet.texture);
    this.sheet = null;
    this.shown = [];
  }
}
