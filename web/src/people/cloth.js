// What the people of the park are made of: plush. One shader edit for every mascot and every guest, laid over
// three's MeshStandardMaterial; core/lighting.js (NK_CHARACTER) does the light. docs/light/CHARACTERS.md.
//
//   dressCloth(material, look)   the edit, on a material that will be drawn (guests, the guest's own body)
//   plushOf(material, look)      a mascot's material -> its plush version (made once; every body shares it)
//
// There is no texture of fibres on it: a fleece grain was tried (2026-12-12) and read as blotches and dirt on skin and
// white cloth. Their own pictures are drawn as they are.
import * as THREE from 'three';
import { PHONE } from '../core/phone.js';

/** Global knobs, live from the console: (await import('./src/people/cloth.js')).PILE.value.x = 2 */
export const PILE = { value: new THREE.Vector4(1, 1, 1, 1) }; // (two unused), fuzz on the edges, all of it (0: bare)

const VERT_PARS = `
varying vec3 vNkB;
`;
const VERT = `
vNkB = position;
`;
const PARS = /* glsl */`
#define NK_CLOTH
#ifndef NK_CHARACTER
#define NK_CHARACTER
#endif
varying vec3 vNkB;
uniform vec4 uNkPile;  // relief, contrast, fuzz, all of it
uniform vec4 uNkClo;   // how much of this material is cloth, depth of its nap, its fuzz, light a face never goes without
uniform vec3 uNkUnit;  // metres per unit of the mesh; 1: y is up and 0 is the ground; how much of the grey is steel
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
const float nkPileH = 0.5;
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
  const own = { uNkClo: { value: new THREE.Vector4(l.cloth, l.nap, l.fuzz, l.face) }, uNkUnit: { value: new THREE.Vector3(l.unit, l.ground, l.steel) } };
  const before = l.before;
  material.userData.cloth = own.uNkClo.value;
  material.onBeforeCompile = function nkCloth(shader) {
    before?.(shader);
    Object.assign(shader.uniforms, own, { uNkPile: PILE });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>${VERT_PARS}`)
      .replace('#include <uv_vertex>', `#include <uv_vertex>${VERT}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `${PARS}#include <common>`)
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
