import { describe, expect, it } from 'vitest';
import { DEFAULT_STATE, type MapState, normalizeCamera } from './mapState';
import { decodeState, encodeState, lacksPlace } from './url';

const STATE: MapState = {
  camera: { lon: 18.0686, lat: 59.3293, height: 250000 },
  year: -11699,
  layers: ['ice', 'coastline'],
  mode: 'flat',
  release: '2027.1',
  reconstruction: 'paleomist',
  variants: { terrain: 'bedrock', ice: 'thickness' },
  inspect: { lat: 59.3293, lon: 18.0686 },
  compareYear: 1950,
  story: { kind: 'war', id: 'scanian-war', step: 2 },
};

describe('share link', () => {
  it('round-trips the full state', () => {
    expect(decodeState(encodeState(STATE))).toEqual({
      ...STATE,
      // Layers come back in canonical order.
      layers: ['coastline', 'ice'],
    });
  });

  it('uses defaults for an empty query', () => {
    expect(decodeState('')).toEqual({
      ...DEFAULT_STATE,
      camera: normalizeCamera(DEFAULT_STATE.camera),
    });
  });

  it('leaves optional parameters out until they are set', () => {
    const query = new URLSearchParams(encodeState(DEFAULT_STATE));
    expect(['t2', 'rec', 'var', 'p', 'war', 'country', 'commander', 'step'].filter((key) => query.has(key))).toEqual([]);
  });

  it('drops invalid variants, points and compare dates', () => {
    const state = decodeState('var=terrain:lava,ice:thickness,biome:x&p=95,10&t2=abc&rec=../x');
    expect(state.variants).toEqual({ ice: 'thickness' });
    expect(state.inspect).toBeNull();
    expect(state.compareYear).toBeNull();
    expect(state.reconstruction).toBeNull();
  });

  it('ignores variant layers named after Object.prototype keys', () => {
    expect(decodeState('var=constructor:x,toString:y,__proto__:z,ice:thickness').variants).toEqual({ ice: 'thickness' });
  });

  it('counts steps from 1 in the link, and drops a war that could leave its folder', () => {
    expect(encodeState(STATE)).toContain('war=scanian-war&step=3');
    expect(decodeState('war=scanian-war').story).toEqual({ kind: 'war', id: 'scanian-war', step: 0 });
    expect(decodeState('war=scanian-war&step=0').story).toEqual({ kind: 'war', id: 'scanian-war', step: 0 });
    expect(decodeState('war=../x&step=2').story).toBeNull();
    expect(decodeState('happening=ides-of-march').story).toEqual({ kind: 'happening', id: 'ides-of-march', step: 0 });
    expect(decodeState('happening=ides-of-march&step=7').story).toEqual({ kind: 'happening', id: 'ides-of-march', step: 6 });
  });

  it('opens the page of a country or a commander without a step', () => {
    expect(decodeState('country=se').story).toEqual({ kind: 'country', id: 'se', step: null });
    expect(decodeState('commander=napoleon&step=4').story).toEqual({ kind: 'commander', id: 'napoleon', step: 3 });
    expect(encodeState({ ...STATE, story: { kind: 'country', id: 'se', step: null } })).toMatch(/&country=se$/);
    expect(['country=constructor', 'country=SE', 'commander=../x'].map((link) => decodeState(link).story)).toEqual([null, null, null]);
  });

  it('knows a link to a story that names no place', () => {
    expect(['war=x', 'country=se&step=2', 'war=x&lat=3', '', 'lat=3', 'war=../x'].map(lacksPlace)).toEqual([true, true, false, false, false, false]);
  });

  it('wraps an inspected point like the camera', () => {
    expect(decodeState('p=10,190').inspect).toEqual({ lat: 10, lon: -170 });
  });

  it('distinguishes no layers from the default layers', () => {
    expect(decodeState('layers=').layers).toEqual([]);
    expect(decodeState('mode=globe').layers).toEqual(DEFAULT_STATE.layers);
  });

  it('falls back per parameter on bad values', () => {
    const state = decodeState('lat=abc&lon=&t=1e9&layers=ice,lava&mode=vr&r=../x');
    expect(state.camera.lat).toBe(DEFAULT_STATE.camera.lat);
    expect(state.camera.lon).toBe(DEFAULT_STATE.camera.lon);
    expect(state.year).toBeLessThanOrEqual(new Date().getFullYear());
    expect(state.layers).toEqual(['ice']);
    expect(state.mode).toBe(DEFAULT_STATE.mode);
    expect(state.release).toBe(DEFAULT_STATE.release);
  });

  it('clamps dates to 20,000 BCE', () => {
    expect(decodeState('t=-50000').year).toBe(-19999);
  });
});

describe('normalizeCamera', () => {
  it('wraps longitude and clamps latitude and height', () => {
    expect(normalizeCamera({ lon: 190, lat: 95, height: 1 })).toEqual({
      lon: -170,
      lat: 90,
      height: 100,
    });
  });

  it('rounds before wrapping so longitude stays below 180', () => {
    expect(normalizeCamera({ lon: -180.00001, lat: -0.00001, height: 5e9 })).toEqual({
      lon: -180,
      lat: 0,
      height: 50_000_000,
    });
    expect(normalizeCamera({ lon: 179.99999, lat: 0, height: 100_000 }).lon).toBe(-180);
  });

  it('keeps a close camera, its tilt and its heading in a link', () => {
    const camera = { lat: 41.892512, lon: 12.485301, height: 900, tilt: 55, heading: -35 };
    expect(decodeState(encodeState({ ...DEFAULT_STATE, camera })).camera).toEqual(camera);
  });
});
