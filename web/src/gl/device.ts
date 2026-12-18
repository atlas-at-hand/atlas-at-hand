// WebGL2 helpers: the context, shader programs, and textures that hold numbers.

import { DECODE_FRAGMENT, FULL_VERTEX, ICE_SHARE_FRAGMENT } from './shaders';

/** Pixels copied to the GPU in one go. Larger images go up over several frames, so none takes 50 ms. */
const UPLOAD_PIXELS = 1_200_000;

/** Samplers of different types may not share a unit, so each has its own, in every program. */
export const UNITS = {
  overview: 0, tiles: 1, pages: 2, grid: 3, ice: 4, ramp: 5, stored: 6, colours: 7, holders: 8, drawn: 9, marks: 10,
  marksBefore: 11, pictureOverview: 12, pictureTiles: 13, picturePages: 14, change: 15, present: 16, shares: 17, wild: 18,
  ground: 19, innerGround: 20, cover: 21, land: 22, shade: 23, picture: 24, shore: 25,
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

export class Device {
  readonly nothing: WebGLVertexArrayObject;
  private readonly anisotropy: { name: number; value: number } | null;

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

  /** An empty array of square tiles of heights or colours, with `levels` mipmap levels each. */
  tileArray(size: number, layers: number, levels: number, colours: boolean): WebGLTexture {
    const { gl } = this;
    const texture = gl.createTexture();
    this.bind('tiles', texture, gl.TEXTURE_2D_ARRAY);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels, colours ? gl.RGBA8 : gl.R16F, size, size, layers);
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

  /** Copy a tile of colours into a layer, and average it into that layer's mipmap levels. */
  pictureTile(image: ImageBitmap, array: WebGLTexture, layer: number, levels: number): void {
    const { gl } = this;
    const { width, height } = image;
    this.bind('tiles', array, gl.TEXTURE_2D_ARRAY);
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, layer, width, height, 1, gl.RGBA, gl.UNSIGNED_BYTE, image);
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

export function decodeImage(blob: Blob): Promise<ImageBitmap> {
  return createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
}
