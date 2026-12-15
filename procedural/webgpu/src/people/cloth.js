// What the people of the park are made of: plush (WebGPU / TSL port).
// Uses native MeshStandardNodeMaterial with all VRM PBR maps intact (no 16-sampler limit in WebGPU)
// and a subtle TSL grazing-angle soft velvet sheen — zero GLSL onBeforeCompile.
import * as THREE from 'three';
import {
  normalView, positionViewDirection, texture, attribute,
  vec3, float, dot, abs, clamp, pow,
} from 'three/tsl';
import { applyNocturneLightNode } from '../core/lighting.js';
import { PHONE } from '../core/phone.js';

/** Global knobs, live from the console: (await import('./src/people/cloth.js')).PILE.value.x = 2 */
export const PILE = { value: new THREE.Vector4(1, 1, 1, 1) };

const DEFAULTS = { cloth: 1, nap: 1, fuzz: 1, face: 0, unit: 1, ground: 1, steel: 0 };

/** Applies plush roughness & subtle TSL grazing-angle velvet sheen without any GLSL onBeforeCompile. */
export function dressCloth(material, look = {}) {
  const l = { ...DEFAULTS, ...look };
  material.userData.cloth = new THREE.Vector4(l.cloth, l.nap, l.fuzz, l.face);
  if (typeof material.roughness === 'number') {
    material.roughness = Math.max(material.roughness, 0.28);
  }
  if (material.isNodeMaterial && l.cloth > 0 && l.fuzz > 0) {
    const ndotv = clamp(abs(dot(normalView, positionViewDirection)), 0.0, 1.0);
    const rim = pow(float(1.0).sub(ndotv), float(2.8)).mul(float(0.12 * l.cloth * l.fuzz));
    const sheen = vec3(0.84, 0.74, 0.94).mul(rim);
    const ei = material.emissiveIntensity ?? 1;
    const ec = material.emissive;
    const hasEmit = ec && (ec.r > 0 || ec.g > 0 || ec.b > 0) && ei > 0;
    if (material.emissiveMap) {
      const baseEmit = texture(material.emissiveMap).rgb.mul(vec3(ec.r * ei, ec.g * ei, ec.b * ei));
      material.emissiveNode = baseEmit.add(sheen);
    } else if (hasEmit) {
      material.emissiveNode = vec3(ec.r * ei, ec.g * ei, ec.b * ei).add(sheen);
    } else {
      material.emissiveNode = sheen;
    }
  }
  if (material.isNodeMaterial) {
    applyNocturneLightNode(material, { character: true });
  }
  material.needsUpdate = true;
  return material;
}

// ------------------------------------------------------------------ the mascots' own materials

const KINDS = [
  [/eye|facedetail|lash|brow|mouth|teeth/i, { cloth: 0, nap: 0, fuzz: 0, face: 1 }],
  [/chain|steel|metal|gem|glass/i, { cloth: 0, nap: 0, fuzz: 0 }],
  [/headskin|face|skin/i, { nap: 0.32, fuzz: 0.8, face: 1 }],
  [/hair/i, { nap: 0.6, fuzz: 1.15, face: 0.3 }],
  [/leather|boot(?!plush)/i, { nap: 0.6, fuzz: 0.7 }],
  [/./, {}],
];

/** The plush version of a glTF or MToon material: all colours and PBR maps on MeshStandardNodeMaterial. */
export function plushOf(material, own = {}, mirror = null) {
  if (material.userData.plush) return material.userData.plush;
  const from = material;
  const m = new THREE.MeshStandardNodeMaterial();
  m.name = from.name;
  m.map = from.map || null;
  if (from.color) m.color.copy(from.color);
  m.side = from.side;
  m.transparent = from.transparent;
  m.depthWrite = from.depthWrite;
  m.alphaTest = from.alphaTest || 0;
  m.opacity = from.opacity ?? 1;
  m.vertexColors = !!from.vertexColors;
  if (from.isMeshStandardMaterial || from.isMeshStandardNodeMaterial) {
    m.normalMap = from.normalMap || null;
    if (from.normalScale) m.normalScale.copy(from.normalScale);
    m.roughness = from.roughness ?? 0.85;
    m.metalness = from.metalness ?? 0;
    m.roughnessMap = from.roughnessMap || null;
    m.metalnessMap = from.metalnessMap || null;
    if (from.emissive) m.emissive.copy(from.emissive);
    m.emissiveMap = from.emissiveMap || null;
    m.emissiveIntensity = from.emissiveIntensity ?? 1;
  } else {
    m.normalMap = from.normalMap || null;
    m.emissiveMap = from.emissiveMap || null;
    if (from.emissive) m.emissive.copy(from.emissive);
    m.emissiveIntensity = from.emissiveIntensity ?? 1;
    m.roughness = 0.88;
    m.metalness = 0;
  }
  const look = { ...KINDS.find(([re]) => re.test(m.name))[1], ...own['*'], ...own[m.name] };
  m.metalness = look.metal ?? m.metalness;
  if (mirror && (m.metalnessMap || m.metalness > 0.5)) {
    m.envMap = mirror;
    m.envMapIntensity = 1;
  }
  if (m.map) m.map.anisotropy = PHONE ? 2 : 8;
  from.userData.plush = m.userData.plush = m;
  return dressCloth(m, look);
}
