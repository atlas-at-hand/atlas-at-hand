// Things in a story that are no people and no ships: a fire on the ground, smoke, a flood in the streets, and a line of floats
// across the water, as a harbour boom or a bridge of barrels. All are drawn to scale over the map.

type Spot = { x: number; y: number };

/** Where it lies on the screen. `right` and `ahead` are a metre of the ground in pixels, `half` half its size in metres. */
export interface Ground {
  spot: Spot;
  right: Spot;
  ahead: Spot;
  half: [across: number, along: number];
}

const TURN = Math.PI * (3 - Math.sqrt(5));
/** Flames over burning houses: about so many metres high, but no lower than so many pixels, and one to so many square pixels. */
const FLAMES = { metres: 14, least: 9, room: 190, most: 90 };
/** Puffs of smoke: how far each reaches, as a part of half the cloud, and how many a small and a large cloud have. */
const PUFFS = { size: 0.42, fewest: 7, most: 26, room: 2600 };
/** Metres between two floats of a line, and pixels where that would be too close to tell them apart. */
const FLOATS = { metres: 9, least: 7 };

const placeAt = ({ spot, right, ahead, half }: Ground, across: number, along: number): Spot => ({
  x: spot.x + right.x * across * half[0] + ahead.x * along * half[1],
  y: spot.y + right.y * across * half[0] + ahead.y * along * half[1],
});

/** How far a ground reaches from its middle on the screen, to the sides and up and down. */
export const reachOf = ({ right, ahead, half }: Ground): [across: number, along: number] =>
  [Math.abs(right.x) * half[0] + Math.abs(ahead.x) * half[1], Math.abs(right.y) * half[0] + Math.abs(ahead.y) * half[1]];

/** The size on the screen of the box around a ground, in square pixels. */
export const roomOf = ({ right, ahead, half }: Ground) => Math.abs(right.x * ahead.y - right.y * ahead.x) * half[0] * half[1] * 4;

/** Where the flames of a fire stand, those further back first. They lie evenly over its ground, and none leaves it. */
export function flamesOf(ground: Ground): Spot[] {
  const many = Math.max(3, Math.min(FLAMES.most, Math.round(roomOf(ground) / FLAMES.room)));
  return Array.from({ length: many }, (_, i) => {
    const out = Math.sqrt((i + 0.5) / many);
    return placeAt(ground, Math.cos(i * TURN) * out, Math.sin(i * TURN) * out);
  }).sort((a, b) => a.y - b.y);
}

/** Where the floats of a line lie, from its one end to the other. */
export function floatsOf(ground: Ground, perPixel: number): Spot[] {
  const long = Math.hypot(ground.right.x, ground.right.y) * ground.half[0] * 2;
  const many = Math.max(2, Math.round(long / Math.max(FLOATS.least, FLOATS.metres / perPixel)) + 1);
  return Array.from({ length: many }, (_, i) => placeAt(ground, (i / (many - 1)) * 2 - 1, 0));
}

/** Fills a ground with a colour that is even over most of it and fades away at its edge. */
function fillGround(context: CanvasRenderingContext2D, { spot, right, ahead, half }: Ground, [inner, outer, edge]: [string, string, string]): void {
  context.save();
  context.transform(right.x * half[0], right.y * half[0], -ahead.x * half[1], -ahead.y * half[1], spot.x, spot.y);
  const fill = context.createRadialGradient(0, 0, 0.3, 0, 0, 1.08);
  fill.addColorStop(0, inner);
  fill.addColorStop(0.8, outer);
  fill.addColorStop(1, edge);
  context.fillStyle = fill;
  context.beginPath();
  context.arc(0, 0, 1.08, 0, Math.PI * 2);
  context.fill();
  context.restore();
}

/** Ground under water. The soft edge says that nobody drew the line of the water. It is fainter while the water runs off. */
export function drawFlood(context: CanvasRenderingContext2D, ground: Ground, high: boolean): void {
  const strength = high ? 1 : 0.5;
  fillGround(context, ground, [`rgb(38 92 128 / ${46 * strength}%)`, `rgb(48 104 138 / ${36 * strength}%)`, 'rgb(48 104 138 / 0%)']);
}

/** Smoke or gas over the ground, as puffs that drift a little. It is thinner while it blows away. */
export function drawSmoke(context: CanvasRenderingContext2D, ground: Ground, thick: boolean, dark: boolean): void {
  const colour = dark ? '190 196 202' : '205 207 208';
  const strength = thick ? 1 : 0.45;
  const puff = context.createRadialGradient(0, 0, 0, 0, 0, 1);
  puff.addColorStop(0, `rgb(${colour} / ${78 * strength}%)`);
  puff.addColorStop(0.55, `rgb(${colour} / ${50 * strength}%)`);
  puff.addColorStop(1, `rgb(${colour} / 0%)`);
  const now = performance.now() / 1000;
  const [across, along] = reachOf(ground);
  const size = Math.max(across, along) * PUFFS.size;
  context.save();
  context.fillStyle = puff;
  for (const [i, { x, y }] of puffsOf(ground).entries()) {
    context.save();
    context.translate(x + size * 0.12 * Math.sin(now * 0.7 + i * 2.1), y + size * 0.08 * Math.cos(now * 0.5 + i * 1.3));
    context.scale(size * (0.85 + 0.3 * Math.sin(i * 12.99) ** 2), size * 0.7);
    context.beginPath();
    context.arc(0, 0, 1, 0, Math.PI * 2);
    context.fill();
    context.restore();
  }
  context.restore();
}

/** Where the puffs of a cloud have their middle: evenly over its ground, and none at its edge. */
export function puffsOf(ground: Ground): Spot[] {
  const many = Math.round(Math.max(PUFFS.fewest, Math.min(PUFFS.most, roomOf(ground) / PUFFS.room)));
  return Array.from({ length: many }, (_, i) => {
    const out = Math.sqrt((i + 0.5) / many) * (1 - PUFFS.size / 2);
    return placeAt(ground, Math.cos(i * TURN) * out, Math.sin(i * TURN) * out);
  });
}

/** The burnt ground, and on it the flames while it burns. */
export function drawFire(context: CanvasRenderingContext2D, ground: Ground, burning: boolean, perPixel: number): void {
  const [inner, outer] = burning ? ['rgb(96 32 10 / 62%)', 'rgb(240 110 20 / 34%)'] : ['rgb(26 22 20 / 66%)', 'rgb(26 22 20 / 50%)'];
  fillGround(context, ground, [inner!, outer!, 'rgb(26 22 20 / 0%)']);
  if (!burning) return;
  const tall = Math.max(FLAMES.least, FLAMES.metres / perPixel);
  const now = performance.now() / 1000;
  flamesOf(ground).forEach(({ x, y }, i) => {
    const size = tall * (0.75 + 0.35 * Math.sin(i * 12.99) + 0.12 * Math.sin(now * 9 + i * 4.1));
    const lean = size * 0.12 * Math.sin(now * 5 + i * 2.3);
    flame(context, x, y, size, lean, '#d9480f');
    flame(context, x, y, size * 0.58, lean * 0.5, '#ffc53d');
  });
}

function flame(context: CanvasRenderingContext2D, x: number, y: number, tall: number, lean: number, colour: string): void {
  context.fillStyle = colour;
  context.beginPath();
  context.moveTo(x + lean, y - tall);
  context.bezierCurveTo(x + tall * 0.08, y - tall * 0.55, x + tall * 0.36, y - tall * 0.42, x + tall * 0.26, y - tall * 0.1);
  context.quadraticCurveTo(x, y + tall * 0.12, x - tall * 0.26, y - tall * 0.1);
  context.bezierCurveTo(x - tall * 0.34, y - tall * 0.4, x - tall * 0.04, y - tall * 0.5, x + lean, y - tall);
  context.fill();
}

/** A chain or a bridge on floats. One that has been cut is faint, and without its chain. */
export function drawFloats(context: CanvasRenderingContext2D, ground: Ground, whole: boolean, perPixel: number, ink: string, paper: string): void {
  const floats = floatsOf(ground, perPixel);
  context.globalAlpha = whole ? 1 : 0.45;
  if (whole) {
    for (const [colour, width] of [[paper, 5], [ink, 2.2]] as const) {
      context.strokeStyle = colour;
      context.lineWidth = width;
      context.beginPath();
      context.moveTo(floats[0]!.x, floats[0]!.y);
      context.lineTo(floats.at(-1)!.x, floats.at(-1)!.y);
      context.stroke();
    }
  }
  const size = Math.max(2.6, 1.6 / perPixel);
  context.fillStyle = ink;
  context.strokeStyle = paper;
  context.lineWidth = 1;
  for (const { x, y } of floats) {
    context.beginPath();
    context.arc(x, y, size, 0, Math.PI * 2);
    context.fill();
    context.stroke();
  }
  context.globalAlpha = 1;
}
