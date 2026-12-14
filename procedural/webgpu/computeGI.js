// WebGPU Compute Shaders (TSL) + 200 Storage-Buffer Lights + Dynamic Capsule GI/Shadows + 32x6x32 3D Radiance Probe Grid
import * as THREE from 'three/webgpu';
import {
  Fn, Loop, If, select, uniform, instancedArray, instanceIndex,
  positionLocal, positionWorld, normalWorld, cameraPosition, vertexColor, texture,
  float, int, uint, vec2, vec3, vec4,
  clamp, max, min, dot, length, mix, smoothstep, sin, cos, exp, floor, fract, abs, pow, normalize,
} from 'three/tsl';
import { GI_GRID, MAX_LIGHTS, CAPSULE_COUNT, HERO_MASCOTS, GUEST_ANCHORS } from './config.js';

// High-resolution 32x6x32 = 6,144 real-time GPU compute 3D radiance probes
const PROBE_GX = 32;
const PROBE_GY = 6;
const PROBE_GZ = 32;
const PROBE_TOTAL = PROBE_GX * PROBE_GY * PROBE_GZ;

/**
 * Create the full WebGPU Compute GI & TSL Material Upgrade pipeline.
 */
export function createComputeGISystem({ manifestLights, sampleGroundHeight }) {
  const GX = PROBE_GX;
  const GY = PROBE_GY;
  const GZ = PROBE_GZ;
  const PROBE_COUNT = PROBE_TOTAL;
  const { MIN, SIZE } = GI_GRID;

  // Shared uniforms across compute & fragment shaders
  const uTime = uniform(0);
  const uGridMin = uniform(new THREE.Vector3(MIN[0], MIN[1], MIN[2]));
  const uGridSize = uniform(new THREE.Vector3(SIZE[0], SIZE[1], SIZE[2]));
  const uPlayerPos = uniform(new THREE.Vector3(0, 1.0, 86));

  // Live toggle uniforms (wired to top-right "WebGPU Graphics ▾" panel)
  // uGiGain: 0.0 = Off, 0.55 = Moody, 1.15 = Full (default Full)
  const uGiGain = uniform(1.15);
  const uLampGain = uniform(1.0);
  const uCapGain = uniform(1.0);
  const uPbrGain = uniform(1.0);

  // ------------------------------------------------------------------
  // 1. Populate Storage Buffers from Manifest LIGHTs & Character Capsules
  // ------------------------------------------------------------------
  const lightBaseArr = new Float32Array(MAX_LIGHTS * 4); // xyz = base pos, w = radius
  const lightBaseCol = new Float32Array(MAX_LIGHTS * 4); // rgb = linear color, w = base intensity
  const lightMetaArr = new Float32Array(MAX_LIGHTS * 4); // x = phase, y = swayAmp, z = pulseAmp, w = pulseFreq

  const actualLightCount = Math.min(manifestLights.length, MAX_LIGHTS);
  for (let i = 0; i < MAX_LIGHTS; i++) {
    if (i < actualLightCount) {
      const l = manifestLights[i];
      const isNeon = l.land === 'cyber' || l.land === 'garden';
      lightBaseArr[i * 4 + 0] = l.pos[0];
      lightBaseArr[i * 4 + 1] = l.pos[1];
      lightBaseArr[i * 4 + 2] = l.pos[2];
      // Generous 14-18m smooth illumination radius matching Nocturne's streetlamp spacing
      lightBaseArr[i * 4 + 3] = Math.max(14.5, Math.min(19.5, (l.radius || 15.0) * 1.15));

      lightBaseCol[i * 4 + 0] = l.color[0];
      lightBaseCol[i * 4 + 1] = l.color[1];
      lightBaseCol[i * 4 + 2] = l.color[2];
      // Vivid luminous warm/neon intensity calibrated for ACESFilmic + HDR bloom
      lightBaseCol[i * 4 + 3] = (l.intensity || 1.4) * (isNeon ? 26.0 : 22.0);

      lightMetaArr[i * 4 + 0] = i * 1.6180339;
      lightMetaArr[i * 4 + 1] = isNeon ? 0.05 : 0.18;   // subtle lantern wind sway
      lightMetaArr[i * 4 + 2] = isNeon ? 0.16 : 0.09;   // warm flicker or neon pulse
      lightMetaArr[i * 4 + 3] = isNeon ? 2.5 : 1.8;
    } else {
      lightBaseArr[i * 4 + 3] = 0.001;
      lightBaseCol[i * 4 + 3] = 0.0;
    }
  }

  // Capsules: 0 = Player, 1..6 = 6 Hero VRM Mascots, 7..23 = 17 Strolling Guests
  const capBaseArr = new Float32Array(CAPSULE_COUNT * 4); // xyz = anchor pos, w = orbitR
  const capMetaArr = new Float32Array(CAPSULE_COUNT * 4); // x = speed, y = phase, z = radius, w = height
  const capColArr = new Float32Array(CAPSULE_COUNT * 4);  // rgb = costume tint, w = bounce strength

  for (let i = 0; i < CAPSULE_COUNT; i++) {
    const src = i < HERO_MASCOTS.length
      ? HERO_MASCOTS[i]
      : GUEST_ANCHORS[(i - HERO_MASCOTS.length) % GUEST_ANCHORS.length];
    const gx = src.pos[0];
    const gz = src.pos[2];
    const gy = sampleGroundHeight ? sampleGroundHeight(gx, gz, src.pos[1] - 1.0) + 1.0 : src.pos[1];

    capBaseArr[i * 4 + 0] = gx;
    capBaseArr[i * 4 + 1] = gy;
    capBaseArr[i * 4 + 2] = gz;
    capBaseArr[i * 4 + 3] = src.orbitR ?? 5.5;

    capMetaArr[i * 4 + 0] = src.speed ?? 0.34;
    capMetaArr[i * 4 + 1] = i * 1.17;
    capMetaArr[i * 4 + 2] = src.radius ?? 0.68;
    capMetaArr[i * 4 + 3] = i < HERO_MASCOTS.length ? 1.8 : 1.65;

    capColArr[i * 4 + 0] = src.color[0];
    capColArr[i * 4 + 1] = src.color[1];
    capColArr[i * 4 + 2] = src.color[2];
    capColArr[i * 4 + 3] = i < HERO_MASCOTS.length ? 1.25 : 0.85;
  }

  // GPU Storage Buffers (ZERO fragment texture units!)
  const sLightBase = instancedArray(lightBaseArr, 'vec4');
  const sLightBaseCol = instancedArray(lightBaseCol, 'vec4');
  const sLightMeta = instancedArray(lightMetaArr, 'vec4');
  const sLightPos = instancedArray(new Float32Array(lightBaseArr), 'vec4');
  const sLightCol = instancedArray(new Float32Array(lightBaseCol), 'vec4');

  const sCapBase = instancedArray(capBaseArr, 'vec4');
  const sCapMeta = instancedArray(capMetaArr, 'vec4');
  const sCapsulesPos = instancedArray(new Float32Array(capBaseArr), 'vec4'); // xyz = world center, w = radius
  const sCapsulesCol = instancedArray(capColArr, 'vec4');

  // 32 x 6 x 32 = 6,144 3D Radiance Probes (rgb = dynamic irradiance, w = capsule visibility)
  const sProbes = instancedArray(new Float32Array(PROBE_COUNT * 4), 'vec4');

  // ------------------------------------------------------------------
  // 2. WebGPU Compute Pass 1: Animate 200 Storage-Buffer Lights
  // ------------------------------------------------------------------
  const computeLights = Fn(() => {
    const idx = instanceIndex;
    const base = sLightBase.element(idx);
    const col = sLightBaseCol.element(idx);
    const meta = sLightMeta.element(idx);

    const phase = meta.x;
    const sway = meta.y;
    const pulseAmp = meta.z;
    const pulseFreq = meta.w;

    const dx = sin(uTime.mul(1.15).add(phase)).mul(sway);
    const dy = sin(uTime.mul(1.65).add(phase.mul(1.3))).mul(sway.mul(0.5));
    const dz = cos(uTime.mul(0.95).add(phase.mul(0.8))).mul(sway);

    const pulse = float(1.0).add(sin(uTime.mul(pulseFreq).add(phase.mul(2.1))).mul(pulseAmp));

    sLightPos.element(idx).assign(vec4(
      base.x.add(dx),
      base.y.add(dy),
      base.z.add(dz),
      base.w,
    ));
    sLightCol.element(idx).assign(vec4(col.xyz, col.w.mul(pulse)));
  })().compute(MAX_LIGHTS);

  // ------------------------------------------------------------------
  // 3. WebGPU Compute Pass 2: Animate 24 Character Capsule Proxies
  // ------------------------------------------------------------------
  const computeCapsules = Fn(() => {
    const idx = instanceIndex;
    const base = sCapBase.element(idx);
    const meta = sCapMeta.element(idx);

    // Index 0 follows the walkable player position in real time
    If(idx.equal(uint(0)), () => {
      sCapsulesPos.element(idx).assign(vec4(uPlayerPos, meta.z));
    });

    // Indices 1..23 patrol their home lands with smooth elliptical strolling + walk bob
    If(idx.greaterThan(uint(0)), () => {
      const ang = uTime.mul(meta.x).add(meta.y);
      const r = base.w;
      const px = base.x.add(cos(ang).mul(r));
      const pz = base.z.add(sin(ang).mul(r.mul(0.75)));
      const bob = abs(sin(uTime.mul(4.2).add(meta.y))).mul(0.09);
      const py = base.y.add(bob);
      sCapsulesPos.element(idx).assign(vec4(px, py, pz, meta.z));
    });
  })().compute(CAPSULE_COUNT);

  // ------------------------------------------------------------------
  // 4. WebGPU Compute Pass 3: Real-Time 32x6x32 3D Radiance Probe Grid
  // ------------------------------------------------------------------
  const computeGIProbes = Fn(() => {
    const idx = instanceIndex;
    const ix = idx.mod(uint(GX));
    const iy = idx.div(uint(GX)).mod(uint(GY));
    const iz = idx.div(uint(GX * GY));

    const uvw = vec3(
      float(ix).add(0.5).div(float(GX)),
      float(iy).add(0.5).div(float(GY)),
      float(iz).add(0.5).div(float(GZ)),
    );
    const probePos = uGridMin.add(uvw.mul(uGridSize));

    // Luminous Nocturne twilight sky gradient (rich plum-indigo near streets, crisp indigo-violet aloft)
    const skyFill = mix(vec3(0.095, 0.075, 0.155), vec3(0.16, 0.175, 0.30), uvw.y);
    const accum = skyFill.toVar();
    const capOcc = float(1.0).toVar();

    // Inject all 200 storage-buffer manifest lights with smooth windowed nkFalloff + wide bounce reach
    Loop(MAX_LIGHTS, ({ i }) => {
      const lp = sLightPos.element(i);
      const lc = sLightCol.element(i);
      const d = lp.xyz.sub(probePos);
      const d2 = dot(d, d);
      const r = lp.w.mul(1.75); // Indirect GI bounce reaches well across wet streets & opposite facades
      const r2 = r.mul(r);
      If(d2.lessThan(r2), () => {
        const ratio = d2.div(r2);
        const w = clamp(float(1.0).sub(ratio.mul(ratio)), 0.0, 1.0);
        const atten = w.mul(w).div(d2.add(3.6));
        accum.addAssign(lc.xyz.mul(lc.w).mul(atten).mul(0.52));
      });
    });

    // Inject dynamic character capsule occlusion + colored plush 1-bounce radiance
    Loop(CAPSULE_COUNT, ({ i }) => {
      const cp = sCapsulesPos.element(i);
      const cc = sCapsulesCol.element(i);
      const d = probePos.sub(cp.xyz);
      const dist = length(d);
      If(dist.lessThan(float(8.5)), () => {
        const occ = smoothstep(cp.w.mul(0.6), cp.w.mul(4.2), dist);
        capOcc.mulAssign(mix(float(1.0), float(0.38).add(occ.mul(0.62)), uCapGain));
        const bounce = exp(dist.negate().mul(0.45)).mul(0.28).mul(cc.w).mul(uCapGain);
        accum.addAssign(cc.xyz.mul(bounce));
      });
    });

    // Temporal hysteresis blend for smooth, flicker-free real-time dynamic GI
    const prev = sProbes.element(idx);
    const nextRgb = mix(prev.xyz, accum.mul(capOcc), 0.32);
    sProbes.element(idx).assign(vec4(nextRgb, capOcc));
  })().compute(PROBE_COUNT);

  // ------------------------------------------------------------------
  // 5. TSL Fragment Shading: Trilinear 3D GI + Storage Lights + Capsule Shadows/Bounce
  // ------------------------------------------------------------------
  const sampleProbe = Fn(([ix, iy, iz]) => {
    const cx = clamp(ix, int(0), int(GX - 1));
    const cy = clamp(iy, int(0), int(GY - 1));
    const cz = clamp(iz, int(0), int(GZ - 1));
    const flatIdx = cz.mul(int(GX * GY)).add(cy.mul(int(GX))).add(cx);
    return sProbes.element(uint(flatIdx));
  });

  // Shared fragment lighting node (0 texture units — reads storage buffers only!)
  const nocturneLightingNode = Fn(([wetFactor]) => {
    const P = positionWorld;
    const N = normalize(normalWorld);
    const V = normalize(cameraPosition.sub(P));

    // 1) Trilinear lookup into compute-updated 32x6x32 3D Radiance Probe storage buffer
    const uvw = clamp(P.sub(uGridMin).div(uGridSize), vec3(0.0), vec3(0.999));
    const gf = uvw.mul(vec3(GX, GY, GZ)).sub(0.5);
    const g0 = floor(gf);
    const f = fract(gf);
    const ix0 = int(g0.x), iy0 = int(g0.y), iz0 = int(g0.z);
    const ix1 = ix0.add(1), iy1 = iy0.add(1), iz1 = iz0.add(1);

    const c000 = sampleProbe(ix0, iy0, iz0).xyz;
    const c100 = sampleProbe(ix1, iy0, iz0).xyz;
    const c010 = sampleProbe(ix0, iy1, iz0).xyz;
    const c110 = sampleProbe(ix1, iy1, iz0).xyz;
    const c001 = sampleProbe(ix0, iy0, iz1).xyz;
    const c101 = sampleProbe(ix1, iy0, iz1).xyz;
    const c011 = sampleProbe(ix0, iy1, iz1).xyz;
    const c111 = sampleProbe(ix1, iy1, iz1).xyz;

    const c00 = mix(c000, c100, f.x);
    const c10 = mix(c010, c110, f.x);
    const c01 = mix(c001, c101, f.x);
    const c11 = mix(c011, c111, f.x);
    const c0 = mix(c00, c10, f.y);
    const c1 = mix(c01, c11, f.y);

    // Subtle normal-hemisphere modulation so upward faces catch more sky bounce and walls stay dimensional
    const hemiMod = float(0.84).add(N.y.mul(0.16));
    const gi = mix(c0, c1, f.z).mul(hemiMod).mul(uGiGain);

    // Grazing wet-cobblestone sky/moon Fresnel sheen so wet streets mirror the glowing twilight sky
    const ndv = clamp(dot(N, V), 0.0, 1.0);
    const fresnel = pow(float(1.0).sub(ndv), float(3.2)).mul(wetFactor).mul(smoothstep(float(0.35), float(0.85), N.y));
    const skyGlint = vec3(0.24, 0.27, 0.52).mul(fresnel).mul(0.55);

    // 2) Direct illumination from 200 storage-buffer manifest lights (Nocturne nkFalloff + wet sheen specular)
    const direct = vec3(0.0).toVar();
    Loop(MAX_LIGHTS, ({ i }) => {
      const lp = sLightPos.element(i);
      const lc = sLightCol.element(i);
      const d = lp.xyz.sub(P);
      const d2 = dot(d, d);
      const r2 = lp.w.mul(lp.w);
      If(d2.lessThan(r2), () => {
        const dist = length(d).add(0.001);
        const L = d.div(dist);
        // Wrapped diffuse (0.12 wrap) softens architectural stone corners & foliage
        const ndl = clamp(dot(N, L).mul(0.88).add(0.12), 0.0, 1.0);
        // Exact Nocturne nkFalloff: w = saturate(1 - (d2/r2)^2); w*w / (d2 + 2.0)
        const ratio = d2.div(r2);
        const w = clamp(float(1.0).sub(ratio.mul(ratio)), 0.0, 1.0);
        const atten = w.mul(w).div(d2.add(2.0));

        // Crisp wet nocturnal street specular glint from every streetlamp & neon sign
        const H = normalize(L.add(V));
        const spec = pow(max(dot(N, H), 0.0), float(32.0)).mul(wetFactor).mul(0.85);

        direct.addAssign(lc.xyz.mul(lc.w).mul(atten).mul(ndl.mul(0.34).add(spec)));
      });
    });

    // 3) Analytic soft character capsule shadows + colored costume bounce onto roads & walls
    const capAO = float(1.0).toVar();
    const capBounce = vec3(0.0).toVar();
    Loop(CAPSULE_COUNT, ({ i }) => {
      const cp = sCapsulesPos.element(i);
      const cc = sCapsulesCol.element(i);
      // Foot contact point is ~0.85m below capsule center
      const dp = P.sub(vec3(cp.x, cp.y.sub(0.85), cp.z));
      const d2 = dot(dp, dp);
      If(d2.lessThan(float(28.0)), () => {
        const dist = length(dp);
        const shadow = smoothstep(cp.w.mul(0.45), cp.w.mul(2.6), dist);
        capAO.mulAssign(mix(float(1.0), float(0.28).add(shadow.mul(0.72)), uCapGain));

        // Colored bounce glow on nearby walls and wet cobblestone
        const bounceAtten = exp(dist.negate().mul(0.68)).mul(0.28).mul(cc.w).mul(uCapGain);
        capBounce.addAssign(cc.xyz.mul(bounceAtten));
      });
    });

    // Soft HDR knee prevents blowout where multiple lanterns overlap while keeping vivid nocturnal saturation
    const combined = gi.add(direct.mul(uLampGain)).add(skyGlint).add(capBounce).mul(capAO);
    return combined.div(combined.mul(0.22).add(1.0));
  });

  // ------------------------------------------------------------------
  // 6. Material Upgrader: MeshStandardMaterial -> MeshStandardNodeMaterial
  //    (Zero 16-sampler stripping + world-space LanternTown PBR + wet street sheen + HDR emissives!)
  // ------------------------------------------------------------------
  function isEmissiveMaterialName(name) {
    return (
      name.includes('neon') ||
      name.includes('window') ||
      name.includes('park_bulb') ||
      name.includes('park_lantern') ||
      name.includes('guide_flame') ||
      name.includes('lantern') ||
      name.includes('bulb') ||
      name.includes('flame') ||
      name.includes('torch') ||
      name.includes('screen') ||
      name.includes('glow') ||
      name.includes('marquee') ||
      name.includes('sign_lit') ||
      name.includes('emissive')
    );
  }

  function upgradeToNocturneMaterial(mat, pbrLibrary) {
    if (!mat || mat.userData?._nocturneUpgraded) return mat;

    const name = (mat.name || '').toLowerCase();
    const emitCol = mat.emissive || null;
    const emitSum = emitCol ? (emitCol.r + emitCol.g + emitCol.b) * (mat.emissiveIntensity ?? 1.0) : 0;
    const isEmissiveAccent = isEmissiveMaterialName(name) || emitSum > 0.12;
    const isWater = name.startsWith('water') || name.includes('canal') || name.includes('pond');

    const nm = new THREE.MeshStandardNodeMaterial({
      name: mat.name,
      color: mat.color ? mat.color.clone() : new THREE.Color(0xffffff),
      map: mat.map || null,
      normalMap: mat.normalMap || null,
      roughnessMap: mat.roughnessMap || null,
      metalnessMap: mat.metalnessMap || null, // Kept intact — zero 16-sampler stripping!
      aoMap: mat.aoMap || null,               // Kept intact — zero 16-sampler stripping!
      emissiveMap: mat.emissiveMap || null,
      roughness: mat.roughness ?? 0.78,
      metalness: mat.metalness ?? 0.0,
      emissive: emitCol ? emitCol.clone() : new THREE.Color(0x000000),
      emissiveIntensity: mat.emissiveIntensity ?? 1.0,
      transparent: Boolean(mat.transparent),
      opacity: mat.opacity ?? 1.0,
      alphaTest: mat.alphaTest ?? 0.0,
      side: mat.side ?? THREE.FrontSide,
      vertexColors: Boolean(mat.vertexColors),
    });
    nm.userData._nocturneUpgraded = true;

    const pbr = (!isEmissiveAccent && pbrLibrary) ? pbrLibrary.getFamily(mat.name) : null;
    const baseCol = mat.color
      ? vec3(mat.color.r, mat.color.g, mat.color.b)
      : vec3(1.0, 1.0, 1.0);
    const mappedBase = mat.map ? baseCol.mul(texture(mat.map).rgb) : baseCol;
    const tintedBase = mat.vertexColors ? mappedBase.mul(vertexColor().xyz) : mappedBase;
    const baseRough = float(mat.roughness ?? 0.78);

    let wetFactorNode = float(isWater ? 0.95 : 0.10);

    if (pbr && !isEmissiveAccent) {
      // World-space planar projection (no UV stretch on walls or cobblestone streets!)
      const P = positionWorld;
      const N = normalize(normalWorld);
      const absN = abs(N);
      const wallUv = select(absN.x.greaterThan(absN.z), P.zy, P.xy);
      const pbrUv = select(absN.y.greaterThan(0.55), P.xz, wallUv).div(float(pbr.tile));

      const pbrSample = texture(pbr.texture, pbrUv);
      // Luminance-normalized pbrRatio (preserves per-land palette while adding crisp masonry/stone micro-detail)
      const pbrAlbedoRatio = clamp(pbrSample.rgb.mul(float(pbr.invMeanLum)), vec3(0.28), vec3(2.2));
      const pbrRough = clamp(pbrSample.a, float(0.16), float(0.96));

      let albedoOut = tintedBase.mul(mix(vec3(1.0), pbrAlbedoRatio, float(pbr.albedoStrength).mul(uPbrGain)));
      let roughOut = mix(baseRough, pbrRough, float(pbr.roughnessStrength).mul(uPbrGain));

      // Nocturne wet-cobblestone roughness (0.22..0.55) on upward-facing cobble / flagstone / asphalt / roofs
      const isStreetFamily =
        pbr.family === 'cobble' ||
        pbr.family === 'flagstone' ||
        pbr.family === 'asphalt' ||
        pbr.family === 'stone' ||
        pbr.family === 'slate';
      const effectiveWet = Math.max(pbr.wetSheen || 0, isStreetFamily ? 0.45 : 0.0);

      if (effectiveWet > 0.0) {
        const puddleWave = sin(P.x.mul(0.21).add(cos(P.z.mul(0.17)))).mul(0.5).add(0.5);
        const puddleDetail = sin(P.x.mul(0.53).sub(P.z.mul(0.47))).mul(0.5).add(0.5);
        const dampMask = smoothstep(
          float(0.28),
          float(0.74),
          puddleWave.mul(0.45).add(puddleDetail.mul(0.25)).add(float(1.0).sub(pbrRough).mul(0.30)),
        ).mul(smoothstep(float(0.45), float(0.88), N.y)).mul(float(effectiveWet)).mul(uPbrGain);

        // Keep wet stone rich without crushing albedo into darkness
        albedoOut = albedoOut.mul(mix(float(1.0), float(0.82), dampMask.mul(0.55)));
        // Crisp 0.22..0.55 wet cobblestone roughness so streets reflect sky, moon & neon!
        const wetRough = clamp(float(0.22).add(pbrRough.mul(0.33)), float(0.22), float(0.55));
        roughOut = mix(roughOut, min(roughOut, wetRough), dampMask);
        wetFactorNode = clamp(float(0.16).add(dampMask.mul(1.25)), float(0.0), float(1.0));
      }

      nm.colorNode = albedoOut;
      nm.roughnessNode = roughOut;
    } else if (isWater) {
      nm.roughnessNode = float(0.12);
      nm.metalnessNode = float(0.28);
    }

    // Emissive surfaces (*_neon_*, *_window_*, park_bulb, park_lantern, guide_flame)
    // bypass PBR albedo darkening and output full HDR radiance for bloom!
    if (isEmissiveAccent) {
      const isStrongBeacon =
        name.includes('neon') ||
        name.includes('flame') ||
        name.includes('bulb') ||
        name.includes('lantern') ||
        name.includes('glow');
      const hdrBoost = isStrongBeacon ? 2.4 : 1.75;
      let emitNode;
      if (emitSum > 0.02) {
        emitNode = vec3(emitCol.r, emitCol.g, emitCol.b).mul(float((mat.emissiveIntensity ?? 1.0) * hdrBoost));
      } else {
        // Fallback for glowing accents authored via base color without emissive channel
        emitNode = tintedBase.mul(float(hdrBoost));
      }
      if (mat.emissiveMap) {
        emitNode = emitNode.mul(texture(mat.emissiveMap).rgb);
      }
      nm.emissiveNode = emitNode;
      return nm;
    }

    // Non-emissive surfaces: combine any subtle original emissive with WebGPU Compute 3D GI + Storage Lights + Capsule GI
    const origEmit = emitCol && emitSum > 0.001
      ? vec3(emitCol.r, emitCol.g, emitCol.b).mul(float(mat.emissiveIntensity ?? 1.0))
      : vec3(0.0);

    const litSurf = nocturneLightingNode(wetFactorNode);
    const surfTint = pbr ? nm.colorNode : tintedBase;
    nm.emissiveNode = origEmit.add(litSurf.mul(surfTint.mul(0.88).add(0.12)));

    return nm;
  }

  // ------------------------------------------------------------------
  // 7. GPU-Instanced Visualizers (Lanterns, Dynamic Capsules, Optional GI Probes)
  // ------------------------------------------------------------------
  function createVisualizers() {
    // A) 200 Storage-Buffer Lantern Glows (HDR radiance for bloom)
    const lanternGeo = new THREE.SphereGeometry(0.22, 10, 8);
    const lanternMat = new THREE.MeshBasicNodeMaterial();
    lanternMat.positionNode = positionLocal.add(sLightPos.element(instanceIndex).xyz);
    lanternMat.colorNode = sLightCol.element(instanceIndex).xyz.mul(2.8);
    const lanternMesh = new THREE.InstancedMesh(lanternGeo, lanternMat, MAX_LIGHTS);
    lanternMesh.frustumCulled = false;

    // B) 24 Dynamic Character Capsule Proxies (Index 0 is hidden visually since the stylized third-person avatar stands there;
    //    it still casts real-time dynamic capsule shadows & GI bounce via sCapsulesPos[0]!)
    const capGeo = new THREE.CapsuleGeometry(0.42, 0.92, 6, 12);
    const capMat = new THREE.MeshStandardNodeMaterial({ roughness: 0.65, metalness: 0.08 });
    const capLocal = select(instanceIndex.equal(uint(0)), vec3(0.0), positionLocal);
    capMat.positionNode = capLocal.add(sCapsulesPos.element(instanceIndex).xyz);
    capMat.colorNode = sCapsulesCol.element(instanceIndex).xyz;
    capMat.emissiveNode = sCapsulesCol.element(instanceIndex).xyz.mul(0.38);
    const capMesh = new THREE.InstancedMesh(capGeo, capMat, CAPSULE_COUNT);
    capMesh.frustumCulled = false;

    // C) Optional 6,144-Probe 3D Radiance Volume Visualizer
    const probeGeo = new THREE.SphereGeometry(0.32, 8, 6);
    const probeMat = new THREE.MeshBasicNodeMaterial();
    const probeWorldPos = Fn(() => {
      const idx = instanceIndex;
      const ix = idx.mod(uint(GX));
      const iy = idx.div(uint(GX)).mod(uint(GY));
      const iz = idx.div(uint(GX * GY));
      const uvw = vec3(
        float(ix).add(0.5).div(float(GX)),
        float(iy).add(0.5).div(float(GY)),
        float(iz).add(0.5).div(float(GZ)),
      );
      return uGridMin.add(uvw.mul(uGridSize));
    })();
    probeMat.positionNode = positionLocal.add(probeWorldPos);
    probeMat.colorNode = sProbes.element(instanceIndex).xyz.mul(2.0);
    const probeMesh = new THREE.InstancedMesh(probeGeo, probeMat, PROBE_COUNT);
    probeMesh.frustumCulled = false;
    probeMesh.visible = false;

    return { lanternMesh, capMesh, probeMesh };
  }

  return {
    uniforms: { uTime, uGridMin, uGridSize, uPlayerPos, uGiGain, uLampGain, uCapGain, uPbrGain },
    computes: { computeLights, computeCapsules, computeGIProbes },
    stats: { lightCount: actualLightCount, capsuleCount: CAPSULE_COUNT, probeCount: PROBE_COUNT, gx: GX, gy: GY, gz: GZ },
    upgradeToNocturneMaterial,
    createVisualizers,
  };
}
