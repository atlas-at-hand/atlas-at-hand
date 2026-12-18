// Asks the worker for a city's shapes.

import type { CityShapes } from './shapes';
import type { TileBlocks, TileMesh } from './tiles';
import type { Reply, Request } from './worker';

export class CityClient {
  private worker: Worker | null = null;
  private next = 0;
  private readonly waiting = new Map<number, { done: (answer: never) => void; fail: (error: Error) => void }>();

  index(url: string): Promise<CityShapes> {
    return this.ask('index', url);
  }

  tile(url: string): Promise<TileMesh> {
    return this.ask('tile', url);
  }

  blocks(url: string): Promise<TileBlocks> {
    return this.ask('blocks', url);
  }

  stop(): void {
    this.worker?.terminate();
    this.worker = null;
    for (const { fail } of this.waiting.values()) fail(new Error('the city was closed'));
    this.waiting.clear();
  }

  private ask<Answer>(kind: Request['kind'], url: string): Promise<Answer> {
    if (!this.worker) {
      this.worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
      this.worker.onmessage = ({ data }: MessageEvent<Reply>) => {
        const question = this.waiting.get(data.id);
        this.waiting.delete(data.id);
        if ('error' in data) question?.fail(new Error(data.error));
        else question?.done(data.answer as never);
      };
    }
    const id = this.next++;
    return new Promise<Answer>((done, fail) => {
      this.waiting.set(id, { done, fail });
      // The worker has the page's address, so a path counts from the site's root either way.
      this.worker!.postMessage({ id, kind, url: new URL(url, location.href).href } satisfies Request);
    });
  }
}
