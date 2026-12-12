// The LanternTown catalogue (assets/glb/lt/, modules/buildings.js) keeps its own painted textures, UVs, tint in
// COLOR_0 and instancing. This adds to its EXISTING shared materials, by name, what the library gives every
// other surface: the palette of the land it stands in, broad world-space variation so forty copies of one house
// are not one colour, and a foot-to-top gradient with grime at the base. No material is added or cloned: the
// edit is chained onto the material's own onBeforeCompile, and the height comes from one byte per vertex.
import * as THREE from 'three';
import { chainCompile } from '../core/lighting.js';

// name (after "lt:", up to the next ":") -> [palette slot, land tint, broad variation, foot shade]
const RULES = [
  [/^(ashlar_|stone_smooth|stone_rough|mortar)/, 'stone', 0.55, 1, 1],
  [/^rubble_/, 'rubble', 0.55, 1, 1],
  [/^plaster_/, 'plaster', 0.6, 1, 1],
  [/^brick_/, 'brick', 0.45, 1, 1],
  [/^(wood_oak|wood_weathered|wood_planks|wood_endgrain)/, 'timber', 0.4, 0.8, 0.6],
  [/^wood_painted/, null, 0, 0.7, 0.8],
  [/^(terracotta|roof_tile_)/, 'roof', 0.6, 1, 0],
  [/^(roof_slate|slate)/, 'roof2', 0.6, 1, 0],
  [/^(flagstone_|sett_)/, 'paving', 0.6, 1, 0],
  [/^(leaf|hedge)/, 'foliage', 0.35, 0.8, 0],
  [/^copper_patina/, null, 0, 0.8, 0],
];

const VERT_HEAD = 'attribute float aNkmH;\nvarying vec4 vNkmLt;\n';
const VERT_BODY = `
  {
    vec4 nkmW = vec4( transformed, 1.0 );
    #ifdef USE_INSTANCING
      nkmW = instanceMatrix * nkmW;
    #endif
    nkmW = modelMatrix * nkmW;
    vNkmLt = vec4( nkmW.xyz, 1.0 - aNkmH );
  }`;
const FRAG_HEAD = `varying vec4 vNkmLt;
uniform sampler2D uNkmNoise; uniform mediump sampler2DArray uNkmLand; uniform vec4 uNkmRect; uniform vec4 uNkmDbg; uniform float uNkmBake;
uniform vec4 uNkmLt;   // palette layer (-1 none), land tint, broad variation, foot shade
uniform vec3 uNkmLtK;  // 1 / the colour the model was painted for (the hub's)
`;
const FRAG_BODY = `
  if ( uNkmDbg.x < 0.5 ) {
    if ( uNkmLt.x >= 0.0 ) {
      vec3 nkmLand = texture( uNkmLand, vec3( ( vNkmLt.xz - uNkmRect.xy ) * uNkmRect.zw, uNkmLt.x ) ).rgb * uNkmLtK;
      diffuseColor.rgb *= mix( vec3( 1.0 ), nkmLand, uNkmLt.y );
    }
    vec4 nkmN = texture2D( uNkmNoise, vNkmLt.xz / 29.0 + vNkmLt.y * vec2( 0.021, 0.013 ) );
    vec4 nkmN2 = texture2D( uNkmNoise, vNkmLt.xz / 5.3 + vNkmLt.y * vec2( 0.11, 0.07 ) );
    float nkmM = uNkmLt.z * uNkmDbg.z;
    diffuseColor.rgb *= 1.0 + ( ( nkmN.g - 0.5 ) * 0.34 + ( nkmN2.r - 0.5 ) * 0.12 ) * nkmM;
    diffuseColor.rgb *= mix( vec3( 1.0 ), mix( vec3( 1.08, 1.0, 0.9 ), vec3( 0.93, 1.0, 1.09 ), nkmN.a ), nkmM );
    // foot to top: grime and contact shade in the first metre and a half, a lift toward the eaves
    float nkmH = vNkmLt.w * 8.0;
    float nkmFoot = ( 1.0 - smoothstep( 0.0, 1.5, nkmH + ( nkmN2.b - 0.5 ) * 0.9 ) ) * uNkmLt.w * uNkmBake;
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.46, 0.4, 0.56 ), nkmFoot * 0.85 );
    diffuseColor.rgb *= 1.0 + 0.14 * uNkmLt.w * uNkmBake * ( smoothstep( 1.5, 8.0, nkmH ) - 0.4 );
  }`;

export function createCatalogue(table, shared) {
  const done = new WeakSet(), all = [];
  let off = false;
  const slots = table.slots;
  const stats = { materials: 0, geometries: 0, bytes: 0 };
  function rule(name) {
    if (!name?.startsWith('lt:')) return null;
    const stem = name.slice(3).split(':')[0];
    return RULES.find((r) => r[0].test(stem)) || null;
  }
  /** called by modules/buildings.js for every part of every model it loads */
  function catalogue(material, geometry, matrix) {
    const r = rule(material?.name);
    if (!r) return false;
    if (geometry && !geometry.attributes.aNkmH && geometry.attributes.position) {
      const p = geometry.attributes.position, e = matrix.elements, a = new Uint8Array(p.count);
      for (let i = 0; i < p.count; i++) {
        const y = e[1] * p.getX(i) + e[5] * p.getY(i) + e[9] * p.getZ(i) + e[13]; // metres above the model's foot
        a[i] = 255 - Math.max(0, Math.min(255, Math.round((y / 8) * 255)));         // stored inverted: no attribute = top
      }
      geometry.setAttribute('aNkmH', new THREE.BufferAttribute(a, 1, true));
      stats.geometries++; stats.bytes += a.length;
    }
    if (done.has(material)) return true;
    done.add(material);
    const [, slot, tint, macro, foot] = r;
    const hub = slot ? new THREE.Color(table.palettes.hub[slot]) : null;
    const uniforms = {
      uNkmLt: { value: new THREE.Vector4(slot ? slots.indexOf(slot) : -1, tint, macro, foot) },
      uNkmLtK: { value: hub ? new THREE.Vector3(1 / Math.max(hub.r, 0.004), 1 / Math.max(hub.g, 0.004), 1 / Math.max(hub.b, 0.004)) : new THREE.Vector3(1, 1, 1) },
    };
    chainCompile(material, 'nkmlt', (shader) => {
      if (off) return;
      if (!shader.vertexShader.includes('#include <fog_vertex>') || !shader.fragmentShader.includes('#include <color_fragment>')) return;
      Object.assign(shader.uniforms, { uNkmNoise: shared.uNkmNoise, uNkmLand: shared.uNkmLand, uNkmRect: shared.uNkmRect, uNkmDbg: shared.uNkmDbg, uNkmBake: shared.uNkmBake }, uniforms);
      shader.vertexShader = VERT_HEAD + shader.vertexShader.replace('#include <fog_vertex>', `#include <fog_vertex>${VERT_BODY}`);
      shader.fragmentShader = FRAG_HEAD + shader.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>${FRAG_BODY}`);
    });
    const key = material.customProgramCacheKey;
    material.customProgramCacheKey = function nkmLtKey() { return `${key.call(material)}${off ? '|off' : ''}`; };
    stats.materials++;
    all.push(material);
    return true;
  }
  /** the edit did not compile here: every catalogue material goes back to what buildings.js made */
  function disable() { off = true; for (const m of all) m.version++; }
  return { catalogue, stats, rule, disable };
}
