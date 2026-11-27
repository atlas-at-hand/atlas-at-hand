import {
  Cartesian3,
  CesiumWidget,
  Color,
  GeographicProjection,
  GeographicTilingScheme,
  GridImageryProvider,
  ImageryLayer,
  Math as CesiumMath,
  Rectangle,
  SceneMode,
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

interface Props {
  mode: 'globe' | 'flat';
  camera: Camera;
  overlays: Overlay[];
  onCameraChange: (camera: Camera) => void;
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

export function CesiumView({ mode, camera, overlays, onCameraChange }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const widgetRef = useRef<CesiumWidget | null>(null);
  const shown = useRef(new Map<string, { key: string; layer: ImageryLayer }>());
  // Read the latest values inside Cesium callbacks without recreating the widget.
  const latest = useRef({ camera, onCameraChange });
  latest.current = { camera, onCameraChange };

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
    return () => {
      removeMoveEnd();
      removeMorph();
      widget.destroy();
      widgetRef.current = null;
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
        remove(entry.layer);
        shown.current.delete(group);
      }
    }
    for (const overlay of overlays) {
      const previous = shown.current.get(overlay.group);
      if (previous?.key === overlay.key) continue;
      const layer = createOverlayLayer(overlay);
      layers.add(layer);
      shown.current.set(overlay.group, { key: overlay.key, layer });
      // Keep the previous date's image until the new one has loaded, so scrubbing does not flicker.
      if (previous) {
        layer.readyEvent.addEventListener(() =>
          overlay.asset.kind === 'tiles' ? whenTilesLoaded(widget, () => remove(previous.layer)) : remove(previous.layer),
        );
        layer.errorEvent.addEventListener(() => remove(previous.layer));
      }
    }
    for (const overlay of overlays) {
      const layer = shown.current.get(overlay.group)?.layer;
      if (layer) layers.raiseToTop(layer);
    }
  }, [overlays]);

  return <div ref={containerRef} className="cesium-view" data-testid="cesium-view" />;
}
