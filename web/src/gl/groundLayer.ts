// The ground a war's step marks: areas filled with hatching or a colour, the lines
// around them, and fronts. Areas made of modern regions take their triangles and
// edges from the regions' mesh. Up to four areas share one pass, one channel each.

import { type Mesh, ringTriangles, type Run, VERTEX_FLOATS } from '../regions/mesh';
import { outlineOf, trianglesOf } from '../regions/ground';
import { unwrap } from '../regions/peoples';
import type { Ground } from '../wars/wars';
import type { Device, Program } from './device';
import { ease } from './fade';
import { rgb } from './ramp';
import { pointVertex, segments, Strips, turns } from './strips';
import { project, type View } from './view';

/** What a step marks, the first at the bottom, and the place its patterns hang on. */
export interface StepGround {
  grounds: Ground[];
  anchor: { lat: number; lon: number };
}

const CHANNELS = 4;
const FLOAT = 4;
const RAD = Math.PI / 180;
/** New ground fades in over this many milliseconds. */
const APPEAR = 500;

/** Triangles in a vertex array of their own, with a run of indices per ground. */
interface Pieces {
  array: WebGLVertexArrayObject;
  indices: WebGLBuffer;
  /** Null where the array reads the mesh's own vertices. */
  vertices: WebGLBuffer | null;
  runs: Run[];
}

export class GroundLayer {
  private ground: StepGround | null = null;
  private since = -Infinity;
  /** What was made for the ground, and from which mesh and its buffer of vertices. */
  private made: { ground: StepGround; mesh: Mesh; source: WebGLBuffer; regions: Pieces; rings: Pieces } | null = null;
  private readonly strokes: Strips;
  private readonly still = matchMedia('(prefers-reduced-motion: reduce)');

  constructor(
    private readonly device: Device,
    private readonly programs: { ground: Program; pattern: Program; stroke: Program },
  ) {
    this.strokes = new Strips(device.gl);
  }

  get busy(): boolean {
    return this.ground !== null && this.appearing < 1;
  }

  private get appearing(): number {
    return Math.min(1, (performance.now() - this.since) / APPEAR);
  }

  show(ground: StepGround | null): void {
    if (ground === this.ground) return;
    this.ground = ground;
    this.since = this.still.matches ? -Infinity : performance.now();
  }

  /**
   * Draw over the map. `channels` clears and binds the target that the grounds are drawn into,
   * and `resolve` makes it the `drawn` texture and binds the screen again.
   */
  draw(
    view: View,
    ratio: number,
    perRadian: number,
    place: (program: Program) => void,
    { mesh, vertices }: { mesh: Mesh; vertices: WebGLBuffer },
    target: { channels: () => void; resolve: () => void },
  ): void {
    const { ground } = this;
    if (!ground || ground.grounds.length === 0) return;
    if (this.made?.ground !== ground || this.made.mesh !== mesh || this.made.source !== vertices) this.make(ground, mesh, vertices);
    const { gl } = this.device;
    const { ground: shape, pattern, stroke } = this.programs;
    const { regions, rings } = this.made!;
    const appear = ease(this.appearing);
    const anchor = project(view, ground.anchor);
    for (let first = 0; first < ground.grounds.length; first += CHANNELS) {
      const group = ground.grounds.slice(first, first + CHANNELS);
      if (group.every((_, i) => regions.runs[first + i]![1] + rings.runs[first + i]![1] === 0)) continue;
      target.channels();
      gl.disable(gl.BLEND);
      gl.enable(gl.CULL_FACE);
      place(shape);
      for (const { array, runs } of [regions, rings]) {
        gl.bindVertexArray(array);
        group.forEach((_, i) => {
          const [start, count] = runs[first + i]!;
          if (count === 0) return;
          gl.colorMask(i === 0, i === 1, i === 2, i === 3);
          turns(gl, view, shape, () => gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, start * FLOAT));
        });
      }
      gl.colorMask(true, true, true, true);
      gl.disable(gl.CULL_FACE);
      target.resolve();
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      place(pattern);
      const fills = Array.from({ length: CHANNELS }, (_, i) => group[i]?.pattern.fill ?? null);
      gl.uniform4fv(pattern.at('inks'), fills.flatMap((fill) => (fill ? [...rgb(fill.colour), fill.opacity] : [0, 0, 0, 0])));
      // An angle turns the stripes clockwise from upright, as in SVG.
      gl.uniform4fv(pattern.at('stripes'), fills.flatMap((fill) =>
        fill ? [Math.cos(fill.angle * RAD), -Math.sin(fill.angle * RAD), fill.width, fill.gap] : [1, 0, 0, 0]));
      gl.uniform1iv(pattern.at('crossed'), fills.map((fill) => (fill?.crossed ? 1 : 0)));
      gl.uniform1f(pattern.at('pixelRatio'), ratio);
      gl.uniform2f(pattern.at('origin'), (anchor?.x ?? 0) * ratio, (view.viewport.height - (anchor?.y ?? 0)) * ratio);
      gl.uniform1f(pattern.at('appear'), appear);
      this.device.fill();
    }
    if (!this.strokes.empty) {
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      place(stroke);
      gl.uniform1f(stroke.at('pixelRatio'), ratio);
      gl.uniform1f(stroke.at('scale'), perRadian * ratio);
      gl.uniform1f(stroke.at('appear'), appear);
      this.strokes.draw(view, stroke);
    }
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  }

  private make(ground: StepGround, mesh: Mesh, vertices: WebGLBuffer): void {
    if (this.made) [this.made.regions, this.made.rings].forEach((pieces) => this.drop(pieces));
    const sets = ground.grounds.map(({ atoms }) => new Set(atoms));
    // Rings are drawn without a jump at 180 degrees, like the marshes and the peoples' outlines.
    const rings = ground.grounds.map((g) => g.rings.map((ring) => unwrap(ring)));
    const lines: number[] = [];
    ground.grounds.forEach(({ lines: fronts, pattern: { edge } }, i) => {
      const numbers = [...rgb(edge.colour), edge.width, ...(edge.dash ?? [0, 0])];
      const outline = sets[i]!.size > 0 ? outlineOf(mesh, sets[i]!) : [];
      const degrees = outline.map((line) => line.map(([lon, lat]): [number, number] => [lon / RAD, lat / RAD]));
      for (const line of [...degrees, ...rings[i]!, ...fronts.map((front) => unwrap(front))]) {
        for (const number of segments(line, numbers)) lines.push(number);
      }
    });
    this.strokes.fill(lines);
    const own = rings.map((list) => ringTriangles(list));
    this.made = {
      ground,
      mesh,
      source: vertices,
      regions: this.pieces(vertices, sets.map((set) => (set.size > 0 ? trianglesOf(mesh, set) : []))),
      rings: this.ringPieces(own),
    };
  }

  private ringPieces(own: { vertices: Float32Array; indices: number[] }[]): Pieces {
    const { gl } = this.device;
    const vertices = gl.createBuffer();
    const all = new Float32Array(own.reduce((sum, one) => sum + one.vertices.length, 0));
    let offset = 0;
    const lists = own.map((one) => {
      const base = offset / VERTEX_FLOATS;
      all.set(one.vertices, offset);
      offset += one.vertices.length;
      return one.indices.map((index) => index + base);
    });
    gl.bindBuffer(gl.ARRAY_BUFFER, vertices);
    gl.bufferData(gl.ARRAY_BUFFER, all, gl.STATIC_DRAW);
    return { ...this.pieces(vertices, lists), vertices };
  }

  private pieces(vertices: WebGLBuffer, lists: number[][]): Pieces {
    const { gl } = this.device;
    const [array, indices] = [gl.createVertexArray(), gl.createBuffer()];
    gl.bindVertexArray(array);
    gl.bindBuffer(gl.ARRAY_BUFFER, vertices);
    pointVertex(gl, 0, 0, VERTEX_FLOATS * FLOAT);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, indices);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, Uint32Array.from(lists.flat()), gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    let start = 0;
    const runs = lists.map((list): Run => {
      start += list.length;
      return [start - list.length, list.length];
    });
    return { array, indices, vertices: null, runs };
  }

  private drop({ array, indices, vertices }: Pieces): void {
    const { gl } = this.device;
    gl.deleteVertexArray(array);
    gl.deleteBuffer(indices);
    gl.deleteBuffer(vertices);
  }
}
