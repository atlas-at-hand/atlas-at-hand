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

/** A file's content, at once if it has loaded before. Null while it loads, and without a URL. */
export function useFile<T>(url: string | null, onError: (error: unknown) => void): T | null {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => {
    if (url === null || files.get(url)?.value !== undefined) return;
    let current = true;
    loadFile<T>(url).then(() => current && redraw(), (error) => current && onError(error));
    return () => {
      current = false;
    };
  }, [url, onError]);
  return url === null ? null : ((files.get(url)?.value as T | undefined) ?? null);
}
