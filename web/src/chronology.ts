// Astronomical-year chronology for the interface. Year 0 is 1 BCE.
// pipeline/src/atlas/chronology.py implements the same rules, and
// shared/chronology-cases.json tests both.

import { numberFormat } from './numberFormat';

export type Era = 'BCE' | 'CE';

export interface EraYear {
  year: number;
  era: Era;
}

const ERA_ALIASES: Record<string, Era> = { BCE: 'BCE', BC: 'BCE', CE: 'CE', AD: 'CE' };
const LABEL = /^\s*(\d{1,3}(?:,\d{3})+|\d+)\s*([A-Za-z]+)\s*$/;

export function fromEra(year: number, era: Era): number {
  if (!Number.isInteger(year) || year < 1) {
    throw new RangeError(`BCE/CE years start at 1, got ${year} ${era}`);
  }
  return era === 'CE' ? year : 1 - year;
}

export function toEra(astronomicalYear: number): EraYear {
  return astronomicalYear >= 1
    ? { year: astronomicalYear, era: 'CE' }
    : { year: 1 - astronomicalYear, era: 'BCE' };
}

/** Parse '20000 BCE', '20,000 BC', '1950 CE' or '1950 AD'. The era is required. */
export function parseYear(text: string): number {
  const match = LABEL.exec(text);
  const era = match ? ERA_ALIASES[match[2]!.toUpperCase()] : undefined;
  if (!match || !era) {
    throw new RangeError(`Expected a year with an era, such as "20000 BCE", got "${text}"`);
  }
  return fromEra(Number(match[1]!.replaceAll(',', '')), era);
}

/** Format an astronomical year for display, such as "20,000 BCE" or "1950 CE". */
export function formatYear(
  astronomicalYear: number,
  locale = 'en',
  eraLabels: Record<Era, string> = { BCE: 'BCE', CE: 'CE' },
): string {
  const { year, era } = toEra(astronomicalYear);
  // Group digits from five digits up: 2026 CE but 20,000 BCE.
  const digits = numberFormat(locale, { useGrouping: year >= 10_000 }).format(year);
  return `${digits} ${eraLabels[era]}`;
}

export interface SpanWords {
  locale?: string;
  eraLabels?: Record<Era, string>;
  /** What stands for the end of something that goes on. */
  today: string;
  circa: (date: string) => string;
  /** Whether the start and the end are approximate. */
  approximate?: [boolean, boolean];
}

/** Format a start and an end, such as "1674–1679 CE" or "3 BCE–14 CE". The era stands once if both share it. */
export function formatSpan(start: number, end: number | null, words: SpanWords): string {
  const { locale, eraLabels, today, circa, approximate: [about, until] = [false, false] } = words;
  const year = (value: number, approximate: boolean, era: boolean) => {
    const full = formatYear(value, locale, eraLabels);
    const text = era ? full : full.slice(0, full.lastIndexOf(' '));
    return approximate ? circa(text) : text;
  };
  if (end === start) return year(start, about || until, true);
  const shared = end !== null && toEra(start).era === toEra(end).era;
  return `${year(start, about, !shared)}–${end === null ? today : year(end, until, true)}`;
}

/**
 * Format a date as World at War's content writes it: "1945-09-02", "1679-09", "-480" or
 * "c. -2334". Anything else, such as "Spring 1676", is words already and stays as it is.
 */
export function formatWritten(date: string, { locale, eraLabels, circa }: Pick<SpanWords, 'locale' | 'eraLabels' | 'circa'>): string {
  const about = /^c\. (-?\d.*)$/.exec(date);
  if (about) return circa(formatWritten(about[1]!, { locale, eraLabels, circa }));
  const match = /^(-?)(\d{1,4})(?:-(0[1-9]|1[0-2])(?:-(0[1-9]|[12]\d|3[01]))?)?$/.exec(date);
  if (!match || Number(match[2]) === 0) return date;
  const [, before, digits, month, day] = match;
  const year = before ? formatYear(fromEra(Number(digits), 'BCE'), locale, eraLabels) : String(Number(digits));
  if (!month) return year;
  // The year 2000 has every day a month can have.
  const named = new Intl.DateTimeFormat(locale === 'en' ? 'en-GB' : locale, { month: 'long', day: day ? 'numeric' : undefined, timeZone: 'UTC' })
    .format(Date.UTC(2000, Number(month) - 1, Number(day ?? 1)));
  return `${named} ${year}`;
}
