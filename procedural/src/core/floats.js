// What drifts through the air of a generated park: petals, ash, embers, spores, fireflies, dandelion seeds. One draw call for all
// of them. Each has its place in a box of air that goes with the visitor and wraps round, so there are always as many as there
// should be; each belongs to a land (parkgen/motion.py, floats) and thins out where that land's air ends.
import * as THREE from 'three';
import { WIND_PARS } from './wind.js';

const BOX = [34, 13, 34];

const VERT = /* glsl */`
${WIND_PARS}
attribute vec4 aSeed; attribute vec2 aKind;         // three places 0..1 and a number; kind, land
uniform sampler2D uMistMap, tAmb; uniform vec4 uPark, uLand[ LANDS ]; uniform vec3 uEye; uniform float uPixel;
// of every kind: shape, habit, size, and up to this much more; fall, and more, drift, ride; colour and glow; second colour; low, high
uniform vec4 uA[ SORTS ], uB[ SORTS ], uC[ SORTS ]; uniform vec3 uD[ SORTS ]; uniform vec2 uE[ SORTS ];
varying vec2 vUv; varying vec4 vCol; varying vec2 vKind;
float shareOf( vec2 p, vec4 r ) {
  vec2 a = smoothstep( vec2( -7.0 ), vec2( 7.0 ), p - r.xz ), b = smoothstep( vec2( -7.0 ), vec2( 7.0 ), r.yw - p );
  return a.x * a.y * b.x * b.y;
}
void main() {
  int sort = int( aKind.x + 0.5 );
  vec4 A = uA[ sort ], B = uB[ sort ], C = uC[ sort ];
  vec2 band = uE[ sort ];
  float t = uWind.x, s = aSeed.w * 6.2831853, habit = A.y, size = A.z + A.w * aSeed.x, fall = B.x + B.y * aSeed.w;
  vec3 box = vec3( ${BOX.map((v) => v.toFixed(1)).join(', ')} ), go = vec3( uWind.z * B.z, - fall, uWind.w * B.z );
  vec3 from = uEye + vec3( 0.0, 2.6, 0.0 ), off = mod( aSeed.xyz * box + go * t - from + box * 0.5, box ) - box * 0.5, p = from + off;
  vec4 w = windAt( p );
  p.xz += w.xy * ( w.z - 0.2 ) * B.w;                // a gust throws it
  float swing = 0.0;
  if ( habit < 0.5 ) { float a = t * ( 0.9 + aSeed.x ) + s; p += vec3( sin( a ) * 0.55, 0.16 * sin( 2.0 * a ) + 0.35 * w.z * sin( a * 0.6 ), cos( a * 0.8 ) * 0.5 ); }   // loose swirls
  else if ( habit < 1.5 ) p += vec3( sin( t * 0.5 + s ), 0.0, cos( t * 0.43 + s * 2.0 ) ) * 0.3;
  else if ( habit < 2.5 ) p += vec3( sin( t * 2.1 + s ) * 0.2 + sin( t * 0.8 + s * 3.0 ) * 0.35, 0.0, cos( t * 1.7 + s * 2.0 ) * 0.25 );
  else if ( habit < 3.5 ) p += vec3( sin( t * 0.31 + s ), 0.4 * sin( t * 0.43 + s * 2.0 ), cos( t * 0.27 + s * 3.0 ) ) * 0.7;
  else if ( habit < 4.5 ) { p += vec3( sin( t * 0.37 + s ) + 0.5 * sin( t * 0.9 + s * 3.0 ), 0.0, cos( t * 0.31 + s * 4.0 ) + 0.5 * cos( t * 0.8 + s ) ) * 1.1; swing = 0.35 * sin( t * 0.7 + s * 2.0 ); }
  else { p += vec3( sin( t * 0.4 + s ), 0.0, cos( t * 0.5 + s ) ) * 0.3; swing = 0.25 * sin( t * 0.6 + s ); }
  float ground = textureLod( uMistMap, ( p.xz - uWindRect.xy ) * uWindRect.zw, 0.0 ).r;
  vec2 e = abs( off.xz ) / ( box.xz * 0.5 );
  float a = 1.0 - smoothstep( 0.72, 0.98, max( e.x, e.y ) );
  if ( band.y > 0.0 ) {                             // keeps to its band above the ground
    float f = fract( aSeed.y - t * fall / ( band.y - band.x ) );
    p.y = ground + mix( band.x, band.y, habit > 3.5 && habit < 4.5 ? aSeed.y * aSeed.y : f ) + swing;
    if ( habit < 3.5 || habit > 4.5 ) a *= smoothstep( 0.0, 0.08, f ) * ( 1.0 - smoothstep( 0.5, 1.0, f ) );
  } else a *= 1.0 - smoothstep( 0.75, 1.0, abs( off.y ) / ( box.y * 0.5 ) );
  a *= shareOf( p.xz, uLand[ int( aKind.y + 0.5 ) ] ) * smoothstep( 0.0, 0.12, p.y - ground );
  vec4 mv = viewMatrix * vec4( p, 1.0 );
  if ( a < 0.01 || mv.z > - 0.3 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
  vKind = vec2( A.x, C.a > 0.0 ? 0.0 : 1.0 );
  vec3 c = mix( C.rgb, uD[ sort ], aSeed.y );
  if ( C.a > 0.0 ) {                                // shines: flickers, breathes or blinks, each in its own time
    float f = habit < 2.5 ? 0.65 + 0.35 * sin( t * 3.1 + s * 5.0 ) : habit < 3.5 ? 0.8 + 0.3 * sin( t * 0.74 + s ) : smoothstep( 0.15, 0.9, sin( t * ( 0.8 + 0.5 * aSeed.w ) + s * 3.0 ) );
    vCol = vec4( c * C.a * f, a );
  } else vCol = vec4( c * ( 0.24 + 0.85 * min( textureLod( tAmb, ( p.xz - uPark.xy ) * uPark.zw, 0.0 ).rgb, vec3( 1.5 ) ) ), a );
  // never thinner than a pixel and a half: what would be gets fainter instead, so nothing crawls or sparkles
  float px = size * uPixel / max( - mv.z, 0.1 ), grow = max( 1.0, 1.5 / px );
  vCol.a *= pow( grow, C.a > 0.0 ? -1.0 : -1.6 ) * smoothstep( 0.35, 1.1, - mv.z );
  float turns = habit < 1.5 ? 1.0 : 0.0, spin = t * turns * ( 1.1 + aSeed.x ) + s, flip = mix( 1.0, 0.35 + 0.65 * abs( sin( t * ( 1.3 + aSeed.y ) + s * 2.0 ) ), turns );
  if ( habit > 4.5 ) spin = 0.35 * sin( t * 0.7 + s );
  vec2 q = mat2( cos( spin ), sin( spin ), - sin( spin ), cos( spin ) ) * ( position.xy * vec2( 1.0, flip ) );
  mv.xy += q * size * grow;
  vUv = position.xy;
  gl_Position = projectionMatrix * mv;
}`;

const FRAG = /* glsl */`
varying vec2 vUv; varying vec4 vCol; varying vec2 vKind;
void main() {
  float r = length( vUv ), a;
  if ( vKind.x < 0.5 ) a = 1.0 - smoothstep( 0.78, 0.95, length( vUv * vec2( 1.0, 1.45 ) ) + 0.3 * max( 0.0, 0.5 - abs( vUv.y ) * 3.0 ) * step( 0.5, vUv.x ) );
  else if ( vKind.x < 1.5 ) a = step( max( abs( vUv.x ), abs( vUv.y ) * 1.7 ), 0.9 );
  else if ( vKind.x < 2.5 ) a = 1.0 - smoothstep( 0.55, 0.95, r + 0.18 * sin( atan( vUv.y, vUv.x ) * 3.0 + vCol.r * 40.0 ) );
  else if ( vKind.x < 3.5 ) a = exp( - r * r * 9.0 ) + 0.3 * pow( max( 0.0, 1.0 - r ), 2.0 );
  else {                                             // an umbrella of fine hairs with the seed hanging under it
    vec2 q = vUv - vec2( 0.0, 0.25 );
    float d = length( q ), an = atan( q.x, q.y ), hair = smoothstep( 0.35, 1.0, cos( an * 9.0 ) ) * step( abs( an ), 1.9 );
    a = hair * smoothstep( 0.7, 0.6, d ) * ( 0.35 + 0.6 * d ) + smoothstep( 0.05, 0.0, abs( vUv.x ) ) * step( -0.8, vUv.y ) * step( vUv.y, 0.25 ) * 0.5
      + smoothstep( 0.13, 0.06, length( ( vUv - vec2( 0.0, -0.8 ) ) * vec2( 1.5, 0.8 ) ) );
    a = min( a, 1.0 ) * 0.85;
  }
  a *= vCol.a;
  if ( a < 0.004 ) discard;
  gl_FragColor = vec4( vCol.rgb * a, a * vKind.y );
}`;

// ---------------------------------------------------------------- paper lanterns that climb from the pagoda
const LAMP_VERT = /* glsl */`
${WIND_PARS}
attribute vec4 aFrom; attribute vec4 aClimb;        // where it is let go, seed; every, in the air for, metres a second, -
varying float vUp; varying float vOn; varying vec3 vN;
void main() {
  float t = uWind.x / aClimb.x + aFrom.w, id = floor( t ), k = fract( t ) * aClimb.x / aClimb.y;
  float r = fract( sin( id * 12.9898 + aFrom.w * 78.233 ) * 43758.5453 );
  if ( k >= 1.0 || r < 0.2 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
  float s = k * aClimb.y, sway = sin( s * 0.5 + r * 6.0 );
  vec3 c = aFrom.xyz + vec3( uWind.z, 0.0, uWind.w ) * ( 0.10 * s + 0.0042 * s * s ) + vec3( cos( r * 6.28 ) * 2.6 + sway * 0.8, s * aClimb.z * ( 0.75 + 0.25 * smoothstep( 0.0, 12.0, s ) ), sin( r * 6.28 ) * 2.6 + cos( s * 0.37 ) * 0.7 );
  float size = smoothstep( 0.0, 0.03, k ), tilt = sway * 0.09;
  vec3 p = position * size;
  p.xy = mat2( cos( tilt ), sin( tilt ), - sin( tilt ), cos( tilt ) ) * p.xy;
  vUp = position.y; vN = normalMatrix * normal;
  vOn = ( 1.0 - smoothstep( 0.82, 1.0, k ) ) * smoothstep( 0.0, 0.04, k ) * ( 0.93 + 0.07 * sin( uWind.x * 6.1 + r * 9.0 ) * sin( uWind.x * 3.7 ) );
  if ( vOn < 0.01 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
  gl_Position = projectionMatrix * viewMatrix * vec4( c + p, 1.0 );
}`;
const LAMP_FRAG = /* glsl */`
varying float vUp; varying float vOn; varying vec3 vN;
void main() {
  float low = exp( - max( vUp, 0.0 ) * 1.9 ), rim = 0.6 + 0.4 * abs( normalize( vN ).z );
  gl_FragColor = vec4( mix( vec3( 0.75, 0.12, 0.03 ), vec3( 2.6, 1.05, 0.28 ), low ) * rim * vOn, 1.0 );
}`;

export function createFloats(ctx, J, wind, maps, calm) {
  const lands = J.lands, sorts = Object.keys(J.drift), seed = [], kind = [];
  let s = 7 + J.seed;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  lands.forEach((l, i) => {
    for (const [k, n] of Object.entries(l.floats || {})) for (let j = 0; j < n * (calm ? 0.4 : 1); j++) { seed.push(rnd(), rnd(), rnd(), rnd()); kind.push(sorts.indexOf(k), i); }
  });
  const out = { meshes: [], update() {} };
  if (seed.length) {
    // shuffled, so that a lower quality can simply draw the first half
    const n = seed.length / 4, order = Array.from({ length: n }, (_, i) => [rnd(), i]).sort((a, b) => a[0] - b[0]).map((q) => q[1]);
    const g = new THREE.InstancedBufferGeometry(), take = (A, w) => new THREE.InstancedBufferAttribute(new Float32Array(order.flatMap((i) => A.slice(i * w, i * w + w))), w);
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    g.setAttribute('aSeed', take(seed, 4)); g.setAttribute('aKind', take(kind, 2));
    const D = sorts.map((k) => J.drift[k]), four = (f) => ({ value: D.map((d) => new THREE.Vector4(...f(d))) });
    const u = {
      ...wind.uniforms, uMistMap: { value: maps.mist.texture }, tAmb: ctx.lights.uniforms.uNkAmb, uPark: ctx.post?.uniforms?.resolve?.uPark || { value: new THREE.Vector4(-1, -1, 1, 1) },
      uA: four((d) => [d.shape, d.habit, ...d.size]), uB: four((d) => [...d.fall, d.drift, d.ride]), uC: four((d) => [...d.color[0], d.glow]),
      uD: { value: D.map((d) => new THREE.Vector3(...d.color[1])) }, uE: { value: D.map((d) => new THREE.Vector2(d.low, d.high)) },
      uEye: { value: new THREE.Vector3() }, uPixel: { value: 600 }, uLand: { value: lands.map((l) => new THREE.Vector4(...l.rect)) },
    };
    const mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({
      name: 'air_floats', vertexShader: VERT.replace('LANDS', String(lands.length)).replaceAll('SORTS', String(sorts.length)), fragmentShader: FRAG, uniforms: u, transparent: true, depthWrite: false,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    }));
    mesh.name = 'air_floats';
    mesh.frustumCulled = false;
    mesh.renderOrder = 5;
    ctx.scene.add(mesh);
    out.meshes.push(mesh);
    const with_ = lands.filter((l) => Object.keys(l.floats || {}).length).map((l) => l.rect);
    out.update = () => {
      const c = ctx.camera, p = c.position;
      u.uEye.value.copy(p);
      mesh.visible = with_.some((r) => p.x > r[0] - 25 && p.x < r[1] + 25 && p.z > r[2] - 25 && p.z < r[3] + 25);
      u.uPixel.value = (ctx.post?.size?.[1] || 720) / (2 * Math.tan((c.fov * Math.PI) / 360));
      g.instanceCount = ctx.post?.quality === 'low' ? Math.ceil(n * 0.55) : n;
    };
  }
  const up = lands.filter((l) => l.aloft);
  if (up.length) {
    const g = new THREE.InstancedBufferGeometry();
    const body = new THREE.LatheGeometry([[0.17, -0.36], [0.22, -0.33], [0.33, 0.0], [0.34, 0.24], [0.25, 0.42], [0.1, 0.47], [0.0, 0.48]].map(([x, y]) => new THREE.Vector2(x, y)), 14);
    g.index = body.index; g.setAttribute('position', body.attributes.position); g.setAttribute('normal', body.attributes.normal);
    const from = [], climb = [];
    for (const l of up) for (let i = 0; i < Math.ceil(l.aloft.last / l.aloft.every); i++) {
      from.push(...l.aloft.p, (i * 0.37 + 0.13) % 1);
      climb.push(l.aloft.every * Math.ceil(l.aloft.last / l.aloft.every), l.aloft.last, l.aloft.climb, 0);
    }
    g.setAttribute('aFrom', new THREE.InstancedBufferAttribute(new Float32Array(from), 4));
    g.setAttribute('aClimb', new THREE.InstancedBufferAttribute(new Float32Array(climb), 4));
    g.instanceCount = from.length / 4;
    const mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'air_lanterns', vertexShader: LAMP_VERT, fragmentShader: LAMP_FRAG, uniforms: { ...wind.uniforms }, side: THREE.DoubleSide }));
    mesh.name = 'air_lanterns';
    mesh.frustumCulled = false;
    ctx.scene.add(mesh);
    out.meshes.push(mesh);
  }
  return out;
}
