// Which release holds each file. Releases share their files: a published one holds only those that no earlier release has,
// and its shared.json says where the rest lie (pipeline/src/atlas/release.py).

/** A release's shared.json. Its numbers count in `releases`. */
export interface Shared {
  releases: string[];
  /** The release that holds each folder's files, '' being the release's own folder. */
  folders: Record<string, number>;
  /** The files that lie in another release than the rest of their folder. */
  files: Record<string, number>;
}

const known = new Map<string, Shared>();

export function holderOf(release: string, path: string): string {
  const shared = known.get(release);
  if (!shared) return release;
  const number = shared.files[path] ?? shared.folders[path.slice(0, Math.max(0, path.lastIndexOf('/')))];
  return number === undefined ? release : shared.releases[number]!;
}

/** Learn where a release's files lie. One published before releases shared files has no shared.json and holds them all. */
export async function learnHolders(release: string, url: string): Promise<void> {
  const response = await fetch(url);
  if (response.status === 404) return;
  if (!response.ok) throw new Error(`${url} failed with ${response.status}`);
  known.set(release, (await response.json()) as Shared);
}
