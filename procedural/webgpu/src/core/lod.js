// Levels of detail by distance: the shared numbers and the shader side of the cross-fade.
//
// Three representations of the park exist (made by blender/scripts/lt_lod.py and build_far.py):
//   full   the LanternTown model as built                       camera .. D1
//   mid    its reduced model (assets/glb/lt/<name>.lod.glb)     D1 .. D2
//   far    the land's far mesh (assets/glb/far/<zone>.glb): terrain, walls, structures, props and buildings
//          as a few vertex-coloured meshes                      beyond D2
// What a PIXEL shows is decided in the fragment shader from a distance to the camera (its own; for the step
// from full to reduced building, that of the building's centre): over the last W metres before a boundary
// the nearer representation is discarded on a growing share of a fixed screen pattern and the farther one on
// the rest. So there is no moment at which anything swaps, nothing to flicker at a threshold, and nothing
// to tune per object. core/world.js `vis` only has to keep both sides drawn while an object straddles a
// boundary (with a margin, which is the hysteresis).
//
// A land the camera is NOT in gives way sooner, and to less. Its far boundary D2 shrinks with the camera's
// distance from its border (NB below: all of D2 up to `grace` metres from it, then `slope` metres less per
// metre, so from about 25 m away none of its own scenery is drawn), and what stands beyond the boundary goes
// from the far mesh to the land's SHELL (a silhouette of some 12,000 triangles, build_far.py): the shell from
// `shell1` metres from the border outwards, the far mesh again from `shell0` inwards (the gap between the two
// is the hysteresis), dissolved over `fade` seconds on the same screen pattern. The boundary is a function of
// where the camera is, not of time: nothing swaps, walking back undoes it exactly. So every land has its own
// D2 and shell share (lodZone), and a material variant made for a land reads those.
import * as THREE from 'three';

export const OUT1 = 1, IN1 = 2, OUT2 = 4, IN2 = 8, OUT_SMALL = 16, OUT3 = 32, IN3 = 64;
// how a land that the camera is not in steps down, by the camera's distance from its border in metres
// remote: a land further than remote1 metres from the camera (its border on the ground, the camera's height
// counted) is its shell even from up high, until it is nearer than remote0 again; unless the camera looks down
// at a point within `subject` metres of it (the land an aerial view is of, and its neighbours)
// gate0, gate1: looking through a land's gate brings the land itself back within gate0 metres of the gate,
// fading out to gate1 (core/world.js throughGate)
export const NB = { grace: 4, slope: 3, shell0: 6, shell1: 10, fade: 0.7, remote0: 115, remote1: 130, subject: 45, gate0: 25, gate1: 40 };

// metres at the reference view (a 900 px high picture, the walking field of view)
const PRESETS = {
  high: { d1: 48, w1: 9, d2: 98, w2: 16, small: 72 },
  medium: { d1: 36, w1: 7, d2: 86, w2: 14, small: 60 },
  low: { d1: 28, w1: 6, d2: 64, w2: 12, small: 44 },
};
const NEVER = 1e7;

export const lod = {
  d1: PRESETS.medium.d1, w1: PRESETS.medium.w1, d2: NEVER, w2: PRESETS.medium.w2,
  small: PRESETS.medium.small, wSmall: 10,
  far: false, // true once the far lands are in the scene: until then nothing gives way to them
  preset: 'medium', scale: 1,
  uniforms: {
    // x = D1, y = W1, z = D2, w = W2
    uNkLod: { value: new THREE.Vector4(PRESETS.medium.d1, PRESETS.medium.w1, NEVER, PRESETS.medium.w2) },
    // x = where street furniture has faded out, y = over how many metres
    uNkLodS: { value: new THREE.Vector4(PRESETS.medium.small, 10, 0, 0) },
  },
  presets: PRESETS,
};

const zones = new Map();
/**
 * A land's own boundaries: uniforms.uNkLod as above but with ITS D2 in z, uniforms.uNkLodZ.x = the share of
 * its far side that is the shell (0 = the far mesh, 1 = the shell). core/world.js `vis` sets d2 and shell
 * every frame (set()); until then, and for a land without a far version, they are the park's.
 */
export function lodZone(zone) {
  let z = zones.get(zone);
  if (!z) {
    z = {
      d2: NEVER, shell: 0,
      uniforms: { uNkLod: { value: lod.uniforms.uNkLod.value.clone() }, uNkLodZ: { value: new THREE.Vector4(0, 0, 0, 0) } },
      set(d2, shell) {
        z.d2 = d2; z.shell = shell;
        z.uniforms.uNkLod.value.set(lod.d1, lod.w1, d2, lod.w2);
        z.uniforms.uNkLodZ.value.x = shell;
      },
    };
    zones.set(zone, z);
  }
  return z;
}

/**
 * Distances for a quality preset, scaled by how large things are on screen: a taller picture or a longer lens
 * (photo zoom) shows more, so the boundaries move out; a small window pulls them in.
 */
let last = ['medium', {}];
export function setLod(preset = last[0], view = last[1]) {
  last = [preset, view];
  const { height = 900, fov = 68, baseFov = 68 } = view;
  const p = PRESETS[preset] || PRESETS.medium;
  const size = Math.min(1.2, Math.max(0.88, Math.sqrt(height / 900)));
  const lens = Math.min(2.2, Math.tan((baseFov * Math.PI) / 360) / Math.tan((fov * Math.PI) / 360));
  const k = size * Math.max(1, lens);
  lod.preset = PRESETS[preset] ? preset : 'medium';
  lod.scale = k;
  lod.d1 = p.d1 * k;
  lod.w1 = p.w1 * k;
  lod.d2 = lod.far ? p.d2 * k : NEVER;
  lod.w2 = p.w2 * k;
  lod.small = p.small * k;
  lod.wSmall = 10 * k;
  lod.uniforms.uNkLod.value.set(lod.d1, lod.w1, lod.d2, lod.w2);
  lod.uniforms.uNkLodS.value.set(lod.small, lod.wSmall, 0, 0);
  for (const z of zones.values()) z.set(Math.min(z.d2, lod.d2), z.shell);
}

const NO_ZONE = { value: new THREE.Vector4(0, 0, 0, 0) };
const PARS = /* glsl */`
uniform vec4 uNkLod;
uniform vec4 uNkLodS;
uniform vec4 uNkLodZ;
varying vec3 vNkLodV;
// 0 up to W metres before the boundary D, 1 at it
float nkLodF( float d, vec2 b ) { return clamp( ( d - b.x ) / b.y + 1.0, 0.0, 1.0 ); }
`;

function inject(shader, mode, zone) {
  const vs = shader.vertexShader, fs = shader.fragmentShader;
  if (typeof vs !== 'string' || !vs.includes('#include <project_vertex>') || !fs.includes('void main() {') || fs.includes('uNkLod')) return;
  const own = zone ? lodZone(zone).uniforms : null;
  shader.uniforms.uNkLod = own ? own.uNkLod : lod.uniforms.uNkLod;
  shader.uniforms.uNkLodS = lod.uniforms.uNkLodS;
  shader.uniforms.uNkLodZ = own ? own.uNkLodZ : NO_ZONE;
  // Buildings change level as a whole, by the distance of their own centre (the instance's place): a house
  // is one thing, and a boundary creeping across its front would be seen. Everything else, and every change to
  // the far land, goes by the pixel's own distance.
  const whole = (mode & (OUT1 | IN1)) !== 0;
  // Where the two representations are both drawn (a pixel in the margin of the boundary) they lie nearly on each other
  // and fought for the pixel, flickering. The farther one is scaled about the camera by a fraction of its distance: the
  // same picture on the screen, a few centimetres deeper, so the nearer always wins. (Not polygonOffset: that is in
  // depth units, which are a millimetre at 30 m but a metre at 1 km.)
  const push = (mode & IN1) ? 0.003 : (mode & (IN2 | IN3)) ? 0.0015 : 0;
  shader.vertexShader = vs
    .replace('#include <common>', `#include <common>\nvarying vec3 vNkLodV;${whole ? '\nvarying float vNkLodI;' : ''}`)
    .replace('#include <project_vertex>', `#include <project_vertex>\n\tvNkLodV = mvPosition.xyz;${push ? `
	gl_Position = projectionMatrix * vec4( mvPosition.xyz * ${(1 + push).toFixed(5)}, 1.0 );` : ''}${whole ? `
	#ifdef USE_INSTANCING
		vNkLodI = length( ( modelViewMatrix * vec4( instanceMatrix[ 3 ].xyz, 1.0 ) ).xyz );
	#else
		vNkLodI = length( mvPosition.xyz );
	#endif` : ''}`);
  // The far side of a boundary is tested a little further out than the near side, so that where the two
  // representations do not lie exactly on each other a pixel is drawn twice rather than not at all.
  const tests = [];
  if (mode & OUT1) tests.push('if ( nkLn < nkLodF( vNkLodI, uNkLod.xy ) ) discard;');
  if (mode & IN1) tests.push('if ( nkLn >= nkLodF( vNkLodI + 1.0, uNkLod.xy ) ) discard;');
  if (mode & OUT2) tests.push('if ( nkLn < nkLodF( nkLd, uNkLod.zw ) ) discard;');
  if (mode & IN2) tests.push('if ( nkLn >= nkLodF( nkLd + 1.2, uNkLod.zw ) ) discard;');
  if (mode & OUT_SMALL) tests.push('if ( nkLn < nkLodF( nkLd, uNkLodS.xy ) ) discard;');
  // the far mesh and the shell share the far side of D2: the shell takes uNkLodZ.x of the pattern
  if (mode & OUT3) tests.push('if ( nkLn < uNkLodZ.x ) discard;');
  if (mode & IN3) tests.push('if ( nkLn >= uNkLodZ.x ) discard;');
  shader.fragmentShader = fs
    .replace('#include <common>', `#include <common>\n${PARS}${whole ? 'varying float vNkLodI;\n' : ''}`)
    .replace('void main() {', `void main() {
	float nkLd = length( vNkLodV );
	float nkLn = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
	#if ! defined( NK_CUT ) || ( NK_CUT & 4 ) == 0
	${tests.join('\n\t')}
	#endif`);
}

// a material id from three's own counter, so the renderer never takes a variant for its base
const freshId = () => new THREE.Material().id;

const variants = new WeakMap();
/**
 * The same material with a cross-fade added: mode is a sum of OUT1 (gives way at D1), IN1 (appears at D1),
 * OUT2, IN2, OUT_SMALL, OUT3 (a far mesh: gives way to the shell) and IN3 (a shell). The variant is a view of
 * `base`, not a copy: colours, maps and every later change to the base show through. It only owns its shader
 * edit, cache key and identity. zone: the land the thing belongs to, whose own D2 and shell share it then
 * follows (lodZone); every mesh, prop and building of a land that has a far version should name it. The
 * program is the same for every land, only the uniform values differ.
 */
export function lodVariant(base, mode, zone) {
  if (!base || !mode || !base.isMaterial) return base;
  let byMode = variants.get(base);
  if (!byMode) variants.set(base, byMode = new Map());
  const slot = zone ? `${mode}|${zone}` : mode;
  let v = byMode.get(slot);
  if (v) return v;
  // core/lighting.js keeps a material's own onBeforeCompile and its wrapper under two symbols; without that
  // hook installed the property is the plain function
  void base.onBeforeCompile;
  const symbol = (d) => Object.getOwnPropertySymbols(base).find((x) => x.description === d);
  const wrapSym = symbol('nkCompile');
  const plain = wrapSym ? null : base.onBeforeCompile;
  v = Object.create(base);
  Object.defineProperty(v, 'id', { value: freshId() }); // `id` is read-only on the base
  v.uuid = THREE.MathUtils.generateUUID();
  v._listeners = undefined;
  if (wrapSym) v[wrapSym] = null; // its own wrapper, bound to the variant
  v.onBeforeCompile = function nkLodCompile(shader, renderer) {
    const userSym = wrapSym && symbol('nkUserCompile');
    const user = wrapSym ? (userSym ? base[userSym] : null) : plain;
    if (typeof user === 'function') user.call(this, shader, renderer);
    inject(shader, mode, zone);
  };
  v.customProgramCacheKey = function nkLodKey() { return `${base.customProgramCacheKey()}|lod${mode}`; };
  v.userData = { ...base.userData, nkLod: mode };
  byMode.set(slot, v);
  return v;
}

/** Variant for a mesh material that may be an array. */
export function lodVariantOf(material, mode, zone) {
  return Array.isArray(material) ? material.map((m) => lodVariant(m, mode, zone)) : lodVariant(material, mode, zone);
}
