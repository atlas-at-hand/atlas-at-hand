// The regions of a release, shared by every map and the inspector. The worker
// behind it starts when something first needs them.

import type { Mesh } from './mesh';
import type { RoomQuestion } from './rooms';
import type { Question, RegionInfo, Reply, Request, Rooms } from './worker';

export class Regions {
  private worker: Worker | null = null;
  private readonly waiting = new Map<number, { resolve: (answer: never) => void; reject: (error: Error) => void }>();
  private readonly meshes = new Map<number, Promise<Mesh>>();
  private known: Promise<RegionInfo> | null = null;
  private next = 0;

  constructor(private readonly url: string) {}

  info(): Promise<RegionInfo> {
    this.known ??= this.ask<RegionInfo>({ kind: 'info' }).catch((error) => {
      this.known = null;
      throw error;
    });
    return this.known;
  }

  /** The mesh at a level of detail. It is kept, so another map or a lost graphics context gets it at once. */
  mesh(level: number): Promise<Mesh> {
    let mesh = this.meshes.get(level);
    if (!mesh) {
      mesh = this.ask<Mesh>({ kind: 'mesh', level });
      mesh.catch(() => this.meshes.delete(level));
      this.meshes.set(level, mesh);
    }
    return mesh;
  }

  /** The number of the area at a place, or -1. */
  atomAt(lat: number, lon: number): Promise<number> {
    return this.ask({ kind: 'atom', lat, lon });
  }

  /** Where names of states and peoples fit in a view. */
  rooms(question: RoomQuestion): Promise<Rooms> {
    return this.ask({ kind: 'rooms', ...question });
  }

  private ask<Answer>(question: Question): Promise<Answer> {
    this.worker ??= this.start();
    const id = this.next++;
    return new Promise<Answer>((resolve, reject) => {
      this.waiting.set(id, { resolve, reject });
      this.worker!.postMessage({ ...question, id, url: new URL(this.url, location.href).href } satisfies Request);
    });
  }

  private start(): Worker {
    const worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
    worker.addEventListener('message', ({ data }: MessageEvent<Reply>) => {
      const asked = this.waiting.get(data.id);
      this.waiting.delete(data.id);
      if ('error' in data) asked?.reject(new Error(data.error));
      else asked?.resolve(data.answer as never);
    });
    worker.addEventListener('error', (event) => {
      for (const { reject } of this.waiting.values()) reject(new Error(event.message || 'the map worker failed'));
      this.waiting.clear();
    });
    return worker;
  }
}

const open = new Map<string, Regions>();

export function regionsAt(url: string): Regions {
  let regions = open.get(url);
  if (!regions) open.set(url, (regions = new Regions(url)));
  return regions;
}
