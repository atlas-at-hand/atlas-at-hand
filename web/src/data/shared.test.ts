import { afterEach, describe, expect, it, vi } from 'vitest';
import type { Shared } from './shared';

const SHARED: Shared = {
  releases: ['2026-12-17', '2026-12-18', '2026-12-20'],
  folders: { '': 2, rome: 1, 'rome/tiles': 0 },
  files: { 'rome/tiles/4.bin.gz': 2, 'names.json': 0 },
};
const CATALOGUE = { release: '2026-12-20', generated_at: '', products: [] };

/** The catalogue module as a published build has it, with what the bucket answers. */
async function published(answers: Record<string, unknown>) {
  vi.resetModules();
  vi.stubEnv('VITE_DATA_URL', 'https://data.example.org/releases/');
  vi.stubGlobal('fetch', (url: string) => {
    const found = answers[url.replace('https://data.example.org/releases/', '')];
    return Promise.resolve(typeof found === 'number' ? new Response('', { status: found }) : Response.json(found));
  });
  return import('./catalogue');
}

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe('where a release’s files lie', () => {
  it('asks each file of the release that holds it', async () => {
    const { dataUrl, loadCatalogue } = await published({ '2026-12-20/catalogue.json': CATALOGUE, '2026-12-20/shared.json': SHARED });
    await loadCatalogue('2026-12-20');
    const at = (path: string) => dataUrl('2026-12-20', path).replace('https://data.example.org/releases/', '');
    expect(at('rome/tiles/3.bin.gz')).toBe('2026-12-17/rome/tiles/3.bin.gz');
    expect(at('rome/tiles/4.bin.gz')).toBe('2026-12-20/rome/tiles/4.bin.gz');
    expect(at('rome/index.json.gz')).toBe('2026-12-18/rome/index.json.gz');
    expect(at('names.json')).toBe('2026-12-17/names.json');
    expect(at('new/a.json')).toBe('2026-12-20/new/a.json');
    expect(dataUrl('2026-12-18', 'rome/tiles/3.bin.gz')).toContain('/2026-12-18/');
  });

  it('finds all files in a release from before they were shared', async () => {
    const { dataUrl, loadCatalogue } = await published({ '2026-12-17/catalogue.json': CATALOGUE, '2026-12-17/shared.json': 404 });
    expect(await loadCatalogue('2026-12-17')).toEqual(CATALOGUE);
    expect(dataUrl('2026-12-17', 'rome/tiles/3.bin.gz')).toContain('/2026-12-17/rome/');
  });

  it('fails rather than guess when the list cannot be read', async () => {
    const { loadCatalogue } = await published({ '2026-12-20/catalogue.json': CATALOGUE, '2026-12-20/shared.json': 500 });
    await expect(loadCatalogue('2026-12-20')).rejects.toThrow('500');
  });
});
