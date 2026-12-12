// What the people of the park are made of: plush. One shader edit for every mascot and every guest, laid over
// three's MeshStandardMaterial; core/lighting.js (NK_CHARACTER) does the light. docs/light/CHARACTERS.md.
//
//   dressCloth(material, look)   the edit, on a material that will be drawn (guests, the guest's own body)
//   plushOf(material, look)      a mascot's material -> its plush version (made once; every body shares it)
//
// The pile is one small tiling picture made here (no file): the slope of the nap, its height, and a broad
// mottle. It is laid on in the body's own rest pose, in metres, so texture coordinates do not matter (the mascots'
// are cut into hundreds of islands) and it stays on the cloth as she moves. Two planes blended make it seamless:
// two texture reads a pixel within about six metres, one on a phone, none beyond.
import * as THREE from 'three';
import { PHONE } from '../core/phone.js';

const TILE = 0.15;  // metres of body one picture covers
const SIZE = 256;

/** Global knobs, live from the console: (await import('./src/people/cloth.js')).PILE.value.x = 2 */
export const PILE = { value: new THREE.Vector4(1, 1, 1, 1) }; // relief, light and dark of the nap, fuzz on the edges, all of it (0: bare)

let picture = null;
/** rg the slope of the nap, b its height (mean one half), a broad mottle. */
function napPicture() {
  if (picture) return picture;
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const n = SIZE, wrap = (i) => ((i % n) + n) % n;
  // a smooth field that repeats
  const field = (cells) => {
    const g = Float32Array.from({ length: cells * cells }, rnd);
    return (x, y) => {
      const u = (x / n) * cells, v = (y / n) * cells, i = Math.floor(u), j = Math.floor(v);
      const s = (t) => t * t * (3 - 2 * t), a = s(u - i), b = s(v - j);
      const at = (p, q) => g[(((q % cells) + cells) % cells) * cells + (((p % cells) + cells) % cells)];
      return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b;
    };
  };
  const clump = field(17), clump2 = field(31), lean = field(7), broad = field(5);
  // fibres: short curved strokes, the upper ones hiding the lower, each tuft leaning its own way
  const h = new Float32Array(n * n);
  for (let k = 0; k < 9000; k++) {
    let x = rnd() * n, y = rnd() * n;
    const tuft = clump(x, y) * 0.65 + clump2(x, y) * 0.35;
    let a = lean(x, y) * Math.PI * 4 + (rnd() - 0.5) * 2.2;
    const turn = (rnd() - 0.5) * 0.28, length = 6 + rnd() * 8, top = 0.25 + 0.55 * tuft + 0.2 * (k / 9000);
    for (let s = 0; s < length; s++) {
      const z = top * Math.sin(((s + 1) / (length + 1)) * Math.PI) ** 0.5;
      for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) {
        const px = Math.floor(x) + i, py = Math.floor(y) + j, d = (px + 0.5 - x) ** 2 + (py + 0.5 - y) ** 2;
        const v = z * (1 - d / 5), o = wrap(py) * n + wrap(px);
        if (v > h[o]) h[o] = v;
      }
      x += Math.cos(a); y += Math.sin(a); a += turn;
    }
  }
  // an even nap: whatever is broader than a tuft would read as a stain, so it is taken out
  const soft = h.slice(), R = 9;
  for (const [dx, dy] of [[1, 0], [0, 1], [1, 0], [0, 1]]) {
    const was = soft.slice();
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      let v = 0;
      for (let i = -R; i <= R; i++) v += was[wrap(y + i * dy) * n + wrap(x + i * dx)];
      soft[y * n + x] = v / (2 * R + 1);
    }
  }
  let dev = 0;
  for (let i = 0; i < h.length; i++) { h[i] -= soft[i]; dev += h[i] ** 2 / h.length; }
  dev = Math.sqrt(dev);
  const byte = (v) => Math.max(0, Math.min(255, Math.round(v * 255)));
  const data = new Uint8Array(n * n * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const at = (i, j) => h[wrap(j) * n + wrap(i)], o = (y * n + x) * 4;
    data[o] = byte(0.5 + (at(x + 1, y) - at(x - 1, y)) * 0.9);
    data[o + 1] = byte(0.5 + (at(x, y + 1) - at(x, y - 1)) * 0.9);
    const v = at(x, y) / dev; // (bent, so that the few deep gaps do not show as dark flecks)
    data[o + 2] = byte(0.5 + (v / (1 + Math.abs(v) * (v < 0 ? 0.9 : 0.5))) * 0.32);
    data[o + 3] = byte(broad(x, y) * 0.6 + lean(x, y) * 0.4);
  }
  picture = new THREE.DataTexture(data, n, n, THREE.RGBAFormat);
  picture.wrapS = picture.wrapT = THREE.RepeatWrapping;
  picture.magFilter = THREE.LinearFilter;
  picture.minFilter = THREE.LinearMipmapLinearFilter;
  picture.generateMipmaps = true;
  picture.anisotropy = PHONE ? 1 : 4;
  picture.needsUpdate = true;
  return picture;
}
const NAP = { value: null };

const VERT_PARS = `
varying vec3 vNkB;
varying vec3 vNkBN;
`;
const VERT = `
vNkB = position;
vNkBN = normal;
`;
const PARS = /* glsl */`
#define NK_CLOTH
#ifndef NK_CHARACTER
#define NK_CHARACTER
#endif
varying vec3 vNkB;
varying vec3 vNkBN;
uniform sampler2D uNkNap;
uniform vec4 uNkPile;  // relief, contrast, fuzz, all of it
uniform vec4 uNkClo;   // how much of this material is cloth, depth of its nap, its fuzz, light a face never goes without
uniform vec3 uNkUnit;  // metres per unit of the mesh; 1: y is up and 0 is the ground; how much of the grey is steel
vec4 nkNapAt( vec2 p, vec2 dx, vec2 dy ) { return textureGrad( uNkNap, p, dx, dy ); }
`;
// after the normal is known and before the material is put together
const PILE_BODY = /* glsl */`
float nkClo = uNkClo.x * uNkPile.w;
float nkMetal = 0.0;
#ifdef USE_METALNESSMAP
  // what the maps call metal, and what they call smooth (gems, glass, lacquer, polished leather), is not cloth
  nkMetal = metalnessFactor;
  nkClo *= ( 1.0 - smoothstep( 0.15, 0.6, nkMetal ) ) * smoothstep( 0.17, 0.36, roughnessFactor );
#else
  // a file without such maps, whose armour is painted: its bright greys are the steel (the entry's steel)
  if ( uNkUnit.z > 0.0 ) {
    float nkHi = max( diffuseColor.r, max( diffuseColor.g, diffuseColor.b ) ), nkLo = min( diffuseColor.r, min( diffuseColor.g, diffuseColor.b ) );
    nkClo *= 1.0 - uNkUnit.z * smoothstep( 0.05, 0.16, nkHi ) * ( 1.0 - smoothstep( 0.12, 0.3, ( nkHi - nkLo ) / max( nkHi, 1e-3 ) ) );
  }
#endif
float nkPileH = 0.5;
{
  vec3 nkDx = dFdx( vNkB ), nkDy = dFdy( vNkB ), nkSx = dFdx( - vViewPosition ), nkSy = dFdy( - vViewPosition );
  float nkPx = sqrt( max( dot( nkDx, nkDx ), dot( nkDy, nkDy ) ) ) * uNkUnit.x;
  float nkK = nkClo * uNkClo.y * ( 1.0 - smoothstep( 0.003, 0.0085, nkPx ) );
  if ( nkK > 0.01 ) {
    float nkS = uNkUnit.x * ${(1 / TILE).toFixed(4)};
    vec3 nkB = vNkB * nkS, nkBx = nkDx * nkS, nkBy = nkDy * nkS, nkA = abs( normalize( vNkBN ) );
    // the two planes she faces most (after Inigo Quilez, biplanar mapping)
    ivec3 nkMa = nkA.x > nkA.y && nkA.x > nkA.z ? ivec3( 0, 1, 2 ) : nkA.y > nkA.z ? ivec3( 1, 2, 0 ) : ivec3( 2, 0, 1 );
    vec4 nkT = nkNapAt( vec2( nkB[ nkMa.y ], nkB[ nkMa.z ] ), vec2( nkBx[ nkMa.y ], nkBx[ nkMa.z ] ), vec2( nkBy[ nkMa.y ], nkBy[ nkMa.z ] ) );
    vec2 nkG1 = nkT.rg - 0.5;
    vec3 nkGr = vec3( 0.0 );
    #ifdef NK_ONE_TAP
      nkGr[ nkMa.y ] = nkG1.x; nkGr[ nkMa.z ] = nkG1.y;
    #else
      ivec3 nkMi = nkA.x < nkA.y && nkA.x < nkA.z ? ivec3( 0, 1, 2 ) : nkA.y < nkA.z ? ivec3( 1, 2, 0 ) : ivec3( 2, 0, 1 );
      ivec3 nkMe = ivec3( 3 ) - nkMi - nkMa;
      vec4 nkU = nkNapAt( vec2( nkB[ nkMe.y ], nkB[ nkMe.z ] ) + 0.37, vec2( nkBx[ nkMe.y ], nkBx[ nkMe.z ] ), vec2( nkBy[ nkMe.y ], nkBy[ nkMe.z ] ) );
      vec2 nkW = clamp( ( vec2( nkA[ nkMa.x ], nkA[ nkMe.x ] ) - 0.5773 ) / 0.4227, 0.0, 1.0 );
      nkW = nkW * nkW + vec2( 1e-3 );
      nkW /= nkW.x + nkW.y;
      vec2 nkG2 = nkU.rg - 0.5;
      nkGr[ nkMa.y ] += nkG1.x * nkW.x; nkGr[ nkMa.z ] += nkG1.y * nkW.x;
      nkGr[ nkMe.y ] += nkG2.x * nkW.y; nkGr[ nkMe.z ] += nkG2.y * nkW.y;
      nkT = nkT * nkW.x + nkU * nkW.y;
    #endif
    // the slope of the nap, carried from the rest pose to the screen by how both move from pixel to pixel
    vec3 nkR1 = cross( nkSy, normal ), nkR2 = cross( normal, nkSx );
    float nkDet = dot( nkSx, nkR1 );
    vec2 nkH = vec2( dot( nkGr, nkDx ), dot( nkGr, nkDy ) ) * uNkUnit.x * ( 1.5 * nkK * uNkPile.x );
    normal = normalize( abs( nkDet ) * normal - sign( nkDet ) * ( nkH.x * nkR1 + nkH.y * nkR2 ) );
    nkPileH = mix( 0.5, nkT.b, nkK );
    // dark between the tufts, pale on the tips, and here and there the nap is brushed the other way
    float nkC = uNkPile.y * nkK;
    diffuseColor.rgb *= 1.0 + nkC * ( ( nkT.b - 0.5 ) * 0.48 + ( nkT.a - 0.5 ) * 0.05 );
  }
}
#ifndef USE_EMISSIVEMAP
  totalEmissiveRadiance = vec3( 0.0 );
#endif
`;
const MATTE = /* glsl */`
material.specularColor *= 1.0 - nkClo;
material.specularF90 *= 1.0 - nkClo;
material.roughness = max( material.roughness, 0.28 );
`;

const DEFAULTS = { cloth: 1, nap: 1, fuzz: 1, face: 0, unit: 1, ground: 1, steel: 0 };

/** look: { cloth 0..1 how much of it is cloth, nap 0..2 how deep, fuzz 0..2 soft edge, face 0..1 light it never
 *  goes without, unit metres per unit of the mesh, ground 1 if the mesh stands on y = 0,
 *  steel 0..1 for painted armour: its greys are not cloth }. */
export function dressCloth(material, look = {}) {
  const l = { ...DEFAULTS, ...look };
  NAP.value = napPicture();
  const own = { uNkClo: { value: new THREE.Vector4(l.cloth, l.nap, l.fuzz, l.face) }, uNkUnit: { value: new THREE.Vector3(l.unit, l.ground, l.steel) } };
  const before = l.before;
  material.userData.cloth = own.uNkClo.value;
  material.onBeforeCompile = function nkCloth(shader) {
    before?.(shader);
    Object.assign(shader.uniforms, own, { uNkNap: NAP, uNkPile: PILE });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>${VERT_PARS}`)
      .replace('#include <uv_vertex>', `#include <uv_vertex>${VERT}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `${PHONE ? '#define NK_ONE_TAP\n' : ''}${PARS}#include <common>`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>${PILE_BODY}`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>${MATTE}`)
      .replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
#ifdef USE_ENVMAP
  radiance *= nkPlace;
  iblIrradiance = vec3( 0.0 );
#endif`);
  };
  // (one program for all of them: what differs is in the uniforms)
  material.customProgramCacheKey = () => `nkCloth${before ? before.name : ''}`;
  material.needsUpdate = true;
  return material;
}

// ------------------------------------------------------------------ the mascots' own materials

// by name, the first that fits; a mascot's entry (people/vrmCast.js cloth: { <material>: {...} }) comes on top
const KINDS = [
  [/eye|facedetail|lash|brow|mouth|teeth/i, { cloth: 0, nap: 0, fuzz: 0, face: 1 }],
  [/chain|steel|metal|gem|glass/i, { cloth: 0, nap: 0, fuzz: 0 }],
  [/headskin|face|skin/i, { nap: 0.32, fuzz: 0.8, face: 1 }],
  [/hair/i, { nap: 0.6, fuzz: 1.15, face: 0.3 }],
  [/leather|boot(?!plush)/i, { nap: 0.6, fuzz: 0.7 }],
  [/./, {}],
];

/** The plush version of a glTF or MToon material: its colours and maps on MeshStandardMaterial. own: the mascot's
 *  overrides by material name ('*' for all). mirror: something for metal and gems to reflect. */
export function plushOf(material, own = {}, mirror = null) {
  if (material.userData.plush) return material.userData.plush;
  const from = material, m = new THREE.MeshStandardMaterial();
  m.name = from.name;
  m.map = from.map || null;
  if (from.color) m.color.copy(from.color);
  m.side = from.side;
  m.transparent = from.transparent;
  m.depthWrite = from.depthWrite;
  m.alphaTest = from.alphaTest || 0;
  m.opacity = from.opacity ?? 1;
  m.vertexColors = !!from.vertexColors;
  if (from.isMeshStandardMaterial) {
    m.normalMap = from.normalMap;
    m.normalScale.copy(from.normalScale);
    m.roughness = from.roughness; m.metalness = from.metalness;
    m.roughnessMap = from.roughnessMap; m.metalnessMap = from.metalnessMap;
    m.emissive.copy(from.emissive); m.emissiveMap = from.emissiveMap; m.emissiveIntensity = from.emissiveIntensity;
  } else { m.roughness = 1; m.metalness = 0; }
  const look = { ...KINDS.find(([re]) => re.test(m.name))[1], ...own['*'], ...own[m.name] };
  m.metalness = look.metal ?? m.metalness;
  if (m.metalnessMap || m.metalness > 0.5) { m.envMap = mirror; m.envMapIntensity = 1; }
  if (m.map) m.map.anisotropy = PHONE ? 2 : 8; // fine weaves shimmer without it
  from.userData.plush = m.userData.plush = m; // (the copy of her body further off asks again)
  return dressCloth(m, look);
}
