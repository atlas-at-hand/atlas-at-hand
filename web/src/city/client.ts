// Asks the worker for a city's shapes.

import type { CityShapes, MadeGroup } from './shapes';
import type { TileBlocks, TileMesh } from './tiles';
import type { Reply, Request } from './worker';

type Question = { kind: 'tile' } | { kind: 'blocks' } | { kind: 'index'; year: number } | { kind: 'solids'; keys: number[] };

export class CityClient {
  private worker: Worker | null = null;
  private next = 0;
  private readonly waiting = new Map<number, { done: (answer: never) => void; fail: (error: Error) => void }>();

  /** The index, and the landmarks of a year. */
  index(url: string, year: number): Promise<CityShapes> {
    return this.ask(url, { kind: 'index', year });
  }

  /** Groups of landmarks of the city whose index was asked for last. */
  solids(url: string, keys: number[]): Promise<MadeGroup[]> {
    return this.ask(url, { kind: 'solids', keys });
  }

  tile(url: string): Promise<TileMesh> {
    return this.ask(url, { kind: 'tile' });
  }

  blocks(url: string): Promise<TileBlocks> {
    return this.ask(url, { kind: 'blocks' });
  }

  stop(): void {
    this.worker?.terminate();
    this.worker = null;
    for (const { fail } of this.waiting.values()) fail(new Error('the city was closed'));
    this.waiting.clear();
  }

  private ask<Answer>(url: string, question: Question): Promise<Answer> {
    if (!this.worker) {
      this.worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
      this.worker.onmessage = ({ data }: MessageEvent<Reply>) => {
        const asked = this.waiting.get(data.id);
        this.waiting.delete(data.id);
        if ('error' in data) asked?.fail(new Error(data.error));
        else asked?.done(data.answer as never);
      };
    }
    const id = this.next++;
    return new Promise<Answer>((done, fail) => {
      this.waiting.set(id, { done, fail });
      // The worker has the page's address, so a path counts from the site's root either way.
      this.worker!.postMessage({ id, url: new URL(url, location.href).href, ...question } satisfies Request);
    });
  }
}
