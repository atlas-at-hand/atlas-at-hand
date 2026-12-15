// Draws areas, borders, coasts, rivers and lakes from the meshes of
// src/regions. The meshes stay on the GPU: a new date uploads only the tables
// that say who holds each area.

import { detailFor, LINE_GROUPS, type LineGroup, type Mesh, type Run, VERTEX_FLOATS } from '../regions/mesh';
import type { Regions } from '../regions/regions';
import { type RegionView, tables, type Tables, waterTier } from '../regions/tables';
import { type Mark, type Move, overGlobe } from '../regions/peoples';
import type { TreatyLine } from '../regions/timeline';
import { unit } from '../regions/topology';
import type { RegionInfo } from '../regions/worker';
import { compile, type Device, type Program } from './device';
import { ease, FADE } from './fade';
import { MarkLayer } from './markLayer';
import { rgb } from './ramp';
import {
  AREA_FRAGMENT, AREA_OVERLAY_FRAGMENT, AREA_VERTEX, BLUR_FRAGMENT, DASH_FRAGMENT, DASH_VERTEX, LINE_FRAGMENT,
  LINE_OVERLAY_FRAGMENT, LINE_VERTEX, MARK_FRAGMENT, MARSH_FRAGMENT, MARSH_VERTEX, MOVE_FRAGMENT,
} from './regionShaders';
import { FULL_VERTEX } from './shaders';
import { focal, metresPerPixel, EARTH_RADIUS_M, type View } from './view';

export interface RegionScene extends RegionView {
  regions: Regions;
  treatyLines: Pick<TreatyLine, 'inks' | 'lines'>[];
  /** Peoples without a state, widest first, and their migrations. Null when that layer is off. */
  peoples: { marks: Mark[]; moves: Move[] } | null;
  /** Outline owned land at the sea, for when no other layer draws a coast. */
  coasts: boolean;
}

const PROGRAMS = {
  area: [AREA_VERTEX, AREA_FRAGMENT],
  areaOverlay: [FULL_VERTEX, AREA_OVERLAY_FRAGMENT],
  line: [LINE_VERTEX, LINE_FRAGMENT],
  lineOverlay: [FULL_VERTEX, LINE_OVERLAY_FRAGMENT],
  dash: [DASH_VERTEX, DASH_FRAGMENT],
  marsh: [MARSH_VERTEX, MARSH_FRAGMENT],
  blur: [FULL_VERTEX, BLUR_FRAGMENT],
  mark: [FULL_VERTEX, MARK_FRAGMENT],
  move: [DASH_VERTEX, MOVE_FRAGMENT],
} as const;
type Name = keyof typeof PROGRAMS;

/** Widths in CSS pixels, in the order of LINE_GROUPS. Rivers widen up to 1.7 times as the map zooms in. */
const WIDTHS: Record<LineGroup, number> = { majorRivers: 1.1, water: 0.8, borders: 1.1, coasts: 1.1 };
const OPACITY: Record<LineGroup, number> = { majorRivers: 0.95, water: 0.8, borders: 0.75, coasts: 0.75 };
const DASH = { width: 1.9, length: 6, gap: 3 };
/** Chevrons of migrations: the strip they fit in, and about how far apart they are. */
const MOVE = { width: 14, gap: 15 };
const SAMPLES = 4;
const FLOAT = 4;
const DASH_FLOATS = 2 * VERTEX_FLOATS + 8;

interface GpuMesh {
  areas: WebGLVertexArrayObject;
  fill: Pick<Mesh['fill'], 'atoms' | 'marshes' | 'lakes'>;
  lines: WebGLVertexArrayObject;
  vertices: WebGLBuffer;
  sides: WebGLBuffer;
  groups: Mesh['lines']['groups'];
}

/** Segments to draw as strips, one per instance. */
interface Strips {
  array: WebGLVertexArrayObject;
  buffer: WebGLBuffer;
  count: number;
}

interface Target {
  width: number;
  height: number;
  texture: WebGLTexture;
  /** Where the finished picture is. */
  framebuffer: WebGLFramebuffer;
  /** Where areas are drawn, with several samples per pixel for smooth edges. */
  sampled: WebGLFramebuffer | null;
  buffer: WebGLRenderbuffer | null;
}

export class RegionLayer {
  private scene: RegionScene | null = null;
  private info: RegionInfo | null = null;
  private readonly meshes = new Map<number, GpuMesh>();
  private readonly requested = new Set<number>();
  private loading = 0;
  private table: { tier: number; now: Tables; before: Uint8Array; colours: WebGLTexture; holders: WebGLTexture } | null = null;
  private fadeStart = -Infinity;
  private targets: { areas: Target; lines: Target } | null = null;
  private readonly dashes: Strips;
  private readonly moves: Strips;
  private readonly marks: MarkLayer;
  private readonly still = matchMedia('(prefers-reduced-motion: reduce)');

  static async create(device: Device, changed: () => void, failed: (error: unknown) => void): Promise<RegionLayer> {
    const names = Object.keys(PROGRAMS) as Name[];
    const built = await Promise.all(names.map((name) => compile(device.gl, PROGRAMS[name][0], PROGRAMS[name][1])));
    return new RegionLayer(device, Object.fromEntries(names.map((name, i) => [name, built[i]!])) as Record<Name, Program>, changed, failed);
  }

  private constructor(
    private readonly device: Device,
    private readonly programs: Record<Name, Program>,
    private readonly changed: () => void,
    private readonly failed: (error: unknown) => void,
  ) {
    [this.dashes, this.moves] = [this.strips(), this.strips()];
    this.marks = new MarkLayer(device, programs.blur, programs.mark);
  }

  /** True while something is loading, or a date still fades in. */
  get busy(): boolean {
    return this.loading > 0 || (this.scene !== null && (this.info === null || this.meshes.size === 0 || this.fading < 1 || this.marks.busy));
  }

  show(scene: RegionScene | null): void {
    const before = this.scene;
    this.scene = scene;
    if (!scene) return;
    if (before && before.regions !== scene.regions) throw new Error('a map keeps the regions it started with');
    if (before?.treatyLines !== scene.treatyLines) this.fillStrips(this.dashes, dashSegments(scene.treatyLines));
    if (before?.peoples !== scene.peoples) {
      this.fillStrips(this.moves, moveSegments(scene.peoples?.moves ?? []));
      this.marks.show(scene.peoples?.marks ?? [], Boolean(before?.peoples && scene.peoples) && !this.still.matches);
    }
    if (!this.info) {
      void this.wait(scene.regions.info(), (info) => {
        this.info = info;
      });
    } else if (this.table) {
      // Turning a layer on or off is no change of owner, so it does not fade.
      const same = Boolean(before?.states) === Boolean(scene.states) && Boolean(before?.water) === Boolean(scene.water);
      this.fillTables(this.table.tier, before !== null && same && !this.still.matches);
    }
    this.changed();
  }

  /** The areas and lakes, for drawing above the terrain. `terrain` binds what their shading needs, if it is on. */
  drawAreas(view: View, ratio: number, place: (program: Program) => void, terrain: ((program: Program) => void) | null): void {
    const mesh = this.ready(view, ratio);
    if (!mesh) return;
    const { gl } = this.device;
    const { area, areaOverlay, marsh } = this.programs;
    const { areas } = this.targets!;
    this.marks.paintDue();
    gl.bindFramebuffer(gl.FRAMEBUFFER, areas.sampled);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.disable(gl.BLEND);
    // Triangles on the far side of the globe turn the other way.
    gl.enable(gl.CULL_FACE);
    const use = (program: Program) => {
      place(program);
      this.device.bind('colours', this.table!.colours);
      gl.uniform1f(program.at('fade'), ease(this.fading));
      gl.bindVertexArray(mesh.areas);
    };
    const draw = (program: Program, [start, count]: Run) =>
      this.turns(view, program, () => gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, start * 4));
    use(area);
    draw(area, mesh.fill.atoms);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (this.scene!.peoples) this.marks.draw(place, terrain);
    if (this.scene!.water) {
      use(marsh);
      gl.uniform1f(marsh.at('pixelRatio'), ratio);
      for (const { kind, anchor: [lon, lat], run } of mesh.fill.marshes) {
        gl.uniform1i(marsh.at('delta'), kind === 'delta' ? 1 : 0);
        gl.uniform3fv(marsh.at('anchorAt'), unit(lon, lat));
        gl.uniform2f(marsh.at('anchorLonLat'), (lon * Math.PI) / 180, (lat * Math.PI) / 180);
        draw(marsh, run);
      }
      gl.disable(gl.BLEND);
      use(area);
      draw(area, mesh.fill.lakes);
    }
    gl.disable(gl.CULL_FACE);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, areas.sampled);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, areas.framebuffer);
    gl.blitFramebuffer(0, 0, areas.width, areas.height, 0, 0, areas.width, areas.height, gl.COLOR_BUFFER_BIT, gl.NEAREST);

    this.overlay(areaOverlay, areas, place, () => {
      terrain?.(areaOverlay);
      gl.uniform1i(areaOverlay.at('shaded'), terrain ? 1 : 0);
    });
    if (this.fading < 1 || this.marks.busy) this.changed();
  }

  /** Rivers, borders and treaty lines, for drawing above the other layers. */
  drawLines(view: View, ratio: number, place: (program: Program) => void): void {
    const mesh = this.ready(view, ratio);
    if (!mesh) return;
    const { gl } = this.device;
    const scene = this.scene!;
    const { line, lineOverlay, dash, move } = this.programs;
    const { lines } = this.targets!;
    const widen = Math.min(1.7, Math.max(1, Math.sqrt(1_900 / metresPerPixel(view))));
    gl.bindFramebuffer(gl.FRAMEBUFFER, lines.framebuffer);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendEquation(gl.MAX);
    place(line);
    this.device.bind('holders', this.table!.holders);
    gl.bindVertexArray(mesh.lines);
    LINE_GROUPS.forEach((name, channel) => {
      const [start, count] = mesh.groups[name];
      const on = name === 'coasts' ? scene.coasts && scene.states : name === 'borders' ? scene.states : scene.water;
      if (!on || count < 2) return;
      const river = name === 'majorRivers' || name === 'water';
      gl.colorMask(channel === 0, channel === 1, channel === 2, channel === 3);
      gl.uniform1f(line.at('lineWidth'), WIDTHS[name] * (river ? widen : 1) * ratio);
      this.pointLines(mesh, start);
      this.turns(view, line, () => gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count - 1));
    });
    gl.colorMask(true, true, true, true);
    gl.blendEquation(gl.FUNC_ADD);

    this.overlay(lineOverlay, lines, place, () => {
      const [river, border] = [scene.water?.river ?? '#000000', scene.states?.borders ?? '#000000'];
      const inks = LINE_GROUPS.flatMap((name) => [...rgb(name === 'borders' || name === 'coasts' ? border : river), OPACITY[name]]);
      gl.uniform4fv(lineOverlay.at('inks'), inks);
    });
    // Patterns along lines grow in whole steps of two, so they stay put on the ground while the map zooms.
    const perRadian = (focal(view.viewport) * EARTH_RADIUS_M) / view.camera.height;
    const steps = 2 ** Math.round(Math.log2(perRadian));
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.drawStrips(view, this.dashes, dash, place, () => {
      gl.uniform1f(dash.at('lineWidth'), DASH.width * ratio);
      gl.uniform2f(dash.at('pattern'), DASH.length * ratio, DASH.gap * ratio);
      gl.uniform1f(dash.at('scale'), steps * ratio);
    });
    this.drawStrips(view, this.moves, move, place, () => {
      gl.uniform1f(move.at('lineWidth'), MOVE.width * ratio);
      gl.uniform1f(move.at('pixelRatio'), ratio);
      gl.uniform1f(move.at('steps'), steps / MOVE.gap);
    });
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  }

  /** The best mesh that is there, with everything else that drawing needs. Asks for the right one if it is missing. */
  private ready(view: View, ratio: number): GpuMesh | null {
    const { scene, info } = this;
    if (!scene || !info) return null;
    const metres = metresPerPixel(view);
    const level = detailFor(metres / ratio);
    if (!this.requested.has(level)) {
      this.requested.add(level);
      void this.wait(scene.regions.mesh(level), (mesh) => this.meshes.set(level, this.upload(mesh))).then((there) => {
        // A later frame may try again.
        if (!there) this.requested.delete(level);
      });
    }
    const mesh = this.meshes.get(level) ?? [...this.meshes.values()][0];
    if (!mesh) return null;
    const tier = waterTier(metres);
    if (this.table?.tier !== tier) this.fillTables(tier, false);
    const [width, height] = [this.device.gl.drawingBufferWidth, this.device.gl.drawingBufferHeight];
    if (this.targets?.areas.width !== width || this.targets.areas.height !== height) {
      if (this.targets) Object.values(this.targets).forEach((target) => this.drop(target));
      this.targets = { areas: this.target(width, height, true), lines: this.target(width, height, false) };
    }
    return mesh;
  }

  private drawStrips(view: View, strips: Strips, program: Program, place: (program: Program) => void, set: () => void): void {
    if (strips.count === 0) return;
    const { gl } = this.device;
    place(program);
    set();
    gl.bindVertexArray(strips.array);
    this.turns(view, program, () => gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, strips.count));
  }

  private async wait<Answer>(answer: Promise<Answer>, use: (answer: Answer) => void): Promise<boolean> {
    this.loading++;
    let there = false;
    try {
      const result = await answer;
      if (!this.device.gl.isContextLost()) use(result);
      there = true;
    } catch (error) {
      this.failed(error);
    }
    this.loading--;
    this.changed();
    return there;
  }

  private get fading(): number {
    return Math.min(1, (performance.now() - this.fadeStart) / FADE);
  }

  private fillTables(tier: number, fade: boolean): void {
    const { gl } = this.device;
    const { table, scene, info } = this;
    const now = tables(info!, scene!, tier);
    const before = fade && table ? this.onScreen() : now.colours;
    const [colours, holders] = table ? [table.colours, table.holders] : [gl.createTexture(), gl.createTexture()];
    const nearest = () => {
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    };
    const both = new Uint8Array(before.length * 2);
    both.set(before);
    both.set(now.colours, before.length);
    this.device.bind('colours', colours);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, now.width, now.height * 2, 0, gl.RGBA, gl.UNSIGNED_BYTE, both);
    nearest();
    this.device.bind('holders', holders);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 2);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16I, now.width, now.height, 0, gl.RED_INTEGER, gl.SHORT, now.holders);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    nearest();
    this.table = { tier, now, before, colours, holders };
    this.fadeStart = fade ? performance.now() : -Infinity;
  }

  /** The colours as they show now, even halfway through a fade. */
  private onScreen(): Uint8Array {
    const { before, now } = this.table!;
    const part = ease(this.fading);
    if (part >= 1) return now.colours;
    const mixed = new Uint8Array(before.length);
    for (let i = 0; i < mixed.length; i++) mixed[i] = before[i]! + (now.colours[i]! - before[i]!) * part + 0.5;
    return mixed;
  }

  /** Draw once, and on a flat map again a turn away, for the part of the world past 180 degrees. */
  private turns(view: View, program: Program, draw: () => void): void {
    const { gl } = this.device;
    const { lon } = view.camera;
    const turns = view.projection === 'flat' && lon !== 0 ? [0, Math.sign(lon)] : [0];
    for (const turn of turns) {
      gl.uniform1f(program.at('turn'), turn * 2 * Math.PI);
      draw();
    }
  }

  /** Lay a finished picture over the map. */
  private overlay(program: Program, target: Target, place: (program: Program) => void, set: () => void): void {
    const { gl } = this.device;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    place(program);
    this.device.bind('drawn', target.texture);
    set();
    this.device.fill();
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  }

  private upload(mesh: Mesh): GpuMesh {
    const { gl } = this.device;
    const buffer = (target: number, data: ArrayBufferView) => {
      const made = gl.createBuffer();
      gl.bindBuffer(target, made);
      gl.bufferData(target, data, gl.STATIC_DRAW);
      return made;
    };
    const areas = gl.createVertexArray();
    gl.bindVertexArray(areas);
    buffer(gl.ARRAY_BUFFER, mesh.fill.vertices);
    this.pointVertex(0, 0, VERTEX_FLOATS * FLOAT);
    buffer(gl.ARRAY_BUFFER, mesh.fill.shapes);
    gl.enableVertexAttribArray(2);
    gl.vertexAttribIPointer(2, 1, gl.UNSIGNED_SHORT, 0, 0);
    buffer(gl.ELEMENT_ARRAY_BUFFER, mesh.fill.indices);
    const lines = gl.createVertexArray();
    gl.bindVertexArray(lines);
    for (const location of [0, 1, 2, 3, 4]) {
      gl.enableVertexAttribArray(location);
      gl.vertexAttribDivisor(location, 1);
    }
    const vertices = buffer(gl.ARRAY_BUFFER, mesh.lines.vertices);
    const sides = buffer(gl.ARRAY_BUFFER, mesh.lines.sides);
    gl.bindVertexArray(null);
    const { atoms, marshes, lakes } = mesh.fill;
    return { areas, fill: { atoms, marshes, lakes }, lines, vertices, sides, groups: mesh.lines.groups };
  }

  /** A vertex's point and its longitude and latitude, at two locations in turn. */
  private pointVertex(location: number, offset: number, stride: number): void {
    const { gl } = this.device;
    gl.enableVertexAttribArray(location);
    gl.vertexAttribPointer(location, 3, gl.FLOAT, false, stride, offset);
    gl.enableVertexAttribArray(location + 1);
    gl.vertexAttribPointer(location + 1, 2, gl.FLOAT, false, stride, offset + 3 * FLOAT);
  }

  /** Segments run from each vertex to the next, so both ends read the same buffer, one vertex apart. */
  private pointLines(mesh: GpuMesh, start: number): void {
    const { gl } = this.device;
    const stride = VERTEX_FLOATS * FLOAT;
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.vertices);
    this.pointVertex(0, start * stride, stride);
    this.pointVertex(2, (start + 1) * stride, stride);
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.sides);
    gl.vertexAttribIPointer(4, 2, gl.UNSIGNED_SHORT, 0, start * 4);
  }

  private strips(): Strips {
    const { gl } = this.device;
    const [array, buffer] = [gl.createVertexArray(), gl.createBuffer()];
    gl.bindVertexArray(array);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    const stride = DASH_FLOATS * FLOAT;
    this.pointVertex(0, 0, stride);
    this.pointVertex(2, VERTEX_FLOATS * FLOAT, stride);
    let offset = 2 * VERTEX_FLOATS * FLOAT;
    for (const [location, size] of [[4, 2], [5, 3], [6, 3]] as const) {
      gl.enableVertexAttribArray(location);
      gl.vertexAttribPointer(location, size, gl.FLOAT, false, stride, offset);
      offset += size * FLOAT;
    }
    for (let location = 0; location <= 6; location++) gl.vertexAttribDivisor(location, 1);
    gl.bindVertexArray(null);
    return { array, buffer, count: 0 };
  }

  private fillStrips(strips: Strips, numbers: Float32Array): void {
    const { gl } = this.device;
    gl.bindBuffer(gl.ARRAY_BUFFER, strips.buffer);
    gl.bufferData(gl.ARRAY_BUFFER, numbers, gl.DYNAMIC_DRAW);
    strips.count = numbers.length / DASH_FLOATS;
  }

  private target(width: number, height: number, sampled: boolean): Target {
    const { gl } = this.device;
    const texture = gl.createTexture();
    this.device.bind('drawn', texture);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, width, height);
    const framebuffer = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0);
    if (!sampled) return { width, height, texture, framebuffer, sampled: null, buffer: null };
    const many = gl.createFramebuffer();
    const buffer = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, buffer);
    gl.renderbufferStorageMultisample(gl.RENDERBUFFER, SAMPLES, gl.RGBA8, width, height);
    gl.bindFramebuffer(gl.FRAMEBUFFER, many);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, buffer);
    return { width, height, texture, framebuffer, sampled: many, buffer };
  }

  private drop({ texture, framebuffer, sampled, buffer }: Target): void {
    const { gl } = this.device;
    gl.deleteTexture(texture);
    gl.deleteFramebuffer(framebuffer);
    gl.deleteFramebuffer(sampled);
    gl.deleteRenderbuffer(buffer);
  }
}

const RAD = Math.PI / 180;

/** Lines as segments: both ends, their distance along the line in radians, and two inks. */
function segments(line: readonly [number, number][], inks: number[]): number[] {
  const numbers: number[] = [];
  let distance = 0;
  for (let i = 1; i < line.length; i++) {
    const [a, b] = [line[i - 1]!, line[i]!];
    const [u, v] = [unit(...a), unit(...b)];
    const next = distance + Math.hypot(u[0] - v[0], u[1] - v[1], u[2] - v[2]);
    // The flat map shows longitudes from -180 to 180, and a turn more on one side.
    const turn = Math.floor((a[0] + 180) / 360) * 360;
    numbers.push(...u, (a[0] - turn) * RAD, a[1] * RAD, ...v, (b[0] - turn) * RAD, b[1] * RAD, distance, next, ...inks);
    distance = next;
  }
  return numbers;
}

/** Treaty lines, straight in longitude and latitude, cut to at most a degree. */
export function dashSegments(treatyLines: RegionScene['treatyLines']): Float32Array {
  return new Float32Array(treatyLines.flatMap(({ inks, lines }) =>
    lines.flatMap((line) => {
      const cut = line.slice(0, 1);
      for (let i = 1; i < line.length; i++) {
        const [a, b] = [line[i - 1]!, line[i]!];
        const parts = Math.max(1, Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1]))));
        for (let k = 1; k <= parts; k++) cut.push([a[0] + ((b[0] - a[0]) * k) / parts, a[1] + ((b[1] - a[1]) * k) / parts]);
      }
      return segments(cut, inks.flatMap((ink) => rgb(ink)));
    })));
}

/** Migrations, along the shortest way over the globe. */
export function moveSegments(moves: readonly Move[]): Float32Array {
  return new Float32Array(moves.flatMap(({ people, path }) => segments(overGlobe(path), [...rgb(people.ink), ...rgb(people.ink)])));
}
