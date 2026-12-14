// The air of a generated park: mist that flows over the ground, haze between the towers, steam that rises and rolls. All of it is
// drawn after the scene into a small picture of its own, which is then laid over the frame with regard to what stands in front,
// so there is no card, no lid and no edge to see. Where the mist lies and what lights it comes from parkgen (motion.py).
import * as THREE from 'three';
import { WIND_PARS } from './wind.js';

const KINDS = ['plume', 'wisp', 'strand', 'burst'];
// size of the small picture, steps through the mist, through the haze, wisps per source
const TIER = { high: [0.5, 16, 7, 1], medium: [0.5, 11, 5, 1], low: [0.4, 6, 3, 0.6] };

/** Soft noise in a cube that tiles: what the mist is made of. */
function noiseCube(n = 32) {
  let s = 91;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  const out = new Float32Array(n * n * n);
  for (const [cells, amp] of [[4, 0.56], [8, 0.29], [16, 0.15]]) {
    const L = Float32Array.from({ length: cells ** 3 }, rnd), ease = (x) => x * x * (3 - 2 * x);
    const at = (x, y, z) => L[((z % cells) * cells + (y % cells)) * cells + (x % cells)];
    for (let z = 0, i = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++, i++) {
      const u = (x / n) * cells, v = (y / n) * cells, w = (z / n) * cells, a = u | 0, b = v | 0, c = w | 0, e = ease(u - a), f = ease(v - b), g = ease(w - c);
      const row = (p, q) => at(a, p, q) * (1 - e) + at(a + 1, p, q) * e, side = (q) => row(b, q) * (1 - f) + row(b + 1, q) * f;
      out[i] += amp * (side(c) * (1 - g) + side(c + 1) * g);
    }
  }
  const sorted = Float32Array.from(out).sort(), lo = sorted[(n ** 3 * 0.03) | 0], hi = sorted[(n ** 3 * 0.97) | 0];
  const t = new THREE.Data3DTexture(Uint8Array.from(out, (v) => Math.max(0, Math.min(255, ((v - lo) / (hi - lo)) * 255))), n, n, n);
  t.format = THREE.RedFormat;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping;
  t.needsUpdate = true;
  return t;
}

const COMMON = /* glsl */`
${WIND_PARS}
uniform sampler2D tDepth, tAmb, uMistMap, uColorMap, uNeonMap; uniform highp sampler3D uNoise3;
uniform mat4 uProjInv, uCamWorld; uniform vec3 uCamPos, uFogLight, uGuest, uWake; uniform vec4 uPark; uniform vec2 uRes;
uniform vec4 uHaze, uHazeRect, uHazeLook; uniform vec3 uHazeColor; uniform vec2 uGround;      // from, to above the ground, share, -; its land; lowest and highest ground
#define LID 3.6
vec3 worldAt( vec2 uv, float d ) { vec4 v = uProjInv * vec4( uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0 ); return ( uCamWorld * vec4( v.xyz / v.w, 1.0 ) ).xyz; }
// where in its step each pixel looks: 16 places, every one of them once in any 4 x 4 pixels, so that SMOOTH leaves no grain
float grain( vec2 p ) { vec2 q = mod( floor( p ), 4.0 ), h = floor( q / 2.0 ), l = mod( q, 2.0 ); return ( 4.0 * mod( 2.0 * l.x + 3.0 * l.y, 4.0 ) + mod( 2.0 * h.x + 3.0 * h.y, 4.0 ) + 0.5 ) / 16.0; }
vec2 parkUv( vec2 p ) { return ( p - uPark.xy ) * uPark.zw; }
vec2 mapUv( vec2 p ) { return ( p - uWindRect.xy ) * uWindRect.zw; }
vec3 lampsAt( vec2 p ) { return texture2D( tAmb, parkUv( p ) ).rgb; }
`;

const marchFrag = (steps, high, flow) => /* glsl */`
${COMMON}
void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec3 P = worldAt( uv, texture2D( tDepth, uv ).r ), rd = P - uCamPos;
  float far = length( rd );
  rd /= max( far, 1e-3 );
  float j = grain( gl_FragCoord.xy );
  vec3 sum = vec3( 0.0 );
  float clear = 1.0;                                 // how much of what is behind still shows through
  // ------------------------------------------------ on the ground, which may be steep: where the ray runs high above it the step
  // is as long as it can be without missing the next slope; inside the mist each step adds up its stretch exactly
  float ta = 0.0, tb = min( far, 95.0 );
  if ( abs( rd.y ) > 1e-4 ) {
    float a = ( uGround.y + LID - uCamPos.y ) / rd.y, b = ( uGround.x - 1.0 - uCamPos.y ) / rd.y;
    ta = max( ta, min( a, b ) ); tb = min( tb, max( a, b ) );
  } else if ( uCamPos.y > uGround.y + LID ) tb = -1.0;
  if ( tb > ta ) {
    float t0 = ta, grow = ${(0.7 * 11 / steps).toFixed(2)}, reach = max( 0.25, 0.45 - rd.y );
    for ( int i = 0; i < ${steps}; i ++ ) {
      if ( t0 >= tb ) break;
      vec3 p0 = uCamPos + rd * t0;
      float above = p0.y - texture2D( uMistMap, mapUv( p0.xz ) ).x - LID;
      if ( above > 0.6 ) { t0 += max( above / reach, grow ); continue; }
      float dt = min( grow + ( t0 - ta ) * ${(0.36 * 11 / steps).toFixed(3)} + t0 * 0.02, tb - t0 ), t = t0 + dt * j;
      if ( i == ${steps} - 1 ) dt = min( tb - t0, dt * 3.0 );
      vec3 p = uCamPos + rd * t;
      vec4 m = texture2D( uMistMap, mapUv( p.xz ) ), c1 = texture2D( uColorMap, mapUv( p.xz ) );   // ground, density, depth, flow x; colour, flow z
      float u0 = max( p0.y - m.x, 0.0 ), u1 = max( p0.y + rd.y * dt - m.x, 0.0 );
      t0 += dt;
      if ( m.y < 0.002 ) continue;
      vec2 go = vec2( m.w, c1.a );
      float n, gust;
      vec3 q = vec3( p.x, min( u0, u1 ) * 1.7 - uWind.x * 0.035, p.z ) * vec3( 0.115, 0.22, 0.115 );
      ${flow ? `// carried along by the wind and down the slope: two pictures that take turns, so nothing is ever stretched far
      gust = windAt( vec3( p.x, m.x, p.z ) ).z;
      float c = uWind.x / 9.0, a = fract( c ), b = fract( c + 0.5 ), k = abs( 2.0 * a - 1.0 );
      vec3 d9 = vec3( go.x, 0.0, go.y ) * 9.0 * 0.115;
      n = mix( texture( uNoise3, q - d9 * a ).r, texture( uNoise3, q - d9 * b + 0.37 ).r, k );
      n = n * 0.72 + 0.28 * texture( uNoise3, q * 2.7 - vec3( uWind.z, 0.0, uWind.w ) * uWind.x * 0.035 ).r;` : `n = texture( uNoise3, q - vec3( uWind.z, 0.0, uWind.w ) * uWind.x * 0.03 ).r;
      gust = 0.3;`}
      // banks of it, with clear ground between them, wander through slower than the curls in them
      float bank = smoothstep( 0.3, 0.72, texture( uNoise3, vec3( p.x, uWind.x * 0.16, p.z ) * 0.031 - vec3( uWind.z, 0.0, uWind.w ) * uWind.x * 0.008 ).r );
      // it billows: where the noise is thick the bed is deeper, and a gust lifts it
      float deep = max( 0.05, m.z * ( 0.3 + 0.9 * n + 0.6 * bank ) * ( 1.0 + 0.35 * gust ) );
      float lie = abs( u1 - u0 ) < 0.02 ? exp( - u0 / deep ) : deep * abs( exp( - u0 / deep ) - exp( - u1 / deep ) ) / abs( u1 - u0 );
      float d = m.y * lie * ( 0.08 + 2.1 * smoothstep( 0.25, 0.85, n ) ) * ( 0.18 + 1.25 * bank );
      // it parts for who walks in it, and takes a moment to close behind
      float g = min( length( p.xz - uGuest.xz ), length( p.xz - uWake.xz ) + 0.6 );
      d *= mix( 0.3, 1.0, smoothstep( 0.5, 3.4, g ) ) * ( 1.0 - smoothstep( 70.0, 95.0, t ) );
      float a1 = 1.0 - exp( - d * dt );
      vec3 lamps = min( lampsAt( p.xz ), vec3( 1.6 ) );
      sum += clear * a1 * ( c1.rgb * ( uFogLight * ( 0.75 + 0.6 * n ) + lamps * 1.7 ) + lamps * 0.16 );
      clear *= 1.0 - a1;
    }
  }
  // ------------------------------------------------ high between the towers
  if ( uHaze.z > 0.01 ) {
    ta = 0.0; tb = min( far, 150.0 );
    if ( abs( rd.y ) > 1e-4 ) { float a = ( uGround.x + uHaze.x - uCamPos.y ) / rd.y, b = ( uGround.y + uHaze.y - uCamPos.y ) / rd.y; ta = max( ta, min( a, b ) ); tb = min( tb, max( a, b ) ); }
    else if ( uCamPos.y < uGround.x + uHaze.x || uCamPos.y > uGround.y + uHaze.y ) tb = -1.0;
    if ( tb > ta ) {
      float dt = ( tb - ta ) / ${high}.0;
      vec3 s = vec3( 0.0 ); float c = 1.0;
      for ( int i = 0; i < ${high}; i ++ ) {
        vec3 p = uCamPos + rd * ( ta + ( float( i ) + j ) * dt );
        vec4 m = texture2D( uNeonMap, mapUv( p.xz ) );
        if ( m.a < 1e-4 ) continue;
        float h = ( p.y - texture2D( uMistMap, mapUv( p.xz ) ).x - uHaze.x ) / ( uHaze.y - uHaze.x );
        float n = texture( uNoise3, p * uHazeLook.xyx - vec3( uWind.z, 0.0, uWind.w ) * uWind.x * 0.016 ).r;
        vec2 e = smoothstep( vec2( -3.0 ), vec2( 3.0 ), p.xz - uHazeRect.xz ) * smoothstep( vec2( -3.0 ), vec2( 3.0 ), uHazeRect.yw - p.xz );
        float d = m.a * uHaze.z * e.x * e.y * smoothstep( 0.0, 0.5, h ) * ( 1.0 - smoothstep( 0.5, 1.0, h ) ) * smoothstep( 4.0, 26.0, distance( p, uCamPos ) ) * ( 0.1 + 2.5 * smoothstep( 0.35, 0.85, n ) );
        float a1 = 1.0 - exp( - d * dt );
        vec3 neon = max( mix( vec3( dot( m.rgb, vec3( 0.333 ) ) ), m.rgb, 1.9 ), 0.0 );      // its colours, not their sum, which is white
        s += c * a1 * ( uHazeColor * 0.3 + min( neon, vec3( 1.2 ) ) * uHazeLook.z );
        c *= 1.0 - a1;
      }
      // whichever is nearer lies in front; the mist is thin where both meet, so the order hardly shows
      if ( uCamPos.y > uGround.x + uHaze.x ) { sum = s + c * sum; } else sum += clear * s;
      clear *= c;
    }
  }
  if ( clear > 0.9985 ) discard;
  gl_FragColor = vec4( sum, 1.0 - clear );
}`;

// a wisp: born at its source, carried by the wind that blows there, growing and thinning. aS source, its size; aT lives for, wisp's share of the
// cycle, seed, kind; aU rise, first and last width, drift; aV colour, glow from below; aW strength, gap between bursts, direction of the street
const PUFF_VERT = /* glsl */`
${COMMON}
attribute vec4 aS, aT, aU, aV, aW;
varying vec2 vUv; varying vec4 vCol; varying vec3 vSeed; varying float vDeep; varying float vWidth;
float h1( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
void main() {
  float life = aT.x, kind = aT.w, t = uWind.x, k, id;
  if ( kind > 2.5 ) {                                // a burst: all wisps leave within a second and a half, then the grate is quiet
    float round_ = life + aW.y, at = t - windAt( aS.xyz ).w / 9.0;     // it runs down the street from grate to grate
    id = floor( at / round_ );
    k = ( mod( at, round_ ) - aT.y * 2.2 ) / ( life * ( 0.75 + 0.25 * h1( aT.y * 91.0 + id ) ) );
  } else { float at = t / life + aT.y + aT.z; id = floor( at ); k = fract( at ); }
  if ( k <= 0.0 || k >= 1.0 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
  float r = h1( aT.y * 37.0 + id * 1.7 + aT.z * 5.0 ), q = h1( r * 61.0 + 3.0 );
  vec4 w = windAt( aS.xyz + vec3( 0.0, aU.x * k * 0.5, 0.0 ) );
  vec3 p = aS.xyz;
  float s = aS.w, e = 1.0 - ( 1.0 - k ) * ( 1.0 - k );
  p.y += aU.x * s * ( kind > 2.5 ? 0.25 + 1.1 * exp( - k * 9.0 ) * smoothstep( 0.0, 0.05, k ) * ( r + 0.2 ) + 0.75 * k * k : mix( k, e, 0.5 ) ) * ( 0.7 + 0.6 * r );
  p.xz += w.xy * aU.w * s * ( 0.35 + w.z ) * k * k;
  float turn = k * 3.1 + aT.z * 20.0 + aT.y * 9.0;
  if ( kind > 2.5 ) {                                // out of the grate with force, then flat along the street, both ways
    float a = aW.z + ( r < 0.5 ? 0.0 : 3.1416 ) + ( fract( q * 7.3 ) - 0.5 ) * 2.4, go = 1.0 - exp( - k * 4.5 );
    p.xz += vec2( cos( a ), - sin( a ) ) * go * ( 1.0 + 4.6 * q ) * s;
  }
  else p.xz += vec2( sin( turn ), cos( turn * 0.83 ) ) * mix( aU.y, aU.z, k ) * 0.35 * s * k;
  float width = mix( aU.y, aU.z, pow( k, 0.75 ) ) * s * ( 0.8 + 0.4 * q );
  vec4 mv = viewMatrix * vec4( p, 1.0 );
  float dist = - mv.z;
  float strand = kind > 1.5 && kind < 2.5 ? 1.0 : 0.0;
  vUv = position.xy; vDeep = dist; vWidth = width;
  vSeed = vec3( r * 7.0 + aT.y * 3.0, q * 5.0, k );
  mv.xy += position.xy * vec2( kind > 2.5 ? width * 1.35 : width, width * ( kind > 2.5 ? 0.55 : 1.0 + 1.6 * strand ) ) * 0.5;
  float a = smoothstep( 0.0, 0.1, k ) * pow( 1.0 - k, kind > 2.5 ? 1.7 : 1.25 ) * aW.x * ( 1.0 - smoothstep( 75.0, 110.0, dist ) ) * smoothstep( 0.5, 2.2, dist );
  vec3 lamps = min( texture2D( tAmb, parkUv( p.xz ) ).rgb, vec3( 1.6 ) );
  float from = aV.w * exp( - ( p.y - aS.y ) * ( kind > 2.5 ? 1.5 : 0.8 ) ) * ( kind > 2.5 ? exp( - 1.7 * distance( p.xz, aS.xz ) ) * 2.2 : 1.0 - k );
  vCol = vec4( aV.rgb * ( uFogLight * 0.7 + lamps * 1.1 ) + lamps * 0.1 + ( kind < 2.5 ? aV.rgb * 0.16 : vec3( 1.0, 0.36, 0.1 ) * 0.5 ) * from, a );
  gl_Position = projectionMatrix * mv;
}`;
const PUFF_FRAG = /* glsl */`
${COMMON}
varying vec2 vUv; varying vec4 vCol; varying vec3 vSeed; varying float vDeep; varying float vWidth;
void main() {
  float r2 = dot( vUv, vUv );
  if ( r2 > 1.0 ) discard;
  vec2 uv = gl_FragCoord.xy / uRes;
  vec3 P = worldAt( uv, texture2D( tDepth, uv ).r );
  float behind = dot( P - uCamPos, - vec3( uCamWorld[ 2 ] ) ) - vDeep;
  // its body is noise that curls as it ages, eaten away from the rim
  vec3 q = vec3( vUv * 0.16 * ( 1.0 + vWidth * 0.12 ), 0.0 ) + vec3( vSeed.x, vSeed.y - vSeed.z * 0.22, vSeed.x + vSeed.z * 0.3 );
  float n = texture( uNoise3, q ).r * 0.65 + texture( uNoise3, q * 2.6 + 0.4 ).r * 0.35;
  float body = smoothstep( 0.0, 0.75, ( 1.0 - sqrt( r2 ) ) * 1.35 + ( n - 0.62 ) * 1.1 );
  float a = vCol.a * body * smoothstep( 0.0, 0.3 * vWidth + 0.05, behind + 0.1 * vWidth );
  if ( a < 0.003 ) discard;
  gl_FragColor = vec4( vCol.rgb * ( 0.7 + 0.6 * n ) * a, a );
}`;

const DEEP = /* glsl */`
uniform sampler2D tAir, tDepth; uniform vec2 uSmall, uNear;
varying vec2 vUv;
float deep( vec2 uv ) { float z = texture2D( tDepth, uv ).r * 2.0 - 1.0; return 2.0 * uNear.x * uNear.y / ( uNear.y + uNear.x - z * ( uNear.y - uNear.x ) ); }`;
// 4 x 4 pixels of the small picture that lie about as deep
const SMOOTH = /* glsl */`${DEEP}
void main() {
  float z = deep( vUv ), all_ = 0.0;
  vec4 sum = vec4( 0.0 );
  for ( int j = -2; j < 2; j ++ ) for ( int i = -2; i < 2; i ++ ) {
    vec2 uv = vUv + vec2( float( i ), float( j ) ) / uSmall;
    float w = 1.0 - smoothstep( 0.06, 0.2, abs( deep( uv ) - z ) / z ) + 1e-4;
    sum += texture2D( tAir, uv ) * w; all_ += w;
  }
  gl_FragColor = sum / all_;
}`;
// laid over the frame: of the four small pixels round a big one, those that lie as deep as it does count
const LAY = /* glsl */`${DEEP}
void main() {
  vec2 p = vUv * uSmall, f = fract( p ), o = floor( p ) + 0.5;           // SMOOTH moved it half a pixel
  float z = deep( vUv ), all_ = 0.0;
  vec4 sum = vec4( 0.0 );
  for ( int j = 0; j < 2; j ++ ) for ( int i = 0; i < 2; i ++ ) {
    vec2 c = vec2( float( i ), float( j ) ), uv = ( o + c ) / uSmall, d = abs( c - f );
    float w = ( 1.0 - d.x ) * ( 1.0 - d.y ) / ( 0.01 + abs( deep( uv ) - z ) / z ) + 1e-5;
    sum += texture2D( tAir, uv ) * w; all_ += w;
  }
  sum /= all_;
  if ( sum.a < 0.0015 ) discard;
  gl_FragColor = sum;
}`;
const FULL = 'varying vec2 vUv; void main() { vUv = position.xy * 0.5 + 0.5; gl_Position = vec4( position.xy, 0.0, 1.0 ); }';

export function createAir(ctx, J, wind, maps) {
  const volumes = ctx.light?.volumes;
  if (!volumes) return null;
  const over = {
    transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation,
    blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  };
  let low = 1e9, top = -1e9;
  for (let i = 0; i < maps.mist.values.length; i += 4) { low = Math.min(low, maps.mist.values[i]); top = Math.max(top, maps.mist.values[i]); }
  const u = {
    ...wind.uniforms, tDepth: { value: null }, tAmb: { value: null }, uNoise3: { value: noiseCube() },
    uMistMap: { value: maps.mist.texture }, uColorMap: { value: maps.color.texture }, uNeonMap: { value: maps.neon.texture },
    uProjInv: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() }, uCamPos: { value: new THREE.Vector3() }, uFogLight: volumes.shared.uFogLight,
    uGuest: { value: new THREE.Vector3(0, -99, 0) }, uWake: { value: new THREE.Vector3(0, -99, 0) }, uPark: { value: new THREE.Vector4() }, uRes: { value: new THREE.Vector2() },
    uHaze: { value: new THREE.Vector4(0, 1, 0, 0) }, uHazeRect: { value: new THREE.Vector4() }, uHazeLook: { value: new THREE.Vector4() }, uHazeColor: { value: new THREE.Vector3() }, uGround: { value: new THREE.Vector2(low, top) },
  };
  const tri = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  const quadCam = new THREE.Camera(), mats = {};
  const march = new THREE.Mesh(tri, null);
  march.frustumCulled = false;
  const lay = new THREE.Mesh(tri, new THREE.ShaderMaterial({
    vertexShader: FULL, fragmentShader: LAY, ...over, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
    uniforms: { tAir: { value: null }, tDepth: u.tDepth, uSmall: { value: new THREE.Vector2() }, uNear: { value: new THREE.Vector2() } },
  }));
  lay.frustumCulled = false;
  const even = new THREE.Mesh(tri, new THREE.ShaderMaterial({ name: 'air_smooth', vertexShader: FULL, fragmentShader: SMOOTH, uniforms: lay.material.uniforms, depthTest: false, depthWrite: false }));
  even.frustumCulled = false;

  // ---------------------------------------------------------------- wisps
  const puffs = new THREE.Scene();
  const sources = J.lands.flatMap((l) => l.smoke), col = new THREE.Color();
  let mesh = null, made = null;
  function makePuffs(share) {
    if (made === share || !sources.length) return;
    made = share;
    if (mesh) { puffs.remove(mesh); mesh.geometry.dispose(); }
    const rows = { aS: [], aT: [], aU: [], aV: [], aW: [] };
    for (const s of sources) {
      const k = J.smoke[s.kind], n = Math.max(4, Math.round(k.n * share));
      col.set(s.color);
      for (let i = 0; i < n; i++) {
        rows.aS.push(...s.p, s.size); rows.aT.push(k.every, i / n, s.seed, KINDS.indexOf(s.kind)); rows.aU.push(k.rise, ...k.wide, k.drift);
        rows.aV.push(col.r, col.g, col.b, s.glow); rows.aW.push(k.alpha * Math.min(1.6, k.n / n), s.gap || 0, s.yaw || 0, 0);
      }
    }
    const g = new THREE.InstancedBufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    for (const [k, a] of Object.entries(rows)) g.setAttribute(k, new THREE.InstancedBufferAttribute(new Float32Array(a), 4));
    g.instanceCount = rows.aS.length / 4;
    mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'air_wisps', vertexShader: PUFF_VERT, fragmentShader: PUFF_FRAG, uniforms: u, ...over }));
    mesh.frustumCulled = false;
    puffs.add(mesh);
  }

  let small = null, second = null;
  const was = volumes.render, hold = new THREE.Color();
  const air = { on: true, calls: 0, uniforms: u };
  const boxes = J.lands.filter((l) => l.mist || l.haze).map((l) => l.rect), hazes = J.lands.filter((l) => l.haze);
  let layer = null;
  const near = (p, b, r) => p.x > b[0] - r && p.x < b[1] + r && p.z > b[2] - r && p.z < b[3] + r;

  volumes.render = function airRender(renderer, camera, depthTexture, width, height, env) {
    const at = u.uCamPos.value.setFromMatrixPosition(camera.matrixWorld);
    const mist = boxes.some((b) => near(at, b, 95)), smoke = sources.length > 0 && sources.some((s) => Math.hypot(s.p[0] - at.x, s.p[2] - at.z) < 110);
    if (air.on && (mist || smoke)) {
      const [share, steps, high, part] = TIER[ctx.post?.quality] || TIER.medium, w = Math.max(2, Math.round(width * share)), h = Math.max(2, Math.round(height * share));
      const key = `${steps}|${high}`;
      makePuffs(part);
      if (!small) [small, second] = [0, 1].map(() => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }));
      if (small.width !== w || small.height !== h) { small.setSize(w, h); second.setSize(w, h); }
      march.material = mats[key] ??= new THREE.ShaderMaterial({ name: 'air_mist', vertexShader: FULL, fragmentShader: marchFrag(steps, high, steps > 6), uniforms: u, ...over });
      u.tDepth.value = depthTexture;
      u.tAmb.value = env.amb;
      u.uPark.value.copy(env.park);
      u.uProjInv.value.copy(camera.projectionMatrixInverse);
      u.uCamWorld.value.copy(camera.matrixWorld);
      u.uRes.value.set(w, h);
      lay.material.uniforms.tAir.value = small.texture;
      lay.material.uniforms.uSmall.value.set(w, h);
      lay.material.uniforms.uNear.value.set(camera.near, camera.far);
      const target = renderer.getRenderTarget(), auto = renderer.autoClear, alpha = renderer.getClearAlpha();
      renderer.getClearColor(hold);
      renderer.autoClear = false;
      renderer.setRenderTarget(small);
      renderer.setClearColor(0x000000, 0);
      renderer.clear(true, false, false);
      if (mist) {
        renderer.render(march, quadCam);
        renderer.setRenderTarget(second);
        renderer.render(even, quadCam);
      }
      if (smoke && mesh) renderer.render(puffs, camera);
      lay.material.uniforms.tAir.value = (mist ? second : small).texture;
      renderer.setRenderTarget(target);
      renderer.setClearColor(hold, alpha);
      renderer.render(lay, quadCam);
      renderer.autoClear = auto;
    }
    was.call(volumes, renderer, camera, depthTexture, width, height, env);
  };
  return Object.assign(air, {
    update(dt) {
      // one layer of haze at a time, the nearest land's; another one takes over once the first has gone
      const c = ctx.camera.position, away = (l) => Math.hypot(Math.max(0, l.rect[0] - c.x, c.x - l.rect[1]), Math.max(0, l.rect[2] - c.z, c.z - l.rect[3]));
      const next = hazes.length ? hazes.reduce((a, b) => (away(b) < away(a) ? b : a)) : null, h = u.uHaze.value;
      if (next && layer !== next && (h.z -= dt) <= 0.01) {
        layer = next;
        h.set(next.haze.low, next.haze.high, 0.02, 0); u.uHazeRect.value.set(...next.rect); u.uHazeColor.value.set(...next.haze.color); u.uHazeLook.value.set(...next.haze.curls, next.haze.glow, 0);
      } else if (layer === next && next) h.z = Math.min(1, h.z + dt);
      const p = ctx.player.position, g = u.uGuest.value, k = u.uWake.value;
      g.copy(p);
      if (k.distanceToSquared(g) > 400) k.copy(g); else k.lerp(g, 1 - Math.exp(-dt * 0.9));
    },
  });
}
