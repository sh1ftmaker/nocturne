// NOCTURNE lighting engine.
//
// 1. Light grid. Every lantern, window, sign and LIGHT mark is a real point light. They are sorted into a flat
//    world-space grid (the park is flat, so one layer of 4 m cells is enough) that lives in two float textures:
//    a cell table (offset, count) and a per-cell list of lights, brightest first. Each lit fragment reads its
//    cell and shades only the lights listed there with the material's own BRDF (so wet stone gets real
//    highlights from every lamp). Hundreds of lights cost the same as the dozen nearest.
// 2. Bounce map. A blurred copy of the same lights, one texel per cell, adds soft coloured fill near lit
//    places and tints the fog in post.js.
// 3. Moon. One directional light whose shadow map covers the whole park and is drawn only when the static
//    scenery changes, so shadows cost one texture lookup per fragment and no extra geometry per frame.
// 4. Characters. Materials with defines.NK_CHARACTER get wrapped (plush) diffuse, a soft fill from the
//    viewer's side and a rim, so faces always read.
//
// The shader code is added to every built-in lit material when it is compiled (see installHook), after the
// material's own onBeforeCompile, so modules do not need to know about it.
import * as THREE from 'three';

export const MOON_DIR = new THREE.Vector3(0.34, 0.46, -0.82).normalize();

// three space: x east, z south. Covers the park wall, the castle hill and a margin.
export const GRID = { x0: -180, z0: -220, cell: 4, w: 90, h: 100 };
const PER_CELL = 24;
const LIST_W = 512;
const DYNAMIC = 4;
// intensity 1 (a street lantern) in the units the shaders use
const UNIT = 62;
// the brightest lights of a cell get the full BRDF (highlights); the rest are diffuse only
const SPECULAR = 4;

const uniforms = {
  uNkCells: { value: null },
  uNkList: { value: null },
  uNkAmb: { value: null },
  // x0, z0, 1 / cell, most lights shaded per fragment
  uNkGrid: { value: new THREE.Vector4(GRID.x0, GRID.z0, 1 / GRID.cell, 12) },
  // rgb fill colour for characters, w rim strength
  uNkChar: { value: new THREE.Vector4(1.2, 1.06, 1.02, 1.2) },
  // x bounce strength, y time
  uNkParams: { value: new THREE.Vector4(1, 0, 0, 0) },
  uNkDynPos: { value: Array.from({ length: DYNAMIC }, () => new THREE.Vector4(0, -100, 0, 1)) },
  uNkDynCol: { value: Array.from({ length: DYNAMIC }, () => new THREE.Vector3()) },
};

const PARS = /* glsl */`
uniform sampler2D uNkCells;
uniform sampler2D uNkList;
uniform sampler2D uNkAmb;
uniform vec4 uNkGrid;
uniform vec4 uNkChar;
uniform vec4 uNkParams;
uniform vec4 uNkDynPos[ ${DYNAMIC} ];
uniform vec3 uNkDynCol[ ${DYNAMIC} ];
// windowed inverse square: physical near the lamp, exactly zero at its radius
float nkFalloff( float d2, float r2 ) {
  float w = d2 / r2;
  w = saturate( 1.0 - w * w );
  return w * w / ( d2 + 2.0 );
}
`;

const BODY = /* glsl */`
#if defined( RE_Direct )
{
  mat3 nkR = transpose( mat3( viewMatrix ) );
  vec3 nkP = nkR * ( geometryPosition - viewMatrix[ 3 ].xyz );
  vec3 nkN = nkR * geometryNormal;
  vec3 nkV = nkR * geometryViewDir;
  vec3 nkCN = nkR * geometryClearcoatNormal;
  vec2 nkG = ( nkP.xz - uNkGrid.xy ) * uNkGrid.z;
  ivec2 nkC = ivec2( floor( nkG ) );
  IncidentLight nkL;
  nkL.visible = true;
  #define NK_SHADE( POS, COL ) { \\
    vec3 nkD = POS.xyz - nkP; \\
    float nkD2 = dot( nkD, nkD ); \\
    float nkR2 = POS.w * POS.w; \\
    if ( nkD2 < nkR2 ) { \\
      nkL.direction = nkD * inversesqrt( nkD2 ); \\
      nkL.color = COL * nkFalloff( nkD2, nkR2 ); \\
      NK_APPLY \\
    } }
  #define NK_DIFFUSE reflectedLight.directDiffuse += saturate( dot( nkN, nkL.direction ) ) * nkL.color * BRDF_Lambert( material.diffuseColor );
  #ifdef NK_CHARACTER
    // plush: light wraps round the form, no hard terminator, no sparkle. Generated character textures
    // often carry a metal map, which would leave nothing to light: use the base colour as it is.
    vec3 nkAlbedo = diffuseColor.rgb * RECIPROCAL_PI;
    #define NK_APPLY reflectedLight.directDiffuse += saturate( ( dot( nkN, nkL.direction ) + 0.5 ) / 1.5 ) * nkL.color * nkAlbedo;
    #undef NK_DIFFUSE
    #define NK_DIFFUSE NK_APPLY
  #else
    #define NK_APPLY RE_Direct( nkL, nkP, nkN, nkV, nkCN, material, reflectedLight );
  #endif
  #ifdef STANDARD
    // a mirror-smooth puddle under a point light is a single white-hot pixel: keep highlights finite
    float nkRough = material.roughness;
    material.roughness = max( material.roughness, 0.16 );
  #endif
  if ( nkC.x >= 0 && nkC.y >= 0 && nkC.x < ${GRID.w} && nkC.y < ${GRID.h} ) {
    vec4 nkCell = texelFetch( uNkCells, nkC, 0 );
    int nkFirst = int( nkCell.r );
    int nkCount = min( int( nkCell.g ), int( uNkGrid.w ) );
    for ( int i = 0; i < nkCount; i ++ ) {
      int e = ( nkFirst + i ) * 2;
      vec4 nkA = texelFetch( uNkList, ivec2( e & ${LIST_W - 1}, e >> ${Math.log2(LIST_W)} ), 0 );
      vec3 nkD = nkA.xyz - nkP;
      float nkD2 = dot( nkD, nkD );
      float nkR2 = nkA.w * nkA.w;
      if ( nkD2 < nkR2 ) {
        vec3 nkB = texelFetch( uNkList, ivec2( ( e + 1 ) & ${LIST_W - 1}, e >> ${Math.log2(LIST_W)} ), 0 ).rgb;
        nkL.direction = nkD * inversesqrt( nkD2 );
        nkL.color = nkB * nkFalloff( nkD2, nkR2 );
        if ( i < ${SPECULAR} ) { NK_APPLY } else { NK_DIFFUSE }
      }
    }
  }
  for ( int i = 0; i < ${DYNAMIC}; i ++ ) {
    NK_SHADE( uNkDynPos[ i ], uNkDynCol[ i ] )
  }
  #ifdef STANDARD
    material.roughness = nkRough;
  #endif
  #if defined( RE_IndirectDiffuse )
    // light bounced off the lit ground and walls nearby
    vec3 nkBounce = texture2D( uNkAmb, nkG / vec2( ${GRID.w}.0, ${GRID.h}.0 ) ).rgb * uNkParams.x;
    irradiance += nkBounce * ( 0.75 - 0.25 * nkN.y ) * exp( - max( nkP.y, 0.0 ) * 0.07 );
    #ifdef NK_CHARACTER
      float nkNV = saturate( dot( nkN, nkV ) );
      // a fill from where the viewer stands, the sky and the bounce on the base colour, and a rim in the
      // colour of the place
      vec3 nkFill = uNkChar.rgb * ( 0.35 + 0.65 * nkNV ) + ( irradiance - nkBounce ) * 0.6 + nkBounce;
      reflectedLight.directDiffuse += nkFill * max( nkAlbedo - material.diffuseColor * RECIPROCAL_PI, vec3( 0.0 ) );
      reflectedLight.directDiffuse += uNkChar.rgb * ( 0.35 + 0.65 * nkNV ) * material.diffuseColor * RECIPROCAL_PI;
      reflectedLight.directDiffuse += ( nkBounce * 2.0 + vec3( 0.16, 0.13, 0.3 ) ) * pow( 1.0 - nkNV, 3.0 ) * uNkChar.w * nkAlbedo;
    #endif
  #endif
  #undef NK_APPLY
  #undef NK_DIFFUSE
  #undef NK_SHADE
}
#endif
`;

// ------------------------------------------------------------------ shader hook
// Material.onBeforeCompile becomes an accessor: whatever a module assigns is kept and run first, then the
// grid code is added to anything that includes the lighting chunk.
let hooked = false;
function installHook() {
  if (hooked) return;
  hooked = true;
  const proto = THREE.Material.prototype;
  const USER = Symbol('nkUserCompile');
  const WRAP = Symbol('nkCompile');
  // one wrapper per material, bound to it, so code that chains `other.onBeforeCompile` keeps working
  const makeWrapper = (material) => function nkCompile(shader, renderer) {
    const user = material[USER];
    if (user) user.call(material, shader, renderer);
    const fs = shader.fragmentShader;
    if (typeof fs !== 'string' || !fs.includes('#include <lights_fragment_begin>') || fs.includes('uNkCells')) return;
    shader.fragmentShader = fs
      .replace('#include <common>', `#include <common>\n${PARS}`)
      .replace('#include <lights_fragment_begin>', `#include <lights_fragment_begin>\n${BODY}`)
      // nothing leaves a material brighter than the half-float target and the bloom can carry
      .replace('#include <opaque_fragment>', '#include <opaque_fragment>\n\tgl_FragColor.rgb = min( gl_FragColor.rgb, vec3( 48.0 ) );');
    Object.assign(shader.uniforms, uniforms);
  };
  Object.defineProperty(proto, 'onBeforeCompile', {
    configurable: true,
    get() { return this[WRAP] || (this[WRAP] = makeWrapper(this)); },
    set(fn) { this[USER] = typeof fn === 'function' ? fn : null; },
  });
  // the default key is the source of onBeforeCompile, which is now the same wrapper for everyone
  proto.customProgramCacheKey = function customProgramCacheKey() {
    const user = this[USER];
    return user ? user.toString() : '';
  };
}
installHook();

// ------------------------------------------------------------------ the system
const luma = (c) => c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;

export function createLighting({ renderer, scene }) {
  const lights = [];
  let dirty = true;
  let listHeight = 0;
  let listData = null;
  const cellData = new Float32Array(GRID.w * GRID.h * 4);
  const cellTex = new THREE.DataTexture(cellData, GRID.w, GRID.h, THREE.RGBAFormat, THREE.FloatType);
  cellTex.minFilter = cellTex.magFilter = THREE.NearestFilter;
  uniforms.uNkCells.value = cellTex;
  const ambData = new Uint16Array(GRID.w * GRID.h * 4);
  const ambTex = new THREE.DataTexture(ambData, GRID.w, GRID.h, THREE.RGBAFormat, THREE.HalfFloatType);
  ambTex.minFilter = ambTex.magFilter = THREE.LinearFilter;
  ambTex.needsUpdate = true;
  uniforms.uNkAmb.value = ambTex;

  function rebuild() {
    dirty = false;
    const { x0, z0, cell, w, h } = GRID;
    const buckets = new Array(w * h);
    const amb = new Float32Array(w * h * 3);
    for (const l of lights) {
      if (l.power <= 0) continue;
      const r = l.radius;
      const i0 = Math.max(0, Math.floor((l.x - r - x0) / cell)), i1 = Math.min(w - 1, Math.floor((l.x + r - x0) / cell));
      const j0 = Math.max(0, Math.floor((l.z - r - z0) / cell)), j1 = Math.min(h - 1, Math.floor((l.z + r - z0) / cell));
      const lum = luma(l.color) * l.power;
      for (let j = j0; j <= j1; j++) {
        for (let i = i0; i <= i1; i++) {
          // nearest point of the cell to the light
          const cx = Math.max(x0 + i * cell, Math.min(l.x, x0 + (i + 1) * cell));
          const cz = Math.max(z0 + j * cell, Math.min(l.z, z0 + (j + 1) * cell));
          const d2 = (cx - l.x) ** 2 + (cz - l.z) ** 2;
          if (d2 >= r * r) continue;
          const k = j * w + i;
          const win = 1 - (d2 / (r * r)) ** 2;
          (buckets[k] || (buckets[k] = [])).push({ l, score: lum * win * win / (d2 + 4) });
        }
      }
      // bounce: a wide soft splat around each light
      const br = r * 1.5, bh2 = 9 + l.y * l.y;
      const a0 = Math.max(0, Math.floor((l.x - br - x0) / cell)), a1 = Math.min(w - 1, Math.floor((l.x + br - x0) / cell));
      const b0 = Math.max(0, Math.floor((l.z - br - z0) / cell)), b1 = Math.min(h - 1, Math.floor((l.z + br - z0) / cell));
      for (let j = b0; j <= b1; j++) {
        for (let i = a0; i <= a1; i++) {
          const dx = x0 + (i + 0.5) * cell - l.x, dz = z0 + (j + 0.5) * cell - l.z;
          const d2 = dx * dx + dz * dz;
          if (d2 >= br * br) continue;
          const win = 1 - d2 / (br * br);
          const g = (l.power * win * win) / (d2 + bh2);
          const k = (j * w + i) * 3;
          amb[k] += l.color.r * g;
          amb[k + 1] += l.color.g * g;
          amb[k + 2] += l.color.b * g;
        }
      }
    }
    let entries = 0;
    for (const b of buckets) if (b) entries += Math.min(PER_CELL, b.length);
    const need = Math.max(1, Math.ceil((entries * 2) / LIST_W));
    if (need > listHeight) {
      listHeight = Math.ceil(need * 1.25);
      listData = new Float32Array(LIST_W * listHeight * 4);
      uniforms.uNkList.value?.dispose();
      const t = new THREE.DataTexture(listData, LIST_W, listHeight, THREE.RGBAFormat, THREE.FloatType);
      t.minFilter = t.magFilter = THREE.NearestFilter;
      uniforms.uNkList.value = t;
    }
    let e = 0, fullest = 0;
    for (let k = 0; k < buckets.length; k++) {
      const b = buckets[k];
      cellData[k * 4] = e;
      if (!b) { cellData[k * 4 + 1] = 0; continue; }
      b.sort((p, q) => q.score - p.score);
      const n = Math.min(PER_CELL, b.length);
      fullest = Math.max(fullest, b.length);
      cellData[k * 4 + 1] = n;
      for (let i = 0; i < n; i++, e++) {
        const l = b[i].l, o = e * 8;
        listData[o] = l.x; listData[o + 1] = l.y; listData[o + 2] = l.z; listData[o + 3] = l.radius;
        listData[o + 4] = l.color.r * l.power; listData[o + 5] = l.color.g * l.power; listData[o + 6] = l.color.b * l.power;
      }
    }
    cellTex.needsUpdate = true;
    uniforms.uNkList.value.needsUpdate = true;
    // bounce: two blur passes, then to half float
    const tmp = new Float32Array(amb.length);
    for (let pass = 0; pass < 2; pass++) {
      for (let j = 0; j < h; j++) {
        for (let i = 0; i < w; i++) {
          for (let c = 0; c < 3; c++) {
            let s = 0, n = 0;
            for (let dj = -1; dj <= 1; dj++) {
              for (let di = -1; di <= 1; di++) {
                const ii = i + di, jj = j + dj;
                if (ii < 0 || jj < 0 || ii >= w || jj >= h) continue;
                s += amb[(jj * w + ii) * 3 + c]; n++;
              }
            }
            tmp[(j * w + i) * 3 + c] = s / n;
          }
        }
      }
      amb.set(tmp);
    }
    for (let k = 0; k < w * h; k++) {
      // soft ceiling so a cluster of lamps does not wash a wall out
      for (let c = 0; c < 3; c++) {
        const v = amb[k * 3 + c] * 0.032;
        ambData[k * 4 + c] = THREE.DataUtils.toHalfFloat(v / (1 + v * 0.9));
      }
      ambData[k * 4 + 3] = THREE.DataUtils.toHalfFloat(1);
    }
    ambTex.needsUpdate = true;
    api.stats = { lights: lights.length, entries, fullest };
  }

  // ---------------------------------------------------------------- sky and moon
  const hemi = new THREE.HemisphereLight(0x8d88e0, 0x4a2c50, 0.46);
  const moon = new THREE.DirectionalLight(0xb6b4ec, 1.0);
  moon.position.copy(MOON_DIR).multiplyScalar(320);
  moon.target.position.set(0, 0, 0);
  moon.castShadow = true;
  const sc = moon.shadow.camera;
  sc.left = -160; sc.right = 160; sc.top = 135; sc.bottom = -125; sc.near = 20; sc.far = 640;
  moon.shadow.mapSize.set(4096, 4096);
  moon.shadow.bias = -0.0004;
  moon.shadow.normalBias = 0.12;
  moon.shadow.radius = 1.6;
  moon.shadow.autoUpdate = false;
  // the last of the afterglow, low in the west: no shadow, it only shapes forms
  const dusk = new THREE.DirectionalLight(0xff8a78, 0.35);
  dusk.position.set(-60, 30, 55);
  scene.add(hemi, moon, moon.target, dusk);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;

  // ---------------------------------------------------------------- static scenery scan
  const STATIC_ROOT = /^(zone_|buildings$|props$)/;
  const listeners = new Set();
  let scanTimer = 0, staticCount = -1, settle = 0, shadowsOn = true;
  function scan() {
    let count = 0;
    const walk = (o, isStatic) => {
      if (STATIC_ROOT.test(o.name)) isStatic = true;
      else if (o.name.startsWith('DYN__')) isStatic = false;
      if (o.isMesh) {
        const m = Array.isArray(o.material) ? o.material[0] : o.material;
        const solid = m && !m.isShaderMaterial && m.depthWrite !== false && (!m.transparent || m.alphaTest > 0)
          && m.blending === THREE.NormalBlending;
        const cast = isStatic && solid && !o.isSkinnedMesh && o.userData.nkCast !== false;
        o.castShadow = cast;
        o.receiveShadow = true;
        if (cast) count += 1 + (o.count || 0);
      }
      for (const c of o.children) walk(c, isStatic);
    };
    for (const c of scene.children) walk(c, false);
    if (count !== staticCount) { staticCount = count; settle = 0.6; }
  }

  const dyn = [];
  const api = {
    uniforms, moon, hemi, dusk, GRID, stats: null,
    /** Add a fixed light. pos in three space; intensity ~1 is a street lantern. Returns a handle. */
    add({ pos, color = '#ffc477', intensity = 1, radius = 14 }) {
      const l = {
        x: pos.x ?? pos[0], y: pos.y ?? pos[1], z: pos.z ?? pos[2],
        color: color.isColor ? color.clone() : new THREE.Color(color), power: intensity * UNIT, radius,
      };
      lights.push(l);
      dirty = true;
      return {
        light: l,
        set({ intensity, ...next }) { Object.assign(l, next); if (intensity !== undefined) l.power = intensity * UNIT; dirty = true; },
        remove() { const i = lights.indexOf(l); if (i >= 0) lights.splice(i, 1); dirty = true; },
      };
    },
    /** One of a few lights that may move or change every frame (no grid rebuild). */
    dynamic({ color = '#ffffff', intensity = 0, radius = 12 } = {}) {
      if (dyn.length >= DYNAMIC) return null;
      const i = dyn.length;
      const d = { position: new THREE.Vector3(0, -100, 0), color: new THREE.Color(color), intensity, radius };
      dyn.push(d);
      d.index = i;
      return d;
    },
    get count() { return lights.length; },
    /** Called when the fixed scenery has changed (models finished loading). */
    onStatic(fn) { listeners.add(fn); },
    refreshShadows() { moon.shadow.needsUpdate = true; renderer.shadowMap.needsUpdate = true; },
    setQuality({ perPixel = 12, shadowSize = 4096, shadows = true } = {}) {
      uniforms.uNkGrid.value.w = Math.min(PER_CELL, perPixel);
      shadowsOn = shadows;
      if (moon.shadow.mapSize.x !== shadowSize) {
        moon.shadow.mapSize.set(shadowSize, shadowSize);
        moon.shadow.map?.dispose();
        moon.shadow.map = null;
      }
      api.refreshShadows();
    },
    setCount() {}, // the old pool's API; kept so stale callers do not throw
    update(dt, camera, t = 0) {
      uniforms.uNkParams.value.y = t;
      if ((scanTimer -= dt) <= 0) { scanTimer = 0.5; scan(); }
      if (settle > 0 && (settle -= dt) <= 0) {
        api.refreshShadows();
        listeners.forEach((fn) => { try { fn(); } catch (e) { console.warn('[lighting] listener failed', e); } });
      }
      if (dirty) rebuild();
      for (const d of dyn) {
        uniforms.uNkDynPos.value[d.index].set(d.position.x, d.position.y, d.position.z, d.radius);
        uniforms.uNkDynCol.value[d.index].set(d.color.r, d.color.g, d.color.b).multiplyScalar(d.intensity * UNIT);
      }
      void camera; void shadowsOn;
    },
  };
  rebuild();
  return api;
}
