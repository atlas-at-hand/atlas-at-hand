// Makes the city's shapes away from the page's own thread.

import type { CityIndex } from './model';
import { type CityShapes, CitySolids, type MadeGroup, standsIn, strips } from './shapes';
import { readBlocks, readTile, type TileBlocks, type TileMesh } from './tiles';

/** A tile's houses as they are, or as blocks for a tile far away; the index with the landmarks of a year; or landmarks of other years. */
export type Request = { id: number; url: string } & ({ kind: 'tile' } | { kind: 'blocks' } | { kind: 'index'; year: number } | { kind: 'solids'; keys: number[] });
export type Reply = { id: number } & ({ answer: TileMesh | TileBlocks | CityShapes | MadeGroup[] } | { error: string });

/** The city's landmarks, kept to make the groups of other years. */
let city: { url: string; solids: CitySolids } | null = null;

async function unpacked(url: string): Promise<ArrayBuffer> {
  const response = await fetch(url);
  if (!response.ok || !response.body) throw new Error(`${url} failed with ${response.status}`);
  const bytes = await response.arrayBuffer();
  const head = new Uint8Array(bytes, 0, 2);
  // A server may have unpacked it already.
  if (head[0] !== 0x1f || head[1] !== 0x8b) return bytes;
  return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

addEventListener('message', async ({ data }: MessageEvent<Request>) => {
  // The lib for pages types postMessage for windows.
  const post = postMessage as (reply: Reply, transfer?: Transferable[]) => void;
  const moved = (groups: MadeGroup[]) => groups.map(({ solids }) => solids);
  try {
    if (data.kind === 'solids') {
      if (city?.url !== data.url) throw new Error(`${data.url} is not the city loaded`);
      const made = city.solids.make(data.keys);
      post({ id: data.id, answer: made }, moved(made));
      return;
    }
    const file = await unpacked(data.url);
    if (data.kind === 'tile') {
      const mesh = readTile(file);
      post({ id: data.id, answer: mesh }, [mesh.trees, mesh.stands, ...mesh.groups.flatMap((g) => [g.walls, g.roofs, g.corners.buffer])]);
    } else if (data.kind === 'blocks') {
      const far = readBlocks(file);
      post({ id: data.id, answer: far }, [...far.groups.map((g) => g.blocks), ...far.kept.flatMap((g) => [g.walls, g.roofs, g.corners.buffer])]);
    } else {
      const index = JSON.parse(new TextDecoder().decode(file)) as CityIndex;
      const solids = new CitySolids(index);
      city = { url: data.url, solids };
      const made = solids.make(solids.groups.filter((group) => standsIn(data.year, group)).map(({ key }) => key));
      const shapes: CityShapes = { index, runs: solids.runs, groups: solids.groups, made, ways: strips(index.ways) };
      post({ id: data.id, answer: shapes }, [...moved(made), shapes.ways.corners, shapes.ways.triangles.buffer]);
    }
  } catch (error) {
    post({ id: data.id, error: error instanceof Error ? error.message : String(error) });
  }
});
