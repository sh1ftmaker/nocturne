// WebGPU Post-Processing pipeline (Three.js 0.175.0 THREE.PostProcessing + three/tsl)
// Matches WebGL2 Golden Checkpoint's rich, crisp, moody nocturnal exposure, HDR bloom,
// depth-only TSL screen-space AO (zero MRT normalView failures, zero horizontal bands),
// and subtle nocturnal vignette & per-land twilight color grade.
import * as THREE from 'three';
import {
  pass, Fn, Loop,
  float, int, vec2, vec3, vec4,
  dot, cross, normalize, reflect, length, pow, exp, step, select,
  mix, smoothstep, clamp, max, min, abs, sin, cos, fract,
  dFdx, dFdy,
  uniform, screenUV, screenCoordinate, perspectiveDepthToViewZ,
} from 'three/tsl';
import { GRID, sampleVolumetricParkLight } from '../core/lighting.js';
import { SKY_MOON } from './sky.js';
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

const graphics = {
  gtao: true,
  gtaoStrength: 0.78,
  puddles: true,
  puddleStrength: 1.0,
  puddleCoverage: 0.42,
  ssgi: true,
  ssgiStrength: 0.45,
  fogScatter: true,
  fogScatterStrength: 0.55,
  volFog: true,
  volFogStrength: 0.60,
  godRays: true,
  godRaysStrength: 0.65,
  glare: false,
  glareStrength: 0.35,
  bloomStrength: BLOOM_STRENGTH,
  exposure: BASE_EXPOSURE,
  charSsgi: false,
};

// Live TSL uniforms for depth-only GTAO, discrete rain puddle SSR, SSGI, fog scatter, volumetric fog, god-rays, glare & grade
const uAoStrength = uniform(0.78);
const uPuddleStrength = uniform(1.0);
const uPuddleCoverage = uniform(0.42);
const uSsgiStrength = uniform(0.45);
const uFogScatter = uniform(0.55);
const uVolFogStrength = uniform(0.60);
const uGodRaysStrength = uniform(0.65);
const uGlareStrength = uniform(0.0);
const uTime = uniform(0.0);
const uMoonScreen = uniform(new THREE.Vector3(0.5, 0.25, 0.0));
const uNear = uniform(0.2);
const uFar = uniform(1400.0);
const uProjScale = uniform(1.0);
const uAspect = uniform(1.0);
const uTexel = uniform(new THREE.Vector2(1 / 1280, 1 / 720));
const uProjInv = uniform(new THREE.Matrix4());
const uCamWorld = uniform(new THREE.Matrix4());
const uViewProj = uniform(new THREE.Matrix4());
const uCamPos = uniform(new THREE.Vector3());
const uIsWebGPU = uniform(1.0);
const uGradeGain = uniform(new THREE.Vector3(1, 1, 1));
const uGradeSat = uniform(1.0);
const _viewProjMat = new THREE.Matrix4();
const _moonWorld = new THREE.Vector3();
const _moonClip = new THREE.Vector4();
const _camForward = new THREE.Vector3();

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
  return graphics.gtaoStrength;
}

function effectivePuddleStrength() {
  const qp = typeof location !== 'undefined' ? new URLSearchParams(location.search) : null;
  if (qp?.has('nossr') || qp?.get('ssr') === '0') return 0;
  if (!graphics.puddles) return 0;
  const q = QUALITY[level] || QUALITY.medium;
  if (q.ssr <= 0) return 0;
  return graphics.puddleStrength;
}

function effectiveSsgiStrength() {
  return graphics.ssgi ? graphics.ssgiStrength : 0;
}

function effectiveFogScatterStrength() {
  return graphics.fogScatter ? graphics.fogScatterStrength : 0;
}

function effectiveVolFogStrength() {
  const qp = typeof location !== 'undefined' ? new URLSearchParams(location.search) : null;
  if (qp?.has('novolfog') || qp?.get('volfog') === '0') return 0;
  return graphics.volFog ? graphics.volFogStrength : 0;
}

function effectiveGodRaysStrength() {
  const qp = typeof location !== 'undefined' ? new URLSearchParams(location.search) : null;
  if (qp?.has('nogodrays') || qp?.get('godrays') === '0') return 0;
  return graphics.godRays ? graphics.godRaysStrength : 0;
}

function effectiveGlareStrength() {
  return graphics.glare ? graphics.glareStrength : 0;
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

  const puddleVal = effectivePuddleStrength();
  uPuddleStrength.value = puddleVal;
  uPuddleCoverage.value = graphics.puddleCoverage;
  resolveUniforms.uSsr.value.z = puddleVal;

  uSsgiStrength.value = effectiveSsgiStrength();
  uFogScatter.value = effectiveFogScatterStrength();
  uVolFogStrength.value = effectiveVolFogStrength();
  uGodRaysStrength.value = effectiveGodRaysStrength();
  uGlareStrength.value = effectiveGlareStrength();

  if (!bloomNode) return;
  const tierMul = level === 'low' ? 0.80 : level === 'high' ? 1.0 : 0.94;
  // Gently respect per-land bloom factor written by light/index.js (default 0.4 -> 1.0x, cyber 0.5 -> 1.25x)
  const landBloom = Math.max(0.75, Math.min(1.28, (finalUniforms.uLook.value.y || 0.4) / 0.4));
  if (bloomNode.threshold) bloomNode.threshold.value = BLOOM_THRESHOLD;
  if (bloomNode.strength) bloomNode.strength.value = graphics.bloomStrength * tierMul * landBloom;
  if (bloomNode.radius) bloomNode.radius.value = BLOOM_RADIUS;
}

function syncCameraAndGradeUniforms(camera) {
  if (camera) {
    camera.updateMatrixWorld();
    uNear.value = camera.near || 0.2;
    uFar.value = camera.far || 1400.0;
    uProjScale.value = (camera.projectionMatrix?.elements?.[5] || 1.732) * 0.5;
    uProjInv.value.copy(camera.projectionMatrixInverse);
    uCamWorld.value.copy(camera.matrixWorld);
    _viewProjMat.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    uViewProj.value.copy(_viewProjMat);
    uCamPos.value.setFromMatrixPosition(camera.matrixWorld);
    uIsWebGPU.value = camera.coordinateSystem === THREE.WebGPUCoordinateSystem ? 1.0 : 0.0;
    resolveUniforms.uProjInv.value.copy(uProjInv.value);
    resolveUniforms.uCamWorld.value.copy(uCamWorld.value);
    resolveUniforms.uViewProj.value.copy(uViewProj.value);
    resolveUniforms.uCamPos.value.copy(uCamPos.value);

    // Project distant moon along SKY_MOON into top-down screenUV space + forward visibility factor
    camera.getWorldDirection(_camForward);
    _moonWorld.copy(uCamPos.value).addScaledVector(SKY_MOON, 500);
    _moonClip.set(_moonWorld.x, _moonWorld.y, _moonWorld.z, 1.0).applyMatrix4(_viewProjMat);
    const invW = Math.abs(_moonClip.w) > 1e-5 ? 1.0 / _moonClip.w : 1.0;
    const moonX = _moonClip.x * invW * 0.5 + 0.5;
    const moonY = 0.5 - _moonClip.y * invW * 0.5;
    const moonDot = _camForward.dot(SKY_MOON);
    const tVis = Math.max(0, Math.min(1, (moonDot - 0.05) / (0.35 - 0.05)));
    const moonVis = (_moonClip.w > 0 ? 1 : 0) * (tVis * tVis * (3 - 2 * tVis));
    uMoonScreen.value.set(moonX, moonY, moonVis);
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

// Discrete Rain Puddles + Damp Darker Halo Screen-Space Reflections (SSR).
// - 100% uniform control flow (unrolled branchless march; WGSL & iOS WebKit Metal safe).
// - Strictly discrete rain pools (pool = 0 outside puddles -> matte, textured cobblestones).
// - 10-20cm darker damp stone rim around each puddle (returned in .w).
// - Grounded by GTAO (aoFactor) so puddles under arches/benches/feet stay anchored.
function createWetSsrNode(scenePassColor, scenePassDepth, aoFactor, steps = 20) {
  return Fn(() => {
    const uv0 = screenUV;
    const d0 = scenePassDepth.sample(uv0).r;

    // Reconstruct view-space position P from depth + uProjInv (supports both WebGPU [0,1] and WebGL [-1,1] NDC Z)
    const ndcZ = mix(d0.mul(float(2.0)).sub(float(1.0)), d0, uIsWebGPU);
    const ndc0 = vec4(
      uv0.x.mul(float(2.0)).sub(float(1.0)),
      float(1.0).sub(uv0.y.mul(float(2.0))),
      ndcZ,
      float(1.0),
    );
    const viewH = uProjInv.mul(ndc0);
    const P = viewH.xyz.div(max(viewH.w, float(1e-5)));

    // Reconstruct camera-facing view-space normal N via screen-space derivatives
    const rawN = cross(dFdx(P), dFdy(P));
    const unitN = rawN.div(max(length(rawN), float(1e-6)));
    const N = select(dot(unitN, P.negate()).lessThan(float(0.0)), unitN.negate(), unitN);

    // Transform to world space
    const worldP = uCamWorld.mul(vec4(P, float(1.0))).xyz;
    const rawWorldN = uCamWorld.mul(vec4(N, float(0.0))).xyz;
    const worldN = rawWorldN.div(max(length(rawWorldN), float(1e-5)));

    // Restrict SSR to upward-facing wet ground surfaces (never buildings, characters, sky, or high roofs)
    const groundMask = smoothstep(float(0.76), float(0.92), worldN.y)
      .mul(smoothstep(float(8.0), float(2.5), worldP.y))
      .mul(step(d0, float(0.9999)));

    // 2-octave warped world-space puddle field (worldP.xz) + subtle cobble-joint break-up
    const warpX = worldP.x.mul(float(0.18)).add(sin(worldP.z.mul(float(0.15))).mul(float(1.15)));
    const warpZ = worldP.z.mul(float(0.18)).add(cos(worldP.x.mul(float(0.17))).mul(float(1.15)));
    const oct1 = sin(warpX.add(cos(warpZ.mul(float(0.9)))));
    const oct2 = cos(warpX.mul(float(2.05)).sub(warpZ.mul(float(1.75))).add(float(1.3)));
    const jointBreakup = sin(worldP.x.mul(float(5.2))).mul(cos(worldP.z.mul(float(5.2)))).mul(float(0.06));
    const puddleField = clamp(
      oct1.mul(float(0.58)).add(oct2.mul(float(0.42))).mul(float(0.5)).add(float(0.5)).add(jointBreakup),
      float(0.0),
      float(1.0),
    );

    // Discrete rain pools (0.0 outside puddles) + 10-20cm damp darker stone halo around each puddle
    const thresh = float(1.0).sub(uPuddleCoverage);
    const pool = smoothstep(thresh, thresh.add(float(0.14)), puddleField);
    const dampHalo = smoothstep(thresh.sub(float(0.13)), thresh, puddleField)
      .mul(float(1.0).sub(pool))
      .mul(groundMask);

    // Clean, flat puddle normal (zero sinusoidal wobble)
    const reflN = normalize(mix(worldN, vec3(0.0, 1.0, 0.0), smoothstep(float(0.84), float(0.95), worldN.y)));

    // Reflected ray in world space (slight upward bias prevents self-grazing hits)
    const viewVec = worldP.sub(uCamPos);
    const dist = length(viewVec);
    const viewDir = viewVec.div(max(dist, float(1e-4)));
    const rawR = reflect(viewDir, reflN);
    const R = normalize(vec3(rawR.x, max(rawR.y, float(0.01)), rawR.z));

    // Per-pixel Interleaved Gradient Noise jitter eliminates step banding
    const ign = fract(
      float(52.9829189).mul(
        fract(dot(screenCoordinate.xy, vec2(0.06711056, 0.00583715)))
      )
    );

    let hitFound = float(0.0);
    let hitUv = vec2(0.5, 0.5);

    let tPrev = 0.0;
    let tCurr = 0.15;
    for (let i = 0; i < steps; i++) {
      const stepLen = Math.max(0.08, tCurr - tPrev);
      const tVal = float(tPrev).add(float(stepLen).mul(float(0.55).add(ign.mul(float(0.45)))));
      const Q = worldP.add(R.mul(tVal));
      const qClip = uViewProj.mul(vec4(Q, float(1.0)));
      const qW = qClip.w;
      const inFront = step(float(0.05), qW);
      const invW = float(1.0).div(max(abs(qW), float(1e-4)));
      const qNdcX = qClip.x.mul(invW);
      const qNdcY = qClip.y.mul(invW);
      const qUvRaw = vec2(qNdcX.mul(float(0.5)).add(float(0.5)), float(0.5).sub(qNdcY.mul(float(0.5))));
      const onScreen = step(float(0.0), qUvRaw.x)
        .mul(step(qUvRaw.x, float(1.0)))
        .mul(step(float(0.0), qUvRaw.y))
        .mul(step(qUvRaw.y, float(1.0)))
        .mul(inFront);
      const qUv = clamp(qUvRaw, vec2(0.001, 0.001), vec2(0.999, 0.999));

      const sceneDepth = scenePassDepth.sample(qUv).r;
      const sceneZ = perspectiveDepthToViewZ(sceneDepth, uNear, uFar).negate();
      const gap = qW.sub(sceneZ);
      const thickness = float(stepLen * 2.4 + 0.45).add(sceneZ.mul(float(0.055)));

      const isHit = onScreen
        .mul(step(sceneDepth, float(0.9998)))
        .mul(step(float(0.02), gap))
        .mul(step(gap, thickness));
      const take = isHit.mul(float(1.0).sub(hitFound));

      hitUv = mix(hitUv, qUv, take);
      hitFound = max(hitFound, isHit);

      tPrev = tCurr;
      tCurr = tCurr * 1.265 + 0.08;
    }

    // Crisp 3-tap vertical puddle reflection filter (smear = 0.004)
    const smear = float(0.004);
    const uvMid = clamp(hitUv, vec2(0.002, 0.002), vec2(0.998, 0.998));
    const uvUp = clamp(hitUv.add(vec2(0.0, smear)), vec2(0.002, 0.002), vec2(0.998, 0.998));
    const uvDn = clamp(hitUv.sub(vec2(0.0, smear.mul(float(0.7)))), vec2(0.002, 0.002), vec2(0.998, 0.998));

    const c0 = min(max(scenePassColor.sample(uvMid).rgb, vec3(0.0)), vec3(4.5));
    const c1 = min(max(scenePassColor.sample(uvUp).rgb, vec3(0.0)), vec3(4.5));
    const c2 = min(max(scenePassColor.sample(uvDn).rgb, vec3(0.0)), vec3(4.5));
    const rawRefl = c0.mul(float(0.5)).add(c1.mul(float(0.25))).add(c2.mul(float(0.25)));

    // Gently desaturate extreme hyper-saturated hits so neon puddle reflections stay believable
    const maxCh = max(rawRefl.r, max(rawRefl.g, rawRefl.b));
    const minCh = min(rawRefl.r, min(rawRefl.g, rawRefl.b));
    const satRatio = maxCh.sub(minCh).div(max(maxCh, float(1e-4)));
    const extremeSat = smoothstep(float(0.75), float(0.98), satRatio);
    const reflLum = dot(rawRefl, vec3(0.2126, 0.7152, 0.0722));
    const reflCol = mix(rawRefl, vec3(reflLum), extremeSat.mul(float(0.32)));

    // Fresnel, screen-edge fade, distance fade, GTAO grounding, and discrete pool mask
    const cosTheta = clamp(dot(reflN, viewDir.negate()), float(0.0), float(1.0));
    const fresnel = float(0.18).add(float(0.82).mul(pow(float(1.0).sub(cosTheta), float(4.0))));

    const edgeFade = smoothstep(float(0.0), float(0.08), hitUv.x)
      .mul(smoothstep(float(1.0), float(0.92), hitUv.x))
      .mul(smoothstep(float(0.0), float(0.08), hitUv.y))
      .mul(smoothstep(float(1.0), float(0.92), hitUv.y));
    const distFade = smoothstep(float(75.0), float(25.0), dist);

    const finalWeight = groundMask
      .mul(hitFound)
      .mul(fresnel)
      .mul(edgeFade)
      .mul(distFade)
      .mul(aoFactor)
      .mul(pool)
      .mul(uPuddleStrength);

    return vec4(reflCol.mul(finalWeight), dampHalo);
  });
}

// Real-Time Screen-Space Global Illumination (8-tap rotated spiral depth-guided bounce).
// - 100% uniform control flow (WGSL & iOS WebKit Metal safe).
// - Gathers nearby colored neon, glowing windows, and streetlamp radiance within ~5.5m radius.
// - Rejects sky & large depth jumps (> 4m), ignores dark pixels, clamps bright taps <= 3.0.
function createSsgiNode(scenePassColor, scenePassDepth) {
  return Fn(() => {
    const uv0 = screenUV;
    const d0 = scenePassDepth.sample(uv0).r;
    const z0 = perspectiveDepthToViewZ(d0, uNear, uFar).negate();
    const isGeom = step(d0, float(0.9998));

    const ign = fract(
      float(52.9829189).mul(
        fract(dot(screenCoordinate.xy, vec2(0.06711056, 0.00583715)))
      )
    );
    const baseAngle = ign.mul(float(6.2831853));

    const R = float(5.5);
    const uvR = clamp(
      uProjScale.mul(R).div(max(z0, float(0.5))),
      uTexel.y.mul(float(6.0)),
      float(0.18),
    );

    let giSum = vec3(0.0, 0.0, 0.0);
    let wSum = float(0.0);
    for (let k = 0; k < 8; k++) {
      const ang = baseAngle.add(float(k * 2.3999632));
      const rad = Math.sqrt((k + 0.5) / 8.0);
      const offset = vec2(cos(ang).mul(uAspect), sin(ang)).mul(uvR.mul(float(rad)));
      const uvTap = clamp(uv0.add(offset), vec2(0.002, 0.002), vec2(0.998, 0.998));

      const dTap = scenePassDepth.sample(uvTap).r;
      const zTap = perspectiveDepthToViewZ(dTap, uNear, uFar).negate();
      const dz = abs(zTap.sub(z0));

      const depthW = float(1.0).sub(smoothstep(float(0.6), float(4.0), dz)).mul(step(dTap, float(0.9998)));
      const radialW = float(1.0 - rad * 0.5);

      const tapCol = min(max(scenePassColor.sample(uvTap).rgb, vec3(0.0)), vec3(3.0));
      const tapLum = dot(tapCol, vec3(0.2126, 0.7152, 0.0722));
      const brightW = smoothstep(float(0.10), float(0.35), tapLum);

      const w = depthW.mul(radialW).mul(brightW);
      giSum = giSum.add(tapCol.mul(w));
      wSum = wSum.add(depthW.mul(radialW));
    }

    const giBounce = giSum.div(max(wSum, float(2.5)));

    // Derive soft surface albedo hint from base color while protecting bright emissives from self-bounce
    const baseCol = max(scenePassColor.sample(uv0).rgb, vec3(0.0));
    const baseLum = dot(baseCol, vec3(0.2126, 0.7152, 0.0722));
    const baseAlbedoHint = clamp(
      baseCol.div(max(baseLum, float(0.18))).mul(float(0.45)).add(vec3(0.22)),
      vec3(0.15),
      vec3(0.85),
    );
    const emissiveProtect = float(1.0).sub(smoothstep(float(0.9), float(2.0), baseLum));
    const distFade = float(1.0).sub(smoothstep(float(35.0), float(75.0), z0));

    return giBounce
      .mul(baseAlbedoHint)
      .mul(emissiveProtect)
      .mul(isGeom)
      .mul(distFade)
      .mul(uSsgiStrength)
      .mul(float(0.55));
  });
}

// LanternTown Atmospheric Height Fog & Fog Light-Scattering.
// - Squared-exponent height-thinning violet-indigo night haze clear in first ~18m.
// - Scatters warm lantern & neon radiance into distant haze (25-120m) using bloomNode or a 4-tap wide blur.
function createFogScatterNode(composedNode, scenePassColor, scenePassDepth, bloomRef) {
  return Fn(() => {
    const uv0 = screenUV;
    const d0 = scenePassDepth.sample(uv0).r;
    const z0 = perspectiveDepthToViewZ(d0, uNear, uFar).negate();
    const isGeom = step(d0, float(0.9998));

    // Reconstruct world Y for height-thinning atmospheric haze
    const ndcZ = mix(d0.mul(float(2.0)).sub(float(1.0)), d0, uIsWebGPU);
    const ndc0 = vec4(
      uv0.x.mul(float(2.0)).sub(float(1.0)),
      float(1.0).sub(uv0.y.mul(float(2.0))),
      ndcZ,
      float(1.0),
    );
    const viewH = uProjInv.mul(ndc0);
    const P = viewH.xyz.div(max(viewH.w, float(1e-5)));
    const worldP = uCamWorld.mul(vec4(P, float(1.0))).xyz;

    // Height thinning: richest near cobble level, thins gently above upper eaves
    const heightThin = exp(max(worldP.y.sub(float(1.5)), float(0.0)).mul(float(-0.045)));

    // Clear in first ~18m, squared-exponent buildup across 25-120m
    const dEff = max(z0.sub(float(18.0)), float(0.0));
    const dNorm = clamp(dEff.div(float(105.0)), float(0.0), float(1.8));
    const fogAmt = float(1.0).sub(exp(dNorm.mul(dNorm).mul(float(-1.35)).mul(heightThin)));
    const fogFactor = clamp(fogAmt, float(0.0), float(0.75)).mul(isGeom);

    // Wide 4-tap bright radiance gather (guarantees scatter even when bloom is low or ?nobloom is set)
    const spread = vec2(float(0.028).mul(uAspect), float(0.028));
    const uvMin = vec2(0.002, 0.002);
    const uvMax = vec2(0.998, 0.998);
    const s0 = min(max(scenePassColor.sample(clamp(uv0.add(vec2(spread.x, spread.y)), uvMin, uvMax)).rgb, vec3(0.0)), vec3(3.0));
    const s1 = min(max(scenePassColor.sample(clamp(uv0.add(vec2(spread.x.negate(), spread.y)), uvMin, uvMax)).rgb, vec3(0.0)), vec3(3.0));
    const s2 = min(max(scenePassColor.sample(clamp(uv0.add(vec2(spread.x, spread.y.negate())), uvMin, uvMax)).rgb, vec3(0.0)), vec3(3.0));
    const s3 = min(max(scenePassColor.sample(clamp(uv0.add(vec2(spread.x.negate(), spread.y.negate())), uvMin, uvMax)).rgb, vec3(0.0)), vec3(3.0));
    const wideAvg = s0.add(s1).add(s2).add(s3).mul(float(0.25));
    const wideLum = dot(wideAvg, vec3(0.2126, 0.7152, 0.0722));
    const wideBright = wideAvg.mul(smoothstep(float(0.18), float(0.75), wideLum));

    const scatterLight = bloomRef
      ? max(bloomRef.rgb, vec3(0.0)).mul(float(1.35)).add(wideBright.mul(float(0.32)))
      : wideBright.mul(float(0.65));

    const hazeColor = vec3(0.048, 0.028, 0.115);
    const hazeMix = clamp(fogFactor.mul(uFogScatter).mul(float(0.42)), float(0.0), float(0.55));
    const scatterAdd = scatterLight.mul(fogFactor).mul(uFogScatter).mul(float(0.50));

    const outRgb = mix(composedNode.rgb, hazeColor, hazeMix).add(scatterAdd);
    return vec4(outRgb, composedNode.a);
  });
}

// Optional Lightweight 6-tap Anamorphic Horizontal Neon Glare (off by default: uGlareStrength = 0).
function createAnamorphicGlareNode(scenePassColor) {
  return Fn(() => {
    const uv0 = screenUV;
    const offsets = [-0.042, -0.024, -0.010, 0.010, 0.024, 0.042];
    const weights = [0.12, 0.22, 0.32, 0.32, 0.22, 0.12];

    let streak = vec3(0.0, 0.0, 0.0);
    for (let i = 0; i < 6; i++) {
      const uvTap = clamp(uv0.add(vec2(float(offsets[i]), float(0.0))), vec2(0.002, 0.002), vec2(0.998, 0.998));
      const c = max(scenePassColor.sample(uvTap).rgb, vec3(0.0));
      const lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
      const excess = max(lum.sub(float(1.35)), float(0.0));
      const bright = min(c.mul(excess.div(max(lum, float(1e-4)))), vec3(3.5));
      streak = streak.add(bright.mul(float(weights[i])));
    }

    // Subtle cool-violet tint on cool neon, warm-gold tint on warm lanterns/windows
    const warmth = smoothstep(float(0.0), float(0.6), streak.r.sub(streak.b));
    const glareTint = mix(vec3(0.86, 0.84, 1.18), vec3(1.10, 0.96, 0.82), warmth);
    return streak.mul(glareTint).mul(uGlareStrength).mul(float(0.45));
  });
}

// Real-Time 3D Raymarched Volumetric Fog (12-step IGN-jittered raymarch).
// - Samples 3D drifting mist wisps with low-altitude height falloff.
// - Combines Henyey-Greenstein (g = 0.62) moonlight forward scattering with real 3D park lamp & neon in-scattering.
// - 100% WGSL & iOS WebKit Metal safe (explicit mip 0 in sampleVolumetricParkLight, guarded on WebGL fallback).
function createVolumetricFogNode(scenePassDepth, isWebGPU = true) {
  return Fn(() => {
    const uv0 = screenUV;
    const d0 = scenePassDepth.sample(uv0).r;
    const dSafe = min(d0, float(0.99995));

    // Reconstruct world ray from depth + uProjInv (WebGPU [0,1] and WebGL [-1,1] NDC Z)
    const ndcZ = mix(dSafe.mul(float(2.0)).sub(float(1.0)), dSafe, uIsWebGPU);
    const ndc0 = vec4(
      uv0.x.mul(float(2.0)).sub(float(1.0)),
      float(1.0).sub(uv0.y.mul(float(2.0))),
      ndcZ,
      float(1.0),
    );
    const viewH = uProjInv.mul(ndc0);
    const P = viewH.xyz.div(max(viewH.w, float(1e-5)));
    const worldP = uCamWorld.mul(vec4(P, float(1.0))).xyz;

    const rayVec = worldP.sub(uCamPos);
    const rayLen = length(rayVec);
    const viewDir = rayVec.div(max(rayLen, float(1e-4)));
    const hitDist = select(
      d0.greaterThanEqual(float(0.9999)),
      float(110.0),
      min(rayLen, float(110.0)),
    );

    // Per-pixel Interleaved Gradient Noise jitter eliminates marching slices
    const ign = fract(
      float(52.9829189).mul(
        fract(dot(screenCoordinate.xy, vec2(0.06711056, 0.00583715)))
      )
    );

    // Henyey-Greenstein phase (g = 0.62) against SKY_MOON for cool silver-lavender moonlit mist
    const moonDir = vec3(SKY_MOON.x, SKY_MOON.y, SKY_MOON.z);
    const cosTheta = dot(viewDir, moonDir);
    const g = 0.62;
    const hgDenom = pow(max(float(1.0 + g * g).sub(float(2.0 * g).mul(cosTheta)), float(0.05)), float(1.5));
    const hgPhase = float(1.0 - g * g).div(float(12.56637).mul(hgDenom));
    const moonScatter = vec3(0.32, 0.28, 0.52).mul(float(0.14).add(hgPhase.mul(float(1.65))));

    const dt = max(hitDist.sub(float(2.0)), float(0.0)).div(float(12.0));
    const volAccum = vec3(0.0, 0.0, 0.0).toVar();

    Loop({ start: int(0), end: int(12), type: 'int', condition: '<' }, ({ i }) => {
      const t = float(2.0).add(float(i).add(ign).mul(dt));
      const Q = uCamPos.add(viewDir.mul(t));

      // Low-altitude height falloff: richest in streets/plazas/alleys, clears above roofs
      const hFog = exp(max(Q.y.sub(float(0.6)), float(0.0)).mul(float(-0.13)));

      // Animated 3D drifting mist wisps
      const wispWave = sin(
        Q.x.mul(float(0.08))
          .add(uTime.mul(float(0.18)))
          .add(cos(Q.z.mul(float(0.07)).sub(uTime.mul(float(0.12)))))
      ).mul(cos(Q.y.mul(float(0.22)).add(Q.z.mul(float(0.06)))));
      const density = hFog.mul(float(0.58).add(float(0.42).mul(wispWave)));

      // Real 3D park lamp & neon in-scattering + moonlight forward scatter
      const parkLight = sampleVolumetricParkLight(Q, isWebGPU);
      const scatter = moonScatter.add(parkLight);
      volAccum.addAssign(scatter.mul(density).mul(dt).mul(float(0.011)));
    });

    return min(volAccum.mul(uVolFogStrength), vec3(0.85));
  });
}

// Real-Time Crepuscular Moonlight & Lamp/Neon God-Rays.
// - 16-tap IGN-jittered radial occlusion march toward uMoonScreen.xy.
// - 6-tap short atmospheric shafts gathering bright HDR streetlamps & neon signs (lum > 1.5).
// - 100% uniform control flow (WGSL & iOS WebKit Metal safe).
function createGodRaysNode(scenePassColor, scenePassDepth) {
  return Fn(() => {
    const uv0 = screenUV;

    const ign = fract(
      float(52.9829189).mul(
        fract(dot(screenCoordinate.xy, vec2(0.06711056, 0.00583715)))
      )
    );

    // 1. Moonlight Crepuscular Shafts: 16-tap radial occlusion march toward projected moon
    const moonUv = uMoonScreen.xy;
    const delta = moonUv.sub(uv0).div(float(16.0)).mul(float(0.88));
    let moonShaft = float(0.0);
    let decay = 1.0;

    for (let k = 0; k < 16; k++) {
      const sampleUv = uv0.add(delta.mul(float(k).add(ign)));
      const inBounds = step(float(0.0), sampleUv.x)
        .mul(step(sampleUv.x, float(1.0)))
        .mul(step(float(0.0), sampleUv.y))
        .mul(step(sampleUv.y, float(1.0)));
      const clampedUv = clamp(sampleUv, vec2(0.001, 0.001), vec2(0.999, 0.999));

      const d = scenePassDepth.sample(clampedUv).r;
      const isSky = step(float(0.9994), d).mul(inBounds);

      const radialDist = length(sampleUv.sub(moonUv).mul(vec2(float(1.0), uAspect)));
      const radialW = exp(radialDist.mul(float(-3.2)));

      moonShaft = moonShaft.add(isSky.mul(radialW).mul(float(decay)));
      decay *= 0.92;
    }

    const moonRays = vec3(0.92, 0.82, 1.05)
      .mul(moonShaft)
      .mul(float(0.044))
      .mul(uMoonScreen.z);

    // 2. Subtle Lamp / Neon Volumetric Shafts: 6 short upward/outward HDR taps (lum > 1.5)
    const lampTaps = [
      [0.0, -0.011, 0.24],
      [0.0, -0.025, 0.18],
      [-0.011, -0.017, 0.16],
      [0.011, -0.017, 0.16],
      [-0.015, 0.012, 0.13],
      [0.015, 0.012, 0.13],
    ];
    const jitterScale = float(0.75).add(ign.mul(float(0.5)));
    let lampShaft = vec3(0.0, 0.0, 0.0);

    for (let i = 0; i < 6; i++) {
      const [ox, oy, w] = lampTaps[i];
      const off = vec2(float(ox).mul(uAspect), float(oy)).mul(jitterScale);
      const tapUv = clamp(uv0.add(off), vec2(0.002, 0.002), vec2(0.998, 0.998));
      const c = max(scenePassColor.sample(tapUv).rgb, vec3(0.0));
      const lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
      const excess = max(lum.sub(float(1.5)), float(0.0));
      const bright = min(c.mul(excess.div(max(lum, float(1e-4)))), vec3(2.5));
      lampShaft = lampShaft.add(bright.mul(float(w)));
    }

    const lampRays = lampShaft.mul(float(0.14));

    return min(moonRays.add(lampRays).mul(uGodRaysStrength), vec3(0.75));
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
    const scenePassDepth = !bare ? scenePass.getTextureNode('depth') : null;
    let composed = scenePassColor;
    let aoFactorNode = float(1.0);

    // 1. Depth-only TSL screen-space AO (no MRT normalView)
    if (!bare && scenePassDepth) {
      try {
        const depthAo = createDepthAoNode(scenePassDepth)();
        // Protect bright emissives (neon, bulbs, lit windows) from AO darkening
        const lum = dot(scenePassColor.rgb, vec3(0.2126, 0.7152, 0.0722));
        const aoFactor = mix(depthAo, float(1.0), smoothstep(float(0.45), float(1.2), lum));
        aoFactorNode = clamp(mix(float(1.0), aoFactor, uAoStrength), float(0.15), float(1.0));
        composed = vec4(scenePassColor.rgb.mul(aoFactorNode), scenePassColor.a);
      } catch (e) {
        console.warn('[post] Depth-only TSL AO construction failed, continuing without AO:', e);
        composed = scenePassColor;
        aoFactorNode = float(1.0);
      }
    }

    // 2. Real-time Screen-Space Global Illumination (8-tap rotated spiral bounce)
    if (!bare && scenePassDepth) {
      try {
        const ssgiBounce = createSsgiNode(scenePassColor, scenePassDepth)();
        composed = vec4(composed.rgb.add(ssgiBounce), composed.a);
      } catch (e) {
        console.warn('[post] TSL SSGI construction failed, continuing without SSGI:', e);
      }
    }

    // 3. Discrete Rain Puddles + Damp Darker Halo SSR (grounded by GTAO)
    if (!bare && scenePassDepth && !qp?.has('nossr') && qp?.get('ssr') !== '0' && level !== 'low') {
      try {
        const wetData = createWetSsrNode(scenePassColor, scenePassDepth, aoFactorNode, 20)();
        const dampDarken = float(1.0).sub(wetData.w.mul(float(0.20)).mul(step(float(0.01), uPuddleStrength)));
        composed = vec4(composed.rgb.mul(dampDarken).add(wetData.xyz), composed.a);
      } catch (e) {
        console.warn('[post] Wet ground TSL SSR construction failed, continuing without SSR:', e);
      }
    }

    // 3b. 3D Raymarched Volumetric Fog (drifting mist + moonlight HG scatter + 3D park lamp/neon pools)
    if (!bare && scenePassDepth) {
      try {
        const isWebGPU = renderer?.backend ? !!renderer.backend.isWebGPUBackend : true;
        const volFog = createVolumetricFogNode(scenePassDepth, isWebGPU)();
        composed = vec4(composed.rgb.add(volFog), composed.a);
      } catch (e) {
        console.warn('[post] TSL volumetric fog construction failed, continuing without volumetric fog:', e);
      }
    }

    // 3c. Crepuscular Moonlight & Lamp/Neon God-Rays (added before bloom & tone mapping)
    if (!bare && scenePassDepth) {
      try {
        const godRays = createGodRaysNode(scenePassColor, scenePassDepth)();
        composed = vec4(composed.rgb.add(godRays), composed.a);
      } catch (e) {
        console.warn('[post] TSL god-rays construction failed, continuing without god-rays:', e);
      }
    }

    // 4. HDR Bloom
    if (!bare && bloomFn && !qp?.has('nobloom')) {
      try {
        bloomNode = bloomFn(scenePassColor, graphics.bloomStrength, BLOOM_RADIUS, BLOOM_THRESHOLD);
        composed = composed.add(bloomNode);
      } catch (e) {
        console.warn('[post] Bloom node construction failed, using raw scenePass:', e);
        bloomNode = null;
      }
    }

    // 5. LanternTown Atmospheric Height Fog & Fog Light-Scattering
    if (!bare && scenePassDepth) {
      try {
        composed = createFogScatterNode(composed, scenePassColor, scenePassDepth, bloomNode)();
      } catch (e) {
        console.warn('[post] TSL fog scatter construction failed, continuing without fog scatter:', e);
      }
    }

    // 6. Optional Anamorphic Horizontal Neon Glare (off by default: uGlareStrength = 0)
    if (!bare) {
      try {
        const glare = createAnamorphicGlareNode(scenePassColor)();
        composed = vec4(composed.rgb.add(glare), composed.a);
      } catch (e) {
        console.warn('[post] TSL anamorphic glare construction failed, continuing without glare:', e);
      }
    }

    // 7. Nocturnal Vignette & Twilight Color Grade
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

function clampNum(v, lo, hi) {
  const n = Number(v);
  return Number.isFinite(n) ? Math.max(lo, Math.min(hi, n)) : null;
}

function setGraphics(opts = {}) {
  if (!opts || typeof opts !== 'object') return { ...graphics };
  let changed = false;
  let exposureChanged = false;

  if (typeof opts.gtao === 'boolean' && graphics.gtao !== opts.gtao) { graphics.gtao = opts.gtao; changed = true; }
  if (typeof opts.charSsgi === 'boolean' && graphics.charSsgi !== opts.charSsgi) { graphics.charSsgi = opts.charSsgi; changed = true; }
  if (typeof opts.puddles === 'boolean' && graphics.puddles !== opts.puddles) { graphics.puddles = opts.puddles; changed = true; }
  if (typeof opts.ssgi === 'boolean' && graphics.ssgi !== opts.ssgi) { graphics.ssgi = opts.ssgi; changed = true; }
  if (typeof opts.fogScatter === 'boolean' && graphics.fogScatter !== opts.fogScatter) { graphics.fogScatter = opts.fogScatter; changed = true; }
  if (typeof opts.volFog === 'boolean' && graphics.volFog !== opts.volFog) { graphics.volFog = opts.volFog; changed = true; }
  if (typeof opts.godRays === 'boolean' && graphics.godRays !== opts.godRays) { graphics.godRays = opts.godRays; changed = true; }
  if (typeof opts.glare === 'boolean' && graphics.glare !== opts.glare) { graphics.glare = opts.glare; changed = true; }

  const gtaoStr = clampNum(opts.gtaoStrength, 0, 1.5);
  if (gtaoStr !== null && graphics.gtaoStrength !== gtaoStr) { graphics.gtaoStrength = gtaoStr; changed = true; }

  const puddleStr = clampNum(opts.puddleStrength, 0, 2.0);
  if (puddleStr !== null && graphics.puddleStrength !== puddleStr) { graphics.puddleStrength = puddleStr; changed = true; }

  const puddleCov = clampNum(opts.puddleCoverage, 0.1, 0.8);
  if (puddleCov !== null && graphics.puddleCoverage !== puddleCov) { graphics.puddleCoverage = puddleCov; changed = true; }

  const ssgiStr = clampNum(opts.ssgiStrength, 0, 1.5);
  if (ssgiStr !== null && graphics.ssgiStrength !== ssgiStr) { graphics.ssgiStrength = ssgiStr; changed = true; }

  const fogStr = clampNum(opts.fogScatterStrength, 0, 1.5);
  if (fogStr !== null && graphics.fogScatterStrength !== fogStr) { graphics.fogScatterStrength = fogStr; changed = true; }

  const volFogStr = clampNum(opts.volFogStrength, 0, 1.5);
  if (volFogStr !== null && graphics.volFogStrength !== volFogStr) { graphics.volFogStrength = volFogStr; changed = true; }

  const godRaysStr = clampNum(opts.godRaysStrength, 0, 1.5);
  if (godRaysStr !== null && graphics.godRaysStrength !== godRaysStr) { graphics.godRaysStrength = godRaysStr; changed = true; }

  const glareStr = clampNum(opts.glareStrength, 0, 1.0);
  if (glareStr !== null && graphics.glareStrength !== glareStr) { graphics.glareStrength = glareStr; changed = true; }

  const bloomStr = clampNum(opts.bloomStrength, 0, 0.8);
  if (bloomStr !== null && graphics.bloomStrength !== bloomStr) { graphics.bloomStrength = bloomStr; changed = true; }

  const expVal = clampNum(opts.exposure, 0.65, 1.35);
  if (expVal !== null && graphics.exposure !== expVal) {
    graphics.exposure = expVal;
    baseExposure = expVal;
    eye = expVal;
    changed = true;
    exposureChanged = true;
  }

  if (changed && ctxRef) {
    resolveUniforms.uCharSsgi.value = graphics.charSsgi ? 1 : 0;
    applyBloomAndAoParams();
    if (exposureChanged) applyExposure();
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

// Gentle eye-adaptation (keeps Nocturne's exposure stable & moody while honoring live exposure slider)
const EYE = { base: BASE_EXPOSURE, pivot: 0.45, power: 0.18, min: 0.65, max: 1.35 };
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
        if (Number.isFinite(n) && n > 0) {
          baseExposure = n;
          graphics.exposure = Math.max(0.65, Math.min(1.35, n));
          eye = n;
          applyExposure();
        }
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
    const stepDt = Math.min(0.1, dt || 0);
    uTime.value += stepDt;
    resolveUniforms.uTime.value = uTime.value;
    expose(stepDt);
  },
};
