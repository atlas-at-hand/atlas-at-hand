// Where years lie on the dial and on the long slider below it. Years are astronomical.

import { toEra } from '../chronology';
import { MAX_YEAR, MIN_YEAR } from '../state/mapState';

/** 3000 BCE, when World at War's borders begin. Nothing on the map is dated to the year before. */
const YEARLY_FROM = -2999;
/** How many years one notch of the dial stands for before then. */
const EARLY_NOTCH = 10;

/** The notch of a year: one for every year from 3000 BCE on, and one for every ten years before. */
export const notchOf = (year: number) =>
  year >= YEARLY_FROM ? year : YEARLY_FROM + (year - YEARLY_FROM) / EARLY_NOTCH;

export const yearOfNotch = (notch: number) =>
  Math.round(notch >= YEARLY_FROM ? notch : YEARLY_FROM + (notch - YEARLY_FROM) * EARLY_NOTCH);

/** The year some notches later, or earlier if negative. */
export const turned = (year: number, notches: number) =>
  Math.min(MAX_YEAR, Math.max(MIN_YEAR, yearOfNotch(notchOf(year) + notches)));

/** Whether a notch is one of every `step`, as historians count: 480 BCE and 1480 CE are both multiples of 10. */
export const isMultiple = (notch: number, step: number) =>
  toEra(yearOfNotch(notch)).year % (notch >= YEARLY_FROM ? step : step * EARLY_NOTCH) === 0;

const LABEL_STEPS = [10, 20, 25, 50, 100];
/** Room for a label such as "12,250 BCE", in pixels. */
const LABEL_ROOM = 78;

/** Which notches get a small tick, a larger one and a label. */
export function dialSteps(perNotch: number) {
  const minor = [1, 5, 10].find((n) => n * perNotch >= 4) ?? 10;
  const label = LABEL_STEPS.find((n) => n * perNotch >= LABEL_ROOM) ?? 100;
  const major = [label / 2, label].find((n) => Number.isInteger(n / minor));
  return { minor, major, label };
}

// The slider gives recent centuries more room: a year's distance from its end grows with the square root of its age.
const ANCHOR = 2100;
const [FIRST, LAST] = [Math.sqrt(ANCHOR - MIN_YEAR), Math.sqrt(ANCHOR - MAX_YEAR)];

/** Where a year lies on the slider, from 0 to 1. */
export const positionOf = (year: number) => (FIRST - Math.sqrt(ANCHOR - year)) / (FIRST - LAST);

export const yearAtPosition = (position: number) =>
  Math.round(ANCHOR - (FIRST - position * (FIRST - LAST)) ** 2);

/** The years named under the slider: 20,000 BCE, 5000 BCE, 1 CE and today. */
export const SLIDER_YEARS = [MIN_YEAR, -4999, 1, MAX_YEAR];
