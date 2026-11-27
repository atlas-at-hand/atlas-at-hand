// Display text for a layer's provenance, shared by the panel and the text view.

import { formatYear } from '../chronology';
import { eraLabels, locale, t } from '../i18n';
import type { ActiveLayer } from './catalogue';

export function shownDate({ snapshot }: ActiveLayer): string {
  return formatYear(snapshot.year, locale, eraLabels);
}

export function sourceDate({ product, snapshot }: ActiveLayer): string {
  return t(product.epoch_assumed ? 'epochAssumed' : 'epochStated', {
    date: snapshot.original_date,
    unit: snapshot.original_unit,
    epoch: product.epoch,
  });
}

/** Two significant figures: the source grids are not more precise than that. */
export function formatResolution(metres: number | null): string {
  if (metres === null) return t('resolutionUnknown');
  const format = new Intl.NumberFormat(locale, { maximumSignificantDigits: 2 });
  return metres >= 1000 ? `${format.format(metres / 1000)} km` : `${format.format(metres)} m`;
}
