import { type FormEvent, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { formatYear, parseYear } from './chronology';
import {
  type ActiveLayer,
  activeLayers,
  availableVariants,
  type Catalogue,
  gridLayers,
  groundOf,
  reconstructions,
  useCatalogue,
  dataUrl,
  type VectorSet,
} from './data/catalogue';
import { shownDate, sourceDate } from './data/describe';
import { useObservations } from './data/observations';
import { activeVectors, type Moment, useNames, useNameScene, usePeoples, useRegionScene, useTimeline } from './data/vectors';
import { useFile } from './data/files';
import { loadStep, useMoment, useStory } from './data/wars';
import { fitBox, focal, limitCamera, type View } from './gl/view';
import { type NameFile, zoomOf } from './names/names';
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
  type Story,
  type Variant,
  VARIANTS,
  type VariantLayer,
  variantOf,
  VIEW_MODES,
} from './state/mapState';
import { type FoundPlace, placesOf } from './search/places';
import { type FoundState, type StateTime, yearFor } from './search/search';
import { openedWithoutPlace, store, useMapState } from './state/store';
import { CameraLink, GlView } from './views/GlView';
import { Inspector } from './views/Inspector';
import { Search } from './views/Search';
import { TextView } from './views/TextView';
import { StoryPanel, WarList } from './views/WarPanel';
import type { StepLine } from './wars/stories';
import type { WarEntry } from './wars/wars';

// Height for the camera after a coordinate search, in metres.
const SEARCH_HEIGHT = 1_500_000;
/** The furthest out the map goes for an ocean and for any other place, in World at War's zoom (names/names.ts). */
const [OCEAN_ZOOM, PLACE_ZOOM] = [0.3, 0.6];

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
  const [searching, setSearching] = useState(false);
  const warSet = catalogue?.vectors?.find((set) => set.layer === 'wars');
  // The search and a story need the timeline's index at any date.
  const anyDate = (searching || state.story !== null) && warSet ? warSet.first_year : null;
  const timeline = useTimeline(state.release, anyDate === null ? vectors : catalogue!.vectors!, [state.year, state.compareYear, anyDate], failed);
  const index = timeline?.index ?? null;
  const peoples = usePeoples(state.release, vectors, timeline, failed);
  const names = useNames(state.release, vectors, timeline, failed);
  // The coastline layer draws the coast of the date itself, and in the landscape the sea shows it.
  const natural = layers.some((layer) => layer.kind === 'landscape');
  const coasts = !state.layers.includes('coastline') && !natural;
  const story = state.layers.includes('wars') && warSet ? state.story : null;
  const wars = useFile<WarEntry[]>(index && (searching || state.layers.includes('wars')) ? dataUrl(state.release, index.wars) : null, failed);
  const steps = useFile<StepLine[][]>(index && searching ? dataUrl(state.release, index.steps) : null, failed);
  const nameFile = useFile<NameFile>(index && searching ? dataUrl(state.release, index.names) : null, failed);
  const stateTimes = useFile<StateTime[]>(index && searching ? dataUrl(state.release, index.states) : null, failed);
  const found = useMemo(
    () => (index && wars && steps && nameFile && stateTimes
      ? { countries: index.countries, commanders: index.commanders, states: stateTimes, places: placesOf(nameFile), wars, steps } : null),
    [index, wars, steps, nameFile, stateTimes],
  );
  const told = useStory(state.release, index, story, failed);
  const { war, step } = told;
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
    if (story && step && state.year !== yearOf(step.name_date)) store.setStory(story, yearOf(step.name_date));
  }, [story, step, state.year]);
  useEffect(() => {
    // A link may name a story that is not there.
    if (!story || !index || !wars) return;
    const known = story.kind === 'war' ? wars.some(({ id }) => id === story.id)
      : story.kind === 'country' ? Object.hasOwn(index.countries, story.id) : index.commanders.some(({ id }) => id === story.id);
    if (!known) store.setStory(null);
  }, [story, index, wars]);

  /** Show a place, given by its middle and its size in kilometres. */
  const flyTo = useCallback(([lon, lat, width, height]: readonly [number, number, number, number]) => {
    const fit = (view: Pick<View, 'viewport' | 'projection'>, covered = 0) =>
      fitBox(view.viewport, view.projection, { lon, lat }, width, height, covered);
    if (!link.fly(fit)) store.setCamera(fit({ viewport: { width: 800, height: 600 }, projection: 'globe' }));
  }, [link]);
  /** Show a place that the search found, at the date on the map. */
  const showPlace = ({ kind, at: [lon, lat], zoom }: FoundPlace) => {
    // A little closer than where its name comes. The names of oceans show from any distance.
    const perPixel = zoomOf(zoom === 0 ? OCEAN_ZOOM : Math.max(PLACE_ZOOM, zoom * 1.2));
    const to = ({ viewport }: Pick<View, 'viewport'>) => limitCamera({ lon, lat, height: perPixel * focal(viewport) });
    if (!link.fly(to)) store.setCamera(to({ viewport: { width: 800, height: 600 } }));
    // A town gets a pin, and the panel says whose it was. A region or a sea shows its name.
    store.setInspect(kind === 'capital' ? { lon, lat } : null);
    if (kind !== 'capital' && !state.layers.includes('names')) store.toggleLayer('names');
  };
  /** Show a state that the search found, at the date on the map if it was there then. */
  const showState = (found: FoundState) => {
    const year = yearFor(found, state.year);
    // Another date leaves a story, whose step has a date of its own.
    if (year !== state.year) store.setYear(year);
    store.setInspect(null);
    for (const layer of ['states', 'names'] as const) if (!state.layers.includes(layer)) store.toggleLayer(layer);
    flyTo(found.place);
  };
  const opening = useRef(0);
  const openStory = useCallback(async (next: Story) => {
    if (!index) return;
    // Of two stories opened quickly, the last one shows.
    const turn = ++opening.current;
    try {
      const to = await loadStep(state.release, index, next);
      if (turn !== opening.current) return;
      store.setStory(next, to ? yearOf(to.name_date) : undefined);
      const place = to?.view ?? (next.kind === 'country' ? index.countries[next.id] : null);
      if (place) flyTo(place);
    } catch (error) {
      failed(error);
    }
  }, [index, state.release, flyTo, failed]);
  const placeless = useRef(openedWithoutPlace);
  useEffect(() => {
    const place = step?.view ?? (story?.kind === 'country' && story.step === null ? index?.countries[story.id] : null);
    if (!placeless.current || !place) return;
    placeless.current = false;
    flyTo(place);
  }, [step, story, index, flyTo]);

  const panel = useRef<HTMLElement>(null);
  const opened = story && `${story.kind} ${story.id} ${story.step === null}`;
  // A story stands at the top of the panel, above the list it was opened from.
  useEffect(() => void (opened && panel.current?.scrollTo(0, 0)), [opened]);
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
        waiting={status === 'loading' || ((loading || (story !== null && story.step !== null && war === null)) && vectorError === null)}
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
      <aside className="panel" ref={panel}>
        <h1>{t('appTitle')}</h1>
        {story && (
          <StoryPanel
            story={story}
            told={told}
            commanders={index?.commanders ?? []}
            polities={timeline?.index.polities ?? []}
            owners={regions.scene?.states?.owners ?? null}
            marker={marker}
            onMarker={setMarker}
            onOpen={openStory}
            onClose={() => store.setStory(null)}
          />
        )}
        <Search
          index={found}
          names={warSet !== undefined}
          polities={index?.polities ?? []}
          onFound={showPlace} onState={showState}
          onWanted={() => setSearching(true)}
          onOpen={openStory}
          onPlace={(place) => store.setCamera({ ...place, height: SEARCH_HEIGHT })}
        />
        <DateControl id="date" label={t('date')} year={state.year} onChange={store.setYear} />
        <CompareControl compareYear={state.compareYear} />
        {!story && vectors.some((set) => set.layer === 'wars' && state.year >= set.first_year) && (
          <WarList wars={wars} year={state.year} onOpen={openStory} />
        )}
        {status === 'missing' && <p className="notice">{t('catalogueMissing', { release: state.release })}</p>}
        {status === 'error' && <p className="error">{t('catalogueError')}</p>}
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
          observationSource={observationSet?.attribution ?? null}
          reconstructionId={reconstructionId}
          timeline={state.layers.includes('states') ? timeline : null}
          peoples={peoples}
          names={names}
          polities={timeline?.index.polities ?? []}
          peoplesFrom={vectors.find((set) => set.layer === 'peoples')?.first_year ?? null}
        />
        <details className="layers">
          <summary>{t('layers')}</summary>
          <ReconstructionPicker catalogue={catalogue} chosen={state.reconstruction} />
          {LAYERS.filter((layer) => !MEASURING.includes(layer)).map(layerRow)}
          <h2>{t('measuring')}</h2>
          {MEASURING.map(layerRow)}
        </details>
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
