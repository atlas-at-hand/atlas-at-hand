// A canvas on which a battlefield is drawn: from metres on the ground to pixels, and what of it can be seen.

import { boxOf, type Line } from './field';

/** Pixels right and down for a metre east and a metre north, and where the middle of the field lies. */
export type Affine = readonly [a: number, b: number, c: number, d: number, x: number, y: number];

export class Pen {
  /** Pixels for a metre. */
  readonly scale: number;
  constructor(readonly context: CanvasRenderingContext2D, readonly affine: Affine, readonly width: number, readonly height: number) {
    this.scale = Math.sqrt(Math.abs(affine[0] * affine[3] - affine[1] * affine[2]));
  }

  at(x: number, y: number): [number, number] {
    const [a, b, c, d, e, f] = this.affine;
    return [a * x + c * y + e, b * x + d * y + f];
  }

  /** The metres under a pixel. */
  under(x: number, y: number): [number, number] {
    const [a, b, c, d, e, f] = this.affine;
    const size = a * d - b * c;
    return [(d * (x - e) - c * (y - f)) / size, (a * (y - f) - b * (x - e)) / size];
  }

  /** Whether any of some lines may be on the picture and larger than `least` pixels. */
  sees(lines: readonly Line[], least = 0): boolean {
    const [west, south, east, north] = boxOf(lines);
    const [[x0, y1], [x1, y0]] = [this.at(west, south), this.at(east, north)];
    const [left, right, top, bottom] = [Math.min(x0, x1), Math.max(x0, x1), Math.min(y0, y1), Math.max(y0, y1)];
    return right > -20 && bottom > -20 && left < this.width + 20 && top < this.height + 20 && Math.max(right - left, bottom - top) >= least;
  }

  /** Metres as pixels, and at least so many. */
  wide(metres: number, least: number): number {
    return Math.max(least, metres * this.scale);
  }

  /** Add lines to the path, without bends too small to see. */
  trace(lines: readonly Line[], close = false): void {
    const { context } = this;
    const [a, b, c, d, e, f] = this.affine;
    const step = 0.6 / this.scale;
    for (const line of lines) {
      let [lastX, lastY] = [Infinity, Infinity];
      for (let i = 0; i < line.length; i += 2) {
        const [x, y] = [line[i]!, line[i + 1]!];
        if (i > 0 && i < line.length - 2 && Math.abs(x - lastX) + Math.abs(y - lastY) < step) continue;
        [lastX, lastY] = [x, y];
        if (i === 0) context.moveTo(a * x + c * y + e, b * x + d * y + f);
        else context.lineTo(a * x + c * y + e, b * x + d * y + f);
      }
      if (close) context.closePath();
    }
  }

  fill(rings: readonly Line[], colour: string | CanvasPattern): void {
    this.context.beginPath();
    this.trace(rings, true);
    this.context.fillStyle = colour;
    this.context.fill('evenodd');
  }

  stroke(lines: readonly Line[], colour: string, width: number, { dash = [], close = false }: { dash?: number[]; close?: boolean } = {}): void {
    const { context } = this;
    // Round joins cost much more, and on a thin line look the same.
    const thin = width < 2.5;
    context.strokeStyle = colour;
    context.lineWidth = width;
    context.lineCap = thin ? 'butt' : 'round';
    context.lineJoin = thin ? 'bevel' : 'round';
    context.setLineDash(dash);
    context.beginPath();
    this.trace(lines, close);
    context.stroke();
    context.setLineDash([]);
  }
}

/** The same numbers from 0 to 1 in the same order each time. */
export function dice(seed: number): () => number {
  let value = seed;
  return () => (value = (value * 16_807) % 2_147_483_647) / 2_147_483_647;
}
