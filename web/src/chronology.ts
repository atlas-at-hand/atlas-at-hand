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
