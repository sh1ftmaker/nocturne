// What travels or runs by itself in a generated park (parkgen/movers.py): hover taxis on their lanes, couriers, birds, koi and
// pennants in the wind, weathervanes, engines that keep the beat, reeds. Every model of a land is one instanced draw call; its parts
// move in the vertex shader, as a function of the clock, the wind (wind.js) and, for lanes, a table of points.
import { lod } from './lod.js';
import * as THREE from 'three';
import { WIND_PARS } from './wind.js';

const PARTS = 24;

const PARS = /* glsl */`
${WIND_PARS}
attribute vec4 aNP, aCol, aSG;                      // normal and part; colour and whether it is painted; glow / 16, roughness, metal
attribute vec4 aAt, aGo, aTint;                     // place and yaw; lane (or -1), rounds a second, phase, size; paint and a number
uniform highp sampler2D uLanes; uniform vec4 uMove; // seconds, length of the beat, seen up to, loose (m)
uniform vec4 uP[ ${PARTS} ], uQ[ ${PARTS} ], uR[ ${PARTS} ]; uniform vec3 uGuest;
varying vec3 vMoCol; varying vec4 vMoGlow;
vec3 mTurn( vec3 v, vec3 a, float t ) { return v * cos( t ) + cross( a, v ) * sin( t ) + a * dot( a, v ) * ( 1.0 - cos( t ) ); }
vec3 mYaw( vec3 v, float a ) { float c = cos( a ), s = sin( a ); return vec3( v.x * c + v.z * s, v.y, - v.x * s + v.z * c ); }
vec3 mLane( float u, int row ) {
  float n = float( textureSize( uLanes, 0 ).x ), f = fract( u ) * n, i = floor( f ), k = f - i;
  int a = int( i ), N = int( n );
  vec3 p0 = texelFetch( uLanes, ivec2( ( a + N - 1 ) % N, row ), 0 ).xyz, p1 = texelFetch( uLanes, ivec2( a, row ), 0 ).xyz;
  vec3 p2 = texelFetch( uLanes, ivec2( ( a + 1 ) % N, row ), 0 ).xyz, p3 = texelFetch( uLanes, ivec2( ( a + 2 ) % N, row ), 0 ).xyz;
  return 0.5 * ( 2.0 * p1 + ( p2 - p0 ) * k + ( 2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3 ) * k * k + ( 3.0 * p1 - p0 - 3.0 * p2 + p3 ) * k * k * k );
}
`;

// moves moP and moN from the model into the park
const MOVE = /* glsl */`
vec3 moP = position, moN = aNP.xyz;
float moGlow = aSG.x * 16.0 * 0.996, moShow = 1.0;
{
  int id = int( aNP.w * 127.0 + 0.5 );
  vec4 P = uP[ id ], Q = uQ[ id ], R = uR[ id ];
  float t = uMove.x, seed = aTint.w, size = aGo.w, kind = P.w;
  vec3 at = aAt.xyz;
  float yaw = aAt.w, bank = 0.0;
  if ( aGo.x > -0.5 ) {                               // on a lane: it looks where it goes and leans into the bend
    int row = int( aGo.x + 0.5 );
    float u = aGo.y * t + aGo.z, d = 1.5 / float( textureSize( uLanes, 0 ).x );
    at = mLane( u, row );
    vec3 b = mLane( u - d, row ), f = mLane( u + d, row ), v = f - b;
    yaw = atan( v.x, v.z );
    vec2 v0 = normalize( at.xz - b.xz ), v1 = normalize( f.xz - at.xz );
    bank = clamp( ( v0.x * v1.y - v0.y * v1.x ) * 3.2, -0.45, 0.45 );
    float s = seed * 6.2831853;
    at += uMove.w * vec3( sin( t * 0.9 + s ) + sin( t * 0.37 + s * 3.0 ), 0.6 * sin( t * 0.7 + s * 2.0 ), cos( t * 0.8 + s * 5.0 ) );
    at.y += 0.09 * sin( t * 1.1 + s );
  }
  float away = distance( at, cameraPosition );
  if ( away > uMove.z ) moShow = 0.0;
  else {
    vec4 w = windAt( at );
    vec3 q = moP - P.xyz;
    if ( kind > 0.5 ) {
      float beat = 6.2831853 * ( t / uMove.y - w.w / 46.0 );   // the same stroke, a little later further down the street
      float ph = 6.2831853 * ( R.y + seed );
      if ( kind < 1.5 ) { float a = mod( Q.w * t + ph, 6.2831853 ); q = mTurn( q, Q.xyz, a ); moN = mTurn( moN, Q.xyz, a ); }
      else if ( kind < 2.5 ) { float a = Q.w * sin( 6.2831853 * t / R.x + ph ); q = mTurn( q, Q.xyz, a ); moN = mTurn( moN, Q.xyz, a ); }
      else if ( kind < 3.5 ) q.y += 0.5 * Q.w * sin( 6.2831853 * t / R.x + ph );
      else if ( kind < 4.5 ) moGlow *= smoothstep( 0.0, 0.12, sin( 6.2831853 * t / ( Q.w + R.x ) + ph ) );
      else if ( kind < 5.5 ) {                        // cloth from its pivot along +x: hangs in still air, streams and ripples in a gust
        float d = q.x, pull = smoothstep( 0.04, 0.62, w.z ), k = min( d, 2.2 );
        float drop = mix( 0.95, 0.06, pull ) + 0.1 * sin( t * 1.7 + ph ), side = 0.24 * ( 1.0 - 0.5 * pull ) * sin( t * 1.13 + ph * 1.3 );
        float wave = Q.w * ( 0.05 + 0.09 * pull ) * k * sin( 5.0 * d - t * ( 3.0 + 4.5 * pull ) + ph );
        vec3 dir = normalize( vec3( w.x, 0.0, w.y ) + vec3( - w.y, 0.0, w.x ) * side ), across = vec3( - dir.z, 0.0, dir.x );
        vec3 along = dir * cos( drop ) - vec3( 0.0, sin( drop ), 0.0 ), up = dir * sin( drop ) + vec3( 0.0, cos( drop ), 0.0 );
        q = along * d + up * ( q.y + 0.35 * wave ) + across * ( q.z + wave );
        moN = along * moN.x + up * moN.y + across * moN.z;
        yaw = 0.0;
      } else if ( kind < 6.5 ) {                      // points into the wind, lazily
        float a = atan( - w.y, w.x ) + 3.14159 + Q.w * ( sin( t * 0.31 + ph ) + 0.5 * sin( t * 0.83 + ph * 2.0 ) ) * ( 0.4 + w.z );
        q = mYaw( q, a ); moN = mYaw( moN, a ); yaw = 0.0;
      } else if ( kind < 7.5 ) {                      // wings: a few strokes, then it glides
        float glide = smoothstep( -0.2, 0.5, sin( t * 0.45 + ph * 3.0 ) ), a = Q.w * mix( 0.18, sin( 6.2831853 * t / R.x + ph ), glide );
        q = mTurn( q, Q.xyz, a ); moN = mTurn( moN, Q.xyz, a );
      } else if ( kind < 8.5 ) {                      // a reed: the tip goes with the wind, and lights up for who walks by
        float h = q.y, k = h * h, near = 1.0 - smoothstep( 1.2, 4.5, distance( at.xz, uGuest.xz ) );
        float s = w.z * ( 0.3 + 0.2 * sin( 2.6 * t - dot( at.xz, w.xy ) * 0.9 + ph * 0.4 ) ) + 0.03 * sin( t * 1.3 + ph );
        vec2 off = mYaw( vec3( w.x, 0.0, w.y ), - yaw ).xz;
        q.xz += off * s * k; q.y -= 0.5 * s * s * k;
        moGlow *= ( 0.55 + 0.15 * sin( t * 0.74 + ph ) + 2.2 * near ) * ( 0.25 + 0.75 * min( h, 1.0 ) );
      } else if ( kind < 9.5 ) { float a = - beat * Q.w; q = mTurn( q, Q.xyz, a ); moN = mTurn( moN, Q.xyz, a ); }
      else if ( kind < 11.5 ) {                       // crank, rod and crosshead: pin at angle beat, the rod reaches from it to the slide
        float r = Q.w, l = R.x, c = r * cos( beat ), s = r * sin( beat ), x = c - sqrt( l * l - s * s );
        if ( kind > 10.5 ) q.x += x - ( r - l );
        else { float a = asin( s / l ); vec3 o = q - vec3( r, 0.0, 0.0 ); q = vec3( c, s, 0.0 ) + mTurn( o, vec3( 0.0, 0.0, 1.0 ), a ); moN = mTurn( moN, vec3( 0.0, 0.0, 1.0 ), a ); }
      } else { float u = fract( beat / 6.2831853 ); q = mTurn( q, Q.xyz, Q.w * ( 0.5 - 1.1 * smoothstep( 0.0, 0.15, u ) * exp( -2.6 * u ) ) ); }
    }
    q = ( q + P.xyz ) * size;
    if ( bank != 0.0 ) { q = mTurn( q, vec3( 0.0, 0.0, 1.0 ), bank ); moN = mTurn( moN, vec3( 0.0, 0.0, 1.0 ), bank ); }
    moP = at + mYaw( q, yaw ); moN = mYaw( moN, yaw );
    moShow = 1.0 - smoothstep( 0.9, 1.0, away / uMove.z );
    moP = mix( at, moP, moShow );
  }
}
vec3 moC = mix( aCol.rgb, aTint.rgb, aCol.a );
vMoCol = moC * moC * ( 0.305 * moC + 0.695 );         // close to linear
vMoGlow = vec4( moGlow, aSG.y, aSG.z, 0.0 );
`;

export async function loadMovers() {
  const [J, B] = await Promise.all([fetch('data/movers.json', { cache: 'no-cache' }).then((r) => r.json()), fetch('data/movers.bin', { cache: 'no-cache' }).then((r) => r.arrayBuffer())]);
  return { J, B };
}

export function createMovers(ctx, data, { J, B }, wind) {
  if (!J.sets.length) return null;
  const table = new THREE.DataTexture(new Float32Array(B, 0, J.lanes * J.lane * 4), J.lane, Math.max(1, J.lanes), THREE.RGBAFormat, THREE.FloatType);
  if (!J.lanes) table.image = { data: new Float32Array(J.lane * 4), width: J.lane, height: 1 };
  table.needsUpdate = true;
  const guest = { value: new THREE.Vector3() }, meshes = [], shape = new Map();

  function geometry(key) {                            // shared by all lands that have the model
    if (shape.has(key)) return shape.get(key);
    const m = J.models[key], f = new THREE.InterleavedBuffer(new Float32Array(B, m.at, m.n * 6), 6);
    const b = new THREE.InterleavedBuffer(new Int8Array(B, m.at, m.n * 24), 24), u = new THREE.InterleavedBuffer(new Uint8Array(B, m.at, m.n * 24), 24);
    const g = { position: new THREE.InterleavedBufferAttribute(f, 3, 0), aNP: new THREE.InterleavedBufferAttribute(b, 4, 12, true), aCol: new THREE.InterleavedBufferAttribute(u, 4, 16, true), aSG: new THREE.InterleavedBufferAttribute(u, 4, 20, true) };
    shape.set(key, g);
    return g;
  }

  for (const s of J.sets) {
    s.at = s.at.map((a, i) => [(i * 0.618034) % 1, a]).sort((a, b) => a[0] - b[0]).map((x) => x[1]);      // so that any share of them is spread over all lanes
    const land = data.lands.find((l) => l.id === s.land), g = new THREE.InstancedBufferGeometry(), m = J.models[s.model], n = s.at.length;
    for (const [k, a] of Object.entries(geometry(s.model))) g.setAttribute(k, a);
    const row = (f) => new THREE.InstancedBufferAttribute(new Float32Array(s.at.flatMap(f)), 4);
    g.setAttribute('aAt', row((a) => a.slice(0, 4)));
    g.setAttribute('aGo', row((a) => a.slice(4, 8)));
    g.setAttribute('aTint', row((a) => [a[8] / 255, a[9] / 255, a[10] / 255, a[11]]));
    g.instanceCount = n;
    const part = (k) => ({ value: Array.from({ length: PARTS }, (_, i) => new THREE.Vector4(...(m.parts[i] || m.parts[0]).slice(k, k + 4))) });
    const own = { uLanes: { value: table }, uMove: { value: new THREE.Vector4(0, land.tempo, s.see, s.loose) }, uP: part(0), uQ: part(4), uR: part(8), uGuest: guest, ...wind.uniforms };
    const mat = new THREE.MeshStandardMaterial({ name: `mover_${s.model}`, roughness: 1, metalness: 1 });
    mat.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, own);
      shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${PARS}`)
        .replace('#include <beginnormal_vertex>', `${MOVE}\nvec3 objectNormal = normalize( moN );`)
        .replace('#include <begin_vertex>', 'vec3 transformed = moP;')
        .replace('#include <project_vertex>', '#include <project_vertex>\nif ( moShow <= 0.0 ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vMoCol; varying vec4 vMoGlow;')
        .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= vMoCol * ( 1.0 - min( 1.0, vMoGlow.x ) * 0.6 );')
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = vMoGlow.y;')
        .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor = vMoGlow.z;')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vMoCol * vMoGlow.x;');
    };
    mat.customProgramCacheKey = () => 'park-mover';
    const mesh = new THREE.Mesh(g, mat);
    mesh.name = `mover_${s.land}_${s.model}`;
    mesh.frustumCulled = false;
    mesh.matrixAutoUpdate = false;
    // where its instances can be: what is out of sight or too far is not drawn at all
    const box = new THREE.Box3(), p = new THREE.Vector3(), far = s.see;
    for (const a of s.at) {
      if (a[4] < 0) box.expandByPoint(p.set(a[0], a[1], a[2]));
      else for (let i = 0; i < J.lane; i += 4) box.expandByPoint(p.fromArray(table.image.data, (a[4] * J.lane + i) * 4));
    }
    box.expandByScalar(6);
    ctx.scene.add(mesh);
    meshes.push({ mesh, box, far, n, move: own.uMove.value });
  }
  const eye = new THREE.Frustum(), view = new THREE.Matrix4();
  return {
    meshes,
    update() {
      const c = ctx.camera, t = wind.uniforms.uWind.value.x;
      guest.value.copy(ctx.player.position);
      eye.setFromProjectionMatrix(view.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse));
      for (const m of meshes) {
        m.move.x = t;
        const d = m.box.distanceToPoint(c.position);
        m.mesh.visible = d < m.far && eye.intersectsBox(m.box);
        // on a phone fewer of them the farther their land is
        m.mesh.geometry.instanceCount = lod.preset === 'low' ? Math.ceil(m.n * Math.min(1, Math.max(0.3, 1.1 - d / 60))) : m.n;
      }

    },
  };
}
