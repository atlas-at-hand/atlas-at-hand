// Which names find a free place. Earlier ones keep theirs, and later ones give way.

export type Box = [left: number, top: number, right: number, bottom: number];

export class Space {
  private readonly taken: Box[] = [];

  constructor(private readonly width: number, private readonly height: number) {}

  /** Keep a box free of names, whatever lies there already. */
  block(box: Box): void {
    this.taken.push(box);
  }

  /** True if the box lies inside the map and touches nothing. */
  free([left, top, right, bottom]: Box): boolean {
    return left >= 0 && top >= 0 && right <= this.width && bottom <= this.height
      && this.taken.every((other) => left >= other[2] || right <= other[0] || top >= other[3] || bottom <= other[1]);
  }

  /** Take the box if it is free. `apart` keeps later names at a distance. */
  take(box: Box, apart = 0): boolean {
    if (!this.free(box)) return false;
    this.block([box[0] - apart, box[1] - apart / 2, box[2] + apart, box[3] + apart / 2]);
    return true;
  }
}

/** The box of a name whose middle lies `x`, `y` from a place. */
export const boxAt = (at: { x: number; y: number }, { width, height }: { width: number; height: number }, x = 0, y = 0): Box => [
  at.x + x - width / 2, at.y + y - height / 2, at.x + x + width / 2, at.y + y + height / 2,
];

/** Capitals show from this zoom on. Further out, a few of them would only look like stray dots. */
const CAPITALS_FROM = 0.3;

/** How many capitals may have a name: more the closer the map is, so that a wide view stays calm. */
export const capitalBudget = (width: number, height: number, zoom: number) =>
  zoom < CAPITALS_FROM ? 0 : Math.max(2, Math.ceil((width * height * zoom * zoom) / 19_000));

/** Where a capital's name goes: right, left, above or below the ring, as the distance of its middle. */
export const besides = ({ width, height }: { width: number; height: number }) => [
  [7 + width / 2, 0], [-7 - width / 2, 0], [0, -5 - height / 2], [0, 5 + height / 2],
] as const;
