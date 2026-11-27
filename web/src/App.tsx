import { type FormEvent, useEffect, useMemo, useState } from 'react';
import { formatYear, parseYear } from './chronology';
import { parseCoordinates } from './coordinates';
import { type ActiveLayer, activeLayers, snapshotAsset, useCatalogue } from './data/catalogue';
import { shownDate, sourceDate } from './data/describe';
import { eraLabels, locale, t } from './i18n';
import { LAYERS, MAX_YEAR, MIN_YEAR, VIEW_MODES } from './state/mapState';
import { store, useMapState } from './state/store';
import { CesiumView, type Overlay } from './views/CesiumView';
import { TextView } from './views/TextView';

// Height for the camera after a coordinate search, in metres.
const SEARCH_HEIGHT = 1_500_000;

export function App() {
  const state = useMapState();
  const { catalogue, status } = useCatalogue(state.release);
  const active = useMemo(
    () => activeLayers(catalogue, state.layers, state.year),
    [catalogue, state.layers, state.year],
  );
  const overlays = useMemo<Overlay[]>(
    () =>
      active.flatMap(({ product, snapshot }) => {
        const asset = snapshotAsset(state.release, product, snapshot);
        return asset
          ? [{ group: product.id, key: asset.url, asset, rectangle: product.rectangle, credit: product.attribution }]
          : [];
      }),
    [active, state.release],
  );
  return (
    <div className="app">
      <aside className="panel">
        <h1>{t('appTitle')}</h1>
        <SearchBox />
        <DateControl year={state.year} />
        <fieldset>
          <legend>{t('layers')}</legend>
          {status === 'missing' && <p className="notice">{t('catalogueMissing', { release: state.release })}</p>}
          {status === 'error' && <p className="error">{t('catalogueError')}</p>}
          {LAYERS.map((layer) => (
            <div key={layer} className="layer">
              <label className="check">
                <input
                  type="checkbox"
                  checked={state.layers.includes(layer)}
                  onChange={() => store.toggleLayer(layer)}
                />
                {t(`layer.${layer}`)}
              </label>
              <LayerStatus entry={active.find((a) => a.layer === layer)} />
            </div>
          ))}
        </fieldset>
        <fieldset className="modes">
          <legend>{t('view')}</legend>
          {VIEW_MODES.map((mode) => (
            <button
              key={mode}
              type="button"
              aria-pressed={state.mode === mode}
              onClick={() => store.setMode(mode)}
            >
              {t(`mode.${mode}`)}
            </button>
          ))}
        </fieldset>
      </aside>
      <main className="view">
        {state.mode === 'text' ? (
          <TextView state={state} active={active} />
        ) : (
          <CesiumView
            mode={state.mode}
            camera={state.camera}
            overlays={overlays}
            onCameraChange={store.setCamera}
          />
        )}
      </main>
    </div>
  );
}

/** The date a layer actually shows, its source date, and its legend. */
function LayerStatus({ entry }: { entry: ActiveLayer | undefined }) {
  if (!entry) return null;
  return (
    <div className="layer-status" data-testid={`layer-status-${entry.layer}`}>
      <p>
        {t('shown')}: {shownDate(entry)}
        <br />
        {sourceDate(entry)}
      </p>
      <ul className="legend">
        {entry.product.legend.map(({ label, colour }) => (
          <li key={label}>
            <span className="swatch" style={{ background: colour }} />
            {label}
          </li>
        ))}
      </ul>
      {!entry.product.publishable && <p className="notice">{t('internalOnly')}</p>}
    </div>
  );
}

function SearchBox() {
  const [query, setQuery] = useState('');
  const [invalid, setInvalid] = useState(false);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const target = parseCoordinates(query);
    setInvalid(target === null);
    if (target) store.setCamera({ ...target, height: SEARCH_HEIGHT });
  };
  return (
    <form onSubmit={submit} role="search">
      <label htmlFor="search">{t('search')}</label>
      <input
        id="search"
        value={query}
        placeholder={t('searchPlaceholder')}
        aria-invalid={invalid}
        aria-describedby={invalid ? 'search-error' : undefined}
        onChange={(event) => setQuery(event.target.value)}
      />
      {invalid && (
        <p id="search-error" className="error">
          {t('searchInvalid')}
        </p>
      )}
    </form>
  );
}

function DateControl({ year }: { year: number }) {
  const formatted = formatYear(year, locale, eraLabels);
  const [draft, setDraft] = useState(formatted);
  const [invalid, setInvalid] = useState(false);
  useEffect(() => {
    setDraft(formatted);
    setInvalid(false);
  }, [formatted]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    try {
      store.setYear(parseYear(draft));
    } catch {
      setInvalid(true);
    }
  };
  return (
    <form onSubmit={submit}>
      <label htmlFor="date">{t('date')}</label>
      <input
        id="date"
        value={draft}
        aria-invalid={invalid}
        aria-describedby={invalid ? 'date-error' : undefined}
        onChange={(event) => setDraft(event.target.value)}
      />
      <input
        type="range"
        aria-label={t('date')}
        min={MIN_YEAR}
        max={MAX_YEAR}
        step={1}
        value={year}
        onChange={(event) => store.setYear(Number(event.target.value))}
      />
      {invalid && (
        <p id="date-error" className="error">
          {t('dateInvalid')}
        </p>
      )}
    </form>
  );
}
