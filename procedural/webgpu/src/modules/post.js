// WebGPU Post-Processing pipeline (Three.js 0.175.0 THREE.PostProcessing + three/tsl)
// Matches WebGL2 Golden Checkpoint's rich, crisp, moody nocturnal exposure, HDR bloom,
// depth-only TSL screen-space AO (zero MRT normalView failures, zero horizontal bands),
// and subtle nocturnal vignette & per-land twilight color grade.
import * as THREE from 'three';
import {
  pass, Fn,
  float, vec2, vec3, vec4,
  dot, mix, smoothstep, clamp, max, abs, sin, cos, fract,
  uniform, screenUV, screenCoordinate, perspectiveDepthToViewZ,
} from 'three/tsl';
import { GRID } from '../core/lighting.js';
import { shared as water } from '../water/shared.js';
import { isTouch } from '../core/touch.js';
import { bakedUniforms } from '../light/baked.js';
import { CARE } from '../core/phone.js';
import { castUniforms } from '../people/cast.js';

const QUALITY = {
  high: { ratio: 2, samples: 4, lights: 16, ssr: 28, grow: 1.26, shadow: 4096, bloom: 6, ao: 0.85, aoSize: 2, air: 10, taps: 2, label: 'High' },
  medium: { ratio: 1.25, samples: 4, lights: 8, ssr: 16, grow: 1.46, shadow: 4096, bloom: 6, ao: 0.78, aoSize: 3, air: 7, haze: true, taps: 2, label: 'Medium' },
  low: { ratio: 1, samples: 0, lights: 6, ssr: 0, grow: 1.5, shadow: 2048, bloom: 5, ao: 0, air: 5, haze: true, taps: 1, label: 'Low' },
};
const DEFAULT = 'medium';
const TOUCH_DEFAULT = 'low';
const TOUCH_RATIO = CARE ? { low: 1, medium: 1, high: 1.25 } : { low: 1.5, medium: 1.5, high: 2 };
const PARK = { x0: GRID.x0, z0: GRID.z0, w: GRID.w * GRID.cell, h: GRID.h * GRID.cell };

// Calibrated nocturnal exposure & HDR bloom (keeps warm shop windows rich amber; crisp neon/lamp halos)
const BASE_EXPOSURE = 0.90;
const BLOOM_THRESHOLD = 1.35;
const BLOOM_STRENGTH = 0.24;
const BLOOM_RADIUS = 0.40;
const NIGHT_FOG_COLOR = 0x160f2a;
const NIGHT_FOG_DENSITY = 0.0036;

const black = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
black.needsUpdate = true;
const white = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1);
white.needsUpdate = true;

// Compatibility uniform bags read/written by light/index.js, core/floats.js, light/modes.js, etc.
const resolveUniforms = {
  tColor: { value: null }, tDepth: { value: null }, tWet: { value: black }, tAmb: { value: black }, tNoise: { value: black },
  uProjInv: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() }, uViewProj: { value: new THREE.Matrix4() },
  uCamPos: { value: new THREE.Vector3() }, uNearFar: { value: new THREE.Vector2(0.1, 1400) },
  uPark: { value: new THREE.Vector4(PARK.x0, PARK.z0, 1 / PARK.w, 1 / PARK.h) },
  uFog: { value: new THREE.Vector4(0.0034, 0.05, 0.3, 1) },
  uFogColor: { value: new THREE.Color(0.075, 0.035, 0.16) },
  tLand: { value: white }, uSea: { value: new THREE.Vector4(0, -4, 3, 0.4) }, uSeaColor: { value: new THREE.Color(0.2, 0.14, 0.34) },
  uBounds: { value: new THREE.Vector4(-190, 194, -174, 176) },
  uNkVol: bakedUniforms.uNkVol, uNkVol0: bakedUniforms.uNkVol0, uNkVol1: bakedUniforms.uNkVol1,
  ...castUniforms,
  uAir: { value: new THREE.Vector2(0, 0.0007) }, tAo: { value: white }, uAo: { value: 0 }, tHaze: { value: black }, uHaze: { value: 0 },
  tSsgi: { value: black }, uCharSsgi: { value: 0 },
  uSsr: { value: new THREE.Vector3(16, 1.4, 1) }, uTime: { value: 0 },
  tWNoise: water.tWNoise, tWRipple: water.tWRipple, uWRipple: water.uWRipple, uWTime: water.uWTime,
};
const downUniforms = { tMap: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 0 }, uKnee: { value: new THREE.Vector2(0.85, 2.4) } };
const upUniforms = { tMap: { value: null }, tBase: { value: null }, uTexel: { value: new THREE.Vector2() }, uScatter: { value: 0.62 } };
const finalUniforms = {
  tColor: { value: null }, tBloom: { value: null }, uLook: { value: new THREE.Vector3(BASE_EXPOSURE, 0.4, 0.48) },
  uLift: { value: new THREE.Vector3(0, 0, 0) }, uGain: { value: new THREE.Vector3(1, 1, 1) }, uGrade: { value: new THREE.Vector4(1, 1, 0, 0) },
};

let ctxRef = null;
let level = DEFAULT;
let scale = 1;
let width = 1, height = 1;
let bare = false;
let adaptive = true;
let dim = 0;
let baseExposure = BASE_EXPOSURE;

const graphics = { gtao: true, charSsgi: false };

// Live TSL uniforms for depth-only GTAO and nocturnal color grade
const uAoStrength = uniform(0.78);
const uNear = uniform(0.2);
const uFar = uniform(1400.0);
const uProjScale = uniform(1.0);
const uAspect = uniform(1.0);
const uTexel = uniform(new THREE.Vector2(1 / 1280, 1 / 720));
const uGradeGain = uniform(new THREE.Vector3(1, 1, 1));
const uGradeSat = uniform(1.0);

// Optional TSL BloomNode addon loaded safely via dynamic import
let bloomFn = null;
let postProcessing = null;
let scenePass = null;
let bloomNode = null;
let pipelineReady = false;
let pipelineError = false;

async function loadAddons() {
  try {
    const mod = await import('three/addons/tsl/display/BloomNode.js');
    bloomFn = mod.bloom || null;
  } catch (e) {
    console.warn('[post] BloomNode addon unavailable, falling back to direct scenePass:', e);
  }
}

function effectiveAoStrength() {
  const qp = typeof location !== 'undefined' ? new URLSearchParams(location.search) : null;
  if (qp?.has('nogtao') || qp?.get('gtao') === '0') return 0;
  if (!graphics.gtao) return 0;
  const q = QUALITY[level] || QUALITY.medium;
  return q.ao > 0 ? q.ao : 0.72;
}

function applyExposure() {
  if (!ctxRef?.renderer) return;
  const eff = Math.max(0.05, eye * (1 - dim));
  ctxRef.renderer.toneMapping = THREE.ACESFilmicToneMapping;
  ctxRef.renderer.toneMappingExposure = eff;
}

function applyBloomAndAoParams() {
  const aoVal = effectiveAoStrength();
  uAoStrength.value = aoVal;
  resolveUniforms.uAo.value = aoVal;

  if (!bloomNode) return;
  const tierMul = level === 'low' ? 0.80 : level === 'high' ? 1.0 : 0.94;
  // Gently respect per-land bloom factor written by light/index.js (default 0.4 -> 1.0x, cyber 0.5 -> 1.25x)
  const landBloom = Math.max(0.75, Math.min(1.28, (finalUniforms.uLook.value.y || 0.4) / 0.4));
  if (bloomNode.threshold) bloomNode.threshold.value = BLOOM_THRESHOLD;
  if (bloomNode.strength) bloomNode.strength.value = BLOOM_STRENGTH * tierMul * landBloom;
  if (bloomNode.radius) bloomNode.radius.value = BLOOM_RADIUS;
}

function syncCameraAndGradeUniforms(camera) {
  if (camera) {
    uNear.value = camera.near || 0.2;
    uFar.value = camera.far || 1400.0;
    uProjScale.value = (camera.projectionMatrix?.elements?.[5] || 1.732) * 0.5;
  }
  uAspect.value = height / Math.max(1, width);
  uTexel.value.set(1 / Math.max(1, width), 1 / Math.max(1, height));
  uGradeGain.value.copy(finalUniforms.uGain.value);
  uGradeSat.value = Math.max(0.75, Math.min(1.30, finalUniforms.uGrade.value.x || 1.0));
}

// Fast depth-only TSL Screen-Space AO (8-tap symmetric-pair rotated spiral).
// - Zero MRT normalView dependency (never fails on Points/Line/Sprite meshes without normals).
// - 100% uniform control flow (WGSL / iOS WebKit Metal safe).
// - Symmetric opposite pairs cancel linear depth slope on flat roads & walls -> zero horizontal bands.
// - Smooth range falloff prevents dark halos around foreground silhouettes & sky edges.
function createDepthAoNode(scenePassDepth) {
  return Fn(() => {
    const uv0 = screenUV;
    const d0 = scenePassDepth.sample(uv0).r;
    const z0 = perspectiveDepthToViewZ(d0, uNear, uFar).negate();

    // Interleaved Gradient Noise (Jimenez 2014) for clean per-pixel spiral rotation
    const ign = fract(
      float(52.9829189).mul(
        fract(dot(screenCoordinate.xy, vec2(0.06711056, 0.00583715)))
      )
    );
    const baseAngle = ign.mul(float(3.14159265));

    const R = float(1.65);
    const uvR = clamp(
      uProjScale.mul(R).div(max(z0, float(0.35))),
      uTexel.y.mul(float(2.5)),
      float(0.055)
    );
    // Distance-scaled grazing-angle bias eliminates 24-bit depth quantization stripes on distant roads
    const bias = max(float(0.03), z0.mul(float(0.008)));
    const invRange = float(1.0).div(R.mul(float(0.42)));

    let occSum = float(0.0);
    const ringScales = [0.30, 0.54, 0.77, 1.0];
    for (let k = 0; k < 4; k++) {
      const ang = baseAngle.add(float(k * 0.78539816));
      const dir = vec2(cos(ang).mul(uAspect), sin(ang)).mul(uvR.mul(float(ringScales[k])));

      const uv1 = clamp(uv0.add(dir), vec2(0.001, 0.001), vec2(0.999, 0.999));
      const uv2 = clamp(uv0.sub(dir), vec2(0.001, 0.001), vec2(0.999, 0.999));

      const z1 = perspectiveDepthToViewZ(scenePassDepth.sample(uv1).r, uNear, uFar).negate();
      const z2 = perspectiveDepthToViewZ(scenePassDepth.sample(uv2).r, uNear, uFar).negate();

      const dz1 = z0.sub(z1);
      const dz2 = z0.sub(z2);

      const w1 = smoothstep(R.mul(float(1.45)), R.mul(float(0.25)), abs(dz1));
      const w2 = smoothstep(R.mul(float(1.45)), R.mul(float(0.25)), abs(dz2));

      const pairDelta = dz1.add(dz2).mul(float(0.5));
      const pairOcc = clamp(pairDelta.sub(bias).mul(invRange), float(0.0), float(1.0)).mul(w1).mul(w2);
      occSum = occSum.add(pairOcc);
    }

    const rawAo = clamp(float(1.0).sub(occSum.mul(float(0.32))), float(0.32), float(1.0));
    const distFade = smoothstep(float(42.0), float(64.0), z0);
    const skyFade = smoothstep(float(0.9995), float(0.9999), d0);
    return mix(rawAo, float(1.0), max(distFade, skyFade));
  });
}

// Subtle nocturnal vignette + twilight color grade in linear HDR before ACESFilmicToneMapping
const applyNocturnalGrade = Fn(([colNode]) => {
  const q = screenUV.sub(vec2(0.5, 0.5));
  const vig = clamp(float(1.0).sub(dot(q, q).mul(float(0.48))), float(0.70), float(1.0));
  const base = max(colNode.rgb, vec3(0.0)).mul(vig);
  const l = dot(base, vec3(0.2126, 0.7152, 0.0722));
  const satCol = mix(vec3(l), base, uGradeSat.mul(float(1.08)));
  const violetShadow = vec3(0.0035, 0.001, 0.0085).mul(float(1.0).sub(smoothstep(float(0.0), float(0.16), l)));
  const warmHi = mix(vec3(1.0, 1.0, 1.0), vec3(1.03, 0.995, 0.955), smoothstep(float(0.35), float(1.2), l));
  return vec4(max(satCol.mul(uGradeGain).mul(warmHi).add(violetShadow), vec3(0.0)), colNode.a);
});

function buildPipeline() {
  if (!ctxRef) return;
  const { renderer, scene, camera } = ctxRef;
  pipelineReady = false;
  pipelineError = false;
  bloomNode = null;
  const qp = typeof location !== 'undefined' ? new URLSearchParams(location.search) : null;
  if (qp?.has('nopost')) {
    postProcessing = null;
    return;
  }

  try {
    postProcessing = new THREE.PostProcessing(renderer);
    scenePass = pass(scene, camera);

    const scenePassColor = scenePass.getTextureNode('output');
    let composed = scenePassColor;

    // Depth-only TSL screen-space AO (no MRT normalView)
    if (!bare) {
      try {
        const scenePassDepth = scenePass.getTextureNode('depth');
        const depthAo = createDepthAoNode(scenePassDepth)();
        // Protect bright emissives (neon, bulbs, lit windows) from AO darkening
        const lum = dot(scenePassColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        const aoFactor = mix(depthAo, float(1.0), smoothstep(float(0.45), float(1.2), lum));
        composed = vec4(scenePassColor.rgb.mul(mix(float(1.0), aoFactor, uAoStrength)), scenePassColor.a);
      } catch (e) {
        console.warn('[post] Depth-only TSL AO construction failed, continuing without AO:', e);
        composed = scenePassColor;
      }
    }

    if (!bare && bloomFn && !qp?.has('nobloom')) {
      try {
        bloomNode = bloomFn(scenePassColor, BLOOM_STRENGTH, BLOOM_RADIUS, BLOOM_THRESHOLD);
        composed = composed.add(bloomNode);
      } catch (e) {
        console.warn('[post] Bloom node construction failed, using raw scenePass:', e);
        bloomNode = null;
      }
    }

    if (!bare) {
      composed = applyNocturnalGrade(composed);
    }

    postProcessing.outputNode = composed;
    syncCameraAndGradeUniforms(camera);
    applyBloomAndAoParams();
    pipelineReady = true;
  } catch (e) {
    console.warn('[post] PostProcessing initialization failed, using direct renderer.render:', e);
    postProcessing = null;
    pipelineReady = false;
    pipelineError = true;
  }
}

function build() {
  if (!ctxRef) return;
  const { renderer, scene } = ctxRef;
  const q = QUALITY[level] || QUALITY.medium;
  const maxRatio = isTouch() ? TOUCH_RATIO[level] : q.ratio;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, maxRatio * scale));
  renderer.setSize(window.innerWidth, window.innerHeight);

  const size = renderer.getDrawingBufferSize(new THREE.Vector2());
  width = Math.max(2, Math.round(size.x));
  height = Math.max(2, Math.round(size.y));

  applyExposure();
  if (!scene.fog) {
    scene.fog = new THREE.FogExp2(NIGHT_FOG_COLOR, NIGHT_FOG_DENSITY);
  }
  resolveUniforms.uAir.value.x = q.air;
  resolveUniforms.uAo.value = effectiveAoStrength();
  resolveUniforms.uSsr.value.set(q.ssr, q.grow, 1);
  if (bakedUniforms.uNkBake.value.x) bakedUniforms.uNkBake.value.x = q.taps;
  else bakedUniforms.uNkBake.want = q.taps;

  ctxRef.lights?.setQuality?.({ perPixel: q.lights, shadowSize: q.shadow });
  buildPipeline();
}

function setGraphics({ gtao, charSsgi } = {}) {
  let changed = false;
  if (typeof gtao === 'boolean' && graphics.gtao !== gtao) { graphics.gtao = gtao; changed = true; }
  if (typeof charSsgi === 'boolean' && graphics.charSsgi !== charSsgi) { graphics.charSsgi = charSsgi; changed = true; }
  if (changed && ctxRef) {
    resolveUniforms.uCharSsgi.value = graphics.charSsgi ? 1 : 0;
    applyBloomAndAoParams();
  }
  return { ...graphics };
}

function setQuality(next) {
  if (!QUALITY[next]) return;
  level = next;
  scale = 1;
  ctxRef?.state?.set?.('quality2', level);
  build();
}

function bakeWet() {
  // No-op on WebGPU: WebGL2 top-down wet mask ShaderMaterial pass is bypassed.
}

function render() {
  if (!ctxRef) return;
  const { renderer, scene, camera } = ctxRef;
  ctxRef.engine?.sanitizeScene?.();
  applyExposure();
  syncCameraAndGradeUniforms(camera);
  applyBloomAndAoParams();

  if (pipelineReady && postProcessing && !pipelineError) {
    try {
      postProcessing.render();
      return;
    } catch (e) {
      console.warn('[post] postProcessing.render() failed, falling back to direct render:', e);
      pipelineError = true;
    }
  }
  renderer.render(scene, camera);
}

// Gentle eye-adaptation (keeps Nocturne's exposure stable & moody without overexposing shop windows)
const EYE = { base: BASE_EXPOSURE, pivot: 0.45, power: 0.18, min: 0.78, max: 0.98 };
let eye = BASE_EXPOSURE;

function expose(dt) {
  const b = ctxRef?.lights?.baked;
  if (!b?.glow) {
    eye = baseExposure;
    finalUniforms.uLook.value.x = eye * (1 - dim);
    return;
  }
  const want = Math.min(EYE.max, Math.max(EYE.min, baseExposure));
  eye = eye + (want - eye) * (1 - Math.exp(-dt * 1.6));
  finalUniforms.uLook.value.x = eye * (1 - dim);
}

export default {
  id: 'post',
  async init(ctx) {
    ctxRef = ctx;
    const first = isTouch() ? TOUCH_DEFAULT : DEFAULT;
    const saved = ctx.state.get('quality2', first);
    level = QUALITY[saved] ? saved : first;

    await loadAddons();
    ctx.engine?.sanitizeScene?.();
    build();

    ctx.engine.render = render;
    ctx.engine.onResize(() => build());

    ctx.post = {
      setQuality,
      get quality() { return level; },
      setGraphics,
      get graphics() { return { ...graphics }; },
      get gpuMs() { return 0; },
      get scale() { return scale; },
      set scale(v) {
        const clamped = Math.max(0.5, Math.min(1, Number(v) || 1));
        if (clamped !== scale) { scale = clamped; build(); }
      },
      async warm() {
        ctx.engine?.sanitizeScene?.();
        if (ctx.renderer.compileAsync) {
          try { await ctx.renderer.compileAsync(ctx.scene, ctx.camera); } catch (e) { console.warn('[post] compileAsync:', e); }
        }
      },
      resize: build,
      render,
      get exposure() { return baseExposure; },
      set exposure(v) {
        const n = Number(v);
        if (Number.isFinite(n) && n > 0) { baseExposure = n; eye = n; applyExposure(); }
      },
      get grade() { return finalUniforms.uGrade.value; },
      set bare(v) {
        const next = !!v;
        if (next !== bare) { bare = next; buildPipeline(); }
      },
      get size() { return [width, height]; },
      uniforms: { resolve: resolveUniforms, final: finalUniforms, up: upUniforms, down: downUniforms },
      bakeWet,
      get dim() { return dim; },
      set dim(v) { dim = Math.max(0, Math.min(1, Number(v) || 0)); applyExposure(); },
      EYE,
      get eye() { return eye; },
      presets: QUALITY,
      set adaptive(v) { adaptive = !!v; },
      get adaptive() { return adaptive; },
    };
    ctx.lights?.onStatic?.(() => {
      ctx.engine?.sanitizeScene?.();
      bakeWet();
    });
  },
  update(dt) {
    expose(Math.min(0.1, dt || 0));
  },
};
