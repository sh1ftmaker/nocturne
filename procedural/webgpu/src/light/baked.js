// The baked light on the page side (WebGPU + TSL compatible).
// Keeps bakedUniforms, VOLUME_PARS, BAKED_PARS and bakedLight(renderer, jobs) 100% compatible with
// Nocturne's modules (core/lighting.js, light/modes.js, core/bench.js, modules/post.js), and exposes
// live TSL uniforms + texture samplers for real Embree 4 baked lamp shadows (lamps.bin) and
// 3D brick-atlas path-traced GI (volume.bin).
import * as THREE from 'three';
import { uniform, float, texture, texture3D } from 'three/tsl';
import { BRICK, BRICK_PARS, airAt } from './bricks.js';

// Safe 1x1x1 / 1x1 dummy textures bound before lamps.bin / volume.bin finish streaming
const none3 = new THREE.Data3DTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, 1);
none3.format = THREE.RGBAFormat;
none3.type = THREE.UnsignedByteType;
none3.minFilter = none3.magFilter = THREE.LinearFilter;
none3.wrapS = none3.wrapT = none3.wrapR = THREE.ClampToEdgeWrapping;
none3.unpackAlignment = 1;
none3.needsUpdate = true;

const none2 = new THREE.DataTexture(new Uint8Array([255]), 1, 1, THREE.RedFormat, THREE.UnsignedByteType);
none2.minFilter = none2.magFilter = THREE.LinearFilter;
none2.wrapS = none2.wrapT = THREE.ClampToEdgeWrapping;
none2.unpackAlignment = 1;
none2.needsUpdate = true;

// Shared TSL uniform nodes updated live by sync() and loader callbacks
export const uBakedGi = uniform(0.0);
export const uBakedSky = uniform(1.0);
export const uVol0 = uniform(new THREE.Vector4(-100, -11, -104, 0));     // corner xyz; w = 1 when volume active & ready
export const uVol1 = uniform(new THREE.Vector4(1 / 200, 1 / 48, 1 / 204, 0.5)); // 1 / size xyz; w = half-cell normal bias (m)
export const uVolDim = uniform(new THREE.Vector4(1, 1, 1, 0));           // xyz = texture dims (w, w, depth); w = D (half brick depth)
export const uVolBricks = uniform(new THREE.Vector3(1, 1, 1));           // brick grid counts (nx, ny, nz)
export const uBake = uniform(new THREE.Vector4(0, 0.6, 2.2, 1));         // x: shadow taps (0/1/2), y: bounce gain, z: spec gain, w: sky shade
export const uLampsT = uniform(new THREE.Vector4(1, 1, 0, 0));           // xy = 1 / lamps atlas size

export const bakedUniforms = {
  uNkVol: { value: none3 },
  uNkLamps: { value: none2 },
  uNkVol0: { value: new THREE.Vector4(-100, -11, -104, 0) },
  uNkVol1: { value: new THREE.Vector4(1 / 200, 1 / 48, 1 / 204, 0.5) },
  uNkBake: { value: new THREE.Vector4(0, 0.6, 2.2, 1) },
  uNkLampsT: { value: new THREE.Vector4(1, 1, 0, 0) },
};

// Track all TSL TextureNode / Texture3DNode instances so late-arriving lamps.bin / volume.bin hot-swap cleanly
const lampsTexNodes = new Set();
const volTexNodes = new Set();

/**
 * Sample baked lamp shadow atlas at explicit mip 0 (WGSL-safe inside non-uniform loops/branches).
 */
export function sampleLamps(uvNode) {
  const n = texture(bakedUniforms.uNkLamps.value, uvNode, float(0.0));
  lampsTexNodes.add(n);
  return n;
}

/**
 * Sample baked 3D GI brick-atlas volume at explicit mip 0 (WGSL-safe inside non-uniform branches).
 */
export function sampleVol3D(uvwNode) {
  const n = texture3D(bakedUniforms.uNkVol.value, uvwNode, float(0.0));
  volTexNodes.add(n);
  return n;
}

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

    uVol0.value.copy(u.uNkVol0.value);
    uVol1.value.copy(u.uNkVol1.value);
    uBake.value.copy(u.uNkBake.value);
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
    t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    t.unpackAlignment = 1;
    t.needsUpdate = true;
    if (!isWebGPU && typeof renderer?.initTexture === 'function') {
      renderer.initTexture(t);
      t.image.data = null;
    }
    u.uNkLamps.value = t;
    u.uNkLampsT.value.set(1 / o.w, 1 / o.h, 0, 0);
    uLampsT.value.set(1 / o.w, 1 / o.h, 0, 0);
    for (const n of lampsTexNodes) n.value = t;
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
    const nx = Math.round(v.size[0] / BRICK);
    const ny = Math.round(v.size[1] / BRICK);
    const nz = Math.round(v.size[2] / BRICK);
    const D = Math.floor((v.depth - nz) * 0.5 + 0.5);

    u.uNkVol.value = t;
    u.uNkVol0.value.set(v.at[0], v.at[1], v.at[2], 0);
    u.uNkVol1.value.set(1 / v.size[0], 1 / v.size[1], 1 / v.size[2], 0.6);
    uVol0.value.copy(u.uNkVol0.value);
    uVol1.value.copy(u.uNkVol1.value);
    uVolDim.value.set(v.w, v.w, v.depth, D);
    uVolBricks.value.set(nx, ny, nz);
    for (const n of volTexNodes) n.value = t;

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
