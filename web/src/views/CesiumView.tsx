import {
  Cartesian3,
  CesiumWidget,
  Color,
  GeographicProjection,
  GridImageryProvider,
  ImageryLayer,
  Math as CesiumMath,
  SceneMode,
} from 'cesium';
import 'cesium/Build/Cesium/Widgets/widgets.css';
import { useEffect, useRef } from 'react';
import type { Camera } from '../state/mapState';

interface Props {
  mode: 'globe' | 'flat';
  camera: Camera;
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

export function CesiumView({ mode, camera, onCameraChange }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const widgetRef = useRef<CesiumWidget | null>(null);
  // Read the latest values inside Cesium callbacks without recreating the widget.
  const latest = useRef({ camera, onCameraChange });
  latest.current = { camera, onCameraChange };

  useEffect(() => {
    const widget = createWidget(containerRef.current!, mode);
    widgetRef.current = widget;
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
    // The widget is created once. Mode and camera changes are applied below.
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

  return <div ref={containerRef} className="cesium-view" data-testid="cesium-view" />;
}
