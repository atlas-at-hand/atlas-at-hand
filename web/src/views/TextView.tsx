import { formatYear } from '../chronology';
import { formatCoordinates } from '../coordinates';
import { eraLabels, locale, t } from '../i18n';
import type { MapState } from '../state/mapState';

export function TextView({ state }: { state: MapState }) {
  return (
    <article className="text-view" data-testid="text-view">
      <h2>{formatYear(state.year, locale, eraLabels)}</h2>
      <dl>
        <dt>{t('location')}</dt>
        <dd>{formatCoordinates(state.camera)}</dd>
        <dt>{t('release')}</dt>
        <dd>{state.release}</dd>
      </dl>
      {state.layers.length === 0 ? (
        <p>{t('noLayers')}</p>
      ) : (
        state.layers.map((layer) => (
          <section key={layer}>
            <h3>{t(`layer.${layer}`)}</h3>
            <p>{t('noData')}</p>
          </section>
        ))
      )}
    </article>
  );
}
