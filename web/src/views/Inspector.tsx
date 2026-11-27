import { useMemo } from 'react';
import { formatCoordinates } from '../coordinates';
import { type ActiveLayer, alternatives, type Catalogue } from '../data/catalogue';
import { describeAnomaly, describeReading, formatSeaLevel, shownDate, sourceDate } from '../data/describe';
import { NEARBY_KM, nearby, type Observation } from '../data/observations';
import { type Reading, useReadings } from '../data/inspect';
import { locale, t } from '../i18n';
import { store } from '../state/store';

interface Props {
  release: string;
  catalogue: Catalogue | null;
  point: { lat: number; lon: number } | null;
  year: number;
  active: ActiveLayer[];
  /** Layers at the compare date, when comparing. */
  compare: ActiveLayer[] | null;
  observations: Observation[];
  /** The reconstruction the observations are compared against. */
  reconstructionId: string | null;
}

const MAX_NEARBY = 5;

/**
 * Values at the inspected point: each layer's value for the shown date, how it
 * was made, the other reconstructions' values, and the compare date's value.
 */
export function Inspector({ release, catalogue, point, year, active, compare, observations, reconstructionId }: Props) {
  const rows = useMemo(
    () =>
      active.map((entry) => ({
        entry,
        others: catalogue ? alternatives(catalogue, entry, year) : [],
        compared: compare?.find((c) => c.layer === entry.layer) ?? null,
      })),
    [active, catalogue, year, compare],
  );
  const entries = useMemo(
    () => rows.flatMap(({ entry, others, compared }) => [entry, ...others, ...(compared ? [compared] : [])]),
    [rows],
  );
  const readings = useReadings(release, entries, point);

  const close = useMemo(() => (point ? nearby(observations, point, year).slice(0, MAX_NEARBY) : []), [observations, point, year]);

  if (!point) return <p className="hint">{t('inspectHint')}</p>;
  const readable = rows.filter(({ entry }) => entry.snapshot.values);
  return (
    <section className="inspector" data-testid="inspector" aria-live="polite">
      <header>
        <h2>{t('inspectTitle')}</h2>
        <button type="button" onClick={() => store.setInspect(null)}>
          {t('inspectClose')}
        </button>
      </header>
      {/* Two decimals, about 1 km: the finest grid shown is 2 arc-minutes (3.7 km). */}
      <p>{formatCoordinates(point, 2)}</p>
      {readable.length === 0 && <p>{t('inspectNothing')}</p>}
      {readable.length > 0 && !readings && <p>{t('inspectLoading')}</p>}
      {readings &&
        readable.map(({ entry, others, compared }) => (
          <div key={entry.layer} className="reading" data-testid={`reading-${entry.layer}`}>
            <h3>{t(`layer.${entry.layer}`)}</h3>
            <ReadingLines reading={readings.get(entry)} />
            <p className="meta">
              {entry.product.reconstruction}, {sourceDate(entry)}
            </p>
            {others.map((other) => (
              <p key={other.product.id} className="alternative">
                {t('inspectAlternative', { reconstruction: other.product.reconstruction, date: sourceDate(other) })}:{' '}
                {readingText(readings.get(other))}
              </p>
            ))}
            {compared && (
              <p className="compared">
                {shownDate(compared)}: {readingText(readings.get(compared))}
              </p>
            )}
          </div>
        ))}
      {close.length > 0 && (
        <div className="reading" data-testid="reading-observations">
          <h3>{t('obsNearby', { km: NEARBY_KM })}</h3>
          {close.map((o) => (
            <p key={o.id} className="meta">
              {observationLine(o, reconstructionId)}
            </p>
          ))}
        </div>
      )}
    </section>
  );
}

function observationLine(o: Observation, reconstructionId: string | null): string {
  const model = reconstructionId ? o.models[reconstructionId]?.rsl : null;
  return t('obsLine', {
    type: t(`obsType.${o.type}`),
    age: new Intl.NumberFormat(locale).format(o.age_bp),
    uncertainty: new Intl.NumberFormat(locale).format(o.age_uncertainty),
    observed: formatSeaLevel(o.rsl),
    low: formatSeaLevel(o.rsl - o.rsl_lower),
    high: formatSeaLevel(o.rsl + o.rsl_upper),
    model: model === null || model === undefined ? t('notAvailable') : formatSeaLevel(model, 0),
  });
}

function readingText(reading: Reading | undefined): string {
  return reading ? describeReading(reading) : t('readingNone');
}

function ReadingLines({ reading }: { reading: Reading | undefined }) {
  const anomaly = reading && describeAnomaly(reading);
  return (
    <>
      <p className="value">{readingText(reading)}</p>
      {anomaly && <p className="meta">{anomaly}</p>}
    </>
  );
}
