// NOCTURNE WebGPU + TSL lighting engine.
//
// 1. 2D Spatial Cell Grid in GPU Storage Buffers (0 extra texture units!):
//    Supports ALL 709+ park lamps with zero truncation by sorting them into 4 m world-space cells
//    (137x137) via bake.worker.js (`buildGrid`). Each fragment only loops over its local cell's
//    brightest ~12 lights instead of scanning the whole park.
// 2. Real Embree 4 Baked Lamp Shadows (`lamps.bin`) & Real 3D Brick-Atlas Baked GI (`volume.bin`):
//    Wired directly into TSL `computeNocturneLight` with WGSL-safe explicit mip-0 sampling so
//    Graphics Mixer toggles (Baked Shadows, Baked GI Off / Moody / Full) use the real baked data.
// 3. Moody nocturnal rig matching WebGL2 Golden Checkpoint: deep violet-indigo shadows, localized
//    warm amber lamp pools, crisp wet cobblestone specular reflections, and hue-preserving emissive
//    rolloff so shop windows & lanterns never blow out.
import * as THREE from 'three';
import {
  Fn, Loop, If, uniform, float, int, vec2, vec3, color, texture, storage, attribute,
  positionWorld, normalWorld, cameraPosition,
  mix, clamp, smoothstep, dot, max, min, pow, normalize, select,
  floor, abs, length, exp, exp2,
} from 'three/tsl';
import { each } from './slices.js';
import { isTouch } from './touch.js';
import {
  bakedLight, bakedUniforms,
  uVol0, uVol1, uVolDim, uVolBricks, uBake, uLampsT,
  sampleLamps, sampleVol3D,
} from '../light/baked.js';
import { capsuleUniforms, createCapsuleShadows } from '../light/capsuleShadows.js';
import { buildGrid } from '../light/lampgrid.js';
import { pool } from './pool.js';

export const MOON_DIR = new THREE.Vector3(0.34, 0.46, -0.82).normalize();

// three space: x east, z south. Covers the park wall, the castle hill and a margin.
export const GRID = { x0: -272, z0: -292, cell: 4, w: 137, h: 137 };
const NUM_CELLS = GRID.w * GRID.h; // 18,769 cells
const PER_CELL = 24;
const MAX_GRID_ENTRIES = 98304;    // supports 709+..1500+ lights across all cells with zero truncation
const SPECULAR = 4;                // brightest 4 lights per cell get full specular highlight
const DYNAMIC = 4;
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

// ------------------------------------------------------------------ GPU storage buffers (2D spatial cell grid)
// All buffers use vec4 (16-byte aligned) for universal WebGPU / Metal / Vulkan safety.
const cellArr = new Float32Array(NUM_CELLS * 4);              // [first, count, 0, 0]
const gridPosRadArr = new Float32Array(MAX_GRID_ENTRIES * 4); // [x, y, z, radius]
const gridColCodeArr = new Float32Array(MAX_GRID_ENTRIES * 4);// [r*power, g*power, b*power, shadowCode]
const dynArr = new Float32Array(DYNAMIC * 2 * 4);             // interleaved [posRad, colPower]

const cellAttr = new THREE.StorageBufferAttribute(cellArr, 4);
const gridPosRadAttr = new THREE.StorageBufferAttribute(gridPosRadArr, 4);
const gridColCodeAttr = new THREE.StorageBufferAttribute(gridColCodeArr, 4);
const dynAttr = new THREE.StorageBufferAttribute(dynArr, 4);

const cellBuf = storage(cellAttr, 'vec4', NUM_CELLS);
const gridPosRadBuf = storage(gridPosRadAttr, 'vec4', MAX_GRID_ENTRIES);
const gridColCodeBuf = storage(gridColCodeAttr, 'vec4', MAX_GRID_ENTRIES);
const dynBuf = storage(dynAttr, 'vec4', DYNAMIC * 2);

if (typeof cellBuf.toReadOnly === 'function') cellBuf.toReadOnly();
if (typeof gridPosRadBuf.toReadOnly === 'function') gridPosRadBuf.toReadOnly();
if (typeof gridColCodeBuf.toReadOnly === 'function') gridColCodeBuf.toReadOnly();
if (typeof dynBuf.toReadOnly === 'function') dynBuf.toReadOnly();

// Blurred 2D flat bounce map (137x137 RGBA8Unorm, universally filterable on every GPU; stored at 0.5x scale)
const ambData = new Uint8Array(NUM_CELLS * 4);
const ambTex = new THREE.DataTexture(ambData, GRID.w, GRID.h, THREE.RGBAFormat, THREE.UnsignedByteType);
ambTex.minFilter = ambTex.magFilter = THREE.LinearFilter;
ambTex.wrapS = ambTex.wrapT = THREE.ClampToEdgeWrapping;
ambTex.needsUpdate = true;
uniforms.uNkAmb.value = ambTex;

// TSL live uniforms synced from createLighting() / light/index.js
const uMaxCellLights = uniform(12, 'int');
const uDynCount = uniform(0, 'int');
const uBounceGain = uniform(1.0);
const uDusk = uniform(new THREE.Vector3(0, 0, 0));
const uFlood = uniform(new THREE.Vector4(1, 0.76, 0.48, 0));
const uFloodP = uniform(new THREE.Vector4(-174, 44, 50, 0.3));

// ------------------------------------------------------------------ TSL lighting kernel
// Real 2D spatial cell grid + Embree 4 baked lamp shadows + 3D brick-atlas baked GI + crisp wet specular
const computeNocturneLight = Fn(([albedo, rough]) => {
  const P = positionWorld;
  const N = normalize(normalWorld);
  const V = normalize(cameraPosition.sub(P));
  const up = smoothstep(float(0.25), float(0.9), N.y);
  // Pale paving under rows of lamps takes slightly less lamp gain so floors don't saturate into a cream sheet
  const floorK = float(1.0).sub(float(0.30).mul(smoothstep(float(0.55), float(0.95), N.y)));

  // Grid coordinates in [0..GRID.w, 0..GRID.h]
  const gx = P.x.sub(float(GRID.x0)).mul(float(1 / GRID.cell));
  const gz = P.z.sub(float(GRID.z0)).mul(float(1 / GRID.cell));
  const ci = int(floor(gx));
  const cj = int(floor(gz));

  // Real 3D Baked Path-Traced GI volume lookup (volume.bin) when active & inside bounds
  const nkBaked = float(0.0).toVar();
  const nkSky = float(1.0).toVar();
  const nkGI = vec3(0.0).toVar();
  const nkGDir = vec3(0.0).toVar();
  const nkOc = float(0.0).toVar();

  const vp = P.add(N.mul(uVol1.w.mul(float(1.3)))).sub(uVol0.xyz).mul(uVol1.xyz);
  const inVol = uVol0.w.greaterThan(float(0.5))
    .and(vp.x.greaterThan(float(0.0))).and(vp.x.lessThan(float(1.0)))
    .and(vp.y.greaterThan(float(0.0))).and(vp.y.lessThan(float(1.0)))
    .and(vp.z.greaterThan(float(0.0))).and(vp.z.lessThan(float(1.0)));

  If(inVol, () => {
    const T = uVolDim.xyz;
    const D = uVolDim.w;
    const n = uVolBricks;
    const b = clamp(vp, float(0.0), float(0.99999)).mul(n);
    const bi = min(floor(b), n.sub(float(1.0)));
    // Exact texel center of directory brick entry (bi.x, bi.y, bi.z + 2*D)
    const dirUvw = vec3(bi.x.add(float(0.5)), bi.y.add(float(0.5)), bi.z.add(D.mul(float(2.0))).add(float(0.5))).div(T);
    const e = floor(sampleVol3D(dirUvw).mul(float(255.0)).add(float(0.5)));
    const far = floor(e.w.mul(float(0.25)));
    const k = e.w.sub(far.mul(float(4.0)));
    const stepSz = select(k.lessThan(float(0.5)), float(8.0), select(k.lessThan(float(1.5)), float(4.0), float(2.0)));
    const volP = vec3(e.x, e.y, e.z.add(far.mul(float(256.0)))).add(float(0.5)).add(b.sub(bi).mul(stepSz)).div(T);
    const volD = D.div(T.z);

    const va = sampleVol3D(volP);
    const vb = sampleVol3D(volP.add(vec3(float(0.0), float(0.0), volD)));

    // Fade out smoothly over the outer 4 m of the baked volume
    const ve = min(vp, float(1.0).sub(vp)).div(uVol1.xyz.mul(float(4.0)));
    const fade = smoothstep(float(0.0), float(1.0), min(ve.x, min(ve.y, ve.z)));
    nkBaked.assign(fade);
    // nkUnlog: (exp2(v * 10.3242) - 1.0) * 0.025
    const unlog = exp2(va.rgb.mul(float(10.3242))).sub(float(1.0)).mul(float(0.025));
    nkGI.assign(unlog.mul(uBake.y));
    nkGDir.assign(vb.xyz.mul(float(4.0157)).sub(float(2.0157)));
    nkSky.assign(mix(float(1.0), va.a, fade));
    nkOc.assign(float(4.0).mul(float(1.0).sub(smoothstep(float(0.05), float(0.85), nkSky))).mul(uBake.w));
  });

  const directDiff = vec3(0.0).toVar();
  const directSpec = vec3(0.0).toVar();

  // Keep wet specular highlights finite and crisp (never single white-hot aliasing pixels)
  const roughEff = max(rough, float(0.16));
  const smoothK = smoothstep(float(0.62), float(0.16), roughEff);
  const wetFactor = smoothK.mul(float(0.28).add(float(0.72).mul(up)));
  const shininess = mix(float(16.0), float(96.0), smoothK);
  const specNorm = shininess.add(float(8.0)).div(float(25.1327)); // normalized Blinn-Phong (n+8)/(8*pi)

  // Local 4 m spatial cell lamp loop (supports all 709+ lights at ~12 lights/fragment cost)
  const inGrid = ci.greaterThanEqual(int(0))
    .and(cj.greaterThanEqual(int(0)))
    .and(ci.lessThan(int(GRID.w)))
    .and(cj.lessThan(int(GRID.h)));

  If(inGrid, () => {
    const cellIdx = cj.mul(int(GRID.w)).add(ci);
    const cell = cellBuf.element(cellIdx);
    const first = int(cell.x);
    const count = min(int(cell.y), uMaxCellLights);

    Loop({ start: int(0), end: count, type: 'int', condition: '<' }, ({ i }) => {
      const idx = first.add(i);
      const pr = gridPosRadBuf.element(idx);
      const diff = pr.xyz.sub(P);
      const d2 = dot(diff, diff);
      const r2 = pr.w.mul(pr.w);
      const ndRaw = dot(diff, N);

      If(d2.lessThan(r2).and(ndRaw.greaterThan(float(0.0))), () => {
        const cc = gridColCodeBuf.element(idx);
        const ratio = d2.div(r2);
        const w = clamp(float(1.0).sub(ratio.mul(ratio)), float(0.0), float(1.0));
        const nkFalloff = w.mul(w).div(d2.add(float(2.0)));

        // Real Embree 4 baked lamp shadow lookup (lamps.bin octahedral atlas)
        const seen = float(1.0).toVar();
        const code = cc.w;
        If(code.greaterThan(float(0.5)).and(uBake.x.greaterThan(float(0.5))), () => {
          const c0 = floor(code.add(float(0.5))).sub(float(1.0));
          const isHi = c0.greaterThanEqual(float(8192.0));
          const res = select(isHi, float(128.0), float(64.0));
          const c = select(isHi, c0.sub(float(8192.0)), c0);
          const row = floor(c.div(float(64.0)));
          const col = c.sub(row.mul(float(64.0)));
          const at = vec2(col, row).mul(float(64.0));

          const sd = P.add(N.mul(float(0.07))).sub(pr.xyz);
          const dist = length(sd);
          const o = sd.div(abs(sd.x).add(abs(sd.y)).add(abs(sd.z)).add(float(1e-5)));
          const sx = select(o.x.greaterThanEqual(float(0.0)), float(1.0), float(-1.0));
          const sz = select(o.z.greaterThanEqual(float(0.0)), float(1.0), float(-1.0));
          const qUpper = vec2(float(1.0).sub(abs(o.z)).mul(sx), float(1.0).sub(abs(o.x)).mul(sz));
          const qRaw = select(o.y.greaterThan(float(0.0)), qUpper, vec2(o.x, o.z));
          const q = qRaw.mul(float(0.5)).add(float(0.5)).mul(res);

          const soft = float(0.1).add(float(0.05).mul(dist));
          const want = dist.sub(float(0.1)).sub(float(0.012).mul(pr.w));
          const maxQ = res.sub(float(0.5));

          const tap = (ox, oy) => {
            const uv = at.add(clamp(q.add(vec2(ox, oy)), vec2(0.5), vec2(maxQ))).mul(uLampsT.xy);
            const depth = sampleLamps(uv).r.mul(pr.w);
            return smoothstep(soft.negate(), float(0.0), depth.sub(want));
          };

          If(uBake.x.lessThan(float(1.5)), () => {
            seen.assign(tap(0.0, 0.0));
          }).Else(() => {
            seen.assign(
              tap(0.3, 0.9)
                .add(tap(-0.9, 0.3))
                .add(tap(-0.3, -0.9))
                .add(tap(0.9, -0.3))
                .mul(float(0.25)),
            );
          });
        });

        const L = normalize(diff);
        const ndl = max(dot(N, L), float(0.0));
        // Calibrated gain matching WebGL2's localized amber pools & rich nocturnal contrast
        const rad = cc.rgb.mul(nkFalloff).mul(floorK).mul(seen).mul(float(0.82));
        directDiff.addAssign(rad.mul(ndl));

        // Brightest SPECULAR lights per cell produce crisp wet cobblestone / metal specular highlights
        If(i.lessThan(int(SPECULAR)).and(wetFactor.greaterThan(float(0.01))), () => {
          const H = normalize(L.add(V));
          const ndh = max(dot(N, H), float(0.0));
          const vdh = max(dot(V, H), float(0.0));
          const fresnel = float(0.04).add(float(0.96).mul(pow(float(1.0).sub(vdh), float(5.0))));
          const specBoost = float(2.2).add(float(0.65).mul(up));
          const spec = pow(ndh, shininess).mul(specNorm).mul(fresnel).mul(wetFactor).mul(ndl).mul(specBoost);
          directSpec.addAssign(rad.mul(spec));
        });
      });
    });
  });

  // Dynamic lights (up to 4 moving lights: character lantern, ride lights, etc.)
  Loop({ start: int(0), end: uDynCount, type: 'int', condition: '<' }, ({ i }) => {
    const pr = dynBuf.element(i.mul(int(2)));
    const diff = pr.xyz.sub(P);
    const d2 = dot(diff, diff);
    const r2 = pr.w.mul(pr.w);
    const ndRaw = dot(diff, N);

    If(d2.lessThan(r2).and(ndRaw.greaterThan(float(0.0))), () => {
      const cc = dynBuf.element(i.mul(int(2)).add(int(1)));
      const ratio = d2.div(r2);
      const w = clamp(float(1.0).sub(ratio.mul(ratio)), float(0.0), float(1.0));
      const nkFalloff = w.mul(w).div(d2.add(float(2.0)));
      const L = normalize(diff);
      const ndl = max(dot(N, L), float(0.0));
      const rad = cc.rgb.mul(nkFalloff).mul(float(0.82));
      directDiff.addAssign(rad.mul(ndl));

      If(wetFactor.greaterThan(float(0.01)), () => {
        const H = normalize(L.add(V));
        const ndh = max(dot(N, H), float(0.0));
        const spec = pow(ndh, shininess).mul(specNorm).mul(wetFactor).mul(ndl).mul(float(0.28));
        directSpec.addAssign(rad.mul(spec));
      });
    });
  });

  // Afterglow low in the south-west: shapes architectural forms, stops under roofs/arcades
  const duskDir = vec3(-0.6917, 0.3459, 0.6341);
  const duskVis = float(1.0).sub(nkOc.mul(float(0.25)));
  directDiff.addAssign(uDusk.mul(duskVis).mul(max(dot(N, duskDir), float(0.0))));

  // Castle floodlights north of the park wall (the Court skyline landmark)
  If(uFlood.w.greaterThan(float(0.0)).and(P.z.lessThan(uFloodP.x.add(float(1.0)))), () => {
    const fy = P.y.sub(uFloodP.y);
    const fk = uFlood.w
      .mul(smoothstep(uFloodP.x.add(float(1.0)), uFloodP.x.sub(float(1.0)), P.z))
      .mul(mix(uFloodP.w.mul(float(0.35).add(float(0.65).mul(smoothstep(float(-40.0), float(0.0), fy)))), float(1.0), smoothstep(float(-5.0), float(1.5), fy)))
      .mul(mix(float(1.0), float(0.62), clamp(fy.div(uFloodP.z), float(0.0), float(1.0))));
    const fCol = uFlood.rgb.mul(fk).mul(float(0.5));
    const fL1 = vec3(0.3511, -0.2107, 0.9123);
    const fL2 = vec3(-0.3511, -0.2107, 0.9123);
    directDiff.addAssign(fCol.mul(max(dot(N, fL1), float(0.0)).add(max(dot(N, fL2), float(0.0)))));
  });

  // Baked GI directional specular glint on damp/glossy surfaces when volume GI is active
  If(nkBaked.greaterThan(float(0.0)), () => {
    const gl = length(nkGDir);
    If(gl.greaterThan(float(0.05)).and(wetFactor.greaterThan(float(0.01))), () => {
      const gL = nkGDir.div(gl);
      const gNdl = max(dot(N, gL), float(0.0));
      const gH = normalize(gL.add(V));
      const gNdh = max(dot(N, gH), float(0.0));
      const gSpecGain = mix(uBake.z, float(1.0), smoothstep(float(0.2), float(1.0), roughEff));
      directSpec.addAssign(
        nkGI.mul(gl).mul(nkBaked).mul(gSpecGain).mul(gNdl)
          .mul(pow(gNdh, float(24.0))).mul(wetFactor).mul(float(0.22)),
      );
    });
  });

  // Indirect bounce: blurred 2D lamp bounce outside volume, smoothly replaced by real 3D baked GI inside
  const ambUv = clamp(vec2(gx, gz).div(vec2(float(GRID.w), float(GRID.h))), vec2(0.002), vec2(0.998));
  const flatBounce = texture(ambTex, ambUv, float(0.0)).rgb
    .mul(float(2.0))
    .mul(uBounceGain)
    .mul(float(0.75).sub(float(0.25).mul(N.y)))
    .mul(exp(max(P.y, float(0.0)).negate().mul(float(0.07))));

  const volBounce = nkGI
    .mul(max(float(1.0).add(dot(nkGDir, N)), float(0.0)))
    .mul(mix(float(1.0), floorK, float(0.7)));

  const bounce = mix(flatBounce, volBounce, nkBaked);

  // Subtle deep violet-indigo nocturnal floor so dark roofs/alcoves never crush to pure #000
  const nightFloor = vec3(0.008, 0.006, 0.016)
    .mul(float(0.8).add(float(0.2).mul(up)))
    .mul(float(1.0).sub(nkOc.mul(float(0.14))));

  // Subtle wet upward-facing twilight sky Fresnel sheen so wet cobblestones catch crisp sky reflections
  const ndv = clamp(dot(N, V), float(0.0), float(1.0));
  const wetSkyFresnel = pow(float(1.0).sub(ndv), float(4.0)).mul(wetFactor).mul(up).mul(nkSky);
  directSpec.addAssign(vec3(0.09, 0.08, 0.16).mul(wetSkyFresnel));

  // Combine Lambertian direct + indirect bounce + wet specular
  const lambert = directDiff.add(bounce).mul(albedo).mul(float(0.3183));
  const lit = lambert.add(directSpec).add(nightFloor);

  // Soft reflected-light highlight knee (WebGL2 uNkTone = 1.1 knee, 2.4 ceiling) so clusters never blow out
  const peak = max(lit.r, max(lit.g, lit.b));
  const knee = float(1.10);
  const over = peak.sub(knee);
  const rolled = select(
    peak.greaterThan(knee),
    lit.mul(knee.add(over.div(float(1.0).add(over.div(float(1.30))))).div(max(peak, float(1e-4)))),
    lit,
  );

  return rolled;
});

// Lightweight TSL volumetric mist lighting helpers (cached Fn nodes for compact WGSL codegen)
const sampleVolumetricParkLightGPU = Fn(([worldPos]) => {
  const gx = worldPos.x.sub(float(GRID.x0)).mul(float(1 / GRID.cell));
  const gz = worldPos.z.sub(float(GRID.z0)).mul(float(1 / GRID.cell));
  const gUv = clamp(
    worldPos.xz.sub(vec2(GRID.x0, GRID.z0)).div(vec2(GRID.w * GRID.cell, GRID.h * GRID.cell)),
    vec2(0.004, 0.004),
    vec2(0.996, 0.996),
  );
  const lowAlt = exp(max(worldPos.y.sub(float(1.5)), float(0.0)).mul(float(-0.16)));
  const total = texture(ambTex, gUv, float(0.0)).rgb.mul(float(1.4)).mul(lowAlt).toVar();

  const ci = int(floor(gx));
  const cj = int(floor(gz));
  const inGrid = ci.greaterThanEqual(int(0))
    .and(cj.greaterThanEqual(int(0)))
    .and(ci.lessThan(int(GRID.w)))
    .and(cj.lessThan(int(GRID.h)));

  If(inGrid, () => {
    const cellIdx = cj.mul(int(GRID.w)).add(ci);
    const cell = cellBuf.element(cellIdx);
    const first = int(cell.x);
    const count = min(int(cell.y), int(3));

    Loop({ start: int(0), end: count, type: 'int', condition: '<' }, ({ i }) => {
      const idx = first.add(i);
      const pr = gridPosRadBuf.element(idx);
      const diff = pr.xyz.sub(worldPos);
      const d2 = dot(diff, diff);
      const r2 = pr.w.mul(pr.w);

      If(d2.lessThan(r2), () => {
        const cc = gridColCodeBuf.element(idx);
        const ratio = d2.div(max(r2, float(1e-4)));
        const w = clamp(float(1.0).sub(ratio.mul(ratio)), float(0.0), float(1.0));
        const scatterAtten = w.mul(w).div(d2.add(float(1.8)));
        total.addAssign(cc.rgb.mul(scatterAtten).mul(float(0.48)));
      });
    });
  });

  return total;
});

const sampleVolumetricParkLightFallback = Fn(([worldPos]) => {
  const gUv = clamp(
    worldPos.xz.sub(vec2(GRID.x0, GRID.z0)).div(vec2(GRID.w * GRID.cell, GRID.h * GRID.cell)),
    vec2(0.004, 0.004),
    vec2(0.996, 0.996),
  );
  const lowAlt = exp(max(worldPos.y.sub(float(1.5)), float(0.0)).mul(float(-0.16)));
  return texture(ambTex, gUv, float(0.0)).rgb.mul(float(1.4)).mul(lowAlt);
});

/**
 * Sample 3D park volumetric light at worldPos: low-altitude 2D street bounce (`ambTex`, mip 0)
 * plus up to 3 local 4 m spatial-grid lamps on WebGPU (guarded off on WebGL fallback).
 */
export function sampleVolumetricParkLight(worldPos, isWebGPU = true) {
  return isWebGPU ? sampleVolumetricParkLightGPU(worldPos) : sampleVolumetricParkLightFallback(worldPos);
}

/**
 * Attach Nocturne's WebGPU spatial-grid lamp lighting + real baked shadows/GI node to a NodeMaterial.
 * Preserves any existing emissive color/map/intensity/emissiveNode with hue-preserving HDR rolloff.
 */
export function applyNocturneLightNode(mat, { albedoNode = null, roughnessNode = null, character = false } = {}) {
  if (!mat || !mat.isNodeMaterial || mat.userData?.nkLitNode) return mat;

  let albedo = albedoNode
    || (mat.colorNode ? mat.colorNode.rgb : null)
    || (mat.map ? texture(mat.map).rgb.mul(color(mat.color || 0xffffff)) : color(mat.color || 0xffffff));
  if (!albedoNode && mat.vertexColors) {
    albedo = albedo.mul(attribute('color', 'vec3'));
  }

  let baseEmissive = null;
  if (mat.emissiveNode) {
    baseEmissive = mat.emissiveNode;
  } else if (mat.emissive && (mat.emissive.r > 0 || mat.emissive.g > 0 || mat.emissive.b > 0) && (mat.emissiveIntensity ?? 1) > 0) {
    const emInt = float(mat.emissiveIntensity ?? 1);
    baseEmissive = mat.emissiveMap
      ? texture(mat.emissiveMap).rgb.mul(color(mat.emissive)).mul(emInt)
      : color(mat.emissive).mul(emInt);
  }

  // Storage buffers require native WebGPU backend; skip storage loop on WebGL fallback or ?nolightnode=1
  const skipLightNode = typeof location !== 'undefined' && new URLSearchParams(location.search).has('nolightnode');
  if (skipLightNode || (typeof window !== 'undefined' && window.__nk?.renderer?.backend && !window.__nk.renderer.backend.isWebGPUBackend)) {
    if (character) {
      const charFallbackFill = albedo.mul(vec3(0.24, 0.21, 0.28));
      mat.emissiveNode = baseEmissive ? baseEmissive.add(charFallbackFill) : charFallbackFill;
      mat.needsUpdate = true;
    }
    mat.userData = { ...(mat.userData || {}), nkLitNode: true };
    return mat;
  }

  const rough = roughnessNode
    || mat.roughnessNode
    || float(mat.roughness ?? 0.7);

  let lampNode = computeNocturneLight(albedo, rough);
  if (character) {
    // WebGL2 warm character lighting boost + subtle warm ambient/sky wrap fill so characters never crush between lamps
    lampNode = lampNode.mul(vec3(1.22, 1.12, 1.06)).add(albedo.mul(vec3(0.22, 0.19, 0.28)));
  }

  if (baseEmissive) {
    // Hue-preserving emissive rolloff above 1.25 (max ~2.8) matching WebGL2 so windows & lanterns stay rich amber
    const emMax = max(baseEmissive.r, max(baseEmissive.g, baseEmissive.b));
    const emOver = emMax.sub(float(1.25));
    const rolledEm = select(
      emMax.greaterThan(float(1.25)),
      baseEmissive.mul(float(1.25).add(emOver.div(float(1.0).add(emOver.div(float(1.55))))).div(max(emMax, float(1e-4)))),
      baseEmissive,
    );
    mat.emissiveNode = rolledEm.add(lampNode);
  } else {
    mat.emissiveNode = lampNode;
  }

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

  // Deep nocturnal twilight vertical gradient (rich violet-indigo zenith, dark ground)
  const grad = g.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0.00, '#070514');
  grad.addColorStop(0.28, '#130e2c');
  grad.addColorStop(0.46, '#231740');
  grad.addColorStop(0.52, '#321f45');
  grad.addColorStop(0.58, '#140d21');
  grad.addColorStop(1.00, '#080610');
  g.fillStyle = grad;
  g.fillRect(0, 0, w, h);

  const drawGlow = (cx, cy, r, rgba0, rgba1) => {
    const rg = g.createRadialGradient(cx, cy, 0, cx, cy, r);
    rg.addColorStop(0, rgba0);
    rg.addColorStop(1, rgba1);
    g.fillStyle = rg;
    g.fillRect(cx - r, cy - r, r * 2, r * 2);
  };
  drawGlow(w * 0.62, h * 0.24, 34, 'rgba(170, 190, 248, 0.50)', 'rgba(170, 190, 248, 0)');
  drawGlow(w * 0.20, h * 0.50, 26, 'rgba(255, 184, 102, 0.42)', 'rgba(255, 184, 102, 0)');
  drawGlow(w * 0.48, h * 0.51, 22, 'rgba(255, 160, 88, 0.36)', 'rgba(255, 160, 88, 0)');
  drawGlow(w * 0.78, h * 0.49, 24, 'rgba(255, 92, 168, 0.28)', 'rgba(255, 92, 168, 0)');
  drawGlow(w * 0.88, h * 0.52, 20, 'rgba(63, 226, 255, 0.26)', 'rgba(63, 226, 255, 0)');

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
  let busy = false;
  let listData = null;

  if (!uniforms.uNkLand.value) {
    const none = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
    none.needsUpdate = true;
    uniforms.uNkLand.value = none;
    uniforms.uNkTop.value = none;
  }

  // Worker pool for lamps.bin / volume.bin decompression AND spatial cell grid sorting
  const jobs = pool(new URL('../light/bake.worker.js', import.meta.url), {
    size: 1,
    fallback: (m) => {
      if (m.do !== 'grid') throw new Error('no worker');
      return buildGrid(m.lamps, m.grid, m.per, null, m.soft || 0);
    },
  });
  const baked = bakedLight(renderer, jobs);
  let lastSoft = baked.soft;
  // Re-sort the spatial grid once lamps.bin or volume.bin arrives so every lamp gets its shadow code & culling
  for (const p of [baked.lamps, baked.volume]) p?.then((ok) => { if (ok) dirty = true; });

  async function rebuild() {
    dirty = false;
    if (busy || !lights.length) return;
    busy = true;
    const lamps = new Float32Array(lights.length * 8);
    for (let i = 0; i < lights.length; i++) {
      const l = lights[i];
      lamps.set(
        [l.x, l.y, l.z, l.radius, l.color.r * l.power, l.color.g * l.power, l.color.b * l.power, luma(l.color) * l.power],
        i * 8,
      );
    }
    try {
      const out = await jobs.run(
        { do: 'grid', lamps, grid: GRID, per: PER_CELL, soft: baked.soft },
        [lamps.buffer],
      );
      take(out);
    } catch (e) {
      console.warn('[lighting] grid', e);
    }
    busy = false;
  }

  function take(o) {
    listData = o.list;
    const totalEntries = Math.min(o.stats?.entries ?? 0, MAX_GRID_ENTRIES);

    // Copy cell table with strict bounds clamping against MAX_GRID_ENTRIES
    for (let k = 0; k < NUM_CELLS; k++) {
      const o4 = k * 4;
      const first = o.cells[o4];
      const rawCount = o.cells[o4 + 1];
      if (first >= 0 && first < MAX_GRID_ENTRIES && rawCount > 0) {
        cellArr[o4] = first;
        cellArr[o4 + 1] = Math.min(rawCount, MAX_GRID_ENTRIES - first);
      } else {
        cellArr[o4] = 0;
        cellArr[o4 + 1] = 0;
      }
      cellArr[o4 + 2] = 0;
      cellArr[o4 + 3] = 0;
    }
    cellAttr.needsUpdate = true;

    // Unpack interleaved 8-float entries [x,y,z,rad, r*p,g*p,b*p,code] into two vec4 storage buffers
    const list = o.list;
    for (let e = 0; e < totalEntries; e++) {
      const src = e * 8;
      const dst = e * 4;
      gridPosRadArr[dst] = list[src];
      gridPosRadArr[dst + 1] = list[src + 1];
      gridPosRadArr[dst + 2] = list[src + 2];
      gridPosRadArr[dst + 3] = list[src + 3];
      gridColCodeArr[dst] = list[src + 4];
      gridColCodeArr[dst + 1] = list[src + 5];
      gridColCodeArr[dst + 2] = list[src + 6];
      gridColCodeArr[dst + 3] = list[src + 7];
    }
    gridPosRadAttr.needsUpdate = true;
    gridColCodeAttr.needsUpdate = true;

    // Upload blurred 2D flat bounce map (stored at 0.5x in RGBA8Unorm -> * 2.0 in shader)
    for (let k = 0; k < NUM_CELLS; k++) {
      for (let c = 0; c < 3; c++) {
        const v = o.amb[k * 3 + c] * 0.032;
        const softV = v / (1 + v * 0.9);
        ambData[k * 4 + c] = Math.min(255, Math.max(0, Math.round(softV * 0.5 * 255)));
      }
      ambData[k * 4 + 3] = 255;
    }
    ambTex.needsUpdate = true;

    api.stats = { ...o.stats, total: lights.length, packed: totalEntries };
  }

  function packDynamicTail() {
    let count = 0;
    for (let i = 0; i < dyn.length && count < DYNAMIC; i++) {
      const d = dyn[i];
      if (!d || d.intensity <= 0.001 || d.radius <= 0.05) continue;
      const o = count * 8;
      dynArr[o] = d.position.x;
      dynArr[o + 1] = d.position.y;
      dynArr[o + 2] = d.position.z;
      dynArr[o + 3] = d.radius;
      dynArr[o + 4] = d.color.r * d.intensity * UNIT;
      dynArr[o + 5] = d.color.g * d.intensity * UNIT;
      dynArr[o + 6] = d.color.b * d.intensity * UNIT;
      dynArr[o + 7] = 0;
      count++;
    }
    dynAttr.needsUpdate = true;
    uDynCount.value = count;
  }

  // ---------------------------------------------------------------- moody nocturnal rig (WebGL2 parity)
  const hemi = new THREE.HemisphereLight(0x8d88e0, 0x3b2345, 0.46);
  const moon = new THREE.DirectionalLight(0xb6b4ec, 0.85);
  moon.position.copy(MOON_DIR).multiplyScalar(280);
  moon.target.position.set(0, 0, 0);
  moon.castShadow = true;
  const sc = moon.shadow.camera;
  sc.left = -180;
  sc.right = 180;
  sc.top = 180;
  sc.bottom = -180;
  sc.near = 15;
  sc.far = 560;
  moon.shadow.mapSize.set(2048, 2048);
  moon.shadow.bias = -0.0004;
  moon.shadow.normalBias = 0.10;
  moon.shadow.radius = 1.8;

  // Afterglow low in the south-west (applied in TSL shader so it stops under roofs; not added to scene)
  const dusk = new THREE.DirectionalLight(0xff8a78, 0.35);
  dusk.position.set(-60, 30, 55);

  scene.add(hemi, moon, moon.target);

  // Procedural twilight PMREM environment map for crisp wet cobblestone & metal reflections
  const env = buildTwilightEnv(renderer);
  if (env) {
    scene.environment = env;
    scene.environmentIntensity = 0.58;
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

    /** Replace all fixed lights at once and schedule spatial grid rebuild. */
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
      dirty = true;
      if (!busy) rebuild();
    },

    /** Adjust nocturnal atmosphere without breaking moody contrast. */
    setAtmosphere({ hemiIntensity, moonIntensity, envIntensity } = {}) {
      if (hemiIntensity !== undefined) hemi.intensity = hemiIntensity;
      if (moonIntensity !== undefined) moon.intensity = moonIntensity;
      if (envIntensity !== undefined) scene.environmentIntensity = envIntensity;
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

    /** One of a few lights that may move or change every frame (no grid rebuild). */
    dynamic({ color: col = '#ffffff', intensity = 0, radius = 12 } = {}) {
      if (dyn.length >= DYNAMIC) return null;
      const i = dyn.length;
      const d = { position: new THREE.Vector3(0, -100, 0), color: new THREE.Color(col), intensity, radius, index: i };
      dyn.push(d);
      return d;
    },

    /** Dominant lamp direction at a point on the ground (O(8) cell lookup, used by contact shadows). */
    from(x, y, z, out) {
      const i = Math.floor((x - GRID.x0) / GRID.cell), j = Math.floor((z - GRID.z0) / GRID.cell);
      if (i < 0 || j < 0 || i >= GRID.w || j >= GRID.h || !listData) return false;
      const k = (j * GRID.w + i) * 4, first = cellArr[k], n = Math.min(8, cellArr[k + 1]);
      let sx = 0, sy = 0, sz = 0, all = 0;
      for (let e = first; e < first + n; e++) {
        const o = e * 8;
        const dx = listData[o] - x, dy = listData[o + 1] - y, dz = listData[o + 2] - z;
        const d2 = dx * dx + dy * dy + dz * dz, r2 = listData[o + 3] ** 2;
        if (d2 >= r2) continue;
        const win = 1 - (d2 / r2) ** 2;
        const v = (listData[o + 4] * 0.2126 + listData[o + 5] * 0.7152 + listData[o + 6] * 0.0722) * win * win / (d2 + 2);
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

    /** Dominant shadow-casting lamp position at a point on the ground (O(8) cell lookup). */
    lampAt(x, y, z, out) {
      const i = Math.floor((x - GRID.x0) / GRID.cell), j = Math.floor((z - GRID.z0) / GRID.cell);
      if (i < 0 || j < 0 || i >= GRID.w || j >= GRID.h || !listData) return false;
      const k = (j * GRID.w + i) * 4, first = cellArr[k], n = Math.min(8, cellArr[k + 1]);
      let sx = 0, sy = 0, sz = 0, sw = 0, sv = 0, all = 0;
      for (let e = first; e < first + n; e++) {
        const o = e * 8;
        const dx = listData[o] - x, dy = listData[o + 1] - y - 1, dz = listData[o + 2] - z;
        const d2 = dx * dx + dy * dy + dz * dz, r2 = listData[o + 3] ** 2;
        if (d2 >= r2) continue;
        const win = 1 - (d2 / r2) ** 2;
        const high = Math.min(1, Math.max(0, (dy - 0.2) / 1.2));
        const v = (listData[o + 4] * 0.2126 + listData[o + 5] * 0.7152 + listData[o + 6] * 0.0722) * win * win / (d2 + 2);
        all += v;
        const w = (v * high) ** 3;
        sx += listData[o] * w;
        sy += listData[o + 1] * w;
        sz += listData[o + 2] * w;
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
      const cap = Math.min(PER_CELL, Math.max(4, perPixel));
      uniforms.uNkGrid.value.w = cap;
      uMaxCellLights.value = cap;
      shadowsOn = shadows;
      moon.castShadow = shadows;
      const sz = Math.min(shadowSize, isTouch() ? 2048 : 4096);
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
      uDusk.value.copy(uniforms.uNkDusk.value);
      uBounceGain.value = uniforms.uNkParams.value.x;
      uFlood.value.copy(uniforms.uNkFlood.value);
      uFloodP.value.copy(uniforms.uNkFloodP.value);

      if ((scanTimer -= dt) <= 0) { scanTimer = 0.5; scanning ||= scan(); }
      if (scanning?.next().done) scanning = null;
      if (settle > 0 && (settle -= dt) <= 0) {
        api.refreshShadows();
        listeners.forEach((fn) => { try { fn(); } catch (e) { console.warn('[lighting] listener failed', e); } });
      }
      if (baked.soft !== lastSoft) {
        lastSoft = baked.soft;
        dirty = true;
      }
      if (dirty && !busy) rebuild();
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
