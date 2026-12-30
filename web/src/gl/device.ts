// WebGL2 helpers: the context, shader programs, and textures that hold numbers.

import { PHONE } from './phone';
import { DECODE_FRAGMENT, FULL_VERTEX, ICE_SHARE_FRAGMENT } from './shaders';

/** Pixels copied to the GPU in one go. Larger images go up over several frames, so none takes 50 ms. */
const UPLOAD_PIXELS = 1_200_000;

/** Samplers of different types may not share a unit, so each has its own, in every program. */
export const UNITS = {
  overview: 0, tiles: 1, pages: 2, grid: 3, ice: 4, ramp: 5, stored: 6, colours: 7, holders: 8, drawn: 9, marks: 10,
  marksBefore: 11, pictureOverview: 12, pictureTiles: 13, picturePages: 14, change: 15, present: 16, shares: 17, wild: 18,
  ground: 19, innerGround: 20, cover: 21, land: 22, shade: 23, picture: 24, shore: 25, pictureOpacity: 26, fields: 27,
  shores: 28,
} as const;
export type Sampler = keyof typeof UNITS;

/** Filterable heights on the GPU: metres in red, surface class in green. */
export interface Heights {
  texture: WebGLTexture;
  width: number;
  height: number;
  /** What Device.ice makes of it, once something has asked. */
  ice?: WebGLTexture;
}

export interface Program {
  program: WebGLProgram;
  at(name: string): WebGLUniformLocation | null;
}

/** How far the share of ice around a cell reaches, as a standard deviation in degrees. */
const ICE_SPREAD = 0.6;
/** Finer grids are halved for it, as their ice is no finer. */
const ICE_ROWS = 600;

const nextFrame = () => new Promise((resolve) => requestAnimationFrame(resolve));

/**
 * What an array of tiles holds: heights, colours, or the colours and the opacity of compressed tiles
 * (pipeline/src/atlas/compressed.py). Those are ASTC 6 x 6, 16 bytes per block of 6 x 6 pixels
 * (WEBGL_compressed_texture_astc), and EAC R11, 8 bytes per block of 4 x 4 (WEBGL_compressed_texture_etc).
 */
export type TileFormat = 'heights' | 'colours' | 'astc' | 'opacity';
export const COMPRESSED = {
  astc: { format: 0x93b4, block: 6, bytes: 16 },
  opacity: { format: 0x9270, block: 4, bytes: 8 },
} as const;

export class Device {
  readonly nothing: WebGLVertexArrayObject;
  private readonly anisotropy: { name: number; value: number } | null;
  /** Whether tiles of colour can stay compressed on the GPU, at 0.94 bytes a pixel instead of 4. */
  readonly compressed: boolean;

  static async create(gl: WebGL2RenderingContext): Promise<Device> {
    // Half-float targets let the GPU decode heights and build their mipmaps.
    if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) {
      throw new Error('This device cannot draw into half-float textures.');
    }
    return new Device(gl, ...(await Promise.all([compile(gl, FULL_VERTEX, DECODE_FRAGMENT), compile(gl, FULL_VERTEX, ICE_SHARE_FRAGMENT)])));
  }

  private constructor(readonly gl: WebGL2RenderingContext, private readonly decoder: Program, private readonly sharer: Program) {
    const filter = gl.getExtension('EXT_texture_filter_anisotropic');
    this.anisotropy = filter && {
      name: filter.TEXTURE_MAX_ANISOTROPY_EXT,
      value: Math.min(8, gl.getParameter(filter.MAX_TEXTURE_MAX_ANISOTROPY_EXT) as number),
    };
    this.nothing = gl.createVertexArray();
    // Computers have the memory, and their tiles in WebP are several times smaller to download.
    this.compressed = PHONE && typeof DecompressionStream === 'function'
      && gl.getExtension('WEBGL_compressed_texture_astc') !== null && gl.getExtension('WEBGL_compressed_texture_etc') !== null;
  }

  bind(unit: Sampler, texture: WebGLTexture, target: number = this.gl.TEXTURE_2D): void {
    this.gl.activeTexture(this.gl.TEXTURE0 + UNITS[unit]);
    this.gl.bindTexture(target, texture);
  }

  /** Draw one triangle over the whole target. */
  fill(): void {
    this.gl.bindVertexArray(this.nothing);
    this.gl.drawArrays(this.gl.TRIANGLES, 0, 3);
  }

  /** Decode a global image into a filterable texture. `companded` is true for terrain. */
  async heights(image: ImageBitmap, companded: boolean): Promise<Heights> {
    const { gl } = this;
    const { width, height } = image;
    const limit = gl.getParameter(gl.MAX_TEXTURE_SIZE) as number;
    if (width > limit) throw new Error(`This device's textures stop at ${limit} pixels, and ${width} are needed.`);
    const stored = this.stored(width, height);
    const rows = Math.max(1, Math.floor(UPLOAD_PIXELS / width));
    for (let row = 0; row < height; row += rows) {
      if (row > 0) await nextFrame();
      // Drawing between bands changes the bindings.
      this.bind('stored', stored);
      gl.pixelStorei(gl.UNPACK_SKIP_ROWS, row);
      gl.texSubImage2D(
        gl.TEXTURE_2D, 0, 0, row, width, Math.min(rows, height - row), gl.RGBA, gl.UNSIGNED_BYTE, image,
      );
      gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0);
    }

    const texture = gl.createTexture();
    this.bind('stored', texture);
    gl.texStorage2D(gl.TEXTURE_2D, Math.floor(Math.log2(Math.max(width, height))) + 1, gl.RG16F, width, height);
    this.filter(gl.TEXTURE_2D, gl.REPEAT);
    this.decode(stored, companded, 1, width, height, () =>
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0));
    gl.deleteTexture(stored);
    this.bind('stored', texture);
    gl.generateMipmap(gl.TEXTURE_2D);
    return { texture, width, height };
  }

  /** The share of ice and the height of the ground around each cell of a grid (ICE_SHARE_FRAGMENT), made once. */
  ice(grid: Heights): WebGLTexture {
    if (grid.ice) return grid.ice;
    const { gl } = this;
    const reduce = grid.height > ICE_ROWS ? 2 : 1;
    const [width, height] = [Math.floor(grid.width / reduce), Math.floor(grid.height / reduce)];
    const make = (format: number, levels: number) => {
      const texture = gl.createTexture();
      this.bind('stored', texture);
      gl.texStorage2D(gl.TEXTURE_2D, levels, format, width, height);
      this.filter(gl.TEXTURE_2D, gl.REPEAT);
      return texture;
    };
    const [rows, share] = [make(gl.RGBA16F, 1), make(gl.RG16F, Math.floor(Math.log2(width)) + 1)];
    const target = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, target);
    gl.viewport(0, 0, width, height);
    gl.disable(gl.BLEND);
    gl.useProgram(this.sharer.program);
    gl.uniform1f(this.sharer.at('spread'), (ICE_SPREAD * height) / 180);
    gl.uniform1i(this.sharer.at('reduce'), reduce);
    for (const [from, to, down] of [[grid.texture, rows, 0], [rows, share, 1]] as const) {
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, to, 0);
      this.bind('stored', from);
      gl.uniform1i(this.sharer.at('down'), down);
      this.fill();
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(target);
    gl.deleteTexture(rows);
    this.bind('stored', share);
    gl.generateMipmap(gl.TEXTURE_2D);
    return (grid.ice = share);
  }

  /** A global picture as a filterable texture, its bytes as they are. */
  picture(image: ImageBitmap): Heights {
    const { gl } = this;
    const { width, height } = image;
    const texture = gl.createTexture();
    this.bind('stored', texture);
    gl.texStorage2D(gl.TEXTURE_2D, Math.floor(Math.log2(Math.max(width, height))) + 1, gl.RGBA8, width, height);
    this.filter(gl.TEXTURE_2D, gl.REPEAT);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, image);
    gl.generateMipmap(gl.TEXTURE_2D);
    return { texture, width, height };
  }

  /** An empty array of square tiles, with `levels` mipmap levels each. */
  tileArray(size: number, layers: number, levels: number, kind: TileFormat): WebGLTexture {
    const { gl } = this;
    const texture = gl.createTexture();
    this.bind('tiles', texture, gl.TEXTURE_2D_ARRAY);
    const format = kind === 'heights' ? gl.R16F : kind === 'colours' ? gl.RGBA8 : COMPRESSED[kind].format;
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels, format, size, size, layers);
    this.filter(gl.TEXTURE_2D_ARRAY, gl.CLAMP_TO_EDGE);
    return texture;
  }

  /** Decode a tile into a layer, and average it into that layer's mipmap levels. */
  tile(image: ImageBitmap, array: WebGLTexture, layer: number, levels: number): void {
    const { gl } = this;
    const { width, height } = image;
    const stored = this.stored(width, height);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, image);
    for (let level = 0; level < levels; level++) {
      this.decode(stored, true, 2 ** level, width >> level, height >> level, () =>
        gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, array, level, layer));
    }
    gl.deleteTexture(stored);
  }

  /** An empty array of images of numbers, each decoded into a layer of its own by `sheet`. */
  sheets(width: number, height: number, layers: number, levels: number): WebGLTexture {
    const { gl } = this;
    const texture = gl.createTexture();
    this.bind('shores', texture, gl.TEXTURE_2D_ARRAY);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels, gl.RG16F, width, height, layers);
    this.filter(gl.TEXTURE_2D_ARRAY, gl.CLAMP_TO_EDGE);
    return texture;
  }

  /** Decode an image into the corner of a layer, `reduce` times smaller, with zeros beside it, and average that into the layer's mipmap levels. */
  sheet(image: ImageBitmap, array: WebGLTexture, layer: number, reduce: number, width: number, height: number, levels: number): void {
    const { gl } = this;
    const stored = this.stored(image.width, image.height);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, image.width, image.height, gl.RGBA, gl.UNSIGNED_BYTE, image);
    this.decode(stored, false, reduce, Math.ceil(image.width / reduce), Math.ceil(image.height / reduce), () => {
      gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, array, 0, layer);
      gl.disable(gl.SCISSOR_TEST);
      gl.clearBufferfv(gl.COLOR, 0, [0, 0, 0, 0]);
    });
    gl.deleteTexture(stored);
    this.halve(array, layer, width, height, levels);
  }

  /** Copy a tile of colours into a layer, and average it into that layer's mipmap levels. */
  pictureTile(image: ImageBitmap, array: WebGLTexture, layer: number, levels: number): void {
    const { gl } = this;
    const { width, height } = image;
    this.bind('tiles', array, gl.TEXTURE_2D_ARRAY);
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, layer, width, height, 1, gl.RGBA, gl.UNSIGNED_BYTE, image);
    this.halve(array, layer, width, height, levels);
  }

  /** Average a layer into its mipmap levels. */
  private halve(array: WebGLTexture, layer: number, width: number, height: number, levels: number): void {
    const { gl } = this;
    const [from, to] = [gl.createFramebuffer(), gl.createFramebuffer()];
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, to);
    for (let level = 1; level < levels; level++) {
      gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, array, level - 1, layer);
      gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, array, level, layer);
      const size = (at: number) => [width >> at, height >> at] as const;
      gl.blitFramebuffer(0, 0, ...size(level - 1), 0, 0, ...size(level), gl.COLOR_BUFFER_BIT, gl.LINEAR);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(from);
    gl.deleteFramebuffer(to);
  }

  /** Copy a compressed tile into a layer: its colours' mipmap levels, then its opacity's, one after the other in `data`. */
  compressedTile(data: Uint8Array, colours: WebGLTexture, opacity: WebGLTexture, layer: number, size: number, levels: number): void {
    const { gl } = this;
    let offset = 0;
    for (const [array, kind] of [[colours, 'astc'], [opacity, 'opacity']] as const) {
      this.bind('tiles', array, gl.TEXTURE_2D_ARRAY);
      for (let level = 0; level < levels; level++) {
        const side = size >> level;
        const length = Math.ceil(side / COMPRESSED[kind].block) ** 2 * COMPRESSED[kind].bytes;
        gl.compressedTexSubImage3D(gl.TEXTURE_2D_ARRAY, level, 0, 0, layer, side, side, 1, COMPRESSED[kind].format, data, offset, length);
        offset += length;
      }
    }
  }

  /** A one-row colour texture. */
  ramp(pixels: Uint8Array): WebGLTexture {
    const { gl } = this;
    const texture = gl.createTexture();
    this.bind('ramp', texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, pixels.length / 4, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    return texture;
  }

  private stored(width: number, height: number): WebGLTexture {
    const { gl } = this;
    const texture = gl.createTexture();
    this.bind('stored', texture);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, width, height);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    return texture;
  }

  private filter(target: number, wrapU: number): void {
    const { gl } = this;
    gl.texParameteri(target, gl.TEXTURE_WRAP_S, wrapU);
    gl.texParameteri(target, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(target, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(target, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    if (this.anisotropy) gl.texParameteri(target, this.anisotropy.name, this.anisotropy.value);
  }

  private decode(
    stored: WebGLTexture, companded: boolean, reduce: number, width: number, height: number, attach: () => void,
  ): void {
    const { gl } = this;
    const target = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, target);
    attach();
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE && !gl.isContextLost()) {
      throw new Error('This device cannot draw into a half-float texture.');
    }
    gl.viewport(0, 0, width, height);
    gl.disable(gl.BLEND);
    gl.useProgram(this.decoder.program);
    this.bind('stored', stored);
    gl.uniform1i(this.decoder.at('companded'), companded ? 1 : 0);
    gl.uniform1i(this.decoder.at('reduce'), reduce);
    this.fill();
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteFramebuffer(target);
  }
}

/** Compile and link without holding up the page, and give every sampler its unit. */
export async function compile(gl: WebGL2RenderingContext, vertex: string, fragment: string): Promise<Program> {
  const program = gl.createProgram();
  const shaders = ([[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]] as const).map(([type, source]) => {
    const shader = gl.createShader(type)!;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    return shader;
  });
  gl.linkProgram(program);
  // Asking for the result blocks until it is there, so first wait for the browser to say so.
  const parallel = gl.getExtension('KHR_parallel_shader_compile');
  while (parallel && !gl.isContextLost() && !gl.getProgramParameter(program, parallel.COMPLETION_STATUS_KHR)) {
    await nextFrame();
  }
  if (!gl.isContextLost() && !gl.getProgramParameter(program, gl.LINK_STATUS)) {
    throw new Error(`shader: ${shaders.map((s) => gl.getShaderInfoLog(s)).join(' ')} ${gl.getProgramInfoLog(program)}`);
  }
  const locations = new Map<string, WebGLUniformLocation | null>();
  const at = (name: string) => {
    if (!locations.has(name)) locations.set(name, gl.getUniformLocation(program, name));
    return locations.get(name)!;
  };
  gl.useProgram(program);
  for (const [name, unit] of Object.entries(UNITS)) if (at(name)) gl.uniform1i(at(name), unit);
  return { program, at };
}

/** Fetch an image of numbers and decode it off the main thread, keeping its bytes exactly as stored. */
export async function loadImage(url: string): Promise<ImageBitmap> {
  return decodeImage(await loadBlob(url));
}

export async function loadBlob(url: string): Promise<Blob> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} failed with ${response.status}`);
  return response.blob();
}

/** Fetch a compressed tile, which the pipeline gzips, and unpack it. A server may have unpacked it already. */
export async function loadCompressed(url: string): Promise<Uint8Array> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} failed with ${response.status}`);
  const bytes = new Uint8Array(await response.arrayBuffer());
  if (bytes[0] !== 0x1f || bytes[1] !== 0x8b) return bytes;
  const unpacked = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(unpacked).arrayBuffer());
}

export function decodeImage(blob: Blob): Promise<ImageBitmap> {
  return createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
}
