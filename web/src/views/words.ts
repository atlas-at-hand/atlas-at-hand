// Dates and numbers of wars in the page's words.

import { formatSpan, formatWritten } from '../chronology';
import { eraLabels, locale, t } from '../i18n';
import type { WarEntry } from '../wars/wars';

const circa = (date: string) => t('warCirca', { date });

/** A date of the source's text, for the page. */
export const written = (date: string) => formatWritten(date, { locale, eraLabels, circa });

export const warYears = ({ start, end, circa: about }: Pick<WarEntry, 'start' | 'end' | 'circa'>) =>
  formatSpan(start, end, {
    locale, eraLabels, today: t('warOngoing'),
    circa, approximate: [about?.includes('s') ?? false, about?.includes('e') ?? false],
  });

export const stepCount = (count: number) =>
  count === 0 ? t('warNoSteps') : count === 1 ? t('warOneStep') : t('warSteps', { count });
