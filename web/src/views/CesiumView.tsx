import {
  Cartesian3,
  Cartographic,
  CesiumWidget,
  Color,
  GeographicProjection,
  GeographicTilingScheme,
  GridImageryProvider,
  ImageryLayer,
  Math as CesiumMath,
  PointPrimitiveCollection,
  Rectangle,
  SceneMode,
  ScreenSpaceEventHandler,
  ScreenSpaceEventType,
  SingleTileImageryProvider,
  UrlTemplateImageryProvider,
} from 'cesium';
import 'cesium/Build/Cesium/Widgets/widgets.css';
import { useEffect, useRef } from 'react';
import type { SnapshotAsset } from '../data/catalogue';
import type { Camera } from '../state/mapState';

/** One image draped on the globe. `group` stays the same while `key` changes with the date. */
export interface Overlay {
  group: string;
  key: string;
  asset: SnapshotAsset;
  /** West, south, east, north in degrees. */
  rectangle: [number, number, number, number];
  credit: string;
}

type Point = { lat: number; lon: number };

interface Props {
  mode: 'globe' | 'flat';
  camera: Camera;
  overlays: Overlay[];
  onCameraChange: (camera: Camera) => void;
  /** The inspected point, drawn as a marker. */
  marker: Point | null;
  onPick: (point: Point) => void;
  /** Point observations, drawn as small dots. */
  points?: { lat: number; lon: number; colour: string }[];
  /** Shown in a corner, such as the date in a compare view. */
  label?: string;
  testId?: string;
}

// The base layer is a plain graticule. Modern imagery would show today's
// coastlines at every date, which misleads at 20,000 BCE.
function createWidget(container: HTMLElement, mode: Props['mode']): CesiumWidget {
  const widget = new CesiumWidget(container, {
    baseLayer: new ImageryLayer(
      new GridImageryProvider({
        cells: 4,
        color: Color.fromCssColorString('#8aa0b4').withAlpha(0.6),
        glowColor: Color.TRANSPARENT,
        backgroundColor: Color.TRANSPARENT,
      }),
    ),
    // Geographic projection keeps both poles on the flat map.
    mapProjection: new GeographicProjection(),
    sceneMode: mode === 'flat' ? SceneMode.SCENE2D : SceneMode.SCENE3D,
  });
  widget.scene.globe.baseColor = Color.fromCssColorString('#1d2a36');
  return widget;
}

function setView(widget: CesiumWidget, { lon, lat, height }: Camera) {
  widget.camera.setView({ destination: Cartesian3.fromDegrees(lon, lat, height) });
}

function readCamera(widget: CesiumWidget): Camera {
  const position = widget.camera.positionCartographic;
  return {
    lon: CesiumMath.toDegrees(position.longitude),
    lat: CesiumMath.toDegrees(position.latitude),
    height: position.height,
  };
}

/** Differs by more than the rounding in normalizeCamera, so a store update never loops back. */
function differs(a: Camera, b: Camera): boolean {
  return (
    Math.abs(a.lon - b.lon) > 1e-3 ||
    Math.abs(a.lat - b.lat) > 1e-3 ||
    Math.abs(a.height - b.height) > 0.01 * Math.max(a.height, b.height)
  );
}

function createOverlayLayer({ asset, rectangle, credit }: Overlay): ImageryLayer {
  const bounds = Rectangle.fromDegrees(...rectangle);
  if (asset.kind === 'image') {
    return ImageryLayer.fromProviderAsync(SingleTileImageryProvider.fromUrl(asset.url, { rectangle: bounds, credit }));
  }
  // The pipeline writes tiles in the geographic scheme (2 x 1 tiles at level 0),
  // which keeps both poles. Beyond maximumLevel Cesium enlarges the deepest tiles.
  const provider = new UrlTemplateImageryProvider({
    url: asset.url,
    tilingScheme: new GeographicTilingScheme(),
    maximumLevel: asset.maxLevel,
    rectangle: bounds,
    credit,
  });
  // fromProviderAsync, so readyEvent fires as it does for single images.
  return ImageryLayer.fromProviderAsync(Promise.resolve(provider));
}

/** Call once the globe has no tiles left to load, which includes the tiles of a newly added layer. */
function whenTilesLoaded(widget: CesiumWidget, callback: () => void) {
  const remove = widget.scene.globe.tileLoadProgressEvent.addEventListener((queued: number) => {
    if (queued > 0) return;
    remove();
    callback();
  });
}

const MARKER_COLOUR = '#ff5a36';

interface ShownOverlay {
  key: string;
  layer: ImageryLayer;
  /** Older, loaded layers of the same group, kept visible until `layer` has loaded. */
  stale: ImageryLayer[];
}

export function CesiumView({ mode, camera, overlays, onCameraChange, marker, onPick, points, label, testId }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const widgetRef = useRef<CesiumWidget | null>(null);
  const markersRef = useRef<PointPrimitiveCollection | null>(null);
  const pointsRef = useRef<PointPrimitiveCollection | null>(null);
  const shown = useRef(new Map<string, ShownOverlay>());
  // Read the latest values inside Cesium callbacks without recreating the widget.
  const latest = useRef({ camera, onCameraChange, onPick });
  latest.current = { camera, onCameraChange, onPick };

  useEffect(() => {
    const widget = createWidget(containerRef.current!, mode);
    widgetRef.current = widget;
    shown.current.clear();
    setView(widget, latest.current.camera);
    const removeMoveEnd = widget.camera.moveEnd.addEventListener(() => {
      latest.current.onCameraChange(readCamera(widget));
    });
    // Switching between globe and flat map resets the camera, so restore it.
    const removeMorph = widget.scene.morphComplete.addEventListener(() => {
      setView(widget, latest.current.camera);
    });
    // A click without dragging inspects the point under the cursor.
    const clicks = new ScreenSpaceEventHandler(widget.scene.canvas);
    clicks.setInputAction(({ position }: ScreenSpaceEventHandler.PositionedEvent) => {
      const hit = widget.camera.pickEllipsoid(position, widget.scene.globe.ellipsoid);
      if (!hit) return;
      const { latitude, longitude } = Cartographic.fromCartesian(hit);
      latest.current.onPick({ lat: CesiumMath.toDegrees(latitude), lon: CesiumMath.toDegrees(longitude) });
    }, ScreenSpaceEventType.LEFT_CLICK);
    pointsRef.current = widget.scene.primitives.add(new PointPrimitiveCollection());
    markersRef.current = widget.scene.primitives.add(new PointPrimitiveCollection());
    return () => {
      clicks.destroy();
      removeMoveEnd();
      removeMorph();
      widget.destroy();
      widgetRef.current = null;
      markersRef.current = null;
      pointsRef.current = null;
    };
    // The widget is created once. Mode, camera and overlay changes are applied below.
  }, []);

  useEffect(() => {
    const widget = widgetRef.current;
    if (!widget) return;
    const target = mode === 'flat' ? SceneMode.SCENE2D : SceneMode.SCENE3D;
    if (widget.scene.mode === target) return;
    if (target === SceneMode.SCENE2D) widget.scene.morphTo2D(0);
    else widget.scene.morphTo3D(0);
  }, [mode]);

  useEffect(() => {
    const widget = widgetRef.current;
    if (widget && differs(readCamera(widget), camera)) setView(widget, camera);
  }, [camera]);

  useEffect(() => {
    const widget = widgetRef.current;
    if (!widget) return;
    const layers = widget.imageryLayers;
    const remove = (layer: ImageryLayer) => {
      if (!widget.isDestroyed() && layers.contains(layer)) layers.remove(layer, true);
    };
    const wanted = new Set(overlays.map((o) => o.group));
    for (const [group, entry] of shown.current) {
      if (!wanted.has(group)) {
        entry.stale.forEach(remove);
        remove(entry.layer);
        shown.current.delete(group);
      }
    }
    for (const overlay of overlays) {
      const previous = shown.current.get(overlay.group);
      if (previous?.key === overlay.key) continue;
      // Keep older dates' images until the new one has loaded, so scrubbing does not flicker.
      // A replaced layer that never loaded has nothing on screen, so it goes at once. Removing
      // it destroys it, and a destroyed layer never fires its ready or error event, which is
      // why the stale layers live on the entry instead of in that layer's listeners.
      const stale = previous ? [...previous.stale] : [];
      if (previous?.layer.ready) stale.push(previous.layer);
      else if (previous) remove(previous.layer);
      const layer = createOverlayLayer(overlay);
      layers.add(layer);
      const entry: ShownOverlay = { key: overlay.key, layer, stale };
      shown.current.set(overlay.group, entry);
      const clearStale = () => {
        entry.stale.forEach(remove);
        entry.stale = [];
      };
      layer.readyEvent.addEventListener(() =>
        overlay.asset.kind === 'tiles' ? whenTilesLoaded(widget, clearStale) : clearStale(),
      );
      layer.errorEvent.addEventListener(clearStale);
    }
    for (const overlay of overlays) {
      const layer = shown.current.get(overlay.group)?.layer;
      if (layer) layers.raiseToTop(layer);
    }
  }, [overlays]);

  useEffect(() => {
    const markers = markersRef.current;
    if (!markers) return;
    markers.removeAll();
    if (marker) {
      markers.add({
        position: Cartesian3.fromDegrees(marker.lon, marker.lat),
        pixelSize: 10,
        color: Color.fromCssColorString(MARKER_COLOUR),
        outlineColor: Color.WHITE,
        outlineWidth: 2,
        // Keep the marker visible on the far side of terrain relief.
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
      });
    }
  }, [marker]);

  useEffect(() => {
    const collection = pointsRef.current;
    if (!collection) return;
    collection.removeAll();
    for (const { lat, lon, colour } of points ?? []) {
      collection.add({
        position: Cartesian3.fromDegrees(lon, lat),
        pixelSize: 7,
        color: Color.fromCssColorString(colour),
        outlineColor: Color.fromCssColorString('#1e2a33'),
        outlineWidth: 1,
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
      });
    }
  }, [points]);

  return (
    <div className="cesium-frame">
      <div ref={containerRef} className="cesium-view" data-testid={testId ?? 'cesium-view'} />
      {label && <div className="view-label">{label}</div>}
    </div>
  );
}
