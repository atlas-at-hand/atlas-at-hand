import { formatYear } from '../chronology';
import { formatCoordinates } from '../coordinates';
import type { ActiveLayer } from '../data/catalogue';
import { formatResolution, shownDate, sourceDate } from '../data/describe';
import { eraLabels, locale, t } from '../i18n';
import type { MapState } from '../state/mapState';

interface Props {
  state: MapState;
  active: ActiveLayer[];
  /** Layers at the compare date, when comparing. */
  compare: ActiveLayer[] | null;
}

export function TextView({ state, active, compare }: Props) {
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
        return (
          <section key={layer}>
            <h3>{t(`layer.${layer}`)}</h3>
            {entry ? <LayerDetails entry={entry} compared={compare?.find((c) => c.layer === layer)} /> : <p>{t('noData')}</p>}
          </section>
        );
      })}
    </article>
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
