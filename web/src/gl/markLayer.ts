// The soft marks of peoples without a state: painted on a picture of the world
// when the year's peoples change, blurred there once, and then only looked up.

import { MARK_HEIGHT, MARK_WIDTH, type Mark, paintMarks } from '../regions/peoples';
import type { Device, Program } from './device';
import { ease, FADE } from './fade';
import { PHONE } from './phone';
import { EARTH_RADIUS_M } from './view';

/** The spread of the edges on the ground. World at War's three box passes of 30 km each way come to the same. */
const SPREAD_KM = 60 * Math.sqrt(2 / 3);
/**
 * The blurred picture is finer than the painted one, which the browser uploads while the date slides.
 * On a phone it is as coarse, which a small screen hardly shows: 4 MB instead of 14.
 */
const [WIDTH, HEIGHT] = PHONE ? [MARK_WIDTH, MARK_HEIGHT] : [MARK_WIDTH * 2, MARK_HEIGHT * 2];
const cellKm = (rows: number) => ((Math.PI / rows) * EARTH_RADIUS_M) / 1000;
/** Painting in cells and reading between them already spread an edge by half a cell. The blur does the rest. */
const BLUR_KM = Math.sqrt(SPREAD_KM ** 2 - cellKm(MARK_HEIGHT) ** 2 / 4);
export const MARK_OPACITY = 0.5;
/** Painting is the slowest part of a date change, so a sliding date paints no more often than this, in milliseconds. */
const PAINT_EVERY = 150;

interface Picture {
  texture: WebGLTexture;
  framebuffer: WebGLFramebuffer;
}

export class MarkLayer {
  private marks: readonly Mark[] = [];
  /** Marks to paint when the next painting is due. */
  private next: readonly Mark[] | null = null;
  private paintedAt = -Infinity;
  private fadeStart = -Infinity;
  private readonly paper = new OffscreenCanvas(MARK_WIDTH, MARK_HEIGHT).getContext('2d', { willReadFrequently: true })!;
  private now: Picture;
  private before: Picture;
  private readonly halfway: Picture;
  private readonly painted: Picture;

  constructor(private readonly device: Device, private readonly blur: Program, private readonly program: Program) {
    [this.now, this.before, this.halfway] = [this.picture(), this.picture(), this.picture()];
    this.painted = this.picture(MARK_WIDTH, MARK_HEIGHT);
  }

  /** Whether the marks still change, so another frame is needed. */
  get busy(): boolean {
    return this.next !== null || this.fading < 1;
  }

  private get fading(): number {
    return Math.min(1, (performance.now() - this.fadeStart) / FADE);
  }

  /** Show other marks: from one frame to the next, or fading over from the ones before. */
  show(marks: readonly Mark[], fade: boolean): void {
    const same = marks.length === this.marks.length && marks.every(({ people, range }, i) => range === this.marks[i]!.range && people === this.marks[i]!.people);
    this.next = same ? null : marks;
    if (fade) return;
    this.paintedAt = -Infinity;
    this.paintDue();
    this.fadeStart = -Infinity;
  }

  /** Paint the marks asked for last, if it is time. It leaves another framebuffer bound. */
  paintDue(): void {
    const now = performance.now();
    if (!this.next || now - this.paintedAt < PAINT_EVERY) return;
    this.paint(this.next);
    this.next = null;
    this.paintedAt = this.fadeStart = now;
  }

  private paint(marks: readonly Mark[]): void {
    this.marks = marks;
    [this.before, this.now] = [this.now, this.before];
    paintMarks(this.paper, marks);
    const { gl } = this.device;
    this.device.bind('marks', this.painted.texture);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, this.paper.canvas);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);

    gl.disable(gl.BLEND);
    gl.viewport(0, 0, WIDTH, HEIGHT);
    gl.useProgram(this.blur.program);
    gl.uniform1f(this.blur.at('spread'), BLUR_KM / cellKm(HEIGHT));
    gl.uniform2f(this.blur.at('size'), WIDTH, HEIGHT);
    for (const [from, to, across] of [[this.painted, this.halfway, 1], [this.halfway, this.now, 0]] as const) {
      this.device.bind('marks', from.texture);
      gl.bindFramebuffer(gl.FRAMEBUFFER, to.framebuffer);
      gl.uniform1i(this.blur.at('across'), across);
      this.device.fill();
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
  }

  /** Lay the marks over the target. */
  draw(place: (program: Program) => void, terrain: ((program: Program) => void) | null, strength = 1): void {
    const part = ease(this.fading);
    if (this.marks.length === 0 && part >= 1) return;
    const { gl } = this.device;
    place(this.program);
    terrain?.(this.program);
    gl.uniform1i(this.program.at('landOnly'), terrain ? 1 : 0);
    this.device.bind('marks', this.now.texture);
    this.device.bind('marksBefore', this.before.texture);
    gl.uniform1f(this.program.at('fade'), part);
    gl.uniform1f(this.program.at('opacity'), MARK_OPACITY * strength);
    this.device.fill();
  }

  private picture(width = WIDTH, height = HEIGHT): Picture {
    const { gl } = this.device;
    const texture = gl.createTexture();
    this.device.bind('marks', texture);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, width, height);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const framebuffer = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return { texture, framebuffer };
  }
}
