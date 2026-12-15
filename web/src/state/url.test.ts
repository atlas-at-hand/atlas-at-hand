import { describe, expect, it } from 'vitest';
import { DEFAULT_STATE, type MapState, normalizeCamera } from './mapState';
import { decodeState, encodeState } from './url';

const STATE: MapState = {
  camera: { lon: 18.0686, lat: 59.3293, height: 250000 },
  year: -11699,
  layers: ['ice', 'coastline'],
  mode: 'flat',
  release: '2027.1',
  reconstruction: 'glac-1d',
  variants: { terrain: 'bedrock', ice: 'thickness' },
  inspect: { lat: 59.3293, lon: 18.0686 },
  compareYear: 1950,
  war: { id: 'scanian-war', step: 2 },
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
    expect(['t2', 'rec', 'var', 'p', 'war', 'step'].filter((key) => query.has(key))).toEqual([]);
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
    expect(decodeState('war=scanian-war').war).toEqual({ id: 'scanian-war', step: 0 });
    expect(decodeState('war=scanian-war&step=0').war).toEqual({ id: 'scanian-war', step: 0 });
    expect(decodeState('war=../x&step=2').war).toBeNull();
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
    expect(normalizeCamera({ lon: 179.99999, lat: 0, height: 1000 }).lon).toBe(-180);
  });
});
