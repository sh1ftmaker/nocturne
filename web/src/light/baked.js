// The baked light on the page side (tools/afterglow/bake.cpp makes it, light/bake.worker.js unpacks it):
//   uNkVol     one 3D texture, two pictures one behind the other (an iPhone has 16 textures a shader, and the library's
//              materials need them all): nkVolA/nkVolB read bounced light of every lamp, emitter and the moon in 1 m (phone 2 m) cells, with a direction; how open
//              each place is to the sky; how much light hangs in the air there
//   uNkLamps   how far each lamp's light gets in every direction: a shadow for each of the park's lamps, one lookup
// Missing or unreadable data leaves the lighting as it was without it. ?bake=0 switches it off (A/B).
import * as THREE from 'three';
import { PHONE } from '../core/phone.js';

const none3 = new THREE.Data3DTexture(new Uint8Array([0, 0, 0, 255]), 1, 1, 1); none3.needsUpdate = true;
const none2 = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); none2.needsUpdate = true;
export const bakedUniforms = {
  uNkVol: { value: none3 }, uNkLamps: { value: none2 },
  uNkVol0: { value: new THREE.Vector4(-100, -11, -104, 0) }, // corner; w = 1 when the volume is there
  uNkVol1: { value: new THREE.Vector4(1 / 200, 1 / 48, 1 / 204, 0.5) }, // 1 / size; w = half a cell, m
  uNkBake: { value: new THREE.Vector4(0, 0.6, 1, 1) }, // lamp shadows: 0 off, 1 one tap, 2 four; gain of the bounce; of its reflection; sky shade
  uNkLampsT: { value: new THREE.Vector4(1, 1, 0, 0) }, // 1 / size of the lamp picture
};
// half a cell is kept clear of the seam between the two pictures (uNkVol1.w = 0.55 cells in m)
export const VOLUME_PARS = /* glsl */`
uniform mediump sampler3D uNkVol; uniform vec4 uNkVol0; uniform vec4 uNkVol1;
vec3 nkVolAt( vec3 p ) { float h = uNkVol1.w * 0.91 * uNkVol1.z; return vec3( p.xy, 0.5 * clamp( p.z, h, 1.0 - h ) ); }
vec4 nkVolA( vec3 p ) { return texture( uNkVol, nkVolAt( p ) ); }
vec4 nkVolB( vec3 p ) { return texture( uNkVol, nkVolAt( p ) + vec3( 0.0, 0.0, 0.5 ) ); }
`;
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
  const want = new URLSearchParams(location.search).get('bake') !== '0' && typeof DecompressionStream === 'function';
  const url = (f) => new URL(`../../data/light/${f}`, import.meta.url).href, u = bakedUniforms;
  const tex3 = (d, w, h, z) => { const t = new THREE.Data3DTexture(d, w, h, z); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true; t.onUpdate = () => { t.image.data = null; t.onUpdate = null; }; return t; };
  const state = { lamps: null, volume: null, want, glow: null, soft: 0, glowAt: () => -1 };
  if (!want) return state;
  const step = PHONE ? 2 : 1, W = 200 / step, H = 48 / step, D = 204 / step;
  state.lamps = jobs.run({ do: 'lamps', url: url('lamps.bin') }).then((o) => {
    const t = new THREE.DataTexture(o.data, o.w, o.h, THREE.RedFormat, THREE.UnsignedByteType); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true;
    renderer.initTexture(t); t.image.data = null; u.uNkLamps.value = t; u.uNkLampsT.value.set(1 / o.w, 1 / o.h, 0, 0); if (!u.uNkBake.value.x) u.uNkBake.value.x = u.uNkBake.want || 1; return true;
  }).catch((e) => { console.warn('[light] no lamp shadows:', e.message); return false; });
  state.volume = jobs.run({ do: 'volume', url: url(`volume_${step}.bin`), w: W, step }).then(({ data, glow }) => {
    const t = tex3(data, W, H, D * 2); renderer.initTexture(t); u.uNkVol.value = t; u.uNkVol1.value.w = step * 0.55; u.uNkVol0.value.w = 1; state.glow = glow; state.soft = step; return true;
  }).catch((e) => { console.warn('[light] no baked bounce:', e.message); return false; });
  /** light in the air at a place (4 m grid, smoothed between), or -1 where nothing is known */
  state.glowAt = (x, y, z) => {
    const g = state.glow; if (!g) return -1; const fx = (x + 100) / 4 - 0.5, fy = (y + 11) / 4 - 0.5, fz = (z + 104) / 4 - 0.5; if (fx < 0 || fy < 0 || fz < 0 || fx >= 49 || fy >= 11 || fz >= 50) return -1;
    const i = fx | 0, j = fy | 0, k = fz | 0; let s = 0; for (let c = 0; c < 8; c++) { const a = c & 1, b = (c >> 1) & 1, d = c >> 2; s += g[((k + d) * 12 + j + b) * 50 + i + a] * (a ? fx - i : 1 - fx + i) * (b ? fy - j : 1 - fy + j) * (d ? fz - k : 1 - fz + k); } return s;
  };
  return state;
}
