// Draws a name once, as a picture that the map then only moves. Phones would not keep up
// with writing every name again in every frame.

import type { Label } from './names';

export interface Look {
  /** As in CSS, with the size in pixels. */
  font: string;
  size: number;
  /** Between letters, in pixels. */
  spacing?: number;
  capitals?: boolean;
  ink: string;
  halo: string;
  haloWidth: number;
  opacity?: number;
}

/** The same look on dark ground, as of the landscape: light letters with a dark edge. */
export function onDarkGround(look: Look): Look {
  if (look.ink === SEA_INK) return look;
  const ink = look.ink === DARK ? '#fdf8ea' : `color-mix(in srgb, ${look.ink} 15%, white)`;
  return { ...look, ink, halo: 'rgb(12 20 22 / 72%)', opacity: 1 };
}

export interface NameImage {
  /** Of the name itself, in CSS pixels. The picture has a margin around it. */
  width: number;
  height: number;
  /** Made by `paintName` once the name is shown. Each is a canvas that holds memory on the GPU. */
  picture: OffscreenCanvas | null;
  /** What `paintName` needs. */
  readonly recipe: Recipe;
}

interface Recipe {
  look: Look;
  ratio: number;
  symbol: Label['symbol'] | undefined;
  rows: { placed: { text: string; at: number }[]; width: number }[];
  before: number;
  wide: number;
}

const DARK = '#1c232b';
const SEA_INK = '#e6f1fa';
const LIGHT_HALO = 'rgb(255 255 255 / 88%)';
const BODY = 'system-ui, sans-serif';
const SERIF = "Georgia, 'Times New Roman', serif";

/** States and peoples by the room they have on screen, the largest first. */
const STATE_SIZES = [{ from: 70_000, size: 14, spacing: 3.6 }, { from: 16_000, size: 11, spacing: 2.2 }, { from: 0, size: 9.5, spacing: 1.1 }];
const PEOPLE_SIZES = [{ from: 90_000, size: 13 }, { from: 20_000, size: 11 }, { from: 0, size: 9.5 }];

export function stateLook(area: number): Look {
  const { size, spacing } = STATE_SIZES.find(({ from }) => area > from)!;
  return { font: `600 ${size}px ${BODY}`, size, spacing, capitals: true, ink: DARK, halo: 'rgb(255 255 255 / 55%)', haloWidth: 2.5, opacity: 0.78 };
}

export function peopleLook(area: number, ink: string): Look {
  const { size } = PEOPLE_SIZES.find(({ from }) => area > from)!;
  return { font: `italic 500 ${size}px ${BODY}`, size, spacing: 0.5, ink, halo: 'rgb(255 255 255 / 65%)', haloWidth: 3 };
}

export function labelLook({ kind, small }: Pick<Label, 'kind' | 'small'>): Look {
  // The atlas's sea is dark, so its names are light.
  if (kind === 'sea') {
    const size = small ? 11.5 : 13;
    return { font: `italic ${size}px ${SERIF}`, size, spacing: 0.3, ink: SEA_INK, halo: 'rgb(16 44 74 / 62%)', haloWidth: 2.5 };
  }
  const size = small ? 11.5 : 11;
  return kind === 'minor'
    ? { font: `italic 500 ${size}px ${BODY}`, size, ink: '#4a5663', halo: 'rgb(255 255 255 / 70%)', haloWidth: 2.5 }
    : { font: `500 ${size}px ${BODY}`, size, ink: DARK, halo: 'rgb(255 255 255 / 70%)', haloWidth: 2.5, opacity: 0.85 };
}

/** A city's landmark. The best known have larger letters. */
export function landmarkLook(furthest: number): Look {
  const size = furthest > 5 ? 13 : 11.5;
  return { font: `600 ${size}px ${BODY}`, size, ink: DARK, halo: LIGHT_HALO, haloWidth: 3 };
}

export const CAPITAL_LOOK: Look = { font: `500 11px ${BODY}`, size: 11, ink: DARK, halo: LIGHT_HALO, haloWidth: 3 };

/** Two slopes facing each other, and water across the way: drawn around its own middle. */
const SYMBOLS = {
  pass: 'M-5,-5.5Q-0.6,0 -5,5.5M5,-5.5Q0.6,0 5,5.5',
  ford: 'M-4.5,-1.4q2.25,-2 4.5,0t4.5,0M-4.5,2.4q2.25,-2 4.5,0t4.5,0',
};
/** From the middle of a symbol to its name, and to its own edge. */
const SYMBOL_GAP = 10;
export const SYMBOL_EDGE = 6;

const MARGIN = 3;
const LINE = 1.25;

/** A name's lines: a long one is cut in two near its middle. */
export function linesOf(name: string): string[] {
  const words = name.split(' ');
  if (name.length <= 15 || words.length < 2) return [name];
  const cuts = words.slice(1).map((_, i) => [words.slice(0, i + 1).join(' '), words.slice(i + 1).join(' ')] as const);
  const longest = (cut: readonly string[]) => Math.max(...cut.map((line) => line.length));
  return [...cuts.reduce((best, cut) => (longest(cut) < longest(best) ? cut : best))];
}

/** Letters with their accents, so that spacing never splits them. */
const letters = (text: string) => Array.from(new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(text), ({ segment }) => segment);

let ruler: OffscreenCanvasRenderingContext2D | null = null;

/** A name measured, without its picture. */
export function measureName(lines: readonly string[], look: Look, ratio: number, symbol?: Label['symbol']): NameImage {
  const { spacing = 0 } = look;
  ruler ??= new OffscreenCanvas(1, 1).getContext('2d')!;
  ruler.font = look.font;
  // Not every browser can space letters on a canvas, so each gets its own place.
  const rows = lines.map((line) => {
    const pieces = spacing > 0 ? letters(look.capitals ? line.toLocaleUpperCase('en') : line) : [line];
    let x = 0;
    const placed = pieces.map((text) => {
      const at = x;
      x += ruler!.measureText(text).width + spacing;
      return { text, at };
    });
    return { placed, width: x - spacing };
  });
  const before = symbol ? SYMBOL_EDGE + SYMBOL_GAP : 0;
  const wide = Math.max(...rows.map(({ width }) => width));
  return { width: before + wide, height: look.size * LINE * lines.length, picture: null, recipe: { look, ratio, symbol, rows, before, wide } };
}

/** Draw a measured name's picture. */
export function paintName({ width, height, recipe: { look, ratio, symbol, rows, before, wide } }: NameImage): OffscreenCanvas {
  const picture = new OffscreenCanvas(Math.ceil((width + MARGIN * 2) * ratio), Math.ceil((height + MARGIN * 2) * ratio));
  const context = picture.getContext('2d')!;
  context.scale(ratio, ratio);
  context.translate(MARGIN, MARGIN);
  context.font = look.font;
  context.lineJoin = context.lineCap = 'round';
  context.strokeStyle = look.halo;
  context.lineWidth = look.haloWidth;
  const write = (how: 'strokeText' | 'fillText') => rows.forEach((row, n) => {
    const left = before + (wide - row.width) / 2;
    for (const { text, at } of row.placed) context[how](text, left + at, look.size * (LINE * (n + 0.5) + 0.35));
  });
  const sign = symbol && new Path2D(SYMBOLS[symbol]);
  const drawSign = (lineWidth: number, ink: string) => {
    if (!sign) return;
    context.save();
    context.translate(SYMBOL_EDGE, height / 2);
    context.lineWidth = lineWidth;
    context.strokeStyle = ink;
    context.stroke(sign);
    context.restore();
  };
  drawSign(4, look.halo);
  write('strokeText');
  context.globalAlpha = look.opacity ?? 1;
  context.fillStyle = look.ink;
  write('fillText');
  drawSign(1.5, look.ink);
  return picture;
}

export const IMAGE_MARGIN = MARGIN;
