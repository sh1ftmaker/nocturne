// NOCTURNE WebGPU + TSL lighting engine.
//
// 1. Storage-Buffer Light Grid (0 texture units!): packs up to 256 brightest park lamps + 4 dynamic lights
//    into read-only GPU storage buffers (`posRad`, `colInt`) read directly by TSL `applyNocturneLightNode(mat)`.
// 2. Moody nocturnal rig: HemisphereLight(0x524585, 0x1a1428, 0.72), moon DirectionalLight(0xa8b8f0, 0.65)
//    with 2048x2048 soft shadow map covering [-110, 110], and procedural twilight PMREM environment map
//    (environmentIntensity = 0.55) so wet cobblestones reflect the night sky & warm lamps.
// 3. Baked light integration (`light/baked.js`) driving TSL `uBakedGi` for live Graphics Mixer toggling.
import * as THREE from 'three';
import {
  Fn, Loop, If, uniform, float, int, vec3, color, texture, storage,
  positionWorld, normalWorld, cameraPosition,
  mix, clamp, smoothstep, dot, max, pow, normalize, select,
} from 'three/tsl';
import { each } from './slices.js';
import { isTouch } from './touch.js';
import { bakedLight, bakedUniforms, uBakedGi } from '../light/baked.js';
import { capsuleUniforms, createCapsuleShadows } from '../light/capsuleShadows.js';
import { buildGrid } from '../light/lampgrid.js';
import { pool } from './pool.js';

export const MOON_DIR = new THREE.Vector3(0.34, 0.46, -0.82).normalize();

// three space: x east, z south. Covers the park wall, the castle hill and a margin.
export const GRID = { x0: -272, z0: -292, cell: 4, w: 137, h: 137 };
const MAX_STATIC_LIGHTS = 256;
const DYNAMIC = 4;
const MAX_TOTAL_LIGHTS = MAX_STATIC_LIGHTS + DYNAMIC;
const UNIT = 62;

export const CUT = isTouch() ? 67 : 0;

// Kept for backwards compatibility with legacy callers (e.g. water/glow.js, light/index.js)
export const extras = { pars: '', body: '', uniforms: {} };

const uniforms = {
  ...bakedUniforms,
  ...capsuleUniforms,
  uNkCells: { value: null },
  uNkList: { value: null },
  uNkAmb: { value: null },
  uNkGrid: { value: new THREE.Vector4(GRID.x0, GRID.z0, 1 / GRID.cell, 12) },
  uNkChar: { value: new THREE.Vector4(1.15, 1.06, 1.02, 1) },
  uNkParams: { value: new THREE.Vector4(1, 0, 1, 0) },
  uNkDynPos: { value: Array.from({ length: DYNAMIC }, () => new THREE.Vector4(0, -100, 0, 1)) },
  uNkDynCol: { value: Array.from({ length: DYNAMIC }, () => new THREE.Vector3()) },
  uNkLand: { value: null },
  uNkTop: { value: null },
  uNkFill: { value: new THREE.Vector4(0, 0, 0, 0) },
  uNkTone: { value: new THREE.Vector4(1000, 2000, 0, 0) },
  uNkDusk: { value: new THREE.Vector3(0, 0, 0) },
  uNkFlood: { value: new THREE.Vector4(1, 0.76, 0.48, 0) },
  uNkFloodP: { value: new THREE.Vector4(-174, 44, 50, 0.3) },
};

// ------------------------------------------------------------------ GPU storage buffers (0 texture units)
const posRadArr = new Float32Array(MAX_TOTAL_LIGHTS * 4);
const colIntArr = new Float32Array(MAX_TOTAL_LIGHTS * 4);
const posRadAttr = new THREE.StorageBufferAttribute(posRadArr, 4);
const colIntAttr = new THREE.StorageBufferAttribute(colIntArr, 4);

const posRadBuf = storage(posRadAttr, 'vec4', MAX_TOTAL_LIGHTS);
const colIntBuf = storage(colIntAttr, 'vec4', MAX_TOTAL_LIGHTS);
if (typeof posRadBuf.toReadOnly === 'function') posRadBuf.toReadOnly();
if (typeof colIntBuf.toReadOnly === 'function') colIntBuf.toReadOnly();

const uLightCount = uniform(0, 'int');
const uGiTintLow = uniform(new THREE.Color(0x281c3a));
const uGiTintHigh = uniform(new THREE.Color(0x47301e));

// Windowed inverse-square TSL direct lighting + wet specular glint + subtle baked GI bounce
const computeNocturneLight = Fn(([albedo, rough]) => {
  const P = positionWorld;
  const N = normalize(normalWorld);
  const V = normalize(cameraPosition.sub(P));
  const up = smoothstep(float(0.25), float(0.9), N.y);
  // Floors take slightly less lamp intensity so pale paving under rows of lamps doesn't blow out
  const floorK = float(1.0).sub(float(0.28).mul(smoothstep(float(0.55), float(0.95), N.y)));

  const directDiff = vec3(0.0).toVar();
  const directSpec = vec3(0.0).toVar();

  // Subtle wet specular glint on upward-facing rough < 0.55 surfaces
  const smoothK = smoothstep(float(0.55), float(0.14), rough);
  const wetFactor = smoothK.mul(float(0.32).add(float(0.68).mul(up)));
  const shininess = mix(float(14.0), float(76.0), smoothK);

  Loop({ start: int(0), end: uLightCount, type: 'int', condition: '<' }, ({ i }) => {
    const pr = posRadBuf.element(i);
    const ci = colIntBuf.element(i);
    const diff = pr.xyz.sub(P);
    const d2 = dot(diff, diff);
    const r2 = pr.w.mul(pr.w);

    If(d2.lessThan(r2), () => {
      const ratio = d2.div(r2);
      const w = clamp(float(1.0).sub(ratio.mul(ratio)), float(0.0), float(1.0));
      const nkFalloff = w.mul(w).div(d2.add(float(2.0)));
      const L = normalize(diff);
      const ndl = dot(N, L);
      // Wrapped diffuse (subtle 0.14 wrap for rich nocturnal form)
      const wrapDiff = clamp(ndl.add(float(0.14)).div(float(1.14)), float(0.0), float(1.0));
      // Calibrated gain for moody, localized lantern & neon pools without washing out the night
      const rad = ci.rgb.mul(ci.w).mul(nkFalloff).mul(floorK).mul(float(30.0));
      directDiff.addAssign(rad.mul(wrapDiff));

      If(ndl.greaterThan(float(0.0)).and(wetFactor.greaterThan(float(0.01))), () => {
        const H = normalize(L.add(V));
        const ndh = max(dot(N, H), float(0.0));
        const spec = pow(ndh, shininess).mul(wetFactor).mul(float(0.30));
        directSpec.addAssign(rad.mul(spec));
      });
    });
  });

  // Lambertian diffuse + wet specular with soft highlight knee so clusters never clip to white
  const lambert = directDiff.mul(albedo).mul(float(0.3183));
  const lit = lambert.add(directSpec);
  const peak = max(lit.r, max(lit.g, lit.b));
  const knee = float(1.15);
  const over = peak.sub(knee);
  const rolled = select(
    peak.greaterThan(knee),
    lit.mul(knee.add(over.div(float(1.0).add(over.div(float(1.6))))).div(max(peak, float(1e-4)))),
    lit,
  );

  // Subtle baked GI warm bounce lift driven by uBakedGi (0 when off, ~0.20 moody, ~0.95 full)
  const giTint = mix(vec3(uGiTintLow), vec3(uGiTintHigh), up);
  const giBounce = albedo.mul(giTint).mul(uBakedGi).mul(float(0.28));

  return rolled.add(giBounce);
});

/**
 * Attach Nocturne's WebGPU storage-buffer lamp lighting + baked GI node to a NodeMaterial.
 * Preserves any existing emissive color/map/intensity/emissiveNode on the material.
 */
export function applyNocturneLightNode(mat, { albedoNode = null, roughnessNode = null } = {}) {
  if (!mat || !mat.isNodeMaterial || mat.userData?.nkLitNode) return mat;
  // Storage buffers require native WebGPU backend; skip storage loop on WebGL fallback or ?nolightnode=1
  const skipLightNode = typeof location !== 'undefined' && new URLSearchParams(location.search).has('nolightnode');
  if (skipLightNode || (typeof window !== 'undefined' && window.__nk?.renderer?.backend && !window.__nk.renderer.backend.isWebGPUBackend)) {
    mat.userData = { ...(mat.userData || {}), nkLitNode: true };
    return mat;
  }

  const albedo = albedoNode
    || (mat.colorNode ? mat.colorNode.rgb : null)
    || (mat.map ? texture(mat.map).rgb.mul(color(mat.color || 0xffffff)) : color(mat.color || 0xffffff));

  const rough = roughnessNode
    || mat.roughnessNode
    || float(mat.roughness ?? 0.7);

  const lampNode = computeNocturneLight(albedo, rough);

  let baseEmissive = null;
  if (mat.emissiveNode) {
    baseEmissive = mat.emissiveNode;
  } else if (mat.emissive && (mat.emissive.r > 0 || mat.emissive.g > 0 || mat.emissive.b > 0) && (mat.emissiveIntensity ?? 1) > 0) {
    const emInt = float(mat.emissiveIntensity ?? 1);
    baseEmissive = mat.emissiveMap
      ? texture(mat.emissiveMap).rgb.mul(color(mat.emissive)).mul(emInt)
      : color(mat.emissive).mul(emInt);
  }

  mat.emissiveNode = baseEmissive ? baseEmissive.add(lampNode) : lampNode;
  (mat.userData ||= {}).nkLitNode = true;
  mat.needsUpdate = true;
  return mat;
}

/**
 * WebGPU compatibility no-op for legacy modules (core/sway.js, light/emissive.js) that call chainCompile.
 */
export function chainCompile(material, _key, _edit) {
  return material;
}

// ------------------------------------------------------------------ procedural twilight PMREM
function buildTwilightEnv(renderer) {
  if (typeof document === 'undefined') return null;
  const w = 256, h = 128;
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const g = canvas.getContext('2d');

  // Deep nocturnal twilight vertical gradient
  const grad = g.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0.00, '#0a071a');
  grad.addColorStop(0.28, '#171133');
  grad.addColorStop(0.46, '#2a1d48');
  grad.addColorStop(0.52, '#3a254d');
  grad.addColorStop(0.58, '#1a1228');
  grad.addColorStop(1.00, '#0c0916');
  g.fillStyle = grad;
  g.fillRect(0, 0, w, h);

  // Subtle moonlight halo in upper sky
  const drawGlow = (cx, cy, r, rgba0, rgba1) => {
    const rg = g.createRadialGradient(cx, cy, 0, cx, cy, r);
    rg.addColorStop(0, rgba0);
    rg.addColorStop(1, rgba1);
    g.fillStyle = rg;
    g.fillRect(cx - r, cy - r, r * 2, r * 2);
  };
  drawGlow(w * 0.62, h * 0.24, 34, 'rgba(170, 190, 248, 0.55)', 'rgba(170, 190, 248, 0)');
  // Warm horizon lantern & neon reflections for wet cobblestones & brass
  drawGlow(w * 0.20, h * 0.50, 26, 'rgba(255, 184, 102, 0.42)', 'rgba(255, 184, 102, 0)');
  drawGlow(w * 0.48, h * 0.51, 22, 'rgba(255, 160, 88, 0.36)', 'rgba(255, 160, 88, 0)');
  drawGlow(w * 0.78, h * 0.49, 24, 'rgba(255, 92, 168, 0.30)', 'rgba(255, 92, 168, 0)');
  drawGlow(w * 0.88, h * 0.52, 20, 'rgba(63, 226, 255, 0.28)', 'rgba(63, 226, 255, 0)');

  const raw = new THREE.CanvasTexture(canvas);
  raw.mapping = THREE.EquirectangularReflectionMapping;
  raw.colorSpace = THREE.SRGBColorSpace;
  raw.needsUpdate = true;

  try {
    if (renderer && typeof THREE.PMREMGenerator === 'function') {
      const pmrem = new THREE.PMREMGenerator(renderer);
      const rt = pmrem.fromEquirectangular(raw);
      pmrem.dispose();
      raw.dispose();
      return rt.texture;
    }
  } catch (e) {
    console.warn('[lighting] PMREM fallback to equirectangular env:', e?.message || e);
  }
  return raw;
}

// ------------------------------------------------------------------ the system
const luma = (c) => c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;

export function createLighting({ renderer, scene }) {
  const lights = [];
  const dyn = [];
  let dirty = true;
  let staticCountPacked = 0;

  if (!uniforms.uNkLand.value) {
    const none = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
    none.needsUpdate = true;
    uniforms.uNkLand.value = none;
    uniforms.uNkTop.value = none;
  }

  // Worker pool for baked.js (lamps.bin / volume.bin decompression)
  const jobs = pool(new URL('../light/bake.worker.js', import.meta.url), {
    size: 1,
    fallback: (m) => {
      if (m.do !== 'grid') throw new Error('no worker');
      return buildGrid(m.lamps, m.grid, m.per);
    },
  });
  const baked = bakedLight(renderer, jobs);

  // Pack top 256 brightest static lights + up to 4 dynamic lights into GPU storage buffers
  function packStaticLights() {
    dirty = false;
    const ranked = lights
      .filter((l) => l.power > 0.001 && l.radius > 0.05)
      .map((l) => ({ l, score: luma(l.color) * l.power * l.radius }))
      .sort((a, b) => b.score - a.score);

    const n = Math.min(MAX_STATIC_LIGHTS, ranked.length);
    for (let i = 0; i < n; i++) {
      const l = ranked[i].l;
      const o = i * 4;
      posRadArr[o] = l.x;
      posRadArr[o + 1] = l.y;
      posRadArr[o + 2] = l.z;
      posRadArr[o + 3] = l.radius;
      colIntArr[o] = l.color.r;
      colIntArr[o + 1] = l.color.g;
      colIntArr[o + 2] = l.color.b;
      colIntArr[o + 3] = l.power / UNIT;
    }
    staticCountPacked = n;
    packDynamicTail();
    api.stats = { total: lights.length, packed: n };
  }

  function packDynamicTail() {
    let total = staticCountPacked;
    for (let i = 0; i < dyn.length && total < MAX_TOTAL_LIGHTS; i++) {
      const d = dyn[i];
      if (!d || d.intensity <= 0.001 || d.radius <= 0.05) continue;
      const o = total * 4;
      posRadArr[o] = d.position.x;
      posRadArr[o + 1] = d.position.y;
      posRadArr[o + 2] = d.position.z;
      posRadArr[o + 3] = d.radius;
      colIntArr[o] = d.color.r;
      colIntArr[o + 1] = d.color.g;
      colIntArr[o + 2] = d.color.b;
      colIntArr[o + 3] = d.intensity;
      total++;
    }
    posRadAttr.needsUpdate = true;
    colIntAttr.needsUpdate = true;
    uLightCount.value = total;
  }

  // ---------------------------------------------------------------- moody nocturnal rig
  const hemi = new THREE.HemisphereLight(0x524585, 0x1a1428, 0.72);
  const moon = new THREE.DirectionalLight(0xa8b8f0, 0.65);
  moon.position.copy(MOON_DIR).multiplyScalar(220);
  moon.target.position.set(0, 0, 0);
  moon.castShadow = true;
  const sc = moon.shadow.camera;
  sc.left = -110;
  sc.right = 110;
  sc.top = 110;
  sc.bottom = -110;
  sc.near = 10;
  sc.far = 480;
  moon.shadow.mapSize.set(2048, 2048);
  moon.shadow.bias = -0.0004;
  moon.shadow.normalBias = 0.08;
  moon.shadow.radius = 2.0;

  // Kept for API compatibility with light/index.js
  const dusk = new THREE.DirectionalLight(0xff8a78, 0.25);
  dusk.position.set(-60, 30, 55);

  scene.add(hemi, moon, moon.target);

  // Procedural twilight PMREM environment map for wet street & metal reflections
  const env = buildTwilightEnv(renderer);
  if (env) {
    scene.environment = env;
    scene.environmentIntensity = 0.55;
  }

  if (renderer?.shadowMap) {
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  }

  // ---------------------------------------------------------------- static scenery scan
  const STATIC_ROOT = /^(zone_|buildings$|props$)/;
  const listeners = new Set();
  let scanTimer = 0, staticCount = -1, settle = 0, shadowsOn = true, scanning = null;

  function* scan() {
    let count = 0;
    const visit = (o, isStatic) => {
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
      return isStatic;
    };
    yield* each(scene, false, visit, 600);
    if (count !== staticCount) { staticCount = count; settle = 0.6; }
  }

  const capsuleShadows = createCapsuleShadows();

  const api = {
    uniforms,
    moon,
    hemi,
    dusk,
    env,
    GRID,
    stats: null,
    baked,
    capsuleShadows,
    attachNocturneLighting: applyNocturneLightNode,

    /** Replace all fixed lights at once and pack GPU storage buffers immediately. */
    setLights(list = []) {
      lights.length = 0;
      for (const item of list) {
        if (!item) continue;
        const pos = item.pos || item.position || item;
        const x = pos.x ?? pos[0] ?? item.x ?? 0;
        const y = pos.y ?? pos[1] ?? item.y ?? 0;
        const z = pos.z ?? pos[2] ?? item.z ?? 0;
        const col = item.color?.isColor ? item.color.clone() : new THREE.Color(item.color || '#ffc477');
        const power = item.power !== undefined ? item.power : (item.intensity ?? 1) * UNIT;
        const radius = item.radius ?? 14;
        lights.push({ x, y, z, color: col, power, radius });
      }
      packStaticLights();
    },

    /** Adjust nocturnal atmosphere / GI tinting without breaking moody contrast. */
    setAtmosphere({ hemiIntensity, moonIntensity, envIntensity, giLow, giHigh } = {}) {
      if (hemiIntensity !== undefined) hemi.intensity = hemiIntensity;
      if (moonIntensity !== undefined) moon.intensity = moonIntensity;
      if (envIntensity !== undefined) scene.environmentIntensity = envIntensity;
      if (giLow) uGiTintLow.value.set(giLow);
      if (giHigh) uGiTintHigh.value.set(giHigh);
    },

    /** Update a dynamic light slot directly by index (0..3). */
    setDynamic(index, pos, col, intensity = 0, radius = 12) {
      if (index < 0 || index >= DYNAMIC) return;
      while (dyn.length <= index) {
        dyn.push({ position: new THREE.Vector3(0, -100, 0), color: new THREE.Color('#ffffff'), intensity: 0, radius: 12, index: dyn.length });
      }
      const d = dyn[index];
      if (pos) d.position.set(pos.x ?? pos[0] ?? 0, pos.y ?? pos[1] ?? 0, pos.z ?? pos[2] ?? 0);
      if (col) d.color.set(col);
      d.intensity = intensity;
      d.radius = radius;
      packDynamicTail();
    },

    /** Add a fixed light. pos in three space; intensity ~1 is a street lantern. Returns a handle. */
    add({ pos, color: col = '#ffc477', intensity = 1, radius = 14 }) {
      const l = {
        x: pos.x ?? pos[0],
        y: pos.y ?? pos[1],
        z: pos.z ?? pos[2],
        color: col.isColor ? col.clone() : new THREE.Color(col),
        power: intensity * UNIT,
        radius,
      };
      lights.push(l);
      dirty = true;
      return {
        light: l,
        set({ intensity: nextInt, ...next }) {
          Object.assign(l, next);
          if (nextInt !== undefined) l.power = nextInt * UNIT;
          dirty = true;
        },
        remove() {
          const i = lights.indexOf(l);
          if (i >= 0) lights.splice(i, 1);
          dirty = true;
        },
      };
    },

    /** One of a few lights that may move or change every frame (no static sort needed). */
    dynamic({ color: col = '#ffffff', intensity = 0, radius = 12 } = {}) {
      if (dyn.length >= DYNAMIC) return null;
      const i = dyn.length;
      const d = { position: new THREE.Vector3(0, -100, 0), color: new THREE.Color(col), intensity, radius, index: i };
      dyn.push(d);
      return d;
    },

    /** Dominant lamp direction at a point on the ground (used by contact shadows). */
    from(x, y, z, out) {
      if (!staticCountPacked) return false;
      let sx = 0, sy = 0, sz = 0, all = 0;
      for (let i = 0; i < staticCountPacked; i++) {
        const o = i * 4;
        const dx = posRadArr[o] - x, dy = posRadArr[o + 1] - y, dz = posRadArr[o + 2] - z;
        const r = posRadArr[o + 3];
        const d2 = dx * dx + dy * dy + dz * dz, r2 = r * r;
        if (d2 >= r2) continue;
        const win = 1 - (d2 / r2) ** 2;
        const lum = (colIntArr[o] * 0.2126 + colIntArr[o + 1] * 0.7152 + colIntArr[o + 2] * 0.0722) * colIntArr[o + 3] * UNIT;
        const v = lum * win * win / (d2 + 2);
        const d = Math.sqrt(d2) + 1e-3;
        all += v;
        sx += (dx / d) * v;
        sy += (Math.max(0, dy) / d) * v;
        sz += (dz / d) * v;
      }
      const flat = Math.hypot(sx, sz);
      if (flat < 1e-4) return false;
      out.x = sx / flat;
      out.z = sz / flat;
      out.rise = sy / flat;
      out.share = flat / (all + 0.7);
      return true;
    },

    /** Dominant shadow-casting lamp position at a point on the ground. */
    lampAt(x, y, z, out) {
      if (!staticCountPacked) return false;
      let sx = 0, sy = 0, sz = 0, sw = 0, sv = 0, all = 0;
      for (let i = 0; i < staticCountPacked; i++) {
        const o = i * 4;
        const dx = posRadArr[o] - x, dy = posRadArr[o + 1] - y - 1, dz = posRadArr[o + 2] - z;
        const r = posRadArr[o + 3];
        const d2 = dx * dx + dy * dy + dz * dz, r2 = r * r;
        if (d2 >= r2) continue;
        const win = 1 - (d2 / r2) ** 2;
        const high = Math.min(1, Math.max(0, (dy - 0.2) / 1.2));
        const lum = (colIntArr[o] * 0.2126 + colIntArr[o + 1] * 0.7152 + colIntArr[o + 2] * 0.0722) * colIntArr[o + 3] * UNIT;
        const v = lum * win * win / (d2 + 2);
        all += v;
        const w = (v * high) ** 3;
        sx += posRadArr[o] * w;
        sy += posRadArr[o + 1] * w;
        sz += posRadArr[o + 2] * w;
        sv += v * high * w;
        sw += w;
      }
      if (sw < 1e-9) return false;
      out.x = sx / sw;
      out.y = sy / sw;
      out.z = sz / sw;
      out.dark = Math.min(0.72, 1.25 * (sv / sw / (all + 0.5)) ** 0.7);
      return true;
    },

    get count() { return lights.length; },
    get all() { return lights; },
    unit: UNIT,
    onStatic(fn) { listeners.add(fn); },
    refreshShadows() {
      moon.shadow.needsUpdate = true;
      if (renderer?.shadowMap) renderer.shadowMap.needsUpdate = true;
    },
    setQuality({ perPixel = 12, shadowSize = 2048, shadows = true } = {}) {
      uniforms.uNkGrid.value.w = Math.min(24, perPixel);
      shadowsOn = shadows;
      moon.castShadow = shadows;
      const sz = Math.min(shadowSize, 2048);
      if (moon.shadow.mapSize.x !== sz) {
        moon.shadow.mapSize.set(sz, sz);
        moon.shadow.map?.dispose();
        moon.shadow.map = null;
        api.refreshShadows();
      }
    },
    setCount() {},

    update(dt, camera, t = 0) {
      uniforms.uNkParams.value.y = t;
      uniforms.uNkDusk.value.set(dusk.color.r, dusk.color.g, dusk.color.b).multiplyScalar(dusk.visible ? dusk.intensity : 0);
      if ((scanTimer -= dt) <= 0) { scanTimer = 0.5; scanning ||= scan(); }
      if (scanning?.next().done) scanning = null;
      if (settle > 0 && (settle -= dt) <= 0) {
        api.refreshShadows();
        listeners.forEach((fn) => { try { fn(); } catch (e) { console.warn('[lighting] listener failed', e); } });
      }
      if (dirty) packStaticLights();
      if (dyn.length) {
        for (const d of dyn) {
          uniforms.uNkDynPos.value[d.index].set(d.position.x, d.position.y, d.position.z, d.radius);
          uniforms.uNkDynCol.value[d.index].set(d.color.r, d.color.g, d.color.b).multiplyScalar(d.intensity * UNIT);
        }
        packDynamicTail();
      }
      capsuleShadows.update(typeof window !== 'undefined' ? window.__nk : null);
      void camera;
      void shadowsOn;
    },
  };

  return api;
}
