import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { formatYear } from './chronology';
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
import { CITIES, type City, cityUnder, nearestCity } from './city/cities';
import { type CityIndex, type Landmark, phaseAt, type Stage } from './city/model';
import { cityNames } from './city/names';
import { notMapped, shownDate, sourceDate } from './data/describe';
import { useObservations } from './data/observations';
import { activeVectors, EARLY_PEOPLES, type Moment, useNames, useNameScene, usePeoples, usePolities, useRegionScene, useTimeline } from './data/vectors';
import { useFile, useFiles } from './data/files';
import { covers, roadsOf, useRoads, useRoadScenes, useRoutes } from './data/roads';
import { inSight, isShores, useShores, useShoreScenes, useWithRivers } from './data/shores';
import { type Battlefield, cameraFor, loadField, loadHappening, openField, useHappenings } from './data/happenings';
import { isOfWars, loadStep, showsPage, useMoment, useStory } from './data/wars';
import { Player } from './happenings/player';
import { dayAt } from './happenings/time';
import { fitBox, focal, limitCamera, MIN_VIEW_HEIGHT, setOpenGround, type View } from './gl/view';
import { type NameFile, zoomOf } from './names/names';
import { isEarly, type Peoples } from './regions/peoples';
import { endOf, shows, type Timeline, yearOf } from './regions/timeline';
import { eraLabels, type MessageKey, locale, t } from './i18n';
import {
  type Camera,
  type LayerId,
  LAYERS,
  type MapState,
  MAX_YEAR,
  MEASURING,
  type Story,
  type Variant,
  VARIANTS,
  type VariantLayer,
  variantOf,
  VIEW_MODES,
} from './state/mapState';
import { inUse, type Route, yearOfUse } from './roads/roads';
import { type FoundPlace, placesOf } from './search/places';
import { type FoundLandmark, type FoundState, type StateTime, yearFor } from './search/search';
import { openedWithoutPlace, store, useMapState } from './state/store';
import { useTheme } from './state/theme';
import { CityPanel } from './views/CityPanel';
import { DateControl } from './views/DateControl';
import { CameraLink, GlView } from './views/GlView';
import { Inspector } from './views/Inspector';
import { Search } from './views/Search';
import { TextView } from './views/TextView';
import { About } from './views/About';
import { type CityChoice, Explore } from './views/Explore';
import { ThemeButton } from './views/ThemeButton';
import { HappeningPanel } from './views/HappeningPanel';
import { RoutePanel } from './views/RoutePanel';
import { StoryPanel } from './views/WarPanel';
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

/** How high the camera goes when the reader leaves a city from its list: well above where cities show. */
const LEFT_CITY = 400_000;

export function App() {
  const state = useMapState();
  const dark = useTheme() === 'dark';
  const { catalogue, status } = useCatalogue(state.release);
  const active = useActive(catalogue, state, state.year)!;
  const compareActive = useActive(catalogue, state, state.compareYear);
  const ground = useGround(catalogue, state, state.year);
  const compareGround = useGround(catalogue, state, state.compareYear);
  const layers = useMemo(() => gridLayers(state.release, active, ground), [state.release, active, ground]);
  const compareLayers = useMemo(() => gridLayers(state.release, compareActive ?? [], compareGround), [state.release, compareActive, compareGround]);
  const [link] = useState(() => {
    // A link into a battle may look at it from close by, before the atlas knows where its ground ends.
    const { story, camera } = store.get();
    if (story?.kind === 'happening' && !cityUnder(camera)) setOpenGround({ lon: camera.lon, lat: camera.lat, reach: 300_000 });
    return new CameraLink();
  });
  // The inspector lists those near its point, so they load when there is one.
  const observationSets = useMemo(
    () => (state.inspect && state.layers.includes('coastline') ? (catalogue?.observations ?? []).filter((o) => o.layer === 'coastline') : []),
    [catalogue, state.inspect, state.layers],
  );
  const observations = useObservations(state.release, observationSets);
  const reconstructionId = comparedReconstruction(catalogue, state, active);
  const vectors = useMemo(() => activeVectors(catalogue, state.layers), [catalogue, state.layers]);
  const [vectorError, setVectorError] = useState<string | null>(null);
  const failed = useCallback((error: unknown) => setVectorError(error instanceof Error ? error.message : String(error)), []);
  useEffect(() => setVectorError(null), [vectors, state.year, state.compareYear]);
  const [searching, setSearching] = useState(false);
  const warSet = catalogue?.vectors?.find((set) => set.layer === 'wars');
  // The search and a story need the timeline's index at any date.
  const anyDate = (searching || state.story !== null) && warSet ? warSet.first_year : null;
  const worldSets = useMemo(() => activeVectors(catalogue, LAYERS), [catalogue]);
  const timeline = useTimeline(state.release, anyDate === null ? vectors : worldSets, [state.year, state.compareYear, anyDate], failed);
  const index = timeline?.index ?? null;
  const peoples = usePeoples(state.release, vectors, timeline, [state.year, state.compareYear], dark, failed);
  const polities = usePolities(timeline, dark);
  const names = useNames(state.release, vectors, timeline, failed);
  // The coastline layer draws the coast of the date itself, and in the landscape the sea shows it.
  const natural = layers.some((layer) => layer.kind === 'landscape');
  const coasts = !state.layers.includes('coastline') && !natural;
  const citySets = useMemo(() => (state.layers.includes('cities') ? catalogue?.vectors?.filter((set) => set.layer === 'cities') ?? [] : []), [catalogue, state.layers]);
  const cityChoices = useMemo(() => CITIES.flatMap((city) => citySets.filter(({ id }) => id === city.id)
    .map(({ id, title }): CityChoice => ({ id, name: title, about: t(`cityEnterText.${city.id}`) }))), [citySets]);
  // The ground of the battle on show, which takes the place of a city there.
  const [battlefield, setBattlefield] = useState<(Battlefield & { id: string; set: VectorSet }) | null>(null);
  const under = battlefield ? null : cityUnder(state.camera);
  const citySet = citySets.find(({ id }) => id === under?.id);
  const nearest = nearestCity(state.camera, citySets.map(({ id }) => id));
  const nearestSet = citySets.find(({ id }) => id === nearest?.id);
  const [chosen, setChosen] = useState<{ city: string; id: string } | null>(null);
  // Away from its city a landmark has no card.
  const landmark = chosen !== null && chosen.city === citySet?.id ? chosen.id : null;
  const cityIndexes = useFiles<CityIndex>(citySets.map((set) => (set === citySet || searching ? dataUrl(state.release, set.index) : null)), failed);
  const loadedCities = cityIndexes.filter((city) => city !== null);
  const inCity = loadedCities.find(({ id }) => id === citySet?.id) ?? null;
  const story = state.layers.includes('wars') && warSet && state.story && isOfWars(state.story) ? state.story : null;
  const happeningSet = catalogue?.vectors?.find((set) => set.id === 'happenings' && state.layers.includes('happenings'));
  // The grounds taken over from World at War, and those made here.
  const fieldSets = useMemo(() => catalogue?.vectors?.filter((set) => set.id === 'battlefields' || set.id === 'battlegrounds') ?? [], [catalogue]);
  const played = happeningSet && state.story?.kind === 'happening' ? state.story : null;
  const { entries: happenings, happening } = useHappenings(state.release, happeningSet, played?.id ?? null, failed);
  // Its first moment is the one of the link. From then on the clock leads, and the link follows.
  const player = useMemo(() => happening && new Player(happening, store.get().story?.step ?? 0), [happening]);
  // A story of a city's end begins with the city as it stood.
  const cityYear = (played && player?.happening.moments[played.step ?? 0]?.cityYear) ?? state.year;
  const naming = state.layers.includes('names') ? inCity : null;
  const named = useMemo(() => naming && cityNames(naming, cityYear, landmark), [naming, cityYear, landmark]);
  const comparedNames = useMemo(() => (naming && state.compareYear !== null ? cityNames(naming, state.compareYear, landmark) : null), [naming, state.compareYear, landmark]);
  useEffect(() => () => player?.pause(), [player]);
  const [actor, setActor] = useState<string | null>(null);
  // The happening whose ground, if it has one, lets the camera close.
  const [readyFor, setReadyFor] = useState<string | null>(null);
  const playedId = played?.id ?? null;
  useEffect(() => {
    if (playedId === null || !catalogue) return;
    let current = true;
    void (async () => {
      const set = await openField(state.release, fieldSets, playedId);
      if (!current) return;
      setReadyFor(playedId);
      const loaded = set && { ...(await loadField(state.release, set, playedId)), id: playedId, set };
      if (current) setBattlefield(loaded);
    })().catch((error) => current && failed(error));
    return () => {
      current = false;
      setBattlefield(null);
      setReadyFor(null);
    };
  }, [playedId, catalogue, fieldSets, state.release, failed]);
  useEffect(() => {
    if (!battlefield) return;
    return () => {
      const { story: next, camera } = store.get();
      // The next story opens ground of its own.
      if (next?.kind === 'happening') return;
      if (cityUnder(camera)) return setOpenGround(null);
      // Without the battlefield there is nothing to see so close by.
      link.fly(() => ({ ...camera, height: Math.max(camera.height, MIN_VIEW_HEIGHT) }));
      window.setTimeout(() => store.get().story?.kind !== 'happening' && setOpenGround(null), 3_000);
    };
  }, [battlefield, link]);
  const following = useRef(actor);
  following.current = actor;
  useEffect(() => setActor(null), [player]);
  const wars = useFile<WarEntry[]>(index && (searching || state.layers.includes('wars')) ? dataUrl(state.release, index.wars) : null, failed);
  const steps = useFile<StepLine[][]>(index && searching ? dataUrl(state.release, index.steps) : null, failed);
  const nameFile = useFile<NameFile>(index && searching ? dataUrl(state.release, index.names) : null, failed);
  const stateTimes = useFile<StateTime[]>(index && searching ? dataUrl(state.release, index.states) : null, failed);
  const found = useMemo(
    () => (index && wars && steps && nameFile && stateTimes
      ? { happenings: happenings ?? [], countries: index.countries, commanders: index.commanders, states: stateTimes, places: placesOf(nameFile), wars, steps, cities: loadedCities } : null),
    // The cities' files stay the same once they have loaded.
    [index, wars, steps, nameFile, stateTimes, happenings, loadedCities.map(({ id }) => id).join()],
  );
  const told = useStory(state.release, index, story, failed);
  const { war, step } = told;
  const onPage = story !== null && showsPage(story, told);
  const moment = useMoment(state.year, war, step);
  const compareMoment = useMemo(() => (state.compareYear === null ? null : { date: endOf(state.compareYear) }), [state.compareYear]);
  const regions = useRegionScene(state.release, vectors, timeline, peoples, moment, coasts, natural, dark, failed);
  const compareRegions = useRegionScene(state.release, vectors, timeline, peoples, compareMoment, coasts, natural, dark, failed);
  const namesFrom = catalogue?.vectors?.find((set) => set.layer === 'names')?.first_year ?? 0;
  const mapNames = useNameScene(timeline, names, namesFrom, regions.scene, regions.moment);
  const compareNames = useNameScene(timeline, names, namesFrom, compareRegions.scene, compareRegions.moment);
  // The lines of the trade routes would lie over that of a ship under way.
  const sailing = happening?.kind === 'voyage';
  const roadSets = useMemo(() => roadsOf(catalogue, sailing ? state.layers.filter((layer) => layer !== 'routes') : state.layers), [catalogue, state.layers, sailing]);
  const roadIndexes = useRoads(state.release, roadSets, [state.year, state.compareYear], failed);
  const routes = useRoutes(state.release, roadSets, roadIndexes, failed);
  const [routeId, setRouteId] = useState<string | null>(null);
  const routeNumber = routes?.findIndex(({ id }) => id === routeId) ?? -1;
  const route = routes?.[routeNumber] ?? null;
  const routeFocus = route && routeNumber;
  const { shores, loading: shoresLoading } = useShores(state.release, catalogue, failed);
  const [shoreScenes, compareShores] = [useShoreScenes(state.release, shores, state.year), useShoreScenes(state.release, shores, state.compareYear)];
  const watered = state.layers.includes('inland_water');
  const roads = useWithRivers(state.release, shores, state.year, watered, useRoadScenes(state.release, roadSets, roadIndexes, state.year, routeFocus));
  const compareRoads = useWithRivers(state.release, shores, state.compareYear, watered, useRoadScenes(state.release, roadSets, roadIndexes, state.compareYear, routeFocus));
  const indexesOf = (layer: LayerId) => roadIndexes.filter((index, i) => index !== null && roadSets[i]!.layer === layer).map((index) => index!);
  const listed = useMemo(() => [...vectors, ...(watered ? shores.map(({ set }) => set) : []), ...roadSets], [vectors, shores, watered, roadSets]);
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
  const flyTo = useCallback(([lon, lat, width, height]: readonly [number, number, number, number], atOnce = false) => {
    const fit = (view: Pick<View, 'viewport' | 'projection'>, covered = 0) =>
      fitBox(view.viewport, view.projection, { lon, lat }, width, height, covered);
    if (!link.fly(fit, atOnce)) store.setCamera(fit({ viewport: { width: 800, height: 600 }, projection: 'globe' }));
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
  /** Show a whole trade route, at the date on the map if any part of it was in use. */
  const showRoute = (found: Route) => {
    setRouteId(found.id);
    if (!inUse(found, state.year)) store.setYear(yearOfUse(found, MAX_YEAR));
    const [west, south, east, north] = found.box;
    const [lon, lat] = [(west + east) / 2, (south + north) / 2];
    const across = Math.cos((lat * Math.PI) / 180);
    flyTo([((lon + 540) % 360) - 180, lat, (east - west) * 111 * across, (north - south) * 111]);
  };
  /** Fly to a place in a city, seen from the side. */
  const enter = (to: Camera) => {
    if (state.mode === 'text') store.setMode('globe');
    if (!link.fly(() => to)) store.setCamera(to);
  };
  const showStage = ({ year, view: { at: [lat, lon], height, tilt, heading } }: Stage) => {
    if (year !== state.year) store.setYear(year);
    setChosen(null);
    store.setInspect(null);
    enter({ lat, lon, height, tilt, heading });
  };
  const showWhole = (city: City) => enter(city.home);
  const showLandmark = (city: string, found: Landmark | null) => {
    setChosen(found && { city, id: found.id });
    if (!found) return;
    store.setInspect(null);
    // At another date if it is not there now: when it was whole.
    const when = phaseAt(found, state.year) ? null : (found.phases.find(({ look }) => look === 'whole') ?? found.phases[0]!).from;
    if (when !== null) store.setYear(Math.min(when + 1, MAX_YEAR));
    enter({ lat: found.lat, lon: found.lon, height: Math.max(380, found.top * 7), tilt: 60, heading: ((found.turn + 180 + 25 + 540) % 360) - 180 });
  };
  const showFoundLandmark = ({ city, landmark: found }: FoundLandmark) => (found ? showLandmark(city, found) : showWhole(CITIES.find(({ id }) => id === city)!));
  /** Fly to a moment of the happening on show. */
  const lookAt = useCallback((moment: number, atOnce = false) => {
    const shown = player?.happening.moments[moment]?.view;
    if (!shown) return;
    if (store.get().mode === 'text') return;
    const to = (view: Pick<View, 'viewport' | 'projection'>, covered = 0) => cameraFor(shown, view, covered);
    if (!link.fly(to, atOnce)) store.setCamera(to({ viewport: { width: 800, height: 600 }, projection: 'globe' }));
  }, [player, link]);
  const goToMoment = useCallback((moment: number) => {
    player?.goTo(moment);
    lookAt(moment);
  }, [player, lookAt]);
  useEffect(() => {
    if (!player) return;
    let last = player.moment;
    const follow = () => {
      const { story: now, year } = store.get();
      if (now?.kind !== 'happening' || now.id !== player.happening.id) return;
      const [moment, today] = [player.moment, dayAt(player.happening.day, player.minute).year];
      if (now.step !== moment || year !== today) store.setStory({ ...now, step: moment }, today);
      // Playing, the map goes along from moment to moment, unless the reader follows somebody.
      if (moment !== last && player.playing && following.current === null) lookAt(moment);
      last = moment;
    };
    follow();
    return player.subscribe(follow);
  }, [player, lookAt]);
  const opening = useRef(0);
  const openStory = useCallback(async (next: Story) => {
    if (next.kind === 'happening') {
      const turn = ++opening.current;
      if (!happeningSet) return;
      try {
        const [{ day, moments }] = await Promise.all([loadHappening(state.release, happeningSet, next.id), openField(state.release, fieldSets, next.id)]);
        if (turn !== opening.current) return;
        const { m, view: shown } = moments[Math.min(next.step ?? 0, moments.length - 1)]!;
        if (store.get().mode === 'text') store.setMode('globe');
        store.setInspect(null);
        setChosen(null);
        store.setStory(next, dayAt(day, m).year);
        const to = (view: Pick<View, 'viewport' | 'projection'>, covered = 0) => cameraFor(shown, view, covered);
        if (!link.fly(to)) store.setCamera(to({ viewport: { width: 800, height: 600 }, projection: 'globe' }));
      } catch (error) {
        failed(error);
      }
      return;
    }
    if (!index || !isOfWars(next)) return;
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
  }, [index, state.release, happeningSet, fieldSets, link, flyTo, failed]);
  const placeless = useRef(openedWithoutPlace);
  useEffect(() => {
    if (!placeless.current || !player || readyFor !== player.happening.id) return;
    placeless.current = false;
    lookAt(player.moment, true);
  }, [player, readyFor, lookAt]);
  useEffect(() => {
    const place = step?.view ?? (story?.kind === 'country' && onPage ? index?.countries[story.id] : null);
    if (!placeless.current || !place) return;
    placeless.current = false;
    flyTo(place, true);
  }, [step, story, onPage, index, flyTo]);

  const peopleYears = vectors.filter((set) => set.layer === 'peoples').map((set) => set.first_year);
  const peoplesFrom = peopleYears.length > 0 ? Math.min(...peopleYears) : null;

  const panel = useRef<HTMLElement>(null);
  const opened = state.story && `${state.story.kind} ${state.story.id} ${state.story.step === null}`;
  // A story stands at the top of the panel, above the list it was opened from.
  useEffect(() => void (opened && panel.current?.scrollTo(0, 0)), [opened]);
  const formatted = (year: number) => formatYear(year, locale, eraLabels);
  const view = (second: boolean, label?: string) => {
    const year = second ? state.compareYear! : state.year;
    const under = second ? compareGround : ground;
    const shown = [...(under ? [under] : []), ...(second ? compareActive! : active)].map((a) => a.product);
    // Each region of shores has sources of its own, too many to name where none of it is on screen.
    const near = new Set(inSight(shores, state.camera).map(({ set }) => set));
    const mapped = [...shown, ...listed.filter((v) => covers(v, year) && (!isShores(v) || near.has(v))), ...(citySet ? [citySet] : []), ...(happening && happeningSet ? [happeningSet] : []), ...(battlefield ? [battlefield.set] : [])];
    const { scene, loading } = second ? compareRegions : regions;
    const roadsLoading = roadSets.some((set, i) => covers(set, year) && roadIndexes[i] === null);
    const credits = new Set(mapped.flatMap((a) => a.attribution.split('; ')));
    return (
      <GlView
        release={state.release}
        mode={state.mode as 'globe' | 'flat'}
        camera={state.camera}
        layers={second ? compareLayers : layers}
        regions={scene}
        roads={second ? compareRoads : roads}
        shores={second ? compareShores : shoreScenes}
        // Close to a battlefield its own names count, and the state's would lie right over them.
        names={battlefield && state.camera.height < MIN_VIEW_HEIGHT ? null : second ? compareNames : mapNames}
        cityNames={second ? comparedNames : named}
        city={nearestSet ? { id: nearestSet.id, url: dataUrl(state.release, nearestSet.index), year: second ? year : cityYear, landmark, frozen: !second && happening?.frozen === true } : null}
        waiting={status === 'loading' || ((loading || roadsLoading || shoresLoading || (story !== null && !onPage && war === null) || (played !== null && happening === null)) && vectorError === null)}
        link={link}
        onCameraChange={store.setCamera}
        marker={state.inspect}
        onPick={(place, found) => {
          setChosen(found !== null && citySet ? { city: citySet.id, id: found } : null);
          store.setInspect(found ? null : place);
        }}
        credits={[...credits]}
        story={!second && war && step ? { war, step, marker, onMarker: setMarker } : null}
        acted={!second && player ? { player, battlefield, actor, onActor: setActor, onMoment: goToMoment } : null}
        label={label}
        notes={!second}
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
      {listed.filter((set) => set.layer === layer).map((set) => (
        <VectorStatus key={set.id} set={set} moment={moment} timeline={timeline} peoples={peoples} />
      ))}
    </div>
  );
  return (
    <div className="app">
      <aside className="panel" ref={panel}>
        <header>
          <h1>{t('appTitle')}</h1>
          <ThemeButton />
        </header>
        {story && (
          <StoryPanel
            story={story}
            told={told}
            commanders={index?.commanders ?? []}
            happenings={happenings ?? []}
            polities={polities}
            owners={regions.scene?.states?.owners ?? null}
            marker={marker}
            onMarker={setMarker}
            onOpen={openStory}
            onClose={() => store.setStory(null)}
          />
        )}
        {player && (
          <HappeningPanel
            happening={player.happening}
            player={player}
            ground={battlefield?.field ?? null}
            actor={actor}
            onActor={setActor}
            onMoment={goToMoment}
            onOpen={openStory}
            onClose={() => store.setStory(null)}
          />
        )}
        <Search
          index={found}
          names={warSet !== undefined}
          polities={index?.polities ?? []}
          onFound={showPlace} onState={showState} onLandmark={showFoundLandmark}
          onWanted={() => setSearching(true)}
          onOpen={openStory}
          onPlace={(place) => store.setCamera({ ...place, height: SEARCH_HEIGHT })}
        />
        <DateControl id="date" label={t('date')} year={state.year} wars={wars} onChange={store.setYear} />
        <CompareControl compareYear={state.compareYear} wars={wars} />
        <Explore
          cities={cityChoices}
          city={citySet?.id ?? null}
          onCity={(id) => showWhole(CITIES.find((city) => city.id === id)!)}
          onLeaveCity={() => store.setCamera({ ...state.camera, height: Math.max(state.camera.height, LEFT_CITY), tilt: 0, heading: 0 })}
          wars={warSet ? wars : null}
          onWantWars={() => setSearching(true)}
          year={state.year}
          countries={warSet && index ? Object.keys(index.countries) : null}
          regions={index?.country_regions}
          commanders={warSet ? (index?.commanders ?? null) : null}
          hasWars={warSet !== undefined}
          routes={routes}
          route={route?.id ?? null}
          onRoute={(id) => showRoute(routes!.find((found) => found.id === id)!)}
          onLeaveRoute={() => setRouteId(null)}
          happenings={happenings}
          story={state.story}
          onOpen={openStory}
          onClose={() => store.setStory(null)}
        />
        {route && <RoutePanel route={route} onClose={() => setRouteId(null)} />}
        {inCity && under && (
          <CityPanel
            index={inCity} year={state.year} last={MAX_YEAR} landmark={inCity.landmarks.find(({ id }) => id === landmark) ?? null}
            happenings={(happenings ?? []).filter((entry) => entry.city === inCity.id && entry.id !== played?.id)} onOpen={openStory}
            onYear={store.setYear} onStage={showStage} onWhole={() => showWhole(under)} onLandmark={(found) => showLandmark(under.id, found)}
          />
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
          shores={watered ? shores : []}
          observations={observations}
          reconstructionId={reconstructionId}
          timeline={state.layers.includes('states') ? timeline : null}
          peoples={peoples}
          names={names}
          roads={indexesOf('roads')}
          routeIndexes={indexesOf('routes')}
          routes={routes}
          onRoute={showRoute}
          polities={timeline?.index.polities ?? []}
          peoplesFrom={peoplesFrom}
        />
        <details className="layers">
          <summary>{t('layers')}</summary>
          <ReconstructionPicker catalogue={catalogue} chosen={state.reconstruction} />
          {LAYERS.filter((layer) => !MEASURING.includes(layer)).map(layerRow)}
          <h2>{t('measuring')}</h2>
          {MEASURING.map(layerRow)}
        </details>
        <About />
      </aside>
      <main className={compareActive && state.mode !== 'text' ? 'view compare' : 'view'}>
        {state.mode === 'text' ? (
          <TextView state={state} moment={moment} active={active} compare={compareActive} vectors={listed} timeline={timeline} peoples={peoples} names={names} city={citySet ?? null} cities={citySets} cityIndex={inCity} />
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

/** The peoples of one of the two sources whose migrations are under way. */
const movingNames = (peoples: Peoples | null, date: number, early: boolean): string[] =>
  [...new Set(peoples?.at(date).moves.filter(({ people }) => isEarly(people) === early).map(({ people }) => people.name))].sort((a, b) => a.localeCompare(b));

/** What a vector layer shows for the date, or where its source starts. */
function VectorStatus({ set, moment: { date, change: last }, timeline, peoples }: {
  set: VectorSet;
  moment: Moment;
  timeline: Timeline | null;
  peoples: Peoples | null;
}) {
  const mapped = covers(set, yearOf(date));
  const change = mapped && set.layer === 'states' ? (last ?? timeline?.changeAt(date) ?? -1) : -1;
  const treaties = set.layer === 'states' && timeline?.index.treaty_lines.some((line) => shows(date, line.periods));
  const early = set.id === EARLY_PEOPLES;
  const moving = set.layer === 'peoples' && mapped ? movingNames(peoples, date, early) : [];
  return (
    <div className="layer-status" data-testid={`layer-status-${set.layer}`}>
      {!mapped && <p>{notMapped(set, date)}</p>}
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
          {set.layer === 'peoples' && <p>{t(early ? 'earlyPeoplesLegend' : 'peoplesLegend')}</p>}
          {set.layer === 'names' && <p>{t('namesLegend')}</p>}
          {set.layer === 'roads' && <p>{t('roadsLegend')}</p>}
          {set.layer === 'routes' && <p>{t('routesLegend')}</p>}
          {set.layer === 'happenings' && <p>{t('happeningsLegend')}</p>}
          {moving.length > 0 && <p>{t(early ? 'earlyMovesLegend' : 'movesLegend', { names: moving.join(', ') })}</p>}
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

function CompareControl({ compareYear, wars }: { compareYear: number | null; wars: WarEntry[] | null }) {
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
        <DateControl id="compare-date" label={t('compareDate')} year={compareYear} wars={wars} onChange={store.setCompareYear} />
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
