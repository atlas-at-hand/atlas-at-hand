// Makes the city's shapes away from the page's own thread.

import type { CityIndex } from './model';
import { type CityShapes, shapes } from './shapes';
import { readBlocks, readTile, type TileBlocks, type TileMesh } from './tiles';

/** A tile's houses as they are, or as blocks for a tile far away. */
export type Request = { id: number; url: string; kind: 'tile' | 'blocks' | 'index' };
export type Reply = { id: number } & ({ answer: TileMesh | TileBlocks | CityShapes } | { error: string });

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
  try {
    const file = await unpacked(data.url);
    if (data.kind === 'tile') {
      const mesh = readTile(file);
      post({ id: data.id, answer: mesh }, [mesh.trees, ...mesh.groups.flatMap((g) => [g.walls, g.roofs, g.corners.buffer])]);
    } else if (data.kind === 'blocks') {
      const far = readBlocks(file);
      post({ id: data.id, answer: far }, [...far.groups.map((g) => g.blocks), ...far.kept.flatMap((g) => [g.walls, g.roofs, g.corners.buffer])]);
    } else {
      const made = shapes(JSON.parse(new TextDecoder().decode(file)) as CityIndex);
      post({ id: data.id, answer: made }, [made.solids, made.ways.corners, made.ways.triangles.buffer]);
    }
  } catch (error) {
    post({ id: data.id, error: error instanceof Error ? error.message : String(error) });
  }
});
