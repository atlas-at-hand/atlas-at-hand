// Makes the meshes off the main thread, finds the area under a point, and the room for names.

import { buildMesh, type Mesh, type ShapeNumbers, shapeNumbers } from './mesh';
import { type Room, type RoomQuestion, roomsOf } from './rooms';
import { atomAt, decode, type RegionFile, type Topology } from './topology';

/** A lake's or river's rank and dated entry, which decide when it shows. */
export interface Water {
  rank: number;
  entry: number | null;
}

export interface RegionInfo {
  numbers: ShapeNumbers;
  lakes: Water[];
  rivers: Water[];
  /** Each marsh's dated entry. */
  marshes: number[];
}

export type Question = { kind: 'info' } | { kind: 'mesh'; level: number } | { kind: 'atom'; lat: number; lon: number } | ({ kind: 'rooms' } & RoomQuestion);
/** Of states, the one with the most on screen first. Of peoples, in the order asked. */
export type Rooms = { states: Room[]; peoples: Room[] };
export type Request = Question & { id: number; url: string };
export type Reply = { id: number } & ({ answer: unknown } | { error: string });

let topology: Promise<Topology> | null = null;

async function load(url: string): Promise<Topology> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} failed with ${response.status}`);
  return decode((await response.json()) as RegionFile);
}

const water = (shapes: { r?: number; w?: number }[]): Water[] => shapes.map(({ r, w }) => ({ rank: r ?? 0, entry: w ?? null }));

function answer(known: Topology, question: Question): RegionInfo | Mesh | Rooms | number {
  switch (question.kind) {
    case 'info':
      return { numbers: shapeNumbers(known), lakes: water(known.lakes), rivers: water(known.rivers), marshes: known.marshes.map(({ w }) => w) };
    case 'mesh':
      return buildMesh(known, question.level);
    case 'atom':
      return atomAt(known, question.lat, question.lon);
    case 'rooms':
      return roomsOf(known, question);
  }
}

addEventListener('message', async ({ data }: MessageEvent<Request>) => {
  // The lib for pages types postMessage for windows.
  const post = postMessage as (reply: Reply, transfer?: Transferable[]) => void;
  try {
    topology ??= load(data.url);
    const result = answer(await topology, data);
    const parts = typeof result === 'object' && 'fill' in result
      ? [result.fill.vertices, result.fill.shapes, result.fill.indices, result.lines.vertices, result.lines.sides].map((array) => array.buffer as ArrayBuffer)
      : [];
    post({ id: data.id, answer: result }, parts);
  } catch (error) {
    // Forget a failed download, so a later question can try again.
    topology = null;
    post({ id: data.id, error: error instanceof Error ? error.message : String(error) });
  }
});
