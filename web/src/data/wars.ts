// The release's wars: the list, loaded when that layer is on, and each war's own
// file, loaded when a reader opens it.

import { useEffect, useMemo, useState } from 'react';
import { endOf, type Timeline } from '../regions/timeline';
import type { Step, War, WarEntry } from '../wars/wars';
import { dataUrl } from './catalogue';
import { json, type Moment } from './vectors';

const files = new Map<string, Promise<War>>();

/** A war's file, kept once it has loaded. */
export function loadWar(release: string, timeline: Timeline, id: string): Promise<War> {
  const url = dataUrl(release, timeline.index.wars.replace(/\.json$/, `/${id}.json`));
  let war = files.get(url);
  if (!war) {
    war = json<War>(url);
    // Forget a failure, so that another try can succeed.
    war.catch(() => files.delete(url));
    files.set(url, war);
  }
  return war;
}

export function useWarList(release: string, timeline: Timeline | null, onError: (error: unknown) => void): WarEntry[] | null {
  const path = timeline ? dataUrl(release, timeline.index.wars) : null;
  const [loaded, setLoaded] = useState<{ path: string; wars: WarEntry[] } | null>(null);
  const there = loaded?.path === path;
  useEffect(() => {
    if (!path || there) return;
    let current = true;
    json<WarEntry[]>(path).then((wars) => current && setLoaded({ path, wars }), (error) => current && onError(error));
    return () => {
      current = false;
    };
  }, [path, there, onError]);
  return there ? (loaded?.wars ?? null) : null;
}

/** The war being followed. While another one loads there is none. */
export function useWar(release: string, timeline: Timeline | null, id: string | null, onError: (error: unknown) => void): War | null {
  const [loaded, setLoaded] = useState<{ id: string; timeline: Timeline; war: War } | null>(null);
  useEffect(() => {
    if (!timeline || id === null) return;
    let current = true;
    loadWar(release, timeline, id).then((war) => current && setLoaded({ id, timeline, war }), (error) => current && onError(error));
    return () => {
      current = false;
    };
  }, [release, timeline, id, onError]);
  return loaded && loaded.id === id && loaded.timeline === timeline ? loaded.war : null;
}

/** What the map shows for a date, or for a step of a war: the borders it names, with the war's sides in focus. */
export function useMoment(year: number, war: War | null, step: Step | null): Moment {
  return useMemo(
    () => (war && step
      ? { date: step.border_date, change: step.change, step: { war, step }, focus: new Set(war.sides.flatMap((side) => side.polities)) }
      : { date: endOf(year) }),
    // With a step, its own date decides.
    [step ? null : year, war, step],
  );
}
