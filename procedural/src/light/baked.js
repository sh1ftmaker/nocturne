// The baked light on the page side (tools/afterglow/bake.cpp makes it, light/bake.worker.js unpacks it):
//   uNkVol     one 3D texture, two pictures one behind the other (an iPhone has 16 textures a shader, and the library's
//              materials need them all): nkVolA/nkVolB read bounced light of every lamp, emitter and the moon in 1 m (phone 2 m) cells, with a direction; how open
//              each place is to the sky; how much light hangs in the air there
//   uNkLamps   how far each lamp's light gets in every direction: a shadow for each of the park's lamps, one lookup
// Missing or unreadable data leaves the lighting as it was without it. ?bake=0 switches it off (A/B).
import * as THREE from 'three';
import { BRICK_PARS, airAt } from './bricks.js';

const none3 = new THREE.Data3DTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, 1); none3.needsUpdate = true;
const none2 = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); none2.needsUpdate = true;
export const bakedUniforms = {
  uNkVol: { value: none3 }, uNkLamps: { value: none2 },
  uNkVol0: { value: new THREE.Vector4(-100, -11, -104, 0) }, // corner; w = 1 when the volume is there
  uNkVol1: { value: new THREE.Vector4(1 / 200, 1 / 48, 1 / 204, 0.5) }, // 1 / size; w = half a cell, m
  uNkBake: { value: new THREE.Vector4(0, 0.6, 2.2, 1) }, // lamp shadows: 0 off, 1 one tap, 2 four; gain of the bounce; of its reflection; sky shade
  uNkLampsT: { value: new THREE.Vector4(1, 1, 0, 0) }, // 1 / size of the lamp picture
};
// half a cell is kept clear of the seam between the two pictures (uNkVol1.w = 0.55 cells in m)
export const VOLUME_PARS = BRICK_PARS; // (parkgen: bricks)
export const BAKED_PARS = VOLUME_PARS + /* glsl */`
uniform sampler2D uNkLamps; uniform vec4 uNkBake; uniform vec4 uNkLampsT;
vec3 nkUnlog( vec3 v ) { return ( exp2( v * 10.3242 ) - 1.0 ) * 0.025; } // log2( 1 + 40 x 32 )
float nkLampSeen( vec4 lamp, float code, vec3 P, vec3 N ) {
  if ( code < 0.5 || uNkBake.x < 0.5 ) return 1.0;
  int c = int( code + 0.5 ) - 1; float res = c >= 8192 ? 128.0 : 64.0; c = c & 8191;
  vec2 at = vec2( float( c & 63 ), float( c >> 6 ) ) * 64.0;
  vec3 d = P + N * 0.07 - lamp.xyz; float dist = length( d );
  vec3 o = d / ( abs( d.x ) + abs( d.y ) + abs( d.z ) + 1e-5 ); vec2 q = o.xz;
  if ( o.y > 0.0 ) q = ( 1.0 - abs( o.zx ) ) * vec2( o.x >= 0.0 ? 1.0 : -1.0, o.z >= 0.0 ? 1.0 : -1.0 );
  q = ( q * 0.5 + 0.5 ) * res; float soft = 0.1 + 0.05 * dist, want = dist - 0.1 - 0.012 * lamp.w; // the edge softens with the distance, as behind a real lantern
  #define NK_TAP( O ) smoothstep( - soft, 0.0, texture2D( uNkLamps, ( at + clamp( q + O, vec2( 0.5 ), vec2( res - 0.5 ) ) ) * uNkLampsT.xy ).r * lamp.w - want )
  if ( uNkBake.x < 1.5 ) return NK_TAP( vec2( 0.0 ) );
  return 0.25 * ( NK_TAP( vec2( 0.3, 0.9 ) ) + NK_TAP( vec2( -0.9, 0.3 ) ) + NK_TAP( vec2( -0.3, -0.9 ) ) + NK_TAP( vec2( 0.9, -0.3 ) ) );
}
`;
export function bakedLight(renderer, jobs) {
  const want = true && new URLSearchParams(location.search).get('bake') !== '0' && typeof DecompressionStream === 'function';
  const url = (f) => new URL(`../../data/light/${f}?v=f43e56697d`, import.meta.url).href, u = bakedUniforms;
  const tex3 = (d, w, h, z) => { const t = new THREE.Data3DTexture(d, w, h, z); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true; t.onUpdate = () => { t.image.data = null; t.onUpdate = null; }; return t; };
  const cfg = { lamps: want, volume: false, bounce: 0.6, spec: 2.2, sky: 1.0, taps: null };
  const sync = () => {
    const useVol = cfg.volume && state.hasVolume;
    const useLamps = cfg.lamps && state.hasLamps;
    const taps = cfg.taps != null ? cfg.taps : (u.uNkBake.want || 2);
    u.uNkVol0.value.w = useVol ? 1 : 0;
    u.uNkBake.value.set(useLamps ? taps : 0, cfg.bounce, cfg.spec, cfg.sky);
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
    lamps: null, volume: null, want, glow: null, soft: 0, glowAt: () => -1,
    hasLamps: false, hasVolume: false, mode: want ? 'shadows' : 'off', enabled: want,
    ready: Promise.resolve([false, false]),
    configure,
    setMode: applyMode,
    setEnabled(on) { return applyMode(on ? 'full' : 'off'); },
  };
  if (!want) return state;
  // (parkgen: the volume brings its own size)
  state.lamps = jobs.run({ do: 'lamps', url: url('lamps.bin') }).then((o) => {
    const t = new THREE.DataTexture(o.data, o.w, o.h, THREE.RedFormat, THREE.UnsignedByteType); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true;
    renderer.initTexture(t); t.image.data = null; u.uNkLamps.value = t; u.uNkLampsT.value.set(1 / o.w, 1 / o.h, 0, 0);
    state.hasLamps = true;
    sync();
    return true;
  }).catch((e) => { console.warn('[light] no lamp shadows:', e.message); return false; });
  state.volume = jobs.run({ do: 'bricks', url: url('volume.bin') }).then((v) => {
    const t = tex3(v.data, v.w, v.w, v.depth); renderer.initTexture(t); u.uNkVol.value = t; u.uNkVol0.value.set(...v.at, 0); u.uNkVol1.value.set(1 / v.size[0], 1 / v.size[1], 1 / v.size[2], 0.6);
    state.hasVolume = true;
    state.glow = v.glow; state.glowAt = airAt(v); state.usual = v.usual;
    sync();
    return true;
  }).catch((e) => { console.warn('[light] no baked bounce:', e.message); return false; });
  state.ready = Promise.all([state.lamps, state.volume]);
  return state;
}
