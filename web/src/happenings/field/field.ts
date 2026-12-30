// The ground of a battle, as atlas/derivations/battlefields.py writes it. Shapes are in metres east and north of `center`.

/** x, y, x, y and so on. */
export type Line = readonly number[];

export const GROUNDS = [
  'ploughland', 'stubble', 'winter-grain', 'fallow', 'meadow', 'pasture', 'gardens', 'marsh', 'heath', 'woods', 'vineyard', 'pond', 'sand', 'bocage', 'paddy',
  'flooded', 'camp', 'snow', 'ice',
] as const;
export type GroundKind = (typeof GROUNDS)[number];

export interface Feature {
  kind: string;
  name?: string;
  /** False for one that gets no name on the map. */
  named?: false;
  /** The town or village of a block of houses. */
  settlement?: string;
  /** Metres across. */
  width?: number;
  /** The minutes between which it is there. */
  from?: number;
  until?: number;
  /** One of these: areas, where a ring in another is a hole, lines, or a point. */
  rings?: Line[];
  lines?: Line[];
  at?: [number, number];
}

export interface Area {
  kind: GroundKind;
  label?: string;
  /** The minutes between which it looks like this. */
  from?: number;
  until?: number;
  rings: Line[];
}

export interface Field {
  center: [lon: number, lat: number];
  /** The south-west and north-east corners. */
  box: [[number, number], [number, number]];
  /** What grew on most of it. */
  ground: GroundKind | null;
  areas: Area[];
  features: Feature[];
  interval: number;
  contours: { height: number; lines: Line[] }[];
  /** Whose elevation model the relief is made from. */
  relief: string;
  /** What is known of the ground and what is estimated, a paragraph each, and the works it is drawn from. Not in those taken over from World at War. */
  about?: string[];
  sources?: { title: string; url?: string }[];
}

export const isThere = ({ from, until }: Pick<Feature, 'from' | 'until'>, minute: number) => (from === undefined || from <= minute) && (until === undefined || minute < until);

export type FieldIndex = Record<string, Pick<Field, 'center' | 'box'>>;

const RAD = Math.PI / 180;
/** The flat map of the battle sites, which the shapes were drawn on. */
export const toLonLat = ([lon, lat]: Field['center'], x: number, y: number) => ({ lon: lon + x / (111_320 * Math.cos(lat * RAD)), lat: lat + y / 110_540 });
export const toMetres = ([lon, lat]: Field['center'], place: { lon: number; lat: number }): [number, number] =>
  [((((place.lon - lon + 180) % 360) + 360) % 360 - 180) * 111_320 * Math.cos(lat * RAD), (place.lat - lat) * 110_540];

/** The box around some rings. */
const boxes = new WeakMap<object, [number, number, number, number]>();
export function boxOf(lines: readonly Line[]): [number, number, number, number] {
  let box = boxes.get(lines);
  if (!box) {
    box = [Infinity, Infinity, -Infinity, -Infinity];
    for (const line of lines) {
      for (let i = 0; i < line.length; i += 2) {
        box = [Math.min(box[0], line[i]!), Math.min(box[1], line[i + 1]!), Math.max(box[2], line[i]!), Math.max(box[3], line[i + 1]!)];
      }
    }
    boxes.set(lines, box);
  }
  return box;
}
