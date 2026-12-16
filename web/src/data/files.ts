// A release's JSON files, each loaded once.

import { useEffect, useReducer } from 'react';

export async function json<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} failed with ${response.status}`);
  return (await response.json()) as T;
}

/** Files are kept once they have loaded. `value` is there from then on. */
const files = new Map<string, { loading: Promise<unknown>; value?: unknown }>();

export function loadFile<T>(url: string): Promise<T> {
  let file = files.get(url);
  if (!file) {
    const loading = json<T>(url);
    const entry: { loading: Promise<unknown>; value?: unknown } = (file = { loading });
    // Forget a failure, so that another try can succeed.
    loading.then((value) => (entry.value = value), () => files.delete(url));
    files.set(url, file);
  }
  return file.loading as Promise<T>;
}

/** The content of some files, at once where they have loaded before. Null for one that loads, and for one without a URL. */
export function useFiles<T>(urls: readonly (string | null)[], onError: (error: unknown) => void): (T | null)[] {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  const key = urls.join('\n');
  useEffect(() => {
    let current = true;
    for (const url of key.split('\n')) {
      if (url === '' || files.get(url)?.value !== undefined) continue;
      loadFile<T>(url).then(() => current && redraw(), (error) => current && onError(error));
    }
    return () => {
      current = false;
    };
  }, [key, onError]);
  return urls.map((url) => (url === null ? null : ((files.get(url)?.value as T | undefined) ?? null)));
}

export const useFile = <T>(url: string | null, onError: (error: unknown) => void): T | null => useFiles<T>([url], onError)[0]!;
