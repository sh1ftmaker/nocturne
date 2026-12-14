// Real shadows of people on the ground, for the price of one small picture. The park's lamps have no shadow maps that
// move, and the materials have no texture to spare for one (an iPhone allows 16). So everybody near the camera is drawn
// once more, flattened onto the ground away from ONE lamp, seen from above, into a picture of the ground (a crowd type is
// one draw call, a mascot the few parts of her coarse copy, people/farbody.js); modules/post.js darkens the ground with it.
//
// The lamp is each person's own: core/lighting.js lampAt() gives a place between the lamps around, pulled hard towards the
// strongest, so it is one lamp's shadow nearly everywhere and swings over to the next one as somebody walks on.
//
//   put(who, x, y, z, what)   called by people/shade.js for everybody it gives a contact shadow; -> 0..1, how much of the
//                             long shadow is drawn here (the soft one takes the rest, and everybody further off)
//   crowd(mesh, anim, pose)   a guest type's instanced mesh, once
//   render(renderer, camera)  once a frame, after the scene (the skeletons are posed by then)
// ?cast=0 leaves it out.
import * as THREE from 'three';
import { PHONE, SAFE } from '../core/phone.js';
import { SKIN_PARS } from './figures.js';
import { coarseParts } from './farbody.js';

const ON = new URLSearchParams(location.search).get('cast') !== '0' && !SAFE;
/** cast.on = false: without them, from the next frame on (to compare). */
export const cast = { on: ON };
const SIZE = PHONE ? 1024 : 2048, HALF = PHONE ? 14 : 20; // pixels, metres either side of the middle: 2 to 3 cm a pixel
// the player's own figure has a picture to itself, some 1 cm a pixel: it is the one always right in front of the camera
const OWN = PHONE ? 768 : 1024, OWN_HALF = 4;
const MOST = PHONE ? 8 : 16;  // people with a skeleton (mascots, physical guests, the player), nearest first
const CROWD = 48;             // of one guest type
const TURN = 3.5;             // 1/s: how fast a shadow follows its lamp
const LONG = 4.2;             // metres, no shadow is longer

/** What modules/post.js reads: uCast = middle x, z, 1 / width (0: nothing there), height that 0.5 stands for. */
export const castUniforms = { tCast: { value: null }, uCast: { value: new THREE.Vector4() },
  tOwn: { value: null }, uOwn: { value: new THREE.Vector4() }, uOwnFeet: { value: new THREE.Vector2() } };
export const CAST_PARS = /* glsl */`
uniform sampler2D tCast; uniform vec4 uCast; uniform sampler2D tOwn; uniform vec4 uOwn; uniform vec2 uOwnFeet;
// r how dark, g the height of the ground the shadow lies on
float nkCastTap( vec2 q, float y ) { vec2 c = texture2D( tCast, q ).rg; return c.r * ( 1.0 - smoothstep( 0.3, 0.55, abs( y - ( c.g - 0.5 ) * 16.0 - uCast.w ) ) ); }
// the player's: sharp at the feet, softer the further it falls
float nkOwnTap( vec2 q, float y ) { vec2 c = texture2D( tOwn, q ).rg; return c.r * ( 1.0 - smoothstep( 0.3, 0.55, abs( y - ( c.g - 0.5 ) * 16.0 - uOwn.w ) ) ); }
float nkOwn( vec3 P ) {
  if ( uOwn.z == 0.0 ) return 0.0;
  vec2 q = ( P.xz - uOwn.xy ) * uOwn.z + 0.5;
  if ( q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0 ) return 0.0;
  float r = ( 0.009 + 0.016 * length( P.xz - uOwnFeet ) ) * uOwn.z, s = nkOwnTap( q, P.y );
  for ( int i = 0; i < 8; i ++ ) { float a = float( i ) * 2.39996; s += nkOwnTap( q + vec2( cos( a ), sin( a ) ) * r * sqrt( ( float( i ) + 1.0 ) / 8.0 ), P.y ); }
  return s / 9.0;
}
float nkCastAll( vec3 P ) {
  if ( uCast.z == 0.0 ) return 0.0;
  vec2 q = ( P.xz - uCast.xy ) * uCast.z + 0.5;
  if ( q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0 ) return 0.0;
  float t = 1.5 / ${SIZE}.0;
  return ( nkCastTap( q, P.y ) * 2.0 + nkCastTap( q + vec2( t, 0.4 * t ), P.y ) + nkCastTap( q + vec2( -0.4 * t, t ), P.y )
    + nkCastTap( q - vec2( t, 0.4 * t ), P.y ) + nkCastTap( q - vec2( -0.4 * t, t ), P.y ) ) / 6.0;
}
float nkCast( vec3 P ) { return max( nkCastAll( P ), nkOwn( P ) ); }
`;

const FLAT = /* glsl */`
uniform vec4 uMid;
varying vec2 vDark;
// where the lamp's ray through p meets the ground at height y
void nkFlatten( vec3 p, vec3 lamp, float y, float dark ) {
  float h = max( p.y - y, 0.0 );
  vec2 away = ( p.xz - lamp.xz ) * h / max( lamp.y - p.y, 0.45 );
  float l = length( away );
  away *= min( 1.0, ${LONG.toFixed(1)} / max( l, 1e-3 ) );
  vec2 q = ( p.xz + away - uMid.xy ) * uMid.z * 2.0;
  gl_Position = vec4( q, 0.0, 1.0 );
  vDark = vec2( dark * ( 1.0 - 0.6 * smoothstep( 0.3, ${LONG.toFixed(1)}, l ) ), clamp( ( y - uMid.w ) / 16.0 + 0.5, 0.0, 1.0 ) );
}
`;
const FRAG = 'varying vec2 vDark; void main() { gl_FragColor = vec4( vDark, 0.0, 1.0 ); }';
const uMid = { value: castUniforms.uCast.value };
const look = { fragmentShader: FRAG, side: THREE.DoubleSide, depthTest: false, depthWrite: false, transparent: true,
  blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor };
const uMidOwn = { value: castUniforms.uOwn.value };
const bodyMaterial = (own) => new THREE.ShaderMaterial({ ...look, uniforms: { uMid: own ? uMidOwn : uMid, uLamp: { value: new THREE.Vector4() }, uFeet: { value: 0 } }, vertexShader: /* glsl */`
uniform vec4 uLamp; uniform float uFeet;
${FLAT}
#include <skinning_pars_vertex>
void main() {
  vec3 transformed = position;
  #include <skinbase_vertex>
  #include <skinning_vertex>
  nkFlatten( ( modelMatrix * vec4( transformed, 1.0 ) ).xyz, uLamp.xyz, uFeet, uLamp.w );
}` });

const scene = new THREE.Scene(), ownScene = new THREE.Scene(), eye = new THREE.OrthographicCamera();
for (const s of [scene, ownScene]) s.matrixWorldAutoUpdate = s.matrixAutoUpdate = false;
const crowds = new Map(); // the crowd's mesh -> its flat twin
const bodies = new Map(); // root -> { parts, material, used }
const people = [];        // this frame: { root, dist, lamp, y }
const lamps = new WeakMap(); // whoever -> the lamp their shadow is thrown by just now
const spot = { x: 0, y: 0, z: 0, dark: 0 };
const _frustum = new THREE.Frustum(), _m = new THREE.Matrix4(), _s = new THREE.Sphere(), _f = new THREE.Vector3();
let target = null, ownTarget = null, ctx = null, clock = 0, has = false;

export function startCast(c) {
  if (!ON || ctx) return;
  ctx = c;
  target = new THREE.WebGLRenderTarget(SIZE, SIZE, { depthBuffer: false });
  castUniforms.tCast.value = target.texture;
  ownTarget = new THREE.WebGLRenderTarget(OWN, OWN, { depthBuffer: false });
  castUniforms.tOwn.value = ownTarget.texture;
}

export function crowd(mesh, anim, pose) {
  if (!ON) return;
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.index = mesh.geometry.index;
  for (const [k, a] of Object.entries(mesh.geometry.attributes)) if (k !== 'color' && k !== 'normal' && k !== 'aAnim') geometry.setAttribute(k, a);
  const most = Math.min(CROWD, mesh.instanceMatrix.count);
  const own = (n) => new THREE.InstancedBufferAttribute(new Float32Array(most * n), n).setUsage(THREE.DynamicDrawUsage);
  const aAnim = own(3), aLamp = own(4);
  geometry.setAttribute('aAnim', aAnim); geometry.setAttribute('aLamp', aLamp);
  const flat = new THREE.InstancedMesh(geometry, new THREE.ShaderMaterial({ ...look, uniforms: { uMid, uPose: { value: pose.texture } }, vertexShader: `${SKIN_PARS}
attribute vec4 aLamp;
${FLAT}
void main() { nkFlatten( ( instanceMatrix * vec4( nkSkin( position, 1.0 ), 1.0 ) ).xyz, aLamp.xyz, instanceMatrix[ 3 ].y, aLamp.w ); }` }), most);
  flat.frustumCulled = false; flat.count = 0; flat.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  scene.add(flat);
  crowds.set(mesh, { flat, aAnim, aLamp, anim });
}

/** The middle of the picture: a little ahead of the camera, on whole pixels, so that edges do not crawl. */
function aim(camera) {
  const u = castUniforms.uCast.value, step = (2 * HALF) / SIZE, p = ctx.player.position;
  camera.getWorldDirection(_f);
  const k = (HALF * 0.62) / Math.max(0.25, Math.hypot(_f.x, _f.z));
  u.set(Math.round((camera.position.x + _f.x * k) / step) * step, Math.round((camera.position.z + _f.z * k) / step) * step, 1 / (2 * HALF), p.y);
}
let aimed = false;

export function put(who, x, y, z, what) {
  if (!ctx || !who || !cast.on) return 0;
  if (!aimed) { aim(ctx.camera); aimed = true; clock = performance.now(); }
  const u = castUniforms.uCast.value, edge = HALF - 1 - Math.max(Math.abs(x - u.x), Math.abs(z - u.y));
  if (edge <= 0 || Math.abs(y - u.w) > 7.5) return 0;
  let l = lamps.get(who);
  // (where no lamp reaches, the last one's shadow fades out)
  if (!ctx.lights.lampAt?.(x, y, z, spot)) { spot.dark = 0; if (l) { spot.x = l.x; spot.y = l.y; spot.z = l.z; } else { spot.x = x; spot.y = y + 4; spot.z = z; } }
  const near = what.own ? 1 : Math.min(1, edge / 2.5);
  if (!l) lamps.set(who, (l = { x: 0, y: 0, z: 0, dark: 0, t: 0 }));
  const dt = (clock - l.t) / 1000;
  if (dt > 0.5) { l.x = spot.x; l.y = spot.y; l.z = spot.z; l.dark = spot.dark; } else { // (somebody new, or long out of sight)
    const k = 1 - Math.exp(-TURN * dt);
    l.x += (spot.x - l.x) * k; l.y += (spot.y - l.y) * k; l.z += (spot.z - l.z) * k; l.dark += (spot.dark - l.dark) * k;
  }
  l.t = clock;
  if (what.mesh) {
    const c = crowds.get(what.mesh);
    if (!c || c.flat.count >= c.aLamp.count) return 0;
    const i = c.flat.count++;
    c.flat.instanceMatrix.array.set(what.mesh.instanceMatrix.array.subarray(what.index * 16, what.index * 16 + 16), i * 16);
    c.aAnim.array.set(c.anim.array.subarray(what.index * 3, what.index * 3 + 3), i * 3);
    c.aLamp.setXYZW(i, l.x, l.y, l.z, l.dark * near);
  } else {
    if ((!what.own && people.length >= MOST) || !what.root || !bodyOf(what.root, what.body, what.own)) return 0; // (no coarse copy of her yet: the soft one)
    people.push({ root: what.root, mesh: what.body || null, lamp: l, y, near, own: !!what.own });
    if (what.own) aimOwn(x, y, z, l);
  }
  has = true;
  return near;
}

/** The player's picture: from the feet to where the head's shadow falls, on whole pixels. */
function aimOwn(x, y, z, l) {
  const k = 1.78 / Math.max(l.y - y - 1.78, 0.45), dx = (x - l.x) * k, dz = (z - l.z) * k, far = Math.hypot(dx, dz), half = far > LONG ? (0.5 * LONG) / far : 0.5;
  const step = (2 * OWN_HALF) / OWN;
  castUniforms.uOwn.value.set(Math.round((x + dx * half) / step) * step, Math.round((z + dz * half) / step) * step, 1 / (2 * OWN_HALF), y);
  castUniforms.uOwnFeet.value.set(x, z);
}

/** The flat twins of one body's parts: the coarse copy where there is one (made when she is first seen), else none yet. */
function bodyOf(root, mesh, own) {
  let b = bodies.get(root);
  if (b?.parts.length) return b;
  const parts = mesh ? [{ geometry: mesh.geometry, shown: () => mesh }] : coarseParts(root);
  if (!parts?.length) return null;
  b = { material: bodyMaterial(own), parts: [] };
  for (const p of parts) {
    const from = p.shown();
    const twin = from.isSkinnedMesh ? new THREE.SkinnedMesh(p.geometry, b.material) : new THREE.Mesh(p.geometry, b.material);
    if (from.isSkinnedMesh) { twin.skeleton = from.skeleton; twin.bindMatrix = from.bindMatrix; }
    twin.frustumCulled = false; twin.matrixAutoUpdate = false; twin.visible = false;
    (own ? ownScene : scene).add(twin);
    b.parts.push({ twin, shown: p.shown });
  }
  bodies.set(root, b);
  return b;
}

export function render(renderer, camera) {
  const u = castUniforms.uCast.value;
  aimed = false;
  const own = people.some((p) => p.own);
  if (!own) castUniforms.uOwn.value.z = 0;
  if (!has) { u.z = 0; return; }
  has = false;
  _frustum.setFromProjectionMatrix(_m.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  for (const p of people) {
    const b = bodyOf(p.root, p.mesh, p.own);
    if (!b) continue;
    // out of view nobody keeps the bones' places up to date (core/matrices.js), but the shadow may be in view
    _s.center.setFromMatrixPosition(p.root.matrixWorld); _s.radius = 2.2;
    if (!_frustum.intersectsSphere(_s)) p.root.updateMatrixWorld(true);
    b.material.uniforms.uLamp.value.set(p.lamp.x, p.lamp.y, p.lamp.z, p.lamp.dark * p.near);
    b.material.uniforms.uFeet.value = p.y;
    for (const { twin, shown } of b.parts) {
      const from = shown();
      twin.visible = !!from;
      if (!from) continue;
      twin.matrixWorld = from.matrixWorld;
      if (from.isSkinnedMesh) twin.bindMatrixInverse = from.bindMatrixInverse;
    }
  }
  for (const { flat, aAnim, aLamp } of crowds.values()) { flat.visible = flat.count > 0; if (flat.count) flat.instanceMatrix.needsUpdate = aAnim.needsUpdate = aLamp.needsUpdate = true; }
  const was = renderer.getRenderTarget(), auto = renderer.shadowMap.needsUpdate, a = renderer.getClearAlpha();
  renderer.getClearColor(_c);
  renderer.shadowMap.needsUpdate = false;
  renderer.setClearColor(0x000000, 0);
  renderer.setRenderTarget(target);
  renderer.clear(true, false, false);
  renderer.render(scene, eye);
  if (own) { renderer.setRenderTarget(ownTarget); renderer.clear(true, false, false); renderer.render(ownScene, eye); }
  renderer.setRenderTarget(was);
  renderer.setClearColor(_c, a);
  renderer.shadowMap.needsUpdate = auto;
  for (const p of people) { const b = bodies.get(p.root); if (b) for (const { twin } of b.parts) twin.visible = false; }
  people.length = 0;
  for (const c of crowds.values()) c.flat.count = 0;
}
const _c = new THREE.Color();
