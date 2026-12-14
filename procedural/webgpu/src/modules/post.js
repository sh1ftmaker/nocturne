// WebGPU Post-Processing pipeline (Three.js 0.175.0 THREE.PostProcessing + three/tsl)
// Preserves Nocturne's rich, moody, crisp nocturnal exposure, HDR bloom, and optional GTAO.
import * as THREE from 'three';
import {
  pass, mrt, output, normalView,
  float, vec3, vec4, dot, mix, smoothstep, uniform,
} from 'three/tsl';
import { GRID } from '../core/lighting.js';
import { shared as water } from '../water/shared.js';
import { isTouch } from '../core/touch.js';
import { bakedUniforms } from '../light/baked.js';
import { CARE } from '../core/phone.js';
import { castUniforms } from '../people/cast.js';

const QUALITY = {
  high: { ratio: 2, samples: 4, lights: 16, ssr: 28, grow: 1.26, shadow: 4096, bloom: 6, ao: 0.75, aoSize: 2, air: 10, taps: 2, label: 'High' },
  medium: { ratio: 1.25, samples: 4, lights: 8, ssr: 16, grow: 1.46, shadow: 4096, bloom: 6, ao: 0.65, aoSize: 3, air: 7, haze: true, taps: 2, label: 'Medium' },
  low: { ratio: 1, samples: 0, lights: 6, ssr: 0, grow: 1.5, shadow: 2048, bloom: 5, ao: 0, air: 5, haze: true, taps: 1, label: 'Low' },
};
const DEFAULT = 'medium';
const TOUCH_DEFAULT = 'low';
const TOUCH_RATIO = CARE ? { low: 1, medium: 1, high: 1.25 } : { low: 1.5, medium: 1.5, high: 2 };
const PARK = { x0: GRID.x0, z0: GRID.z0, w: GRID.w * GRID.cell, h: GRID.h * GRID.cell };

// Nocturne's crisp moody night exposure & HDR bloom defaults
const BASE_EXPOSURE = 1.02;
const BLOOM_THRESHOLD = 1.05;
const BLOOM_STRENGTH = 0.32;
const BLOOM_RADIUS = 0.48;
const NIGHT_FOG_COLOR = 0x160f2a;
const NIGHT_FOG_DENSITY = 0.0038;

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
const downUniforms = { tMap: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 0 }, uKnee: { value: new THREE.Vector2(0.25, 1.6) } };
const upUniforms = { tMap: { value: null }, tBase: { value: null }, uTexel: { value: new THREE.Vector2() }, uScatter: { value: 0.62 } };
const finalUniforms = {
  tColor: { value: null }, tBloom: { value: null }, uLook: { value: new THREE.Vector3(BASE_EXPOSURE, BLOOM_STRENGTH, 0.55) },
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
let sanitizedOnce = false;

const graphics = { gtao: true, charSsgi: false };
const uAoStrength = uniform(0.65);

// Optional TSL display addons loaded safely via dynamic import
let bloomFn = null;
let aoFn = null;
let postProcessing = null;
let scenePass = null;
let bloomNode = null;
let aoNode = null;
let pipelineReady = false;
let pipelineError = false;

async function loadAddons() {
  try {
    const mod = await import('three/addons/tsl/display/BloomNode.js');
    bloomFn = mod.bloom || null;
  } catch (e) {
    console.warn('[post] BloomNode addon unavailable, falling back to direct scenePass:', e);
  }
  try {
    const mod = await import('three/addons/tsl/display/GTAONode.js');
    aoFn = mod.ao || null;
  } catch (e) {
    console.warn('[post] GTAONode addon unavailable, continuing without GTAO:', e);
  }
}

function applyExposure() {
  if (!ctxRef?.renderer) return;
  const eff = Math.max(0.05, baseExposure * (1 - dim));
  ctxRef.renderer.toneMapping = THREE.ACESFilmicToneMapping;
  ctxRef.renderer.toneMappingExposure = eff;
}

function applyBloomParams() {
  if (!bloomNode) return;
  const q = QUALITY[level] || QUALITY.medium;
  const tierMul = level === 'low' ? 0.78 : level === 'high' ? 1.0 : 0.94;
  if (bloomNode.threshold) bloomNode.threshold.value = BLOOM_THRESHOLD;
  if (bloomNode.strength) bloomNode.strength.value = BLOOM_STRENGTH * tierMul;
  if (bloomNode.radius) bloomNode.radius.value = BLOOM_RADIUS;
  uAoStrength.value = (graphics.gtao && q.ao > 0) ? q.ao : 0;
}

function buildPipeline() {
  if (!ctxRef) return;
  const { renderer, scene, camera } = ctxRef;
  pipelineReady = false;
  pipelineError = false;
  bloomNode = null;
  aoNode = null;
  if (new URLSearchParams(location.search).has('nopost')) {
    postProcessing = null;
    return;
  }

  try {
    postProcessing = new THREE.PostProcessing(renderer);
    scenePass = pass(scene, camera);

    const q = QUALITY[level] || QUALITY.medium;
    const useAo = false; // MRT normalView fails on Points/Line meshes without normal attribute in r175 WebGPU
    if (useAo) {
      try {
        scenePass.setMRT(mrt({ output, normal: normalView }));
      } catch (e) {
        console.warn('[post] MRT setup failed, disabling GTAO:', e);
      }
    }

    const scenePassColor = scenePass.getTextureNode('output');
    let composed = scenePassColor;

    if (useAo) {
      try {
        const scenePassDepth = scenePass.getTextureNode('depth');
        const scenePassNormal = scenePass.getTextureNode('normal');
        aoNode = aoFn(scenePassDepth, scenePassNormal, camera);
        if (aoNode.resolutionScale !== undefined) aoNode.resolutionScale = 0.5;
        if (aoNode.radius) aoNode.radius.value = 1.4;
        if (aoNode.distanceExponent) aoNode.distanceExponent.value = 1.5;
        if (aoNode.scale) aoNode.scale.value = 1.0;

        // Protect emissive neon/bulbs/windows from AO darkening
        const lum = dot(scenePassColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        const aoTex = aoNode.getTextureNode ? aoNode.getTextureNode().r : aoNode.r;
        const aoFactor = mix(aoTex, float(1.0), smoothstep(0.45, 1.2, lum));
        composed = vec4(scenePassColor.rgb.mul(mix(float(1.0), aoFactor, uAoStrength)), scenePassColor.a);
      } catch (e) {
        console.warn('[post] GTAO node construction failed, falling back to bloom-only:', e);
        aoNode = null;
        composed = scenePassColor;
      }
    }

    if (!bare && bloomFn && !new URLSearchParams(location.search).has('nobloom')) {
      try {
        bloomNode = bloomFn(scenePassColor, BLOOM_STRENGTH, BLOOM_RADIUS, BLOOM_THRESHOLD);
        composed = composed.add(bloomNode);
      } catch (e) {
        console.warn('[post] Bloom node construction failed, using raw scenePass:', e);
        bloomNode = null;
      }
    }

    postProcessing.outputNode = composed;
    applyBloomParams();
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
  resolveUniforms.uAo.value = graphics.gtao ? (q.ao || 0.65) : 0;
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
    const q = QUALITY[level] || QUALITY.medium;
    resolveUniforms.uAo.value = graphics.gtao ? (q.ao || 0.65) : 0;
    resolveUniforms.uCharSsgi.value = graphics.charSsgi ? 1 : 0;
    buildPipeline();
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
  if (!sanitizedOnce) {
    sanitizedOnce = true;
    ctxRef.engine?.sanitizeScene?.();
  }
  applyExposure();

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

// Gentle eye-adaptation stub (keeps Nocturne's exposure stable & moody without overexposing)
const EYE = { base: BASE_EXPOSURE, pivot: 0.45, power: 0.15, min: 0.88, max: 1.08 };
let eye = BASE_EXPOSURE;

function expose(dt) {
  const b = ctxRef?.lights?.baked;
  if (!b?.glow) {
    finalUniforms.uLook.value.x = baseExposure * (1 - dim);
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
        sanitizedOnce = true;
        if (ctx.renderer.compileAsync) {
          try { await ctx.renderer.compileAsync(ctx.scene, ctx.camera); } catch (e) { console.warn('[post] compileAsync:', e); }
        }
      },
      resize: build,
      render,
      get exposure() { return baseExposure; },
      set exposure(v) {
        const n = Number(v);
        if (Number.isFinite(n) && n > 0) { baseExposure = n; applyExposure(); }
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
