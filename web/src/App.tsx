import { type FormEvent, useCallback, useEffect, useMemo, useState } from 'react';
import { formatYear, parseYear } from './chronology';
import { parseCoordinates } from './coordinates';
import {
  type ActiveLayer,
  activeLayers,
  availableVariants,
  type Catalogue,
  gridLayers,
  groundOf,
  reconstructions,
  useCatalogue,
} from './data/catalogue';
import { shownDate, sourceDate } from './data/describe';
import { useObservations } from './data/observations';
import type { VectorSet } from './data/catalogue';
import { activeVectors, type Moment, useNames, useNameScene, usePeoples, useRegionScene, useTimeline } from './data/vectors';
import { loadWar, useMoment, useWar, useWarList } from './data/wars';
import { fitBox, type View } from './gl/view';
import { type Peoples } from './regions/peoples';
import { endOf, shows, type Timeline, yearOf } from './regions/timeline';
import { eraLabels, type MessageKey, locale, t } from './i18n';
import {
  type LayerId,
  LAYERS,
  type MapState,
  MAX_YEAR,
  MEASURING,
  MIN_YEAR,
  type Variant,
  VARIANTS,
  type VariantLayer,
  variantOf,
  VIEW_MODES,
} from './state/mapState';
import { store, useMapState } from './state/store';
import { CameraLink, GlView } from './views/GlView';
import { Inspector } from './views/Inspector';
import { TextView } from './views/TextView';
import { WarList, WarStory } from './views/WarPanel';

// Height for the camera after a coordinate search, in metres.
const SEARCH_HEIGHT = 1_500_000;

function useActive(catalogue: Catalogue | null, state: MapState, year: number | null): ActiveLayer[] | null {
  const { layers, reconstruction, variants } = state;
  return useMemo(
    () => (year === null ? null : activeLayers(catalogue, { layers, year, reconstruction, variants })),
    [catalogue, layers, reconstruction, variants, year],
  );
}

/** What the landscape lies on. */
function useGround(catalogue: Catalogue | null, state: MapState, year: number | null): ActiveLayer | null {
  const { layers, reconstruction, variants } = state;
  return useMemo(
    () => (year === null ? null : groundOf(catalogue, { layers, year, reconstruction, variants })),
    [catalogue, layers, reconstruction, variants, year],
  );
}

/** The reconstruction observations are compared against: the one the coastline layer shows. */
function comparedReconstruction(catalogue: Catalogue | null, state: MapState, active: ActiveLayer[]): string | null {
  return (
    active.find((a) => a.layer === 'coastline')?.product.reconstruction_id ??
    state.reconstruction ??
    reconstructions(catalogue)[0]?.id ??
    null
  );
}

export function App() {
  const state = useMapState();
  const { catalogue, status } = useCatalogue(state.release);
  const active = useActive(catalogue, state, state.year)!;
  const compareActive = useActive(catalogue, state, state.compareYear);
  const ground = useGround(catalogue, state, state.year);
  const compareGround = useGround(catalogue, state, state.compareYear);
  const layers = useMemo(() => gridLayers(state.release, active, ground), [state.release, active, ground]);
  const compareLayers = useMemo(() => gridLayers(state.release, compareActive ?? [], compareGround), [state.release, compareActive, compareGround]);
  const [link] = useState(() => new CameraLink());
  // The inspector lists those near its point, so they load when there is one.
  const observationSet = state.inspect && state.layers.includes('coastline')
    ? catalogue?.observations?.find((o) => o.layer === 'coastline')
    : undefined;
  const observations = useObservations(state.release, observationSet);
  const reconstructionId = comparedReconstruction(catalogue, state, active);
  const vectors = useMemo(() => activeVectors(catalogue, state.layers), [catalogue, state.layers]);
  const [vectorError, setVectorError] = useState<string | null>(null);
  const failed = useCallback((error: unknown) => setVectorError(error instanceof Error ? error.message : String(error)), []);
  useEffect(() => setVectorError(null), [vectors, state.year, state.compareYear]);
  const timeline = useTimeline(state.release, vectors, [state.year, state.compareYear], failed);
  const peoples = usePeoples(state.release, vectors, timeline, failed);
  const names = useNames(state.release, vectors, timeline, failed);
  // The coastline layer draws the coast of the date itself, and in the landscape the sea shows it.
  const natural = layers.some((layer) => layer.kind === 'landscape');
  const coasts = !state.layers.includes('coastline') && !natural;
  const warring = state.layers.includes('wars') && vectors.some((set) => set.layer === 'wars') ? state.war : null;
  const wars = useWarList(state.release, state.layers.includes('wars') ? timeline : null, failed);
  const war = useWar(state.release, timeline, warring?.id ?? null, failed);
  // A link may name a step that is not there.
  const at = Math.min(warring?.step ?? 0, Math.max(0, (war?.steps.length ?? 0) - 1));
  const step = war?.steps[at] ?? null;
  const moment = useMoment(state.year, war, step);
  const compareMoment = useMemo(() => (state.compareYear === null ? null : { date: endOf(state.compareYear) }), [state.compareYear]);
  const regions = useRegionScene(state.release, vectors, timeline, peoples, moment, coasts, natural, failed);
  const compareRegions = useRegionScene(state.release, vectors, timeline, peoples, compareMoment, coasts, natural, failed);
  const mapNames = useNameScene(timeline, names, regions.scene, regions.moment);
  const compareNames = useNameScene(timeline, names, compareRegions.scene, compareRegions.moment);
  const [marker, setMarker] = useState<number | null>(null);
  useEffect(() => setMarker(null), [step]);
  useEffect(() => {
    // The date is the step's, whatever a link says.
    if (warring && step && state.year !== yearOf(step.name_date)) store.setWar(warring, yearOf(step.name_date));
  }, [warring, step, state.year]);
  const openWar = useCallback(async (id: string, number: number) => {
    if (!timeline) return;
    try {
      const next = (await loadWar(state.release, timeline, id)).steps[number];
      store.setWar({ id, step: number }, next && yearOf(next.name_date));
      if (!next) return;
      const [lon, lat, width, height] = next.view;
      const fit = (view: Pick<View, 'viewport' | 'projection'>, covered = 0) =>
        fitBox(view.viewport, view.projection, { lon, lat }, width, height, covered);
      if (!link.fly(fit)) store.setCamera(fit({ viewport: { width: 800, height: 600 }, projection: 'globe' }));
    } catch (error) {
      failed(error);
    }
  }, [timeline, state.release, link, failed]);
  const formatted = (year: number) => formatYear(year, locale, eraLabels);
  const view = (second: boolean, label?: string) => {
    const year = second ? state.compareYear! : state.year;
    const under = second ? compareGround : ground;
    const shown = [...(under ? [under] : []), ...(second ? compareActive! : active)].map((a) => a.product);
    const mapped = [...shown, ...vectors.filter((v) => year >= v.first_year)];
    const { scene, loading } = second ? compareRegions : regions;
    const credits = new Set(mapped.flatMap((a) => a.attribution.split('; ')));
    return (
      <GlView
        release={state.release}
        mode={state.mode as 'globe' | 'flat'}
        camera={state.camera}
        layers={second ? compareLayers : layers}
        regions={scene}
        names={second ? compareNames : mapNames}
        waiting={status === 'loading' || ((loading || (warring !== null && war === null)) && vectorError === null)}
        link={link}
        onCameraChange={store.setCamera}
        marker={state.inspect}
        onPick={store.setInspect}
        credits={[...credits]}
        story={!second && war && step ? { war, step, marker, onMarker: setMarker } : null}
        label={label}
        testId={second ? 'gl-view-compare' : 'gl-view'}
      />
    );
  };
  const layerRow = (layer: LayerId) => (
    <div key={layer} className="layer">
      <label className="check">
        <input
          type="checkbox"
          checked={state.layers.includes(layer)}
          onChange={() => store.toggleLayer(layer)}
        />
        {t(`layer.${layer}`)}
      </label>
      {state.layers.includes(layer) && (
        <VariantPicker catalogue={catalogue} layer={layer} chosen={variantOf(layer, state.variants)} />
      )}
      <LayerStatus
        entry={active.find((a) => a.layer === layer)}
        compared={compareActive?.find((a) => a.layer === layer)}
      />
      {vectors.filter((set) => set.layer === layer).map((set) => (
        <VectorStatus key={set.id} set={set} moment={moment} timeline={timeline} peoples={peoples} />
      ))}
    </div>
  );
  return (
    <div className="app">
      <aside className="panel">
        <h1>{t('appTitle')}</h1>
        {warring && (
          <WarStory
            war={war}
            at={at}
            polities={timeline?.index.polities ?? []}
            owners={regions.scene?.states?.owners ?? null}
            marker={marker}
            onMarker={setMarker}
            onOpen={openWar}
            onClose={() => store.setWar(null)}
          />
        )}
        <SearchBox />
        <DateControl id="date" label={t('date')} year={state.year} onChange={store.setYear} />
        <CompareControl compareYear={state.compareYear} />
        {!warring && vectors.some((set) => set.layer === 'wars' && state.year >= set.first_year) && (
          <WarList wars={wars} year={state.year} onOpen={openWar} />
        )}
        <fieldset>
          <legend>{t('layers')}</legend>
          {status === 'missing' && <p className="notice">{t('catalogueMissing', { release: state.release })}</p>}
          {status === 'error' && <p className="error">{t('catalogueError')}</p>}
          <ReconstructionPicker catalogue={catalogue} chosen={state.reconstruction} />
          {LAYERS.filter((layer) => !MEASURING.includes(layer)).map(layerRow)}
          <details open={MEASURING.some((layer) => state.layers.includes(layer)) || undefined}>
            <summary>{t('measuring')}</summary>
            {MEASURING.map(layerRow)}
          </details>
        </fieldset>
        {vectorError && <p className="error">{t('mapError', { reason: vectorError })}</p>}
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
        <Inspector
          release={state.release}
          catalogue={catalogue}
          point={state.inspect}
          year={state.year}
          moment={moment}
          active={active}
          compare={compareActive}
          compareYear={state.compareYear}
          observations={observations}
          reconstructionId={reconstructionId}
          timeline={state.layers.includes('states') ? timeline : null}
          peoples={peoples}
          names={names}
          polities={timeline?.index.polities ?? []}
          peoplesFrom={vectors.find((set) => set.layer === 'peoples')?.first_year ?? null}
        />
      </aside>
      <main className={compareActive && state.mode !== 'text' ? 'view compare' : 'view'}>
        {state.mode === 'text' ? (
          <TextView state={state} moment={moment} active={active} compare={compareActive} vectors={vectors} timeline={timeline} peoples={peoples} names={names} />
        ) : status === 'loading' ? null : compareActive && state.compareYear !== null ? (
          <>
            {view(false, formatted(state.year))}
            {view(true, formatted(state.compareYear))}
          </>
        ) : (
          view(false)
        )}
      </main>
    </div>
  );
}

/** What a vector layer shows for the date, or where its source starts. */
function VectorStatus({ set, moment: { date, change: last }, timeline, peoples }: {
  set: VectorSet;
  moment: Moment;
  timeline: Timeline | null;
  peoples: Peoples | null;
}) {
  const mapped = date >= set.first_year;
  const change = mapped && set.layer === 'states' ? (last ?? timeline?.changeAt(date) ?? -1) : -1;
  const treaties = set.layer === 'states' && timeline?.index.treaty_lines.some((line) => shows(date, line.periods));
  const moving = set.layer === 'peoples' && mapped ? (peoples?.at(date).moving ?? []) : [];
  return (
    <div className="layer-status" data-testid={`layer-status-${set.layer}`}>
      {!mapped && <p>{t('notMappedBefore', { date: formatYear(set.first_year, locale, eraLabels) })}</p>}
      {mapped && (
        <>
          <p>
            <strong>{set.title}</strong> ({t(`evidence.${set.evidence_class}`)})
            {change >= 0 && (
              <>
                <br />
                {t('latestChange', { date: formatYear(timeline!.index.years[change]!, locale, eraLabels) })}
              </>
            )}
          </p>
          {set.layer === 'peoples' && <p>{t('peoplesLegend')}</p>}
          {set.layer === 'names' && <p>{t('namesLegend')}</p>}
          {moving.length > 0 && <p>{t('movesLegend', { names: moving.join(', ') })}</p>}
          <ul className="legend">
            {set.legend.map(({ label, colour }) => (
              <li key={label}>
                <span className="swatch" style={{ background: colour }} />
                {label}
              </li>
            ))}
          </ul>
          {treaties && <p>{t('treatyLines')}</p>}
        </>
      )}
      {!set.publishable && <p className="notice">{t('internalOnly')}</p>}
    </div>
  );
}

function ReconstructionPicker({ catalogue, chosen }: { catalogue: Catalogue | null; chosen: string | null }) {
  const options = reconstructions(catalogue);
  if (options.length < 2) return null;
  return (
    <label className="picker">
      {t('reconstruction')}
      <select value={chosen ?? options[0]!.id} onChange={(event) => store.setReconstruction(event.target.value)}>
        {options.map(({ id, name }) => (
          <option key={id} value={id}>
            {name}
          </option>
        ))}
      </select>
    </label>
  );
}

function VariantPicker({ catalogue, layer, chosen }: { catalogue: Catalogue | null; layer: LayerId; chosen: string }) {
  if (!(layer in VARIANTS)) return null;
  const available = new Set(availableVariants(catalogue, layer));
  const options = VARIANTS[layer as VariantLayer].filter((v) => available.has(v));
  if (options.length < 2) return null;
  return (
    <div className="variants" role="radiogroup" aria-label={t(`layer.${layer}`)}>
      {options.map((variant) => (
        <label key={variant} className="check">
          <input
            type="radio"
            name={`variant-${layer}`}
            checked={chosen === variant}
            onChange={() => store.setVariant(layer as VariantLayer, variant as Variant)}
          />
          {t(`variant.${variant}` as MessageKey)}
        </label>
      ))}
    </div>
  );
}

function CompareControl({ compareYear }: { compareYear: number | null }) {
  return (
    <div className="compare-control">
      <label className="check">
        <input
          type="checkbox"
          checked={compareYear !== null}
          onChange={(event) => store.setCompareYear(event.target.checked ? MAX_YEAR : null)}
        />
        {t('compare')}
      </label>
      {compareYear !== null && (
        <DateControl id="compare-date" label={t('compareDate')} year={compareYear} onChange={store.setCompareYear} />
      )}
    </div>
  );
}

/** The date a layer actually shows, its source date, and its legend. */
function LayerStatus({ entry, compared }: { entry: ActiveLayer | undefined; compared: ActiveLayer | undefined }) {
  if (!entry) return null;
  return (
    <div className="layer-status" data-testid={`layer-status-${entry.layer}`}>
      <p>
        {t('shown')}: {shownDate(entry)}
        <br />
        {sourceDate(entry)}
      </p>
      {compared && (
        <p data-testid={`layer-compare-${entry.layer}`}>
          {t('compareDate')}: {shownDate(compared)}
          <br />
          {sourceDate(compared)}
        </p>
      )}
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

function DateControl({
  id,
  label,
  year,
  onChange,
}: {
  id: string;
  label: string;
  year: number;
  onChange: (year: number) => void;
}) {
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
      onChange(parseYear(draft));
    } catch {
      setInvalid(true);
    }
  };
  return (
    <form onSubmit={submit}>
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        value={draft}
        aria-invalid={invalid}
        aria-describedby={invalid ? `${id}-error` : undefined}
        onChange={(event) => setDraft(event.target.value)}
      />
      <input
        type="range"
        aria-label={label}
        min={MIN_YEAR}
        max={MAX_YEAR}
        step={1}
        value={year}
        onChange={(event) => onChange(Number(event.target.value))}
      />
      {invalid && (
        <p id={`${id}-error`} className="error">
          {t('dateInvalid')}
        </p>
      )}
    </form>
  );
}
