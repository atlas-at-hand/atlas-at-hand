// Dates and numbers of wars in the page's words.

import { formatSpan, formatWritten } from '../chronology';
import { eraLabels, locale, t } from '../i18n';
import type { CommanderEntry } from '../regions/timeline';
import type { Route } from '../roads/roads';
import type { WarEntry } from '../wars/wars';

const circa = (date: string) => t('warCirca', { date });

/** A date of the source's text, for the page. */
export const written = (date: string) => formatWritten(date, { locale, eraLabels, circa });

export const warYears = ({ start, end, circa: about }: Pick<WarEntry, 'start' | 'end' | 'circa'>) =>
  formatSpan(start, end, {
    locale, eraLabels, today: t('warOngoing'),
    circa, approximate: [about?.includes('s') ?? false, about?.includes('e') ?? false],
  });

/** The years in which a commander lived. */
export const lifeYears = ({ born, died, circa: about }: Pick<CommanderEntry, 'born' | 'died' | 'circa'>) => warYears({ start: born, end: died, circa: about });

/** The years of a battle, an event or a voyage. */
export const happeningYears = ([first, last]: readonly [number, number]) => formatSpan(first, last, { locale, eraLabels, today: '', circa: String });

export const stepCount = (count: number) =>
  count === 0 ? t('warNoSteps') : count === 1 ? t('warOneStep') : t('warSteps', { count });

/** The years of a trade route, up to today if it is still in use. */
export const routeYears = (first: number, last: number) => formatSpan(first, last >= new Date().getFullYear() ? null : last, { locale, eraLabels, today: t('warOngoing'), circa: String });

/** What went along a trade route, such as "Silk, horses." */
export function goodsOf({ goods }: Pick<Route, 'goods'>): string {
  const list = goods.join(', ');
  return list && `${list[0]!.toLocaleUpperCase(locale)}${list.slice(1)}.`;
}
