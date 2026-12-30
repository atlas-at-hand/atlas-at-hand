import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { dataUrl } from '../data/catalogue';
import { type CityScene, GlobeMap, type GridLayer } from '../gl/map';
import type { ShoreScene } from '../gl/shoreImages';
import { CLOSED_IN_CITY } from '../gl/phone';
import type { RegionScene } from '../gl/regionLayer';
import type { RoadScene } from '../gl/roadLayer';
import type { Projection, View } from '../gl/view';
import type { CityName } from '../city/names';
import { NameLayer, type NameScene } from '../names/nameLayer';
import { t } from '../i18n';
import type { Step, War } from '../wars/wars';
import { CameraButtons } from './CameraButtons';
import { ActorLayer } from '../happenings/actorLayer';
import type { Battlefield } from '../data/happenings';
import { FieldLayer } from '../happenings/field/fieldLayer';
import { type Snow, snowAt } from '../happenings/happenings';
import type { Player } from '../happenings/player';
import { useTheme } from '../state/theme';
import { PlayerBar } from './PlayerBar';
import { StepOverlay } from './StepOverlay';
import type { Camera } from '../state/mapState';

type Point = { lat: number; lon: number };

/** Keeps the cameras of two maps together while one of them moves. */
export class CameraLink {
  private readonly maps = new Set<GlobeMap>();

  add(map: GlobeMap): () => void {
    this.maps.add(map);
    return () => this.maps.delete(map);
  }

  moved(source: GlobeMap, camera: Camera): void {
    for (const map of this.maps) if (map !== source) map.setCamera(camera);
  }

  /**
   * Move smoothly to the camera that `to` gives for the maps' view, whose lowest `covered`
   * pixels lie under the credits. A page that opens goes there at once. False without a map on the page.
   */
  fly(to: (view: View, covered: number) => Camera, atOnce = false): boolean {
    // One map moves, and the other follows it.
    const [map] = this.maps;
    const credits = map?.canvas.closest('.map-frame')?.querySelector<HTMLElement>('.credits');
    map?.fly(to(map.view, credits?.offsetHeight ?? 0), atOnce);
    return map !== undefined;
  }
}

/** The maps on the page, for the browser tests and scripts/read-gl-masks.mjs. */
const maps = new Set<GlobeMap>();
Object.assign(window, { atlasMaps: maps });

interface Props {
  release: string;
  mode: Projection;
  camera: Camera;
  layers: GridLayer[];
  /** States, borders and inland water. */
  regions: RegionScene | null;
  roads: readonly RoadScene[];
  /** The shores of regions at the date, where they differ from the terrain's. */
  shores: readonly ShoreScene[];
  names: NameScene | null;
  /** A city to show close up. */
  city: CityScene | null;
  /** Its names in that year. */
  cityNames: readonly CityName[] | null;
  /** True while something for this view still loads outside the map. */
  waiting: boolean;
  link: CameraLink;
  onCameraChange: (camera: Camera) => void;
  /** The inspected point, drawn as a marker. */
  marker: Point | null;
  onPick: (point: Point, landmark: string | null) => void;
  /** Credits for the layers on screen. */
  credits: string[];
  /** The step of a war to show, and the number of the marker whose text is open. */
  story?: { war: War; step: Step; marker: number | null; onMarker: (marker: number | null) => void } | null;
  /** The happening to play, and who of it is chosen. */
  acted?: { player: Player; battlefield: Battlefield | null; actor: string | null; onActor: (id: string | null) => void; onMoment: (moment: number) => void } | null;
  /** Shown in a corner, such as the date in a compare view. */
  label?: string;
  /** Whether this map tells the reader about the page itself. Of two maps, one does. */
  notes?: boolean;
  testId?: string;
}

const MARKER_COLOUR = '#ff5a36';
/** The link in the address bar follows the camera once it has rested this long, in milliseconds. */
const SETTLE = 150;

export function GlView(props: Props) {
  const { release, mode, camera, layers, regions, roads, shores, names, city, cityNames, waiting, link, marker, credits, story, acted, label, notes, testId } = props;
  const container = useRef<HTMLDivElement>(null);
  const labels = useRef<HTMLCanvasElement>(null);
  const nameLayer = useRef<NameLayer | null>(null);
  const ground = useRef<HTMLCanvasElement>(null);
  const actors = useRef<HTMLCanvasElement>(null);
  const actorLayer = useRef<ActorLayer | null>(null);
  const dark = useTheme() === 'dark';
  const [map, setMap] = useState<GlobeMap | null>(null);
  const [error, setError] = useState<string | null>(null);
  // Read the latest values inside map callbacks without recreating the map.
  const latest = useRef(props);
  latest.current = props;
  /** The camera that the map was last given. */
  const given = useRef<Camera | null>(null);

  useEffect(() => {
    // A canvas keeps its graphics context for life, so each map gets a new one.
    const canvas = document.createElement('canvas');
    canvas.tabIndex = 0;
    canvas.setAttribute('role', 'application');
    canvas.setAttribute('aria-label', t('mapLabel'));
    container.current!.append(canvas);
    const fail = (cause: unknown) => {
      console.warn(cause);
      setError(cause instanceof Error ? cause.message : String(cause));
    };
    let settle = 0;
    let created: GlobeMap;
    try {
      created = new GlobeMap(canvas, (path) => dataUrl(release, path), {
        onCamera: (moved) => {
          link.moved(created, moved);
          window.clearTimeout(settle);
          // Frames can come so slowly that the map seems to rest on the way.
          if (!created.flying) settle = window.setTimeout(() => latest.current.onCameraChange(created.view.camera), SETTLE);
        },
        onPick: (place, landmark) => {
          const actor = actorLayer.current?.hit(place) ?? null;
          if (actor !== null) return latest.current.acted?.onActor(actor);
          const found = nameLayer.current?.landmarkAt(place) ?? landmark;
          latest.current.onPick(found ? place : (nameLayer.current?.snap(place) ?? place), found);
        },
        onError: fail,
      });
    } catch (cause) {
      fail(cause);
      return () => canvas.remove();
    }
    // Before the link knows the map, so that a flight that begins at once is not cut short by the camera it began at.
    given.current = latest.current.camera;
    created.setCamera(given.current);
    const unlink = link.add(created);
    maps.add(created);
    setMap(created);
    return () => {
      window.clearTimeout(settle);
      unlink();
      maps.delete(created);
      created.destroy();
      canvas.remove();
      setMap(null);
    };
  }, [release, link]);

  useEffect(() => {
    if (camera === given.current) return;
    given.current = camera;
    map?.setCamera(camera);
  }, [map, camera]);
  useEffect(() => map?.setProjection(mode), [map, mode]);
  useEffect(() => {
    setError(null);
    map?.setLayers(layers);
  }, [map, layers]);
  useEffect(() => map?.setRegions(regions), [map, regions]);
  useEffect(() => map?.setRoads(roads), [map, roads]);
  useEffect(() => map?.setShores(shores), [map, shores]);
  useEffect(() => map?.setCity(city), [map, city?.id, city?.url, city?.year, city?.landmark, city?.frozen]);
  useEffect(() => map?.setWaiting(waiting), [map, waiting]);
  useEffect(() => {
    if (!map) return;
    const layer = (nameLayer.current = new NameLayer(labels.current!, map));
    return () => {
      layer.destroy();
      nameLayer.current = null;
    };
  }, [map]);
  useEffect(() => nameLayer.current?.show(names), [map, names]);
  useEffect(() => nameLayer.current?.showCity(cityNames), [map, cityNames]);
  const player = acted?.player ?? null;
  const actor = acted?.actor ?? null;
  const battlefield = acted?.battlefield ?? null;
  useEffect(() => {
    if (!map || !player) return;
    let shown: Snow | null = null;
    const fall = () => {
      const now = snowAt(player.happening, player.minute);
      if (now === shown) return;
      shown = now;
      map.setSnow(now && { lon: now.at[0], lat: now.at[1], radius: now.radius });
    };
    fall();
    const stop = player.subscribe(fall);
    return () => {
      stop();
      map.setSnow(null);
    };
  }, [map, player]);
  useEffect(() => {
    if (!map || !player || !battlefield) return;
    const layer = new FieldLayer(ground.current!, map, player, battlefield.field, battlefield.relief);
    return () => layer.destroy();
  }, [map, player, battlefield]);
  useEffect(() => {
    if (!map || !player) return;
    const layer = (actorLayer.current = new ActorLayer(actors.current!, map, player, dark, latest.current.acted?.actor ?? null, battlefield?.field ?? null));
    return () => {
      layer.destroy();
      actorLayer.current = null;
    };
  }, [map, player, dark, battlefield]);
  useEffect(() => actorLayer.current?.choose(actor), [actor, player]);
  useEffect(() => {
    map?.setDots(marker ? [{ ...marker, colour: MARKER_COLOUR, size: 13, edge: '#ffffff' }] : []);
  }, [map, marker]);

  return (
    <div className="map-frame">
      <div ref={container} className="gl-view" data-testid={testId ?? 'gl-view'} />
      {/* The inspector and the text view tell the same names. */}
      <canvas ref={ground} className="ground" aria-hidden="true" />
      <canvas ref={labels} className="names" aria-hidden="true" />
      <canvas ref={actors} className="actors" aria-hidden="true" />
      {map && story && (
        // A new step starts its arrows from the beginning.
        <StepOverlay
          key={`${story.war.id} ${story.war.steps.indexOf(story.step)}`}
          map={map}
          war={story.war}
          step={story.step}
          open={story.marker}
          onOpen={story.onMarker}
        />
      )}
      {map && city && <CameraButtons map={map} />}
      {acted && <PlayerBar player={acted.player} onMoment={acted.onMoment} />}
      {label && <div className="view-label">{label}</div>}
      {error && (
        <p className="map-error" role="alert">
          {t('mapError', { reason: error })}
        </p>
      )}
      {notes && CLOSED_IN_CITY && <ClosedNote />}
      {credits.length > 0 && <Credits credits={credits} folds={acted != null} />}
    </div>
  );
}

/** How long the note that the page was closed stays, in milliseconds. */
const NOTE_FOR = 12_000;

/** Says that the browser closed the page in a city and the map now keeps less. A tap or time hides it. */
function ClosedNote() {
  const [shown, setShown] = useState(true);
  useEffect(() => {
    const timer = window.setTimeout(() => setShown(false), NOTE_FOR);
    return () => window.clearTimeout(timer);
  }, []);
  if (!shown) return null;
  return (
    <p className="map-error map-note" role="status" onClick={() => setShown(false)}>
      {t('closedInCity')}
    </p>
  );
}

/** A phone has no room for the credits. */
const NARROW = window.matchMedia('(max-width: 700px)');
const onNarrow = (changed: () => void) => {
  NARROW.addEventListener('change', changed);
  return () => NARROW.removeEventListener('change', changed);
};

/** They are long, so the map shows their first lines, and on a phone or over a story none. A button in the corner opens all. */
function Credits({ credits, folds }: { credits: string[]; folds: boolean }) {
  const narrow = useSyncExternalStore(onNarrow, () => NARROW.matches);
  const [open, setOpen] = useState(false);
  // OpenStreetMap asks to be named where everybody sees it.
  const named = [...credits].sort((a, b) => Number(b.includes('OpenStreetMap')) - Number(a.includes('OpenStreetMap')));
  return (
    <div className={`credits${folds || narrow ? ' folds' : ''}${open ? ' open' : ''}`}>
      <button type="button" aria-expanded={open} aria-label={t('credits')} onClick={() => setOpen(!open)}>{open ? '×' : 'i'}</button>
      <p>{named.join('; ')}</p>
    </div>
  );
}
