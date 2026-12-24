// Buttons to lean and turn the camera close to a city, for readers without a second finger or a right mouse button.

import { useEffect, useRef, useState } from 'react';
import { cityUnder } from '../city/cities';
import type { GlobeMap } from '../gl/map';
import { onOpenGround } from '../gl/view';
import { t } from '../i18n';

const TILT = 58;

export function CameraButtons({ map }: { map: GlobeMap }) {
  const needle = useRef<SVGSVGElement>(null);
  const [near, setNear] = useState(false);
  const [leaning, setLeaning] = useState(false);
  useEffect(() => map.follow(({ camera, projection }) => {
    setNear(projection === 'globe' && cityUnder(camera) !== null && camera.height < 15_000 && !onOpenGround(camera));
    setLeaning((camera.tilt ?? 0) > 5);
    if (needle.current) needle.current.style.transform = `rotate(${-(camera.heading ?? 0)}deg)`;
  }), [map]);
  if (!near) return null;
  const { camera } = map.view;
  return (
    <div className="camera-buttons">
      <button type="button" aria-label={t(leaning ? 'cameraDown' : 'cameraTilt')} title={t(leaning ? 'cameraDown' : 'cameraTilt')}
        onClick={() => map.fly({ ...map.view.camera, tilt: leaning ? 0 : TILT })}>{leaning ? '2D' : '3D'}</button>
      <button type="button" aria-label={t('cameraNorth')} title={t('cameraNorth')} onClick={() => map.fly({ ...map.view.camera, heading: 0 })}>
        <svg ref={needle} viewBox="-12 -12 24 24" width="24" height="24" aria-hidden="true" style={{ transform: `rotate(${-(camera.heading ?? 0)}deg)` }}>
          <path className="north" d="M0,-10L4,0H-4Z" />
          <path className="south" d="M0,10L4,0H-4Z" />
        </svg>
      </button>
    </div>
  );
}
