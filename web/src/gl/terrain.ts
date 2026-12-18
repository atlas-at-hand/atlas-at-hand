// Modern terrain, and the satellite picture that lies on it, loaded by what is on screen
// (pipeline/src/atlas/terrain_tiles.py and derivations/landscape.py).
//
// Tiles of every level live in one array texture. A small page texture says, for
// each tile position of the finest level, which layer to read there. So the
// shader draws whatever has loaded, coarser until the finer tile arrives.

import { COMPRESSED, type Device, type Heights, loadCompressed, loadImage, type Sampler } from './device';
import { LIGHT, PHONE } from './phone';
import { EARTH_RADIUS_M, metresPerPixel, unproject, type View } from './view';

export interface TerrainIndex {
  /** Cells along a tile's side, without its border. */
  tile: number;
  border: number;
  /** Tile rows at level 0. Each level doubles them, and there are twice as many columns. */
  rows: number;
  levels: number;
  /** The whole globe, coarse first. Paths are relative to the release. */
  overviews: { path: string; width: number; height: number }[];
  tiles: string;
  /** The set's own tiles, for the positions in `own` (z/y/x). */
  own_tiles: string | null;
  own: string[];
  /** The same tiles as ASTC and EAC with their mipmap levels, gzipped, for devices that keep them compressed (Device.compressed). */
  compressed_tiles?: string;
}

export interface TilePosition {
  level: number;
  row: number;
  column: number;
}

/** What tiles hold: the samplers to read them by, and the layers of the tile array. */
interface TileKind {
  colours: boolean;
  overview: Sampler;
  tiles: Sampler;
  pages: Sampler;
  /** Where compressed colours have their opacity, in an array of its own. */
  opacity?: Sampler;
  layers: number;
}
/**
 * Each layer takes about half a megabyte of GPU memory. A phone's small screen needs fewer tiles: 32 to 44 away from
 * the poles, and more near them, where the furthest then stay coarser. After the browser closed the page, fewer still.
 */
export const HEIGHTS: TileKind = { colours: false, overview: 'overview', tiles: 'tiles', pages: 'pages', layers: LIGHT ? 32 : PHONE ? 48 : 96 };
/** Each layer takes about a megabyte. The picture is coarser than the terrain, so a view needs fewer tiles. */
export const PICTURE: TileKind = {
  colours: true, overview: 'pictureOverview', tiles: 'pictureTiles', pages: 'picturePages', opacity: 'pictureOpacity',
  layers: LIGHT ? 16 : PHONE ? 24 : 48,
};
/** The most tiles a view asks for. */
const LAYERS = HEIGHTS.layers;
/** The border of a tile allows this many mipmap levels. */
const MIPMAPS = 3;
const REQUESTS = 6;
const UPLOADS_PER_FRAME = 2;
/** CSS pixels between the points that decide which tiles are in view. */
const SPACING = 48;
/** Tiles load once a pixel covers less than this share of the next coarser cell. */
const SHARPNESS = 1.2;

const tileUrl = (template: string, { level, row, column }: TilePosition) =>
  template.replace('{z}', String(level)).replace('{y}', String(row)).replace('{x}', String(column));

/** The coarsest tile level that is sharp enough, or -1 where the overview is. */
export function levelFor(index: TerrainIndex, metres: number): number {
  const sharp = (rows: number) => (Math.PI * EARTH_RADIUS_M) / rows <= metres * SHARPNESS;
  if (index.overviews.some((o) => sharp(o.height))) return -1;
  for (let level = 0; level < index.levels; level++) if (sharp(index.rows * 2 ** level * index.tile)) return level;
  return index.levels - 1;
}

/** Tiles of a level in view, those nearest the centre first. */
export function tilesInView(index: TerrainIndex, level: number, view: View): TilePosition[] {
  if (level < 0) return [];
  const { width, height } = view.viewport;
  const rows = index.rows * 2 ** level;
  const found = new Map<string, TilePosition & { distance: number }>();
  const [across, down] = [Math.ceil(width / SPACING), Math.ceil(height / SPACING)];
  for (let i = 0; i <= across; i++) {
    for (let j = 0; j <= down; j++) {
      const [x, y] = [(i / across) * width, (j / down) * height];
      const place = unproject(view, x, y);
      if (!place) continue;
      const row = Math.min(rows - 1, Math.floor(((90 - place.lat) / 180) * rows));
      const column = Math.min(2 * rows - 1, Math.floor(((place.lon + 180) / 360) * 2 * rows));
      const distance = Math.hypot(x - width / 2, y - height / 2);
      const known = found.get(`${row}/${column}`);
      if (!known || known.distance > distance) found.set(`${row}/${column}`, { level, row, column, distance });
    }
  }
  return [...found.values()]
    .sort((a, b) => a.distance - b.distance)
    .slice(0, LAYERS)
    .map(({ distance: _, ...tile }) => tile);
}

/** Bytes of a compressed tile of `size` pixels with its mipmap levels, colours and opacity (Device.compressedTile). */
export function compressedBytes(size: number): number {
  let bytes = 0;
  for (const { block, bytes: each } of Object.values(COMPRESSED)) {
    for (let level = 0; level < MIPMAPS; level++) bytes += Math.ceil((size >> level) / block) ** 2 * each;
  }
  return bytes;
}

/** Loaded tiles by URL. Terrain sets share most tiles, so they share one store. */
export class TileStore {
  private readonly layers = new Map<string, number>();
  private readonly free: number[];
  private readonly requests = new Set<string>();
  private readonly arrived = new Map<string, ImageBitmap | Uint8Array>();
  private readonly failed = new Set<string>();
  private readonly array: WebGLTexture;
  /** Whether tiles come as ASTC and EAC and stay compressed on the GPU. Only colours do. */
  readonly compressed: boolean;
  /** The opacity of compressed colours. */
  private readonly opacity: WebGLTexture | null;
  private wanted: string[] = [];
  /** Counts changes to the loaded tiles, so page textures know when to update. */
  version = 0;

  constructor(
    private readonly device: Device,
    readonly tile: number,
    readonly border: number,
    private readonly onArrival: () => void,
    readonly kind: TileKind = HEIGHTS,
    /** Whether the release has compressed tiles (TerrainIndex.compressed_tiles). */
    compressed = false,
  ) {
    this.free = Array.from({ length: kind.layers }, (_, i) => kind.layers - 1 - i);
    this.compressed = kind.colours && device.compressed && compressed;
    const size = tile + 2 * border;
    this.array = device.tileArray(size, kind.layers, MIPMAPS, this.compressed ? 'astc' : kind.colours ? 'colours' : 'heights');
    this.opacity = this.compressed ? device.tileArray(size, kind.layers, MIPMAPS, 'opacity') : null;
  }

  /** The tiles on screen, most important first. Tiles no longer wanted stay until their layer is needed. */
  want(urls: string[]): void {
    this.wanted = urls.slice(0, this.kind.layers);
    // Map order is the order of use, so the first layers to go are those unseen for longest.
    for (const url of [...this.wanted].reverse()) {
      const layer = this.layers.get(url);
      if (layer === undefined) continue;
      this.layers.delete(url);
      this.layers.set(url, layer);
    }
    this.request();
  }

  /** URL and layer of every tile on the GPU. */
  loaded(): Iterable<[string, number]> {
    return this.layers;
  }

  has(url: string): boolean {
    return this.layers.has(url);
  }

  get busy(): boolean {
    return this.arrived.size > 0 || this.wanted.some((url) => !this.layers.has(url) && !this.failed.has(url));
  }

  /** Copy a few arrived tiles to the GPU. Call once per frame. Returns whether more are waiting. */
  upload(): boolean {
    let left = UPLOADS_PER_FRAME;
    for (const [url, image] of this.arrived) {
      if (left === 0) return true;
      this.arrived.delete(url);
      const layer = this.wanted.includes(url) ? this.claim() : undefined;
      if (layer !== undefined) {
        if (image instanceof Uint8Array) {
          this.device.compressedTile(image, this.array, this.opacity!, layer, this.tile + 2 * this.border, MIPMAPS);
        }
        else if (this.kind.colours) this.device.pictureTile(image, this.array, layer, MIPMAPS);
        else this.device.tile(image, this.array, layer, MIPMAPS);
        this.layers.set(url, layer);
        this.version++;
        left--;
      }
      if (image instanceof ImageBitmap) image.close();
    }
    return false;
  }

  bind(): void {
    const { gl } = this.device;
    this.device.bind(this.kind.tiles, this.array, gl.TEXTURE_2D_ARRAY);
    // Without compression the opacity is in the colours, and the shader does not read this. Binding them keeps the unit filled.
    if (this.kind.opacity) this.device.bind(this.kind.opacity, this.opacity ?? this.array, gl.TEXTURE_2D_ARRAY);
  }

  /** A compressed tile with all its levels, or an error. */
  private checked(bytes: Uint8Array): Uint8Array {
    const size = this.tile + 2 * this.border;
    if (bytes.length !== compressedBytes(size)) throw new Error(`a compressed tile of ${size} pixels has ${bytes.length} bytes`);
    return bytes;
  }

  private claim(): number | undefined {
    const free = this.free.pop();
    if (free !== undefined) return free;
    const wanted = new Set(this.wanted);
    for (const [url, layer] of this.layers) {
      if (wanted.has(url)) continue;
      this.layers.delete(url);
      return layer;
    }
    return undefined;
  }

  private request(): void {
    for (const url of this.wanted) {
      if (this.requests.size >= REQUESTS) return;
      if (this.layers.has(url) || this.requests.has(url) || this.arrived.has(url) || this.failed.has(url)) continue;
      this.requests.add(url);
      (this.compressed ? loadCompressed(url).then((bytes) => this.checked(bytes)) : loadImage(url))
        .then(
          (image) => this.arrived.set(url, image),
          // The coarser terrain stays on screen. Not asking again avoids a loop of failures.
          () => this.failed.add(url),
        )
        .finally(() => {
          this.requests.delete(url);
          this.request();
          this.onArrival();
        });
    }
  }
}

/** One terrain set, or the satellite picture: its overview and the page texture that points into the tile store. */
export class Terrain {
  private overview: Heights | null = null;
  private readonly pages: WebGLTexture;
  private readonly columns: number;
  private readonly finestRows: number;
  private readonly own: Set<string>;
  /** Where each tile URL of this set belongs. */
  private readonly positions = new Map<string, TilePosition>();
  private drawn = '';

  constructor(
    private readonly device: Device,
    readonly index: TerrainIndex,
    private readonly store: TileStore,
    private readonly url: (path: string) => string,
  ) {
    this.finestRows = index.rows * 2 ** (index.levels - 1);
    this.columns = 2 * this.finestRows;
    this.own = new Set(index.own);
    for (let level = 0; level < index.levels; level++) {
      const rows = index.rows * 2 ** level;
      for (let i = 0; i < 2 * rows * rows; i++) {
        const at = { level, row: Math.floor(i / (2 * rows)), column: i % (2 * rows) };
        this.positions.set(this.tileUrl(at), at);
      }
    }
    const { gl } = device;
    this.pages = gl.createTexture();
    device.bind(store.kind.pages, this.pages);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RG8UI, this.columns, this.finestRows);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  }

  /** Load the coarsest overview, then replace it with the finer ones without holding the caller up. */
  async loadOverview(onChange: () => void): Promise<void> {
    const load = async ({ path }: TerrainIndex['overviews'][number]) => {
      const image = await loadImage(this.url(path));
      const next = this.store.kind.colours ? this.device.picture(image) : await this.device.heights(image, true);
      image.close();
      if (this.overview) this.device.gl.deleteTexture(this.overview.texture);
      this.overview = next;
      onChange();
    };
    const [first, ...finer] = this.index.overviews;
    await load(first!);
    this.finer = finer.reduce((done, level) => done.then(() => load(level)), Promise.resolve())
      // The coarse overview stays, so a failure costs sharpness only.
      .catch(() => {});
  }

  /** Settles when every overview has loaded or failed. */
  finer: Promise<void> = Promise.resolve();

  get ready(): boolean {
    return this.overview !== null;
  }

  /** Whether the tiles' opacity lies in an array of its own (TileStore.compressed). */
  get compressed(): boolean {
    return this.store.compressed;
  }

  tileUrl(tile: TilePosition): string {
    const own = this.index.own_tiles !== null && this.own.has(`${tile.level}/${tile.row}/${tile.column}`);
    const shared = this.store.compressed && this.index.compressed_tiles ? this.index.compressed_tiles : this.index.tiles;
    return this.url(tileUrl(own ? this.index.own_tiles! : shared, tile));
  }

  /** URLs of the tiles a view needs. */
  needs(view: View): string[] {
    const level = levelFor(this.index, metresPerPixel(view));
    return tilesInView(this.index, level, view).map((tile) => this.tileUrl(tile));
  }

  /**
   * Bind the set for drawing. Tiles finer than `level` are skipped: zoomed out,
   * they would need more mipmap levels than they have.
   */
  bind(level: number): void {
    this.device.bind(this.store.kind.overview, this.overview!.texture);
    this.store.bind();
    const key = `${level}:${this.store.version}`;
    this.device.bind(this.store.kind.pages, this.pages);
    if (key === this.drawn) return;
    this.drawn = key;
    const { gl } = this.device;
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texSubImage2D(
      gl.TEXTURE_2D, 0, 0, 0, this.columns, this.finestRows, gl.RG_INTEGER, gl.UNSIGNED_BYTE, this.table(level),
    );
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
  }

  private table(finest: number): Uint8Array {
    const out = new Uint8Array(this.columns * this.finestRows * 2);
    const loaded = [...this.store.loaded()].flatMap(([url, layer]) => {
      const at = this.positions.get(url);
      return at && at.level <= finest ? [{ ...at, layer }] : [];
    });
    // Coarse levels first, so finer tiles overwrite them.
    for (const { level, row, column, layer } of loaded.sort((a, b) => a.level - b.level)) {
      const span = this.finestRows / (this.index.rows * 2 ** level);
      for (let y = row * span; y < (row + 1) * span; y++) {
        for (let x = column * span; x < (column + 1) * span; x++) out.set([layer + 1, level], (y * this.columns + x) * 2);
      }
    }
    return out;
  }
}
