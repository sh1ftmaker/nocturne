// World-space LanternTown PBR (albedo + normal + ORM + wet-street sheen) patch for Nocturne's material library.
// Hooks cleanly into src/materials/shader.js and src/materials/library.js without needing mesh UVs.
// Texture unit budget: adds +3 samplers (uNkmPbrA, uNkmPbrN, uNkmPbrORM) and disables uNkmTexA (-1),
// net +2 texture units (~9-11 total, safely under mobile WebGL2's 16-texture-unit limit).
import * as THREE from 'three';

export const PBR_FRAG_PARS = /* glsl */`
#ifdef NKM_PBR
uniform sampler2D uNkmPbrA;    // sRGB tileable albedo
uniform sampler2D uNkmPbrN;    // linear tangent-space normal map (OpenGL +Y)
uniform sampler2D uNkmPbrORM;  // linear R=AO, G=Roughness, B=Metalness
uniform vec4 uNkmPbrP;         // x: 1/tile_m, y: 1/mean_lum, z: albedo_strength, w: normal_strength
uniform vec4 uNkmPbrR;         // x: roughness_strength, y: wet_sheen, z: unused, w: unused
#endif
`;

export const PBR_FRAG_DECLS = /* glsl */`
#ifdef NKM_PBR
vec3 nkmPbrT = vec3( 0.0, 0.0, 1.0 );
vec3 nkmPbrTw = vec3( 1.0, 0.0, 0.0 );
vec3 nkmPbrBw = vec3( 0.0, 0.0, 1.0 );
#endif
`;

// Injected inside FRAG_COLOR (when uNkmDbg.x < 0.5) right after the family pattern block.
// Uses shader.js's existing world-space face-aligned uv + orthonormal (Tw, Bw, Ng) basis.
export const PBR_FRAG_SAMPLE = /* glsl */`
    #ifdef NKM_PBR
    {
      vec2 pbrUv = uv * uNkmPbrP.x;
      vec3 pbrA = texture2D( uNkmPbrA, pbrUv ).rgb * uNkmPbrP.y;
      vec3 pbrN = texture2D( uNkmPbrN, pbrUv ).xyz * 2.0 - 1.0;
      vec3 pbrORM = texture2D( uNkmPbrORM, pbrUv ).rgb;
      #if NKM_FAMILY == 20 || NKM_FAMILY == 23
        // Dual-scale stochastic blend on large rock cliffs and asphalt to eliminate tiling
        vec2 pbrUv2 = pbrUv * 0.41 + vec2( 0.37, 0.71 );
        float pbrMix = smoothstep( 0.3, 0.7, n1.b );
        pbrA = mix( pbrA, texture2D( uNkmPbrA, pbrUv2 ).rgb * uNkmPbrP.y, pbrMix );
        pbrN = normalize( mix( pbrN, texture2D( uNkmPbrN, pbrUv2 ).xyz * 2.0 - 1.0, pbrMix ) );
        pbrORM = mix( pbrORM, texture2D( uNkmPbrORM, pbrUv2 ).rgb, pbrMix );
      #endif
      float pbrVis = 1.0 - fade * 0.85;
      // Preserve Nocturne's per-land colour palette: modulate by luminance-normalized PBR albedo
      vec3 pbrRatio = clamp( pbrA, vec3( 0.28 ), vec3( 2.1 ) );
      col *= mix( vec3( 1.0 ), pbrRatio, uNkmPbrP.z * pbrVis );
      // Subtle micro-AO from ORM.r
      col *= mix( vec3( 1.0 ), 0.55 + 0.45 * pbrORM.r, uNkmPbrP.z * 0.65 * pbrVis );
      // Blend real PBR roughness (ORM.g) into the family's base roughness
      rough = mix( rough, clamp( pbrORM.g, 0.08, 0.98 ), uNkmPbrR.x * pbrVis );
      // Damp nocturnal street sheen on upward-facing cobble / flagstone / asphalt / roofs
      if ( uNkmPbrR.y > 0.0 && up > 0.5 ) {
        float dampN = texture2D( uNkmPuddle, vNkmP.xz / 19.0 + vec2( 0.17, 0.53 ) ).r;
        float damp = smoothstep( 0.28, 0.72, dampN * 0.65 + ( 1.0 - pbrORM.g ) * 0.35 )
          * smoothstep( 0.5, 0.9, up ) * uNkmPbrR.y;
        col *= mix( 1.0, 0.72, damp * 0.65 );
        rough = mix( rough, min( rough, 0.16 + 0.14 * pbrORM.g ), damp );
      }
      nkmPbrT = pbrN;
      nkmPbrTw = Tw;
      nkmPbrBw = Bw;
    }
    #endif
`;

// Injected inside FRAG_NORMAL right after shader.js's procedural height bump.
export const PBR_FRAG_NORMAL = /* glsl */`
#ifdef NKM_PBR
{
  float pbrNGain = uNkmPbrP.w * uNkmDbg.y * ( 1.0 - nkmFade * 0.9 ) * ( 1.0 - 0.92 * nkmPool );
  if ( pbrNGain > 0.001 ) {
    vec3 pbrTvRaw = ( viewMatrix * vec4( nkmPbrTw, 0.0 ) ).xyz;
    vec3 pbrBvRaw = ( viewMatrix * vec4( nkmPbrBw, 0.0 ) ).xyz;
    pbrTvRaw -= normal * dot( pbrTvRaw, normal );
    pbrBvRaw -= normal * dot( pbrBvRaw, normal );
    float pbrTL = dot( pbrTvRaw, pbrTvRaw );
    float pbrBL = dot( pbrBvRaw, pbrBvRaw );
    if ( pbrTL > 1e-6 && pbrBL > 1e-6 ) {
      vec3 pbrTv = pbrTvRaw * inversesqrt( pbrTL );
      vec3 pbrBv = pbrBvRaw * inversesqrt( pbrBL );
      vec3 pbrNn = normalize(
        pbrTv * ( nkmPbrT.x * pbrNGain ) +
        pbrBv * ( nkmPbrT.y * pbrNGain ) +
        normal * max( nkmPbrT.z, 0.15 )
      );
      float pbrGraz = smoothstep( 0.05, 0.35, abs( dot( normal, normalize( vViewPosition ) ) ) );
      normal = normalize( mix( normal, pbrNn, pbrGraz ) );
    }
  }
}
#endif
`;

/** Create default per-material PBR uniforms (safe 1x1 fallbacks before textures load). */
export function makePbrUniforms(white1) {
  return {
    uNkmPbrA: { value: white1 },
    uNkmPbrN: { value: white1 },
    uNkmPbrORM: { value: white1 },
    uNkmPbrP: { value: new THREE.Vector4(0.5, 1, 0, 0) },
    uNkmPbrR: { value: new THREE.Vector4(0, 0, 0, 0) },
  };
}

/**
 * Patch a shader already modified by shader.js's inject(shader, uniforms, family, flags).
 * Call this right after inject(...) inside library.js's m.onBeforeCompile when flags.pbr is true.
 */
export function applyPbrToShader(shader, uniforms, _family, flags) {
  if (!flags?.pbr) return;
  shader.uniforms.uNkmPbrA = uniforms.uNkmPbrA;
  shader.uniforms.uNkmPbrN = uniforms.uNkmPbrN;
  shader.uniforms.uNkmPbrORM = uniforms.uNkmPbrORM;
  shader.uniforms.uNkmPbrP = uniforms.uNkmPbrP;
  shader.uniforms.uNkmPbrR = uniforms.uNkmPbrR;

  shader.fragmentShader = shader.fragmentShader
    .replace('#define NKM_FAMILY ', '#define NKM_PBR\n#define NKM_FAMILY ')
    .replace('uniform vec3 uNkmR3;', `uniform vec3 uNkmR3;\n${PBR_FRAG_PARS}`)
    .replace(
      'float nkmRough = uNkmQ.z, nkmMetal = uNkmQ.w, nkmHt = 0.0, nkmPool = 0.0, nkmFade = 0.0;',
      `float nkmRough = uNkmQ.z, nkmMetal = uNkmQ.w, nkmHt = 0.0, nkmPool = 0.0, nkmFade = 0.0;\n${PBR_FRAG_DECLS}`,
    )
    .replace(
      '// what no two stones, houses or metres share:',
      `${PBR_FRAG_SAMPLE}\n    // what no two stones, houses or metres share:`,
    )
    .replace('#if NKM_FAMILY == 15', `${PBR_FRAG_NORMAL}\n#if NKM_FAMILY == 15`);
}

/**
 * Creates a PBR manifest/texture loader and material dresser for library.js.
 * Usage in library.js:
 *   const pbr = createPbrLoader({ anisotropy, smaller, maxSize: SCENERY });
 *   // in dress(m): pbr.dress(m);
 *   // on api: loadPbr: (base) => pbr.load(base, materials, stats),
 */
export function createPbrLoader({ anisotropy = 8, smaller = (img) => img, maxSize = 512 } = {}) {
  const flatNormal = new THREE.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1);
  flatNormal.needsUpdate = true;
  const flatOrm = new THREE.DataTexture(new Uint8Array([255, 192, 0, 255]), 1, 1);
  flatOrm.needsUpdate = true;

  let manifest = null;
  const loadedSets = new Map(); // stem -> { albedo, normal, orm, meanLum }

  function configureTex(tex, isSrgb) {
    tex.image = smaller(tex.image, maxSize);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.colorSpace = isSrgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    tex.anisotropy = anisotropy;
    tex.needsUpdate = true;
    return tex;
  }

  function dress(m) {
    if (!manifest || !m?.userData?.nkm) return false;
    const { family, uniforms, flags } = m.userData.nkm;
    if (flags.local || flags.pbr) return false;
    const fcfg = manifest.families?.[family];
    if (!fcfg) return false;
    const set = loadedSets.get(fcfg.set);
    if (!set) return false;

    // Disable legacy single-channel NKM_TEX when full PBR is active (saves 1 texture unit)
    flags.tex = false;
    flags.texs = false;
    flags.pbr = true;

    uniforms.uNkmPbrA.value = set.albedo;
    uniforms.uNkmPbrN.value = set.normal || flatNormal;
    uniforms.uNkmPbrORM.value = set.orm || flatOrm;
    uniforms.uNkmPbrP.value.set(
      1 / (fcfg.tile_m || 2.0),
      1 / Math.max(set.meanLum || 0.25, 0.02),
      fcfg.albedo_strength ?? 0.55,
      fcfg.normal_strength ?? 0.8,
    );
    uniforms.uNkmPbrR.value.set(
      fcfg.roughness_strength ?? 0.55,
      fcfg.wet_sheen ?? 0.0,
      0,
      0,
    );
    m.needsUpdate = true;
    return true;
  }

  async function load(baseUrl, materialsMap, stats) {
    const base = baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`;
    const res = await fetch(`${base}pbr_manifest.json`, { cache: 'no-cache' });
    if (!res.ok) return false;
    manifest = await res.json();

    const loader = new THREE.TextureLoader();
    const stems = Object.keys(manifest.sets || {});

    await Promise.all(stems.map(async (stem) => {
      const cfg = manifest.sets[stem];
      if (!cfg?.albedo) return;
      try {
        const [a, n, orm] = await Promise.all([
          loader.loadAsync(base + cfg.albedo).then((t) => configureTex(t, true)),
          cfg.normal ? loader.loadAsync(base + cfg.normal).then((t) => configureTex(t, false)) : Promise.resolve(null),
          cfg.orm ? loader.loadAsync(base + cfg.orm).then((t) => configureTex(t, false)) : Promise.resolve(null),
        ]);
        loadedSets.set(stem, { albedo: a, normal: n, orm, meanLum: cfg.mean_lum || 0.25 });
        if (stats) {
          for (const t of [a, n, orm]) {
            if (t?.image) stats.texBytes = (stats.texBytes || 0) + Math.round(t.image.width * t.image.height * 4 * 1.333);
          }
        }
      } catch (e) {
        console.warn(`[materials/pbr] failed to load set ${stem}`, e);
      }
    }));

    if (materialsMap) {
      for (const m of materialsMap.values()) dress(m);
    }
    return true;
  }

  return { load, dress, loadedSets };
}
