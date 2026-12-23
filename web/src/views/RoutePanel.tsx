// What the atlas tells of a chosen trade route, with its sources.

import { t } from '../i18n';
import type { Route } from '../roads/roads';
import { goodsOf, routeYears } from './words';

export function RoutePanel({ route, onClose }: { route: Route; onClose: () => void }) {
  const { name, note, sources, years: [first, last] } = route;
  return (
    <section className="war route" data-testid="route-panel">
      <header>
        <h2>{name}</h2>
        <button type="button" onClick={onClose}>{t('inspectClose')}</button>
      </header>
      <p>{routeYears(first, last)}. {goodsOf(route)}</p>
      <p>{note}</p>
      <p className="meta">{t('routeEstimate')} {sources.length > 0 && t('peopleSources', { sources: sources.join('; ') })}</p>
    </section>
  );
}
