// People as small figures seen from the side. A crowd draws one picture of a figure many times, which costs a phone
// far less than drawing each figure from its lines.

import { pixelRatio } from '../gl/view';

/** How many figures a crowd has when its unit asks for no number of its own, and how many a phone draws at most. */
const FIGURES = { usual: 70, fewest: 12, phone: 250 };
/** Square metres of ground, and square pixels of the screen, for one figure of a crowd. */
const ROOM = { metres: 9, pixels: 24 };

/**
 * How many figures a crowd has. `figures` is what the story asks for, `ground` is in square metres and `room` in square
 * pixels. From afar the figures keep their least size, so a great crowd has fewer of them there.
 */
export function figuresOf({ strength = Infinity, figures = FIGURES.usual }: { strength?: number; figures?: number }, ground: number, room: number, phone: boolean): number {
  const most = Math.min(phone ? Math.max(FIGURES.phone, FIGURES.usual) : Infinity, figures, Math.max(FIGURES.usual, room / ROOM.pixels));
  return Math.round(Math.min(most, strength, Math.max(FIGURES.fewest, ground / ROOM.metres)));
}

/** A person with the feet on the origin of the context. */
export function drawFigure(context: CanvasRenderingContext2D, tall: number, ink: string, dark: boolean): void {
  context.fillStyle = ink;
  context.strokeStyle = dark ? 'rgb(10 14 19 / 85%)' : 'rgb(255 255 255 / 90%)';
  context.lineWidth = Math.max(0.8, tall * 0.09);
  context.beginPath();
  context.moveTo(-tall * 0.2, 0);
  context.quadraticCurveTo(-tall * 0.24, -tall * 0.72, 0, -tall * 0.74);
  context.quadraticCurveTo(tall * 0.24, -tall * 0.72, tall * 0.2, 0);
  context.closePath();
  context.stroke();
  context.fill();
  context.beginPath();
  context.arc(0, -tall * 0.87, tall * 0.15, 0, Math.PI * 2);
  context.stroke();
  context.fill();
}

/** One picture of a figure for each ink, made again when the size or the scheme changes. */
const pictures = new Map<string, { canvas: HTMLCanvasElement; key: string }>();

/** Draws a figure at each spot, in the order given. */
export function drawCrowd(context: CanvasRenderingContext2D, spots: readonly { x: number; y: number }[], tall: number, ink: string, dark: boolean): void {
  const ratio = pixelRatio();
  // The outline reaches a little beyond the feet and the head.
  const [side, above, below] = [tall * 0.32 + 1, tall * 1.1 + 1, tall * 0.08 + 1];
  const key = `${tall} ${dark} ${ratio}`;
  let picture = pictures.get(ink);
  if (picture?.key !== key) {
    const canvas = picture?.canvas ?? document.createElement('canvas');
    canvas.width = Math.ceil(side * 2 * ratio);
    canvas.height = Math.ceil((above + below) * ratio);
    const own = canvas.getContext('2d')!;
    own.setTransform(ratio, 0, 0, ratio, side * ratio, above * ratio);
    drawFigure(own, tall, ink, dark);
    picture = { canvas, key };
    pictures.set(ink, picture);
  }
  const { canvas } = picture!;
  for (const { x, y } of spots) context.drawImage(canvas, x - side, y - above, canvas.width / ratio, canvas.height / ratio);
}
