// The baked light on the page side (WebGPU + TSL compatible).
// Keeps bakedUniforms, VOLUME_PARS, BAKED_PARS and bakedLight(renderer, jobs) 100% compatible with
// Nocturne's modules (core/lighting.js, light/modes.js, core/bench.js, modules/post.js), and drives
// TSL uniforms (uBakedGi, uBakedSky) for live Graphics Mixer toggling.
import * as THREE from 'three';
import { uniform } from 'three/tsl';
import { BRICK_PARS, airAt } from './bricks.js';

const none3 = new THREE.Data3DTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, 1);
none3.needsUpdate = true;
const none2 = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
none2.needsUpdate = true;

export const uBakedGi = uniform(0.0);
export const uBakedSky = uniform(1.0);

export const bakedUniforms = {
  uNkVol: { value: none3 },
  uNkLamps: { value: none2 },
  uNkVol0: { value: new THREE.Vector4(-100, -11, -104, 0) }, // corner; w = 1 when the volume is there
  uNkVol1: { value: new THREE.Vector4(1 / 200, 1 / 48, 1 / 204, 0.5) }, // 1 / size; w = half a cell, m
  uNkBake: { value: new THREE.Vector4(0, 0.6, 2.2, 1) }, // lamp shadows: 0 off, 1 one tap, 2 four; gain of bounce; reflection; sky shade
  uNkLampsT: { value: new THREE.Vector4(1, 1, 0, 0) }, // 1 / size of the lamp picture
};

export const VOLUME_PARS = BRICK_PARS;
export const BAKED_PARS = VOLUME_PARS;

export function bakedLight(renderer, jobs) {
  const want = typeof location !== 'undefined'
    && new URLSearchParams(location.search).get('bake') !== '0'
    && typeof DecompressionStream === 'function';
  const url = (f) => new URL(`../../../data/light/${f}?v=f43e56697d`, import.meta.url).href;
  const u = bakedUniforms;

  const tex3 = (d, w, h, z) => {
    const t = new THREE.Data3DTexture(d, w, h, z);
    t.format = THREE.RGBAFormat;
    t.type = THREE.UnsignedByteType;
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping;
    t.unpackAlignment = 1;
    t.needsUpdate = true;
    return t;
  };

  const cfg = { lamps: want, volume: false, bounce: 0.6, spec: 2.2, sky: 1.0, taps: null };

  const sync = () => {
    const useVol = cfg.volume && state.hasVolume;
    const useLamps = cfg.lamps && state.hasLamps;
    const taps = cfg.taps != null ? cfg.taps : (u.uNkBake.want || 2);
    u.uNkVol0.value.w = useVol ? 1 : 0;
    u.uNkBake.value.set(useLamps ? taps : 0, cfg.bounce, cfg.spec, cfg.sky);
    uBakedGi.value = cfg.volume ? Math.max(0, Math.min(1.5, cfg.bounce)) : 0.0;
    uBakedSky.value = cfg.sky;
    state.soft = useVol ? 1 : 0;
    state.enabled = cfg.lamps || cfg.volume;
    return state.mode;
  };

  const configure = ({ mode, lamps, volume, bounce, spec, sky, taps } = {}) => {
    if (mode !== undefined) state.mode = mode;
    if (lamps !== undefined) cfg.lamps = !!lamps;
    if (volume !== undefined) cfg.volume = !!volume;
    if (bounce !== undefined) cfg.bounce = bounce;
    if (spec !== undefined) cfg.spec = spec;
    if (sky !== undefined) cfg.sky = sky;
    if (taps !== undefined) cfg.taps = taps;
    return sync();
  };

  const applyMode = (mode) => configure({
    mode,
    lamps: mode === 'shadows' || mode === 'full',
    volume: mode === 'full',
    bounce: 0.6,
    spec: 2.2,
    sky: 1.0,
    taps: null,
  });

  const state = {
    lamps: null,
    volume: null,
    want,
    glow: null,
    soft: 0,
    glowAt: () => -1,
    hasLamps: false,
    hasVolume: false,
    mode: want ? 'shadows' : 'off',
    enabled: want,
    ready: Promise.resolve([false, false]),
    configure,
    setMode: applyMode,
    setEnabled(on) { return applyMode(on ? 'full' : 'off'); },
  };

  if (!want || !jobs) return state;

  const isWebGPU = Boolean(renderer?.capabilities?.isWebGPU || renderer?.isWebGPURenderer);

  state.lamps = jobs.run({ do: 'lamps', url: url('lamps.bin') }).then((o) => {
    const t = new THREE.DataTexture(o.data, o.w, o.h, THREE.RedFormat, THREE.UnsignedByteType);
    t.minFilter = t.magFilter = THREE.LinearFilter;
    t.unpackAlignment = 1;
    t.needsUpdate = true;
    if (!isWebGPU && typeof renderer?.initTexture === 'function') {
      renderer.initTexture(t);
      t.image.data = null;
    }
    u.uNkLamps.value = t;
    u.uNkLampsT.value.set(1 / o.w, 1 / o.h, 0, 0);
    state.hasLamps = true;
    sync();
    return true;
  }).catch((e) => {
    console.warn('[light] no lamp shadows:', e.message);
    return false;
  });

  state.volume = jobs.run({ do: 'bricks', url: url('volume.bin') }).then((v) => {
    const t = tex3(v.data, v.w, v.w, v.depth);
    if (!isWebGPU && typeof renderer?.initTexture === 'function') {
      renderer.initTexture(t);
    }
    u.uNkVol.value = t;
    u.uNkVol0.value.set(...v.at, 0);
    u.uNkVol1.value.set(1 / v.size[0], 1 / v.size[1], 1 / v.size[2], 0.6);
    state.hasVolume = true;
    state.glow = v.glow;
    state.glowAt = airAt(v);
    state.usual = v.usual;
    sync();
    return true;
  }).catch((e) => {
    console.warn('[light] no baked bounce:', e.message);
    return false;
  });

  state.ready = Promise.all([state.lamps, state.volume]);
  return state;
}
