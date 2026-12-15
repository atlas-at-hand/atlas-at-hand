import { formatYear } from '../chronology';
import { formatCoordinates } from '../coordinates';
import type { ActiveLayer, VectorSet } from '../data/catalogue';
import { formatResolution, shownDate, sourceDate } from '../data/describe';
import { useHolders } from '../data/vectors';
import { eraLabels, locale, t } from '../i18n';
import type { Timeline } from '../regions/timeline';
import type { MapState } from '../state/mapState';

interface Props {
  state: MapState;
  active: ActiveLayer[];
  /** Layers at the compare date, when comparing. */
  compare: ActiveLayer[] | null;
  vectors: VectorSet[];
  timeline: Timeline | null;
}

export function TextView({ state, active, compare, vectors, timeline }: Props) {
  return (
    <article className="text-view" data-testid="text-view">
      <h2>{formatYear(state.year, locale, eraLabels)}</h2>
      <dl>
        <dt>{t('location')}</dt>
        <dd>{formatCoordinates(state.camera)}</dd>
        <dt>{t('release')}</dt>
        <dd>{state.release}</dd>
        {state.compareYear !== null && (
          <>
            <dt>{t('compareDate')}</dt>
            <dd>{formatYear(state.compareYear, locale, eraLabels)}</dd>
          </>
        )}
      </dl>
      {state.layers.length === 0 && <p>{t('noLayers')}</p>}
      {state.layers.map((layer) => {
        const entry = active.find((a) => a.layer === layer);
        const set = vectors.find((v) => v.layer === layer);
        return (
          <section key={layer}>
            <h3>{t(`layer.${layer}`)}</h3>
            {entry ? (
              <LayerDetails entry={entry} compared={compare?.find((c) => c.layer === layer)} />
            ) : set ? (
              <VectorDetails set={set} year={state.year} timeline={timeline} />
            ) : (
              <p>{t('noData')}</p>
            )}
          </section>
        );
      })}
    </article>
  );
}

function VectorDetails({ set, year, timeline }: { set: VectorSet; year: number; timeline: Timeline | null }) {
  const names = useHolders(set.layer === 'states' ? timeline : null, year);
  if (year < set.first_year) {
    return <p>{t('notMappedBefore', { date: formatYear(set.first_year, locale, eraLabels) })}</p>;
  }
  return (
    <>
      {!set.publishable && <p className="notice">{t('internalOnly')}</p>}
      <dl>
        {names.length > 0 && (
          <>
            <dt>{t('holdersTitle')}</dt>
            <dd>{names.join('; ')}</dd>
          </>
        )}
        <dt>{t('evidence')}</dt>
        <dd>
          {t(`evidence.${set.evidence_class}`)}: {set.title}
        </dd>
        <dt>{t('uncertainty')}</dt>
        <dd>{set.uncertainty.state === 'unknown' ? t('uncertaintyUnknown') : (set.uncertainty.text ?? set.uncertainty.state)}</dd>
        <dt>{t('method')}</dt>
        <dd>{set.method}</dd>
        <dt>{t('source')}</dt>
        <dd>{set.citation}</dd>
      </dl>
    </>
  );
}

function LayerDetails({ entry, compared }: { entry: ActiveLayer; compared: ActiveLayer | undefined }) {
  const { product } = entry;
  return (
    <>
      {!product.publishable && <p className="notice">{t('internalOnly')}</p>}
      <dl>
        <dt>{t('shown')}</dt>
        <dd>{shownDate(entry)}</dd>
        <dt>{t('originalDate')}</dt>
        <dd>{sourceDate(entry)}</dd>
        {compared && (
          <>
            <dt>{t('compareDate')}</dt>
            <dd>
              {shownDate(compared)}, {sourceDate(compared)}
            </dd>
          </>
        )}
        <dt>{t('evidence')}</dt>
        <dd>
          {t(`evidence.${product.evidence_class}`)}: {product.reconstruction}
        </dd>
        <dt>{t('resolution')}</dt>
        <dd>{formatResolution(product.spatial_resolution_m)}</dd>
        <dt>{t('uncertainty')}</dt>
        <dd>
          {product.uncertainty.state === 'unknown'
            ? t('uncertaintyUnknown')
            : (product.uncertainty.text ?? product.uncertainty.state)}
        </dd>
        <dt>{t('method')}</dt>
        <dd>{product.method}</dd>
        <dt>{t('source')}</dt>
        <dd>{product.citation}</dd>
      </dl>
    </>
  );
}
