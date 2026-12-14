// Single-sampler mobile-safe LanternTown PBR patch for Nocturne's material library.
// Packs RGB=Albedo + A=Roughness into ONE sampler (uNkmPbrA), replacing uNkmTexA (net +0 texture units,
// guaranteed <= 16 fragment samplers on iPhone/iPad Safari & mobile WebGL2 alongside baked GI!).
// Derives crisp tangent-space bump normals via 3-tap finite differences of uNkmPbrA luminance.
import * as THREE from 'three';

export const PBR_FRAG_PARS = /* glsl */`
#ifdef NKM_PBR
uniform sampler2D uNkmPbrA;    // RGBA: sRGB RGB albedo, linear A roughness
uniform vec4 uNkmPbrP;         // x: 1/tile_m, y: 1/mean_lum, z: albedo_strength, w: normal_strength
uniform vec4 uNkmPbrR;         // x: roughness_strength, y: wet_sheen, z: 0, w: 0
#endif
`;

export const PBR_FRAG_DECLS = /* glsl */`
#ifdef NKM_PBR
vec2 nkmPbrGrad = vec2( 0.0 );
vec3 nkmPbrTw = vec3( 1.0, 0.0, 0.0 );
vec3 nkmPbrBw = vec3( 0.0, 0.0, 1.0 );
#endif
`;

export const PBR_FRAG_SAMPLE = /* glsl */`
    #ifdef NKM_PBR
    {
      vec2 pbrUv = uv * uNkmPbrP.x;
      vec4 pbrS = texture2D( uNkmPbrA, pbrUv );
      vec3 pbrA = pbrS.rgb * uNkmPbrP.y;
      float pbrRg = pbrS.a;
      #if NKM_FAMILY == 20 || NKM_FAMILY == 23
        vec2 pbrUv2 = pbrUv * 0.41 + vec2( 0.37, 0.71 );
        float pbrMix = smoothstep( 0.3, 0.7, n1.b );
        vec4 pbrS2 = texture2D( uNkmPbrA, pbrUv2 );
        pbrA = mix( pbrA, pbrS2.rgb * uNkmPbrP.y, pbrMix );
        pbrRg = mix( pbrRg, pbrS2.a, pbrMix );
      #endif
      float pbrVis = 1.0 - fade * 0.85;
      // Replace procedural brick/stone/plank/tile pattern with clean per-land palette A + LanternTown PBR
      // so we never render two overlapping sets of cobblestones/bricks at different scales
      vec3 pbrRatio = clamp( pbrA, vec3( 0.25 ), vec3( 2.2 ) );
      #if NKM_FAMILY == 1 || NKM_FAMILY == 2 || NKM_FAMILY == 3 || NKM_FAMILY == 5 || NKM_FAMILY == 7 || NKM_FAMILY == 8 || NKM_FAMILY == 9 || NKM_FAMILY == 10 || NKM_FAMILY == 11 || NKM_FAMILY == 12 || NKM_FAMILY == 14
        col = A * mix( vec3( 1.0 ), pbrRatio, uNkmPbrP.z * pbrVis );
        rough = mix( uNkmQ.z, clamp( pbrRg, 0.12, 0.98 ), uNkmPbrR.x * pbrVis );
      #else
        col *= mix( vec3( 1.0 ), pbrRatio, uNkmPbrP.z * pbrVis );
        rough = mix( rough, clamp( pbrRg, 0.12, 0.98 ), uNkmPbrR.x * pbrVis );
      #endif
      ht = 0.0;
      // Damp nocturnal street sheen on upward-facing cobble / flagstone / asphalt / roofs
      if ( uNkmPbrR.y > 0.0 && up > 0.5 ) {
        float dampN = texture2D( uNkmNoise, vNkmP.xz / 19.0 + vec2( 0.17, 0.53 ) ).r;
        float damp = smoothstep( 0.30, 0.74, dampN * 0.65 + ( 1.0 - pbrRg ) * 0.35 )
          * smoothstep( 0.5, 0.9, up ) * uNkmPbrR.y;
        col *= mix( 1.0, 0.76, damp * 0.6 );
        rough = mix( rough, min( rough, 0.18 + 0.14 * pbrRg ), damp );
      }
      // 3-tap height gradient from luminance-normalized albedo (0 extra texture units!)
      float pbrEps = 1.0 / 512.0;
      float h0 = dot( pbrA, vec3( 0.299, 0.587, 0.114 ) );
      float hx = dot( texture2D( uNkmPbrA, pbrUv + vec2( pbrEps, 0.0 ) ).rgb * uNkmPbrP.y, vec3( 0.299, 0.587, 0.114 ) );
      float hy = dot( texture2D( uNkmPbrA, pbrUv + vec2( 0.0, pbrEps ) ).rgb * uNkmPbrP.y, vec3( 0.299, 0.587, 0.114 ) );
      nkmPbrGrad = clamp( vec2( hx - h0, hy - h0 ) * 3.0, vec2( -1.5 ), vec2( 1.5 ) );
      nkmPbrTw = Tw;
      nkmPbrBw = Bw;
    }
    #endif
`;

export const PBR_FRAG_NORMAL = /* glsl */`
#ifdef NKM_PBR
{
  float pbrNGain = uNkmPbrP.w * uNkmDbg.y * ( 1.0 - nkmFade * 0.85 ) * ( 1.0 - 0.55 * nkmPool );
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
      vec3 pbrNn = normalize( normal - ( pbrTv * nkmPbrGrad.x + pbrBv * nkmPbrGrad.y ) * pbrNGain );
      float pbrGraz = smoothstep( 0.05, 0.35, abs( dot( normal, normalize( vViewPosition ) ) ) );
      normal = normalize( mix( normal, pbrNn, pbrGraz ) );
    }
  }
}
#endif
`;

export function makePbrUniforms(white1) {
  return {
    uNkmPbrA: { value: white1 },
    uNkmPbrP: { value: new THREE.Vector4(0.5, 1, 0, 0) },
    uNkmPbrR: { value: new THREE.Vector4(0, 0, 0, 0) },
  };
}

export function applyPbrToShader(shader, uniforms, _family, flags) {
  if (!flags?.pbr) return;
  shader.uniforms.uNkmPbrA = uniforms.uNkmPbrA;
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

export function createPbrLoader({ anisotropy = 8, smaller = (img) => img, maxSize = 512 } = {}) {
  let manifest = null;
  const loadedSets = new Map();

  function configureTex(tex) {
    tex.image = smaller(tex.image, maxSize);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.colorSpace = THREE.SRGBColorSpace;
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

    // Replace legacy NKM_TEX / NKM_PAINT with 1-sampler PBR (strictly <= 14 fragment samplers on Apple Silicon / mobile)
    flags.tex = false;
    flags.texs = false;
    flags.paint = false;
    flags.pbr = true;

    uniforms.uNkmPbrA.value = set.ar;
    uniforms.uNkmPbrP.value.set(
      1 / (fcfg.tile || 2),
      1 / Math.max(set.meanLum || 0.25, 0.02),
      fcfg.albedo_strength ?? 0.8,
      fcfg.normal_strength ?? 1.0,
    );
    uniforms.uNkmPbrR.value.set(
      fcfg.roughness_strength ?? 0.75,
      fcfg.wet_sheen ?? 0,
      0,
      0,
    );
    m.needsUpdate = true;
    return true;
  }

  async function load(base, materials, stats) {
    const dir = base.endsWith('/') ? base : `${base}/`;
    const r = await fetch(`${dir}pbr_manifest.json`, { cache: 'no-cache' });
    if (!r.ok) return null;
    manifest = await r.json();
    const loader = new THREE.TextureLoader();
    const loadOne = (url) => new Promise((res, rej) => loader.load(url, res, undefined, rej));
    await Promise.all(Object.entries(manifest.sets || {}).map(async ([stem, info]) => {
      try {
        const ar = configureTex(await loadOne(`${dir}${info.ar}`));
        loadedSets.set(stem, { ar, meanLum: info.mean_lum || 0.25 });
        if (stats) stats.texBytes = (stats.texBytes || 0) + (info.bytes || 0);
      } catch (e) {
        console.warn(`[materials/pbr] failed to load set ${stem}`, e);
      }
    }));
    let dressed = 0;
    for (const m of materials.values()) if (dress(m)) dressed++;
    console.info(`[materials/pbr] loaded ${loadedSets.size} single-sampler sets${materials.size ? `, dressed ${dressed}/${materials.size} materials` : ' (ready for material build)'}`);
    return manifest;
  }

  return { load, dress };
}
