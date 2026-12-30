// The ground of a battle over the map. It is drawn into a picture larger than the map, which is copied while the map
// moves, stretched while it zooms, and drawn again once it rests.

import type { GlobeMap } from '../../gl/map';
import { pixelRatio, projector, type View } from '../../gl/view';
import { snowAt } from '../happenings';
import type { Player } from '../player';
import { drawField, drawLabels, labelsOf } from './drawField';
import { type Field, isThere, toLonLat, toMetres } from './field';
import { type Affine, Pen } from './pen';

/** Pixels that the picture reaches beyond the map on each side. */
const MARGIN = 140;
/** The field shows from this size on the screen, in pixels, and wholly from the second. */
const [FIRST, WHOLE] = [70, 220];
/** Part of the field's width over which it goes into the landscape around it. */
const EDGE = 0.07;

export class FieldLayer {
  private readonly context: CanvasRenderingContext2D;
  private readonly picture = document.createElement('canvas');
  private readonly stops: (() => void)[];
  private view: View | null = null;
  /** How the picture was drawn, and what was there then. */
  private drawn: { affine: Affine; there: string; width: number; height: number; quick: boolean } | null = null;
  private timer = 0;

  constructor(private readonly canvas: HTMLCanvasElement, private readonly map: GlobeMap, private readonly player: Player, private readonly field: Field, private readonly relief: ImageBitmap | null) {
    this.context = canvas.getContext('2d')!;
    this.stops = [
      map.follow((view) => {
        this.view = view;
        this.show();
      }),
      player.subscribe(() => this.there() !== this.drawn?.there && this.show()),
    ];
  }

  destroy(): void {
    window.clearTimeout(this.timer);
    this.stops.forEach((stop) => stop());
    this.context.setTransform(1, 0, 0, 1, 0, 0);
    this.context.clearRect(0, 0, this.canvas.width, this.canvas.height);
    // Safari holds on to the memory of a canvas until it is small.
    this.picture.width = this.picture.height = 0;
  }

  /** Whether snow lies now, and which of the features that come or go are there. */
  private there(): string {
    return `${this.snow ? 'snow ' : ''}${this.features()}`;
  }

  private get snow(): boolean {
    return snowAt(this.player.happening, this.player.minute) !== null;
  }

  private features(): string {
    return this.field.features.filter(({ from, until }) => from !== undefined || until !== undefined).map((one) => Number(isThere(one, this.player.minute))).join('');
  }

  /** From the field's metres to the map's pixels, exact around the middle of the map. */
  private affineOf(view: View): Affine | null {
    const { center, box } = this.field;
    const at = projector(view);
    const here = toMetres(center, view.camera);
    // On the field, or at its nearest edge.
    const [x, y] = [0, 1].map((i) => Math.min(box[1][i]!, Math.max(box[0][i]!, here[i]!))) as [number, number];
    const step = Math.max(10, view.camera.height / 20);
    // Beside a 3D city the camera and the people stand at the height of its ground, as at Otumba near Teotihuacan.
    const altitude = this.map.groundAt(view.camera);
    const [spot, east, north] = [[x, y], [x + step, y], [x, y + step]].map(([px, py]) => at({ ...toLonLat(center, px!, py!), altitude }));
    if (!spot || !east || !north) return null;
    const [a, b, c, d] = [(east.x - spot.x) / step, (east.y - spot.y) / step, (north.x - spot.x) / step, (north.y - spot.y) / step];
    return [a, b, c, d, spot.x - a * x - c * y, spot.y - b * x - d * y];
  }

  private show(): void {
    const { canvas, context, view, field } = this;
    if (!view) return;
    const { width, height } = view.viewport;
    const ratio = pixelRatio();
    if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) {
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
    }
    context.setTransform(1, 0, 0, 1, 0, 0);
    context.clearRect(0, 0, canvas.width, canvas.height);
    const affine = this.affineOf(view);
    if (!affine) return;
    const size = Math.hypot(affine[0], affine[1]) * (field.box[1][0] - field.box[0][0]);
    if (size < FIRST) return;
    const [[x0, y1], [x1, y0]] = field.box.map(([x, y]) => [affine[0] * x + affine[2] * y + affine[4], affine[1] * x + affine[3] * y + affine[5]]) as [[number, number], [number, number]];
    if (x1 < 0 || y1 < 0 || x0 > width || y0 > height) return;

    window.clearTimeout(this.timer);
    const there = this.there();
    const old = this.drawn;
    const zoomed = old ? Math.hypot(affine[0], affine[1]) / Math.hypot(old.affine[0], old.affine[1]) : 0;
    if (!old || old.there !== there || old.width !== width || old.height !== height || zoomed < 0.4 || zoomed > 2.5) this.draw(affine, there, width, height);
    else if (old.quick || Math.abs(zoomed - 1) > 1e-4 || !this.covers(affine, width, height)) {
      if (Math.abs(zoomed - 1) <= 1e-4 && !this.covers(affine, width, height)) this.draw(affine, there, width, height);
      else this.timer = window.setTimeout(() => {
        this.drawn = null;
        this.show();
      }, 140);
    }
    // From the picture's pixels back to the field, and on to the map's.
    const { affine: from } = this.drawn!;
    const part = affine[0] / from[0];
    const tall = affine[3] / from[3];
    context.globalAlpha = Math.min(1, (size - FIRST) / (WHOLE - FIRST));
    context.setTransform(ratio * part, 0, 0, ratio * tall, ratio * (affine[4] - from[4] * part), ratio * (affine[5] - from[5] * tall));
    context.drawImage(this.picture, 0, 0, width + 2 * MARGIN, height + 2 * MARGIN);
    context.globalAlpha = 1;
  }

  /** Whether the picture, moved, still covers the map or as much of it as the field does. */
  private covers(affine: Affine, width: number, height: number): boolean {
    const { affine: from } = this.drawn!;
    const [left, top] = [affine[4] - from[4], affine[5] - from[5]];
    return left <= 0 && top <= 0 && left + width + 2 * MARGIN >= width && top + height + 2 * MARGIN >= height;
  }

  private draw(affine: Affine, there: string, width: number, height: number): void {
    const [w, h] = [width + 2 * MARGIN, height + 2 * MARGIN];
    const ratio = pixelRatio();
    this.picture.width = Math.round(w * ratio);
    this.picture.height = Math.round(h * ratio);
    const context = this.picture.getContext('2d')!;
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    const own: Affine = [affine[0], affine[1], affine[2], affine[3], affine[4] + MARGIN, affine[5] + MARGIN];
    const pen = new Pen(context, own, w, h);
    const { minute } = this.player;
    // On the way down the map passes through many scales, and single trees and houses can wait.
    const quick = this.map.flying;
    drawField(pen, this.field, this.relief, minute, { quick, snow: this.snow });
    this.fadeEdges(pen);
    drawLabels(pen, labelsOf(this.field, minute, (this.player.happening.lines ?? []).flatMap(({ ground = [] }) => ground)));
    this.drawn = { affine: own, there, width, height, quick };
  }

  /** Take the field's edges away bit by bit, and all that reaches beyond them. */
  private fadeEdges(pen: Pen): void {
    const { context } = pen;
    const [[x0, y1], [x1, y0]] = [pen.at(...this.field.box[0]), pen.at(...this.field.box[1])];
    const edge = (x1 - x0) * EDGE;
    context.globalCompositeOperation = 'destination-in';
    for (const [from, to, across] of [[x0, x1, context.createLinearGradient(x0, 0, x1, 0)], [y0, y1, context.createLinearGradient(0, y0, 0, y1)]] as const) {
      const part = Math.min(0.45, edge / (to - from));
      across.addColorStop(0, 'rgb(0 0 0 / 0%)');
      across.addColorStop(part, '#000');
      across.addColorStop(1 - part, '#000');
      across.addColorStop(1, 'rgb(0 0 0 / 0%)');
      context.fillStyle = across;
      context.fillRect(0, 0, pen.width, pen.height);
    }
    context.globalCompositeOperation = 'source-over';
  }
}
