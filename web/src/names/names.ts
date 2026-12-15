// Names of regions, seas and passes, and the capitals of each date, from a release's
// names.json (pipeline/src/atlas/derivations/world_at_war.py).

import { inPeriod, type Period } from '../regions/timeline';

type At = [lon: number, lat: number];

export interface Label {
  text: string;
  at: At;
  kind: 'region' | 'minor' | 'sea';
  small?: boolean;
  /** How far in the map must be to show it: World at War's zoom, see `zoomOf`. */
  zoom: number;
  period: Period;
  /** Which end of the name is at the place. Without one, its middle. */
  anchor?: 'start' | 'end';
  symbol?: 'pass' | 'ford';
}

export interface Capital {
  name: string;
  at: At;
  polity: number;
  /** What the place was, where "capital" would be wrong. */
  role?: string;
}

export interface NameFile {
  labels: Label[];
  capitals: Capital[];
  /** In order. The numbers are those of `capitals`. */
  changes: { date: number; added: number[]; removed: number[] }[];
}

/** World at War's zoom: 1 where a pixel is 2.857 km of ground. */
export const zoomOf = (metresPerPixel: number) => 20_000 / 7 / metresPerPixel;

export class Names {
  private capitals: { change: number; list: Capital[] } | null = null;

  constructor(readonly file: NameFile) {}

  labelsAt(date: number): Label[] {
    return this.file.labels.filter(({ period }) => inPeriod(date, period));
  }

  /** The capitals of a date. Dates without a change between them give the same list. */
  capitalsAt(date: number): Capital[] {
    const { capitals, changes } = this.file;
    const next = changes.findIndex((change) => change.date > date);
    const change = next < 0 ? changes.length : next;
    if (this.capitals?.change !== change) {
      const there = new Set<number>();
      for (const { added, removed } of changes.slice(0, change)) {
        for (const i of removed) there.delete(i);
        for (const i of added) there.add(i);
      }
      this.capitals = { change, list: [...there].map((i) => capitals[i]!) };
    }
    return this.capitals.list;
  }
}

/** Degrees within which a place counts as a capital's own. Links keep fewer decimals than this. */
const SAME_PLACE = 0.01;

/** The capitals at a place: more than one where states shared it. */
export function capitalsAround(capitals: readonly Capital[], { lat, lon }: { lat: number; lon: number }): Capital[] {
  return capitals.filter(({ at }) => Math.abs(at[0] - lon) < SAME_PLACE && Math.abs(at[1] - lat) < SAME_PLACE);
}
