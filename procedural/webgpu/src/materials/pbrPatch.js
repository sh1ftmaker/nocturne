// WebGPU + TSL LanternTown PBR loader for Nocturne's material library.
// Loads packed RGBA textures (RGB = sRGB Albedo, A = linear Roughness) from pbr_manifest.json
// and binds them directly into each MeshStandardNodeMaterial's TSL TextureNode & uniforms.
import * as THREE from 'three';

export function makePbrUniforms(white1) {
  return {
    uNkmPbrA: { value: white1 },
    uNkmPbrP: { value: new THREE.Vector4(0.5, 1, 0, 0) },
    uNkmPbrR: { value: new THREE.Vector4(0, 0, 0, 0) },
  };
}

// Legacy WebGL shim (no-op under WebGPU/TSL)
export function applyPbrToShader() {}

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
    const { family, uniforms, flags, tsl } = m.userData.nkm;
    if (flags.local || flags.pbr) return false;
    const fcfg = manifest.families?.[family];
    if (!fcfg) return false;
    const set = loadedSets.get(fcfg.set);
    if (!set) return false;

    flags.tex = false;
    flags.texs = false;
    flags.paint = false;
    flags.pbr = true;

    const invTile = 1 / (fcfg.tile || 2);
    const invMean = 1 / Math.max(set.meanLum || 0.25, 0.02);
    const albStr = fcfg.albedo_strength ?? 0.8;
    const normStr = fcfg.normal_strength ?? 1.0;
    const roughStr = fcfg.roughness_strength ?? 0.75;
    const wetSheen = fcfg.wet_sheen ?? (tsl?.uPbrR?.value?.y || 0);

    uniforms.uNkmPbrA.value = set.ar;
    uniforms.uNkmPbrP.value.set(invTile, invMean, albStr, normStr);
    uniforms.uNkmPbrR.value.set(roughStr, wetSheen, 0, 0);

    if (tsl) {
      if (tsl.pbrTexNode) tsl.pbrTexNode.value = set.ar;
      if (tsl.uPbrP) tsl.uPbrP.value.set(invTile, invMean, albStr, normStr);
      if (tsl.uPbrR) tsl.uPbrR.value.set(roughStr, wetSheen, 0, 0);
    }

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
    console.info(`[materials/pbr] loaded ${loadedSets.size} WebGPU PBR sets${materials.size ? `, dressed ${dressed}/${materials.size} materials` : ' (ready for material build)'}`);
    return manifest;
  }

  return { load, dress };
}
