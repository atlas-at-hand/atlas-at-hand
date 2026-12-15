// Lines drawn as strips of pixels, one segment per instance, and what they share
// with the other things drawn from vertices.

import { VERTEX_FLOATS } from '../regions/mesh';
import { unit } from '../regions/topology';
import type { Program } from './device';
import type { View } from './view';

const FLOAT = 4;
/** Both ends, their distance along the line in radians, and two threes of numbers: inks, or an ink and a stroke. */
const SEGMENT_FLOATS = 2 * VERTEX_FLOATS + 8;
const RAD = Math.PI / 180;

/** Draw once, and on a flat map again a turn away, for the part of the world past 180 degrees. */
export function turns(gl: WebGL2RenderingContext, view: View, program: Program, draw: () => void): void {
  const { lon } = view.camera;
  const turns = view.projection === 'flat' && lon !== 0 ? [0, Math.sign(lon)] : [0];
  for (const turn of turns) {
    gl.uniform1f(program.at('turn'), turn * 2 * Math.PI);
    draw();
  }
}

/** A vertex's point and its longitude and latitude, at two locations in turn. */
export function pointVertex(gl: WebGL2RenderingContext, location: number, offset: number, stride: number): void {
  gl.enableVertexAttribArray(location);
  gl.vertexAttribPointer(location, 3, gl.FLOAT, false, stride, offset);
  gl.enableVertexAttribArray(location + 1);
  gl.vertexAttribPointer(location + 1, 2, gl.FLOAT, false, stride, offset + 3 * FLOAT);
}

export class Strips {
  private readonly array: WebGLVertexArrayObject;
  private readonly buffer: WebGLBuffer;
  private count = 0;

  constructor(private readonly gl: WebGL2RenderingContext) {
    [this.array, this.buffer] = [gl.createVertexArray(), gl.createBuffer()];
    gl.bindVertexArray(this.array);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer);
    const stride = SEGMENT_FLOATS * FLOAT;
    pointVertex(gl, 0, 0, stride);
    pointVertex(gl, 2, VERTEX_FLOATS * FLOAT, stride);
    let offset = 2 * VERTEX_FLOATS * FLOAT;
    for (const [location, size] of [[4, 2], [5, 3], [6, 3]] as const) {
      gl.enableVertexAttribArray(location);
      gl.vertexAttribPointer(location, size, gl.FLOAT, false, stride, offset);
      offset += size * FLOAT;
    }
    for (let location = 0; location <= 6; location++) gl.vertexAttribDivisor(location, 1);
    gl.bindVertexArray(null);
  }

  get empty(): boolean {
    return this.count === 0;
  }

  fill(segments: number[]): void {
    const { gl } = this;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(segments), gl.DYNAMIC_DRAW);
    this.count = segments.length / SEGMENT_FLOATS;
  }

  /** The program is in use, with its uniforms set. */
  draw(view: View, program: Program): void {
    const { gl } = this;
    gl.bindVertexArray(this.array);
    turns(gl, view, program, () => gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, this.count));
  }
}

/** A line of degrees as segments, with six numbers more for each. */
export function segments(line: readonly (readonly [number, number])[], numbers: readonly number[]): number[] {
  const out: number[] = [];
  let distance = 0;
  for (let i = 1; i < line.length; i++) {
    const [a, b] = [line[i - 1]!, line[i]!];
    const [u, v] = [unit(...a), unit(...b)];
    const next = distance + Math.hypot(u[0] - v[0], u[1] - v[1], u[2] - v[2]);
    // The flat map shows longitudes from -180 to 180, and a turn more on one side.
    const turn = Math.floor((a[0] + 180) / 360) * 360;
    out.push(...u, (a[0] - turn) * RAD, a[1] * RAD, ...v, (b[0] - turn) * RAD, b[1] * RAD, distance, next, ...numbers);
    distance = next;
  }
  return out;
}

/** A line that is straight in longitude and latitude, cut to at most a degree. */
export function cutStraight(line: readonly [number, number][]): [number, number][] {
  const cut = line.slice(0, 1);
  for (let i = 1; i < line.length; i++) {
    const [a, b] = [line[i - 1]!, line[i]!];
    const parts = Math.max(1, Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1]))));
    for (let k = 1; k <= parts; k++) cut.push([a[0] + ((b[0] - a[0]) * k) / parts, a[1] + ((b[1] - a[1]) * k) / parts]);
  }
  return cut;
}
