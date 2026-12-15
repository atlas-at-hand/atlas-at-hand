import { useEffect, useRef, useState } from 'react';
import { dataUrl } from '../data/catalogue';
import { type Dot, GlobeMap, type GridLayer } from '../gl/map';
import type { RegionScene } from '../gl/regionLayer';
import type { Projection } from '../gl/view';
import { t } from '../i18n';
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
  /** True while something for this view still loads outside the map. */
  waiting: boolean;
  link: CameraLink;
  onCameraChange: (camera: Camera) => void;
  /** The inspected point, drawn as a marker. */
  marker: Point | null;
  onPick: (point: Point) => void;
  /** Point observations, drawn as small dots. */
  points: (Point & { colour: string })[];
  /** Credits for the layers on screen. */
  credits: string[];
  /** Shown in a corner, such as the date in a compare view. */
  label?: string;
  testId?: string;
}

const MARKER_COLOUR = '#ff5a36';
/** The link in the address bar follows the camera once it has rested this long, in milliseconds. */
const SETTLE = 150;

export function GlView(props: Props) {
  const { release, mode, camera, layers, regions, waiting, link, marker, points, credits, label, testId } = props;
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<GlobeMap | null>(null);
  const [error, setError] = useState<string | null>(null);
  // Read the latest values inside map callbacks without recreating the map.
  const latest = useRef(props);
  latest.current = props;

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
          settle = window.setTimeout(() => latest.current.onCameraChange(created.view.camera), SETTLE);
        },
        onPick: (place) => latest.current.onPick(place),
        onError: fail,
      });
    } catch (cause) {
      fail(cause);
      return () => canvas.remove();
    }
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

  useEffect(() => map?.setCamera(camera), [map, camera]);
  useEffect(() => map?.setProjection(mode), [map, mode]);
  useEffect(() => {
    setError(null);
    map?.setLayers(layers);
  }, [map, layers]);
  useEffect(() => map?.setRegions(regions), [map, regions]);
  useEffect(() => map?.setWaiting(waiting), [map, waiting]);
  useEffect(() => {
    const dots: Dot[] = points.map((point) => ({ ...point, size: 7, edge: '#1e2a33' }));
    if (marker) dots.push({ ...marker, colour: MARKER_COLOUR, size: 13, edge: '#ffffff' });
    map?.setDots(dots);
  }, [map, points, marker]);

  return (
    <div className="map-frame">
      <div ref={container} className="gl-view" data-testid={testId ?? 'gl-view'} />
      {label && <div className="view-label">{label}</div>}
      {error && (
        <p className="map-error" role="alert">
          {t('mapError', { reason: error })}
        </p>
      )}
      {credits.length > 0 && <p className="credits">{credits.join('; ')}</p>}
    </div>
  );
}
