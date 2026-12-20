// Display text for a layer's provenance, shared by the panel and the text view.

import { formatYear } from '../chronology';
import { eraLabels, locale, t } from '../i18n';
import type { ActiveLayer, VectorSet } from './catalogue';
import type { Reading } from './inspect';
import type { Observation } from './observations';
import { numberFormat } from '../numberFormat';

/** That a set of areas and lines does not cover a date, and when it does. */
export function notMapped({ first_year, last_year }: Pick<VectorSet, 'first_year' | 'last_year'>, date: number): string {
  if (date < first_year) return t('notMappedBefore', { date: formatYear(first_year, locale, eraLabels) });
  return t('notMappedAfter', { date: formatYear(last_year!, locale, eraLabels) });
}

export function shownDate({ snapshot }: ActiveLayer): string {
  return formatYear(snapshot.year, locale, eraLabels);
}

export function sourceDate({ product, snapshot }: ActiveLayer): string {
  // Only ages counted back from a present need to say which one.
  const key = snapshot.original_unit === 'CE' ? 'epochNone' : product.epoch_assumed ? 'epochAssumed' : 'epochStated';
  return t(key, {
    date: snapshot.original_date,
    unit: snapshot.original_unit,
    epoch: product.epoch,
  });
}

/** An observation's age, naming the epoch when the provider does not document it. */
export function observationAge(o: Observation): string {
  const number = numberFormat(locale);
  const values = { age: number.format(o.age_bp), uncertainty: number.format(o.age_uncertainty) };
  if (!o.epoch_assumed) return t('obsAge', values);
  return t('obsAgeAssumed', { ...values, method: o.dating_method ?? t('obsMethodUnknown'), epoch: o.epoch });
}

/** Two significant figures: the source grids are not more precise than that. */
export function formatResolution(metres: number | null): string {
  if (metres === null) return t('resolutionUnknown');
  const format = numberFormat(locale, { maximumSignificantDigits: 2 });
  return metres >= 1000 ? `${format.format(metres / 1000)} km` : `${format.format(metres)} m`;
}

/**
 * Metres rounded to 10 m. The inputs are a 3.7 km mean of GEBCO plus a model
 * change with unquantified uncertainty, so single metres would overstate them.
 */
export function formatMetres(metres: number, signed = false, step = 10): string {
  const rounded = Math.round(metres / step) * step + 0;
  const format = numberFormat(locale, {
    signDisplay: signed ? 'exceptZero' : 'auto',
    maximumFractionDigits: step < 1 ? 1 : 0,
  });
  return `${format.format(rounded)} m`;
}

/** The main line for a reading: what the layer says at the point. */
export function describeReading({ entry, value, failed }: Reading): string {
  if (failed) return t('readingFailed');
  const values = entry.product.values;
  if (entry.product.values?.quantity === 'thickness') {
    return value === null ? t('readingNoIce') : t('readingThickness', { value: formatMetres(value) });
  }
  if (value === null || !values) return t('readingNone');
  if (values.quantity === 'surface_class') {
    return values.classes.find((c) => c.value === value)?.label ?? t('readingNone');
  }
  if (entry.layer === 'coastline') return value > 0 ? t('readingLand') : t('readingSea');
  return t(entry.product.variant === 'bedrock' ? 'readingBedrock' : 'readingElevation', { value: formatMetres(value) });
}

/** How an anomaly-method value splits into the modern base and the reconstruction's change. */
export function describeAnomaly({ value, base }: Reading): string | null {
  if (value === null || base === null) return null;
  return t('readingAnomaly', { base: formatMetres(base), change: formatMetres(value - base, true) });
}

/** Observed sea level keeps a decimal; the provider gives tenths of a metre. */
export function formatSeaLevel(metres: number, digits = 1): string {
  const format = numberFormat(locale, { maximumFractionDigits: digits, minimumFractionDigits: digits });
  return `${format.format(metres + 0)} m`;
}
