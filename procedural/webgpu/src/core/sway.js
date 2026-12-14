// What swings, flutters, breathes and flickers among the things a land already has. Nothing is moved on the processor: parkgen
// (motion.py, joints) says where lanterns, awnings, banners, cords, caps and rings hang, every corner of them gets its joint as a
// vertex attribute once, and the materials' own shaders bend them in the wind (wind.js). At rest the land is what it was.
import * as THREE from 'three';
import { chainCompile } from './lighting.js';
import { baseOf } from '../light/emissive.js';
import { WIND_PARS } from './wind.js';

const CLASS = {
  lantern: /^market_lantern/, cloth: /^(velvet|canvas)/, cap: /glow_cap/, window_gold: /window_gold/, iron: /^iron/, gilt: /^gilt/,
  bulb: /^park_bulb/, neon: /_neon_/, neon_gold: /neon_gold/, screen: /_screen_/,
};
const HANG = 2, STRING = 8, GRID = 6;

/** aSway = pivot, kind + size / 32. For kind 8 (a string between two walls) the pivot's y is its middle and the size its share of the swing. */
export const SWAY_PARS = /* glsl */`
${WIND_PARS}
uniform vec4 uAlive;      // seconds, how lively (1; less for who asked for calm), -, -
uniform vec3 uGuest;
vec3 swayTurn( vec3 v, vec3 a, float t ) { return v * cos( t ) + cross( a, v ) * sin( t ) + a * dot( a, v ) * ( 1.0 - cos( t ) ); }
float swayHash( vec3 p ) { return fract( sin( dot( floor( p * 8.0 + 0.5 ), vec3( 12.9898, 78.233, 37.719 ) ) ) * 43758.5453 ); }
vec3 swayOf( vec3 p, vec4 a, out float glow ) {
  glow = 1.0;
  float kind = floor( a.w ), size = fract( a.w ) * 32.0, t = uAlive.x;
  if ( kind < 1.5 ) return vec3( 0.0 );
  vec3 q = p - a.xyz;
  if ( kind > 4.5 && kind < 5.5 ) {                                              // breathes: every cap in its own time
    float b = sin( t * 0.74 - length( a.xz - vec2( 68.0, -53.0 ) ) * 0.045 + swayHash( a.xyz ) * 1.2 );
    glow = 1.0 + ( 0.3 * b + 0.05 * sin( t * 1.9 + a.x ) ) * uAlive.y + 0.7 * ( 1.0 - smoothstep( 2.0, 7.0, distance( a.xyz, uGuest ) ) );   // and lights up for who comes near
    return q * vec3( 0.021, 0.034, 0.021 ) * b * uAlive.y;
  }
  if ( kind > 5.5 && kind < 6.5 ) return swayTurn( q, vec3( 0.0, 1.0, 0.0 ), mod( t * ( fract( a.w ) < 0.5 ? size : size - 32.0 ) * 0.10472, 6.2831853 ) ) - q;
  if ( kind > 6.5 && kind < 7.5 ) {                                              // a clock's hand: one tick a second, with a little spring in it
    float s = floor( t ) + min( 1.0, 1.18 * smoothstep( 0.0, 0.1, fract( t ) ) - 0.18 * smoothstep( 0.1, 0.3, fract( t ) ) );
    return swayTurn( q, vec3( 0.0, 0.0, 1.0 ), - mod( s * ( fract( a.w ) < 0.5 ? size : size - 32.0 ) * 0.10472, 6.2831853 ) ) - q;
  }
  vec4 w = windAt( a.xyz );
  vec2 side = vec2( - w.y, w.x );
  float ph = swayHash( a.xyz ) * 6.2831853;
  if ( kind < 2.5 ) {                                                            // hangs: leans with the wind and swings round that, in waves down the row
    ph = 0.22 * ph - w.w * 0.42;
    float om = 2.9 / sqrt( max( size, 0.45 ) ), k = clamp( - q.y, 0.0, size + 0.3 );
    float lean = w.z * ( 0.26 + 0.26 * sin( om * t + ph ) + 0.05 * sin( om * 2.3 * t + ph * 2.0 ) ), off = w.z * 0.12 * sin( om * 0.87 * t + ph * 1.7 );
    float bend = size > 1.5 ? k / size : 1.0;                                    // a long cord bends
    return vec3( w.x * lean + side.x * off, 0.5 * lean * lean, w.y * lean + side.y * off ) * k * bend;
  }
  if ( kind < 3.5 ) {                                                            // an awning: its free edge flutters, the wall side holds
    float k = clamp( - q.y / max( size, 0.1 ), 0.0, 1.0 ), x = dot( p.xz, vec2( 0.83, 0.56 ) );
    float f = sin( x * 2.1 - t * 4.1 + ph * 0.0 ) + 0.6 * sin( x * 4.7 + t * 6.3 );
    return vec3( w.x, 0.0, w.y ) * k * k * w.z * ( 0.05 + 0.035 * f ) + vec3( 0.0, k * w.z * 0.03 * f, 0.0 );
  }
  if ( kind < 4.5 ) {                                                            // a long banner on its rod: waves run down it
    float k = clamp( - q.y / size, 0.0, 1.0 );
    float f = 0.5 + 0.42 * sin( 5.2 * k - t * 2.6 + ph ) + 0.2 * sin( 9.0 * k - t * 4.3 + ph );
    return vec3( w.x, 0.0, w.y ) * k * w.z * 0.42 * f + vec3( 0.0, k * k * w.z * w.z * 0.08, 0.0 );
  }
  if ( kind > 7.5 && kind < 8.5 ) {                                              // a string of lights: the middle swings most
    float k = size * 0.04, s = sin( 1.9 * t + ph );
    return vec3( w.x * ( 0.45 + 0.4 * s ), 0.1 * s, w.y * ( 0.45 + 0.4 * s ) ) * w.z * k;
  }
  return vec3( 0.0 );
}
`;
const APPLY = (pos) => /* glsl */`
#include <project_vertex>
{
  vec3 swP = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;
  vec3 swD = ${pos};
  mvPosition.xyz += mat3( viewMatrix ) * swD;
  gl_Position = projectionMatrix * mvPosition;
}`;
// crowns and bushes need no joint: the higher above the ground the further they give way, their leaves tremble
const CROWN = /* glsl */`
vec3 crownOf( vec3 p ) {
  float up = p.y - textureLod( uMistMap, ( p.xz - uWindRect.xy ) * uWindRect.zw, 0.0 ).r, k = smoothstep( 0.4, 6.5, up );
  if ( k <= 0.0 ) return vec3( 0.0 );
  vec4 w = windAt( p );
  float x = dot( p.xz, w.xy ), t = uAlive.x;
  float f = 0.55 + 0.45 * sin( 1.25 * t - x * 0.7 + 0.4 * sin( p.x + p.z ) );
  vec3 leaf = vec3( sin( 4.1 * t + dot( p, vec3( 3.1, 2.3, 2.7 ) ) ), 0.7 * sin( 5.3 * t + dot( p, vec3( 2.2, 3.7, 1.9 ) ) ), cos( 3.7 * t + dot( p, vec3( 2.9, 1.7, 3.3 ) ) ) );
  return ( vec3( w.x, -0.12, w.y ) * f * 0.34 * k + leaf * 0.02 * min( 1.0, k * 4.0 ) ) * w.z;
}`;
// gas flames: soft, rare dips, every lamp its own; furnace windows swell with the beat as it runs down the street
const FLAME = /* glsl */`
float flameOf( vec3 p ) {
  float s = swayHash( floor( p / vec3( 1.1, 1.4, 1.1 ) ) ) * 40.0, t = uAlive.x;
  float f = 0.5 * sin( t * 5.3 + s ) * sin( t * 3.1 + s * 1.7 ) + 0.5 * sin( t * 1.3 + s * 2.3 );
  return 1.0 + uAlive.y * ( 0.1 * f - 0.22 * smoothstep( 0.9, 1.0, sin( t * 0.83 + s * 3.0 ) * sin( t * 1.9 + s ) ) );
}
float forgeOf( vec3 p ) {
  float far = textureLod( uWindMap, ( p.xz - uWindRect.xy ) * uWindRect.zw, 0.0 ).z;
  float u = fract( uAlive.x / FORGE - far / 46.0 );
  return 0.8 + uAlive.y * ( 0.55 * smoothstep( 0.0, 0.12, u ) * exp( -3.2 * u ) + 0.05 * sin( uAlive.x * 7.0 + p.x ) );
}`;

// neon: one tube in forty is tired and dips softly now and then; screens wipe to another colour every few seconds, each in its own time
const CITY = /* glsl */`
float tubeOf( vec3 p ) {
  float s = swayHash( floor( p / vec3( 6.0, 4.0, 6.0 ) ) ), u = fract( uAlive.x / ( 17.0 + 9.0 * s ) + s * 7.0 );
  if ( s > 0.04 ) return 1.0;
  return 1.0 - 0.75 * uAlive.y * smoothstep( 0.0, 0.01, u ) * ( 1.0 - smoothstep( 0.07, 0.09, u ) ) * ( 0.6 + 0.4 * sin( u * 260.0 ) );
}`;
const SCREEN = /* glsl */`
vec3 screenOf( vec3 was, vec3 p ) {
  float s = fract( sin( dot( floor( p.xz / 9.0 ), vec2( 12.9898, 78.233 ) ) ) * 43758.5453 ), T = uAlive.x / ( 7.0 + 5.0 * s ) + s * 9.0;
  float k = floor( T ), line = fract( T ) * 7.0 - fract( p.y / 14.0 + s );         // the line runs up the screen, then the picture stands
  vec3 other = was.b > was.r ? was.brg : was.gbr, a = mod( k, 2.0 ) < 1.0 ? was : other, b = mod( k, 2.0 ) < 1.0 ? other : was;
  vec3 c = mix( a, b * ( 0.25 + 0.75 * smoothstep( 0.1, 1.1, line ) ), smoothstep( -0.03, 0.03, line ) );
  return mix( was, c * ( 0.94 + 0.08 * sin( uAlive.x * 0.9 + s * 20.0 ) ) + a * 0.7 * exp( -14.0 * abs( line ) ), uAlive.y );
}`;
// behind every third lit window of the kit that is near enough to be a piece of its own (further off the kit joins them) somebody crosses the room now and then, stops, goes on
const PEOPLE = /* glsl */`
float roomOf( vec3 q, float s ) {
  if ( s > 0.36 ) return 1.0;                          // q: metres from the middle of the sill
  float n = s * 97.0, T = uAlive.x / ( 13.0 + 17.0 * fract( n ) ) + fract( n * 3.7 ), f = fract( T ), way = fract( n * 5.3 + floor( T ) * 0.61 ) < 0.5 ? 1.0 : -1.0;
  float x = way * ( smoothstep( 0.05, 0.22, f ) + smoothstep( 0.45, 0.62, f ) - 1.0 ) * 1.6 + 0.2 * ( fract( n * 7.1 ) - 0.5 ), y = q.y - 0.02 * sin( f * 70.0 );
  vec2 head = ( vec2( q.x - x, y - 0.98 ) ) / vec2( 0.12, 0.155 ), body = ( vec2( q.x - x, y - 0.36 ) ) / vec2( 0.27, 0.48 );
  float m = max( 1.0 - smoothstep( 0.72, 1.15, length( head ) ), 1.0 - smoothstep( 0.8, 1.12, pow( pow( abs( body.x ), 2.6 ) + pow( abs( body.y ), 2.6 ), 0.385 ) ) );
  return 1.0 - 0.78 * m;
}`;

export function createSway(ctx, J, wind, maps) {
  const uniforms = { ...wind.uniforms, uMistMap: { value: maps.mist.texture }, uAlive: { value: new THREE.Vector4(0, 1, 0, 0) }, uGuest: { value: ctx.player.position } };
  const dressed = new Set(), stats = { joints: 0, corners: 0, meshes: 0 };
  const PARS = `${SWAY_PARS}\nuniform sampler2D uMistMap;\nvarying float vSwayGlow;`;

  /** One edit per material: `bend` says where a corner goes, `glow` how bright it shines. */
  function dress(material, key, pars, code) {
    const m = baseOf(material);
    if (dressed.has(m)) return;
    dressed.add(m);
    chainCompile(m, `park-${key}`, (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${PARS}\n${pars}`).replace('#include <project_vertex>', code);
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vSwayGlow;')
        .replace('#include <lights_fragment_begin>', 'totalEmissiveRadiance *= vSwayGlow;\n#include <lights_fragment_begin>');
    });
  }

  /** The same for what is decided per pixel: `at` sets vSwayP (and vSwayGlow), `code` changes the emission. */
  function inside(material, key, pars, at, code) {
    const m = baseOf(material);
    if (dressed.has(m)) return;
    dressed.add(m);
    chainCompile(m, `park-${key}`, (shader) => {
      Object.assign(shader.uniforms, uniforms);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vSwayP; varying float vSwayGlow;').replace('#include <project_vertex>', `#include <project_vertex>\nvSwayGlow = 1.0;\n${at}`);
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\nuniform vec4 uAlive; varying vec3 vSwayP; varying float vSwayGlow;\n${pars}`)
        .replace('#include <lights_fragment_begin>', `${code}\n#include <lights_fragment_begin>`);
    });
  }
  /** kit.js asks this for every material it makes. */
  const peopled = new Set(J.lands.filter((l) => l.alive.people).map((l) => l.id));
  function room(material, name, zone) {
    if (peopled.has(zone) && /_window_(?!dark)/.test(name)) inside(material, 'room', PEOPLE, `
#ifdef USE_BATCHING
  float roomK = length( batchingMatrix[ 0 ].xyz );     // the kit packs a piece into -1..1
  vSwayP = position * roomK; vSwayGlow = roomK > 3.5 ? 1.0 : fract( sin( dot( batchingMatrix[ 3 ].xyz, vec3( 12.9898, 78.233, 37.719 ) ) ) * 43758.5453 );
#endif`, 'totalEmissiveRadiance *= roomOf( vSwayP, vSwayGlow );');
  }

  const v = new THREE.Vector3();
  for (const L of J.lands) {
    // the joints of each class of material, by place
    const cells = new Map(), put = (cls, j, x0, x1, z0, z1) => {
      for (let a = Math.floor(x0 / GRID); a <= Math.floor(x1 / GRID); a++) for (let b = Math.floor(z0 / GRID); b <= Math.floor(z1 / GRID); b++) {
        const k = `${cls}|${a}|${b}`;
        if (!cells.has(k)) cells.set(k, []);
        cells.get(k).push(j);
      }
    };
    for (const j of L.joints) {
      stats.joints++;
      if (j.k === STRING) j.b = [Math.min(j.a[0], j.e[0]) - 0.3, Math.max(j.a[0], j.e[0]) + 0.3, 0, 0, Math.min(j.a[2], j.e[2]) - 0.3, Math.max(j.a[2], j.e[2]) + 0.3];
      for (const cls of j.m.split('|')) put(cls, j, j.b[0], j.b[1], j.b[4], j.b[5]);
    }
    const find = (classes, p) => {
      for (const cls of classes) for (const j of cells.get(`${cls}|${Math.floor(p.x / GRID)}|${Math.floor(p.z / GRID)}`) || []) {
        if (j.k === STRING) {
          const dx = j.e[0] - j.a[0], dz = j.e[2] - j.a[2], l = dx * dx + dz * dz, u = ((p.x - j.a[0]) * dx + (p.z - j.a[2]) * dz) / l;
          if (u <= 0 || u >= 1 || Math.hypot(p.x - j.a[0] - u * dx, p.z - j.a[2] - u * dz) > 0.4) continue;
          const y = j.a[1] + (j.e[1] - j.a[1]) * u - j.s * 4 * u * (1 - u);
          if (p.y < y - 0.8 || p.y > y + 0.5) continue;
          return [j.p[0], j.p[1], j.p[2], j.k + Math.min(0.99, (4 * u * (1 - u) * 24) / 32)];
        }
        const b = j.b;
        if (p.x >= b[0] && p.x <= b[1] && p.y >= b[2] && p.y <= b[3] && p.z >= b[4] && p.z <= b[5]) return [...j.p, j.k + (((j.s / 32) % 1) + 1) % 1];
      }
      return null;
    };
    const classesOf = (name) => Object.keys(CLASS).filter((c) => CLASS[c].test(name));
    for (const root of [ctx.world.zoneRoots[L.id], ctx.scene.getObjectByName(`zone_${L.id}_sky`)]) {
      root?.updateMatrixWorld(true);
      root?.traverse((o) => {
        const pos = o.isMesh && o.geometry?.attributes?.position, name = String(o.material?.name || '').replace(/[._]\d{3}$/, '');
        if (!pos || Array.isArray(o.material)) return;
        for (let p = o; p && p !== root; p = p.parent) if (p.name.startsWith('DYN__')) return;
        if (/^foliage__/.test(name)) dress(o.material, 'crown', CROWN, `${APPLY('crownOf( swP ) * uAlive.y')}\nvSwayGlow = 1.0;`);
        else if (/^park_lantern$/.test(name)) dress(o.material, 'flame', FLAME.replace('FORGE', '1.0'), '#include <project_vertex>\nvSwayGlow = flameOf( ( modelMatrix * vec4( transformed, 1.0 ) ).xyz );');
        else if (L.alive.forge && /^foundry_window_orange/.test(name)) dress(o.material, 'forge', FLAME.replace('FORGE', L.tempo.toFixed(2)), '#include <project_vertex>\nvSwayGlow = forgeOf( ( modelMatrix * vec4( transformed, 1.0 ) ).xyz );');
        if (L.alive.flicker && /^cyber_neon_/.test(name)) dress(o.material, 'tube', CITY, '#include <project_vertex>\nvSwayGlow = tubeOf( ( modelMatrix * vec4( transformed, 1.0 ) ).xyz );');
        else if (L.alive.screens && /_screen_(?!night)/.test(name)) inside(o.material, 'screen', SCREEN, 'vSwayP = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;', 'totalEmissiveRadiance = screenOf( totalEmissiveRadiance, vSwayP );');
        const classes = classesOf(name);
        if (!classes.length) return;
        const data = new Float32Array(pos.count * 4);
        let n = 0;
        for (let i = 0; i < pos.count; i++) {
          const a = find(classes, v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld));
          if (a) { data.set(a, i * 4); n++; }
        }
        if (!n) return;
        stats.corners += n; stats.meshes++;
        o.geometry.setAttribute('aSway', new THREE.BufferAttribute(data, 4));
        dress(o.material, 'joint', 'attribute vec4 aSway;', APPLY('swayOf( swP, aSway, vSwayGlow ) * uAlive.y'));
      });
    }
    // the halos of hanging lights hang on them
    const b = ctx.light?.glow?.batches.get(`land_${L.id}`);
    if (b) for (let i = 0; i < b.wh.length / 2; i++) {
      if (b.an[i * 4 + 3]) continue;
      const a = find(['lantern', 'neon', 'window_gold', 'bulb'], v.fromArray(b.ps, i * 4));
      if (a && (Math.floor(a[3]) === HANG)) { b.wh[i * 2] = a[3]; b.wh[i * 2 + 1] = a[1] - v.y; b.dirty = true; }
    }
  }
  const glow = ctx.light?.glow?.material;
  if (glow) {
    Object.assign(glow.uniforms, uniforms);
    glow.vertexShader = glow.vertexShader.replace('void main() {', `${SWAY_PARS}\nvoid main() {`).replace('vec4 mv = modelViewMatrix * vec4(aPS.xyz, 1.0);', `vec3 swG = aPS.xyz;
  if (aAN.w < 0.5 && aWH.x > 1.5) { float g; swG += swayOf(swG, vec4(swG.x, swG.y + aWH.y, swG.z, aWH.x), g) * uAlive.y; }
  vec4 mv = modelViewMatrix * vec4(swG, 1.0);`);
    glow.needsUpdate = true;
  }
  return { uniforms, stats, room, update(t, lively) { uniforms.uAlive.value.x = t; uniforms.uAlive.value.y = lively; } };
}
