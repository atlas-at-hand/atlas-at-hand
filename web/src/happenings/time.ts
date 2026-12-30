// The dates and hours of a happening. Days are Julian day numbers, and dates before 15 October 1582 are in the Julian
// calendar, as historians write them. atlas/derivations/happenings.py counts the same way.

import { formatYear } from '../chronology';
import { eraLabels, locale, t } from '../i18n';

export const DAY = 1440;
const GREGORIAN = 2_299_161;

export interface Day {
  /** Astronomical. */
  year: number;
  month: number;
  day: number;
}

/** The date of a Julian day number (Richards's method). */
export function dateOf(number: number): Day {
  const b = number >= GREGORIAN ? Math.floor((4 * (number + 32_044) + 3) / 146_097) : 0;
  const c = number >= GREGORIAN ? number + 32_044 - Math.floor((146_097 * b) / 4) : number + 32_082;
  const d = Math.floor((4 * c + 3) / 1461);
  const e = c - Math.floor((1461 * d) / 4);
  const m = Math.floor((5 * e + 2) / 153);
  return { year: 100 * b + d - 4800 + Math.floor(m / 10), month: m + 3 - 12 * Math.floor(m / 10), day: e - Math.floor((153 * m + 2) / 5) + 1 };
}

export const dayAt = (first: number, minute: number): Day => dateOf(first + Math.floor(minute / DAY));

/** Such as "15 March 44 BCE". */
export function formatDay({ year, month, day }: Day, withYear = true): string {
  // The year 2000 has every day a month can have.
  const named = new Intl.DateTimeFormat(locale === 'en' ? 'en-GB' : locale, { month: 'long', day: 'numeric', timeZone: 'UTC' }).format(Date.UTC(2000, month - 1, day));
  if (!withYear) return named;
  return `${named} ${year >= 1000 ? year : formatYear(year, locale, eraLabels)}`;
}

/** Such as "11:40". */
export function formatHour(minute: number): string {
  const inDay = ((Math.floor(minute) % DAY) + DAY) % DAY;
  return `${String(Math.floor(inDay / 60)).padStart(2, '0')}:${String(inDay % 60).padStart(2, '0')}`;
}

/** How a story counts its time: its first day, and whether its days and hours are known. */
export interface Dated {
  day: number;
  clock: boolean;
  days?: false;
}

/** The day of a minute, or such as "c. 1003" in a story whose days nobody knows. */
export function formatDate({ day, days }: Dated, minute: number): string {
  const date = dayAt(day, minute);
  return days === false ? t('warCirca', { date: formatYear(date.year, locale, eraLabels) }) : formatDay(date);
}

/** The time of a minute as the player shows it. */
export function formatTime(story: Dated, minute: number): string {
  const { clock } = story;
  const date = formatDate(story, minute);
  return clock ? t('happeningTime', { date, hour: formatHour(minute) }) : date;
}
