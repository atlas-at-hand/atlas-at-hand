// Draws areas, borders, coasts, rivers, lakes and the ground of a war's step from the meshes of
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
import { GroundLayer, type StepGround } from './groundLayer';
import { MarkLayer } from './markLayer';
import { PHONE } from './phone';
import { rgb } from './ramp';
import {
  AREA_FRAGMENT, AREA_OVERLAY_FRAGMENT, AREA_VERTEX, BLUR_FRAGMENT, DASH_FRAGMENT, DASH_VERTEX, GROUND_FRAGMENT,
  GROUND_VERTEX, LINE_FRAGMENT, LINE_OVERLAY_FRAGMENT, LINE_VERTEX, MARK_FRAGMENT, MARSH_FRAGMENT, MARSH_VERTEX,
  MOVE_FRAGMENT, PATTERN_FRAGMENT, STROKE_FRAGMENT, STROKE_VERTEX,
} from './regionShaders';
import { FULL_VERTEX } from './shaders';
import { cutStraight, pointVertex, segments, Strips, turns } from './strips';
import { focal, metresPerPixel, EARTH_RADIUS_M, type View } from './view';

export interface RegionScene extends RegionView {
  regions: Regions;
  treatyLines: Pick<TreatyLine, 'inks' | 'lines'>[];
  /** Peoples without a state, widest first, and their migrations. Null when that layer is off. */
  peoples: { marks: Mark[]; moves: Move[] } | null;
  /** Outline owned land at the sea, for when no other layer draws a coast. */
  coasts: boolean;
  /** Over the landscape, which then shows through the colours of the states. */
  natural: boolean;
  /** In dark mode, with dark colours for states and peoples. */
  dark: boolean;
  /** What the step of a war marks, above the rest. */
  ground: StepGround | null;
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
  ground: [GROUND_VERTEX, GROUND_FRAGMENT],
  pattern: [FULL_VERTEX, PATTERN_FRAGMENT],
  stroke: [STROKE_VERTEX, STROKE_FRAGMENT],
} as const;
type Name = keyof typeof PROGRAMS;

/** Widths in CSS pixels, in the order of LINE_GROUPS. Rivers widen up to 1.7 times as the map zooms in. */
const WIDTHS: Record<LineGroup, number> = { majorRivers: 1.1, water: 0.8, borders: 1.1, coasts: 1.1 };
const OPACITY: Record<LineGroup, number> = { majorRivers: 0.95, water: 0.8, borders: 0.75, coasts: 0.75 };
/** States over the landscape: how strong their colours are, and borders that show on dark ground. */
const VEIL = { strength: 0.45, marks: 1, border: '#fff3d1' };
/** Dark colours need more strength to show on ground that is dark itself. */
const DARK_VEIL = { ...VEIL, strength: 0.6, marks: 1.2 };
const DASH = { width: 1.9, length: 6, gap: 3 };
/** Chevrons of migrations: the strip they fit in, and about how far apart they are. */
const MOVE = { width: 14, gap: 15 };
/** Samples per pixel for smooth edges. Their buffer is allocated in full, so a phone takes fewer. */
const SAMPLES = PHONE ? 2 : 4;
const FLOAT = 4;

interface GpuMesh {
  areas: WebGLVertexArrayObject;
  areaVertices: WebGLBuffer;
  lines: WebGLVertexArrayObject;
  vertices: WebGLBuffer;
  sides: WebGLBuffer;
  /** Every buffer, for dropping the mesh. */
  buffers: WebGLBuffer[];
  /** The numbers it was made from, which the release's regions keep anyway. */
  mesh: Mesh;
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
  private readonly ground: GroundLayer;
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
    [this.dashes, this.moves] = [new Strips(device.gl), new Strips(device.gl)];
    this.marks = new MarkLayer(device, programs.blur, programs.mark);
    this.ground = new GroundLayer(device, programs);
  }

  /** True while something is loading, or a date still fades in. */
  get busy(): boolean {
    return this.loading > 0 || (this.scene !== null && (this.info === null || this.meshes.size === 0 || this.fading < 1 || this.marks.busy || this.ground.busy));
  }

  show(scene: RegionScene | null): void {
    const before = this.scene;
    this.scene = scene;
    if (!scene) return;
    if (before && before.regions !== scene.regions) throw new Error('a map keeps the regions it started with');
    if (before?.treatyLines !== scene.treatyLines) this.dashes.fill(dashSegments(scene.treatyLines));
    this.ground.show(scene.ground);
    if (before?.peoples !== scene.peoples) {
      this.moves.fill(moveSegments(scene.peoples?.moves ?? []));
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

  /** The areas and lakes, for drawing above the terrain. `terrain` binds what their shading needs, if it is on.
   *  States and peoples show with a part `quiet` of their strength. */
  drawAreas(view: View, ratio: number, place: (program: Program) => void, terrain: ((program: Program) => void) | null, quiet = 1): void {
    const mesh = this.ready(view, ratio);
    if (!mesh) return;
    const { gl } = this.device;
    const { area, areaOverlay, marsh } = this.programs;
    const { areas } = this.targets!;
    const veil = this.scene!.dark ? DARK_VEIL : VEIL;
    this.marks.paintDue();
    this.clearAreas();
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
      turns(gl, view, program, () => gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, start * 4));
    use(area);
    gl.uniform1f(area.at('strength'), (this.scene!.natural ? veil.strength : 1) * quiet);
    draw(area, mesh.mesh.fill.atoms);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (this.scene!.peoples) this.marks.draw(place, terrain, (this.scene!.natural ? veil.marks : 1) * quiet);
    if (this.scene!.water) {
      use(marsh);
      gl.uniform1f(marsh.at('pixelRatio'), ratio);
      for (const { kind, anchor: [lon, lat], run } of mesh.mesh.fill.marshes) {
        gl.uniform1i(marsh.at('delta'), kind === 'delta' ? 1 : 0);
        gl.uniform3fv(marsh.at('anchorAt'), unit(lon, lat));
        gl.uniform2f(marsh.at('anchorLonLat'), (lon * Math.PI) / 180, (lat * Math.PI) / 180);
        draw(marsh, run);
      }
      gl.disable(gl.BLEND);
      use(area);
      gl.uniform1f(area.at('strength'), 1);
      draw(area, mesh.mesh.fill.lakes);
    }
    gl.disable(gl.CULL_FACE);
    this.resolveAreas();

    this.overlay(areaOverlay, areas, place, () => {
      terrain?.(areaOverlay);
      gl.uniform1i(areaOverlay.at('shaded'), terrain ? 1 : 0);
      gl.uniform1i(areaOverlay.at('natural'), terrain && this.scene!.natural ? 1 : 0);
      gl.uniform3fv(areaOverlay.at('lakeInk'), rgb(this.scene!.water?.lake ?? '#000000'));
    });
    if (this.fading < 1 || this.marks.busy || this.ground.busy) this.changed();
  }

  /** Rivers, borders and treaty lines, for drawing above the other layers. */
  drawLines(view: View, ratio: number, place: (program: Program) => void, quiet = 1): void {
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
      const [start, count] = mesh.mesh.lines.groups[name];
      const on = name === 'coasts' ? scene.coasts && scene.states : name === 'borders' ? scene.states : scene.water;
      if (!on || count < 2) return;
      const river = name === 'majorRivers' || name === 'water';
      gl.colorMask(channel === 0, channel === 1, channel === 2, channel === 3);
      gl.uniform1f(line.at('lineWidth'), WIDTHS[name] * (river ? widen : 1) * ratio);
      this.pointLines(mesh, start);
      turns(gl, view, line, () => gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count - 1));
    });
    gl.colorMask(true, true, true, true);
    gl.blendEquation(gl.FUNC_ADD);

    this.overlay(lineOverlay, lines, place, () => {
      const [river, border] = [scene.water?.river ?? '#000000', scene.natural || scene.dark ? VEIL.border : (scene.states?.borders ?? '#000000')];
      const inks = LINE_GROUPS.flatMap((name) => [...rgb(name === 'borders' || name === 'coasts' ? border : river), OPACITY[name] * quiet]);
      gl.uniform4fv(lineOverlay.at('inks'), inks);
    });
    // Patterns along lines grow in whole steps of two, so they stay put on the ground while the map zooms.
    const perRadian = (focal(view.viewport) * EARTH_RADIUS_M) / view.camera.height;
    const steps = 2 ** Math.round(Math.log2(perRadian));
    const target = this.targets!.areas;
    this.ground.draw(view, ratio, steps, place, { mesh: mesh.mesh, vertices: mesh.areaVertices }, {
      channels: () => this.clearAreas(),
      resolve: () => {
        this.resolveAreas();
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        this.device.bind('drawn', target.texture);
      },
    });
    gl.enable(gl.BLEND);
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
      gl.uniform3fv(move.at('edgeInk'), rgb(scene.dark ? '#11161c' : '#ffffff'));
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
    // Once the level in use is there, the others go. The release's regions keep their numbers, so going back is quick.
    if (this.meshes.has(level) && this.meshes.size > 1) {
      for (const [other, unused] of this.meshes) {
        if (other === level) continue;
        this.dropMesh(unused);
        this.meshes.delete(other);
        this.requested.delete(other);
      }
    }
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
    if (strips.empty) return;
    place(program);
    set();
    strips.draw(view, program);
  }

  /** Start drawing areas with smooth edges. */
  private clearAreas(): void {
    const { gl } = this.device;
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.targets!.areas.sampled);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
  }

  /** Average the samples into the texture. */
  private resolveAreas(): void {
    const { gl } = this.device;
    const { sampled, framebuffer, width, height } = this.targets!.areas;
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, sampled);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, framebuffer);
    gl.blitFramebuffer(0, 0, width, height, 0, 0, width, height, gl.COLOR_BUFFER_BIT, gl.NEAREST);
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
    const buffers: WebGLBuffer[] = [];
    const buffer = (target: number, data: ArrayBufferView) => {
      const made = gl.createBuffer();
      gl.bindBuffer(target, made);
      gl.bufferData(target, data, gl.STATIC_DRAW);
      buffers.push(made);
      return made;
    };
    const areas = gl.createVertexArray();
    gl.bindVertexArray(areas);
    const areaVertices = buffer(gl.ARRAY_BUFFER, mesh.fill.vertices);
    pointVertex(gl, 0, 0, VERTEX_FLOATS * FLOAT);
    // Four bytes each: ANGLE would copy attributes of two bytes into four anyway, and keep both.
    buffer(gl.ARRAY_BUFFER, new Uint32Array(mesh.fill.shapes));
    gl.enableVertexAttribArray(1);
    gl.vertexAttribIPointer(1, 1, gl.UNSIGNED_INT, 0, 0);
    buffer(gl.ELEMENT_ARRAY_BUFFER, mesh.fill.indices);
    const lines = gl.createVertexArray();
    gl.bindVertexArray(lines);
    for (const location of [0, 1, 2]) {
      gl.enableVertexAttribArray(location);
      gl.vertexAttribDivisor(location, 1);
    }
    const vertices = buffer(gl.ARRAY_BUFFER, mesh.lines.vertices);
    const sides = buffer(gl.ARRAY_BUFFER, mesh.lines.sides);
    gl.bindVertexArray(null);
    return { areas, areaVertices, lines, vertices, sides, buffers, mesh };
  }

  private dropMesh({ areas, lines, buffers }: GpuMesh): void {
    const { gl } = this.device;
    gl.deleteVertexArray(areas);
    gl.deleteVertexArray(lines);
    for (const buffer of buffers) gl.deleteBuffer(buffer);
  }

  /** Segments run from each vertex to the next, so both ends read the same buffer, one vertex apart. */
  private pointLines(mesh: GpuMesh, start: number): void {
    const { gl } = this.device;
    const stride = VERTEX_FLOATS * FLOAT;
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.vertices);
    pointVertex(gl, 0, start * stride, stride);
    pointVertex(gl, 1, (start + 1) * stride, stride);
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.sides);
    gl.vertexAttribIPointer(2, 2, gl.UNSIGNED_SHORT, 0, start * 4);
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

/** Treaty lines, straight in longitude and latitude. */
export function dashSegments(treatyLines: RegionScene['treatyLines']): number[] {
  return treatyLines.flatMap(({ inks, lines }) =>
    lines.flatMap((line) => segments(cutStraight(line), inks.flatMap((ink) => rgb(ink)))));
}

/** Migrations, along the shortest way over the globe. In place of a second ink comes whether they are inferred. */
export function moveSegments(moves: readonly Move[]): number[] {
  return moves.flatMap(({ people, path, inferred }) => segments(overGlobe(path), [...rgb(people.ink), inferred ? 1 : 0, 0, 0]));
}
