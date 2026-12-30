// Who holds each area in a year, from a release's index and its files of border
// changes (pipeline/src/atlas/derivations/world_at_war.py). Ported from World at
// War's site/border-timeline.js and map-at-date.js.
//
// Years are astronomical. A date is a year with the month and the day behind the
// point: 1648.1024 is 24 October 1648. The map shows a year as it stood at its end.

/** The date a year is shown at. */
export const endOf = (year: number) => year + 0.9999;
export const yearOf = (date: number) => Math.floor(date);

export interface Polity {
  id: string;
  name: string;
  colour: string;
  /** Paler, for when other polities matter. */
  muted: string;
  /** Earlier names, oldest first, each held until its date. */
  names?: [until: number, name: string][];
  /** Places for its name, the best first: longitude and latitude. */
  hints?: [number, number][];
}

/** From a date until another, the end not included. Null leaves that side open. */
export type Period = [from: number | null, until: number | null];

export interface TreatyLine {
  name: string;
  /** One for each side. */
  inks: [string, string];
  periods: Period[];
  /** Longitude and latitude. */
  lines: [number, number][][];
}

export interface CommanderEntry {
  id: string;
  name: string;
  /** Years. */
  born: number;
  died: number;
  /** Which of them are approximate: the birth, the death or both. Releases before January 2027 do not say. */
  circa?: 's' | 'e' | 'se';
}

export interface RegionIndex {
  regions: string;
  polities: Polity[];
  /** The year of every border change, in order. */
  years: number[];
  /** Files of changes, and the number of the first change in each. */
  changes: { start: number; path: string }[];
  /** When each dated lake, canal, drowned river or marsh shows. */
  water: Period[][];
  treaty_lines: TreatyLine[];
  /** The file of peoples.ts. */
  peoples: string;
  /** The list of wars.ts. Each war's own file lies in the folder of the same name. */
  wars: string;
  /** The steps of all wars in short (wars/stories.ts). */
  steps: string;
  /** When and where each state was (StateTime in search/search.ts). */
  states: string;
  /** Today's countries by ISO code: the middle of their land, and its width and height in kilometres. Null without a place. */
  countries: Record<string, [lon: number, lat: number, width: number, height: number] | null>;
  /** The world region World at War lists each country under, such as "europe". Missing in releases before 2026-12-19. */
  country_regions?: Record<string, string>;
  /** In order of birth. Each one's own file lies in the folder "commanders". */
  commanders: CommanderEntry[];
  /** The file of names.ts. */
  names: string;
}

export interface Change {
  /** As the source writes it. */
  date: string;
  note: string;
  /** Area and new owner in turn. Owner -1 is none. */
  owners: number[];
}

export interface ChangeFile {
  /** Every area's owner before the first change. */
  base: number[];
  entries: Change[];
}

export const inPeriod = (date: number, [from, until]: Period) =>
  (from === null || date >= from) && (until === null || date < until);

export const shows = (date: number, periods: readonly Period[]) => periods.some((period) => inPeriod(date, period));

export function polityName(polity: Polity, date: number): string {
  return polity.names?.find(([until]) => date < until)?.[1] ?? polity.name;
}

/** Owner lists kept, so going back to a year is instant and gives the same list. */
const KEPT = 40;

export class Timeline {
  private readonly files = new Map<number, Promise<ChangeFile>>();
  private readonly known = new Map<number, Int16Array>();

  constructor(
    readonly index: RegionIndex,
    private readonly load: (path: string) => Promise<ChangeFile>,
  ) {}

  /** The number of the last change by the end of a year, or -1. */
  changeAt(year: number): number {
    const { years } = this.index;
    let [low, high] = [0, years.length];
    while (low < high) {
      const middle = (low + high) >> 1;
      if (years[middle]! <= year) low = middle + 1;
      else high = middle;
    }
    return low - 1;
  }

  /**
   * Every area's owner at the end of a year, or after a change: a polity's number, or -1.
   * Null before the first change.
   */
  async owners(year: number, change = this.changeAt(year)): Promise<Int16Array | null> {
    if (change < 0) return null;
    const file = this.fileOf(change);
    const { base, entries } = await this.file(file);
    let owners = this.known.get(change);
    if (!owners) {
      owners = new Int16Array(base);
      const { start } = this.index.changes[file]!;
      for (const { owners: changes } of entries.slice(0, change - start + 1)) {
        for (let n = 0; n < changes.length; n += 2) owners[changes[n]!] = changes[n + 1]!;
      }
      if (this.known.size >= KEPT) this.known.delete(this.known.keys().next().value!);
      this.known.set(change, owners);
    }
    return owners;
  }

  /** The change that gave an area its owner in a year, or by the change `last`. */
  async lastChange(atom: number, year: number, last = this.changeAt(year)): Promise<{ year: number; change: Change } | null> {
    if (last < 0) return null;
    for (let file = this.fileOf(last); file >= 0; file--) {
      const { start } = this.index.changes[file]!;
      const { entries } = await this.file(file);
      for (let i = Math.min(last - start, entries.length - 1); i >= 0; i--) {
        const { owners } = entries[i]!;
        for (let n = 0; n < owners.length; n += 2) {
          if (owners[n] === atom) return { year: this.index.years[start + i]!, change: entries[i]! };
        }
      }
    }
    return null;
  }

  private fileOf(change: number): number {
    return this.index.changes.filter(({ start }) => start <= change).length - 1;
  }

  private file(number: number): Promise<ChangeFile> {
    let file = this.files.get(number);
    if (!file) {
      file = this.load(this.index.changes[number]!.path);
      // Forget a failure, so a later date can try again.
      file.catch(() => this.files.delete(number));
      this.files.set(number, file);
    }
    return file;
  }
}
