// Asset loaders for gzipped Golden Checkpoint GLBs, land manifests, and LanternTown PBR maps.
import * as THREE from 'three/webgpu';

/**
 * Fetch a binary file that may be raw gzip-compressed (magic 0x1f 0x8b) and
 * transparently decompress it with DecompressionStream('gzip').
 */
export async function fetchDecompressedBuffer(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Failed to fetch ${url} (${res.status})`);
  const rawBuf = await res.arrayBuffer();
  const bytes = new Uint8Array(rawBuf);

  if (bytes.length >= 2 && bytes[0] === 0x1f && bytes[1] === 0x8b) {
    if (typeof DecompressionStream === 'undefined') {
      throw new Error('Browser lacks DecompressionStream("gzip") required for compressed assets.');
    }
    const ds = new DecompressionStream('gzip');
    const stream = new Blob([rawBuf]).stream().pipeThrough(ds);
    return new Response(stream).arrayBuffer();
  }

  return rawBuf;
}

/**
 * Fetch a .glb file that may be raw gzip-compressed (magic 0x1f 0x8b),
 * transparently decompress with DecompressionStream('gzip'), and parse via GLTFLoader.
 */
export async function loadGzippedGLB(url, gltfLoader) {
  const glbBuf = await fetchDecompressedBuffer(url);
  return gltfLoader.parseAsync(glbBuf, '');
}

/**
 * Parse a hex color string like "#ffc070" into linear [r, g, b].
 */
function hexToLinearRgb(hex) {
  const c = new THREE.Color(hex || '#ffc070');
  return [c.r, c.g, c.b];
}

/**
 * Load all 5 land manifests in parallel and extract:
 * - lights: all LIGHT marks ({ pos, color, intensity, radius, land })
 * - mascots: all MASCOT marks
 * - groundSampler(x, z): exact heightfield sampler from GROUND entries
 */
export async function loadAllManifests(lands) {
  const results = await Promise.all(
    lands.map(async (land) => {
      const res = await fetch(land.manifest);
      if (!res.ok) throw new Error(`Manifest fetch failed: ${land.manifest}`);
      const items = await res.json();
      return { land: land.id, items };
    }),
  );

  const lights = [];
  const mascots = [];
  const fields = [];

  for (const { land, items } of results) {
    for (const item of items) {
      if (item.kind === 'LIGHT' && Array.isArray(item.pos)) {
        const p = item.props || {};
        lights.push({
          land,
          pos: item.pos,
          color: hexToLinearRgb(p.color || '#ffc070'),
          intensity: typeof p.intensity === 'number' ? p.intensity : 1.4,
          radius: typeof p.radius === 'number' ? p.radius : 14.0,
        });
      } else if (item.kind === 'MASCOT' && Array.isArray(item.pos)) {
        mascots.push({
          land,
          id: item.id,
          pos: item.pos,
          yaw: item.yaw || 0,
        });
      } else if (item.kind === 'GROUND' && item.props?.heights) {
        const p = item.props;
        fields.push({
          land,
          x0: p.x0,
          n0: p.north0,
          nx: p.nx,
          ny: p.ny,
          cell: p.cell || 1.0,
          h: Int16Array.from(p.heights),
          holes: new Set(p.holes || []),
        });
      }
    }
  }

  /**
   * Sample terrain elevation at world (x, z) using the Golden Checkpoint GROUND heightfields.
   */
  function sampleGroundHeight(x, z, fallback = 0.0) {
    for (const f of fields) {
      const u = (x - f.x0) / f.cell;
      const v = (-z - f.n0) / f.cell;
      if (u < 0 || v < 0 || u > f.nx - 1 || v > f.ny - 1) continue;
      const i = Math.min(f.nx - 2, Math.floor(u));
      const j = Math.min(f.ny - 2, Math.floor(v));
      if (f.holes.has(j * (f.nx - 1) + i)) continue;
      const h00 = f.h[j * f.nx + i];
      const h10 = f.h[j * f.nx + i + 1];
      const h11 = f.h[(j + 1) * f.nx + i + 1];
      const h01 = f.h[(j + 1) * f.nx + i];
      if (h00 === -32768 || h10 === -32768 || h11 === -32768 || h01 === -32768) continue;
      const a = u - i;
      const b = v - j;
      const cm = a >= b
        ? h00 + a * (h10 - h00) + b * (h11 - h10)
        : h00 + a * (h11 - h01) + b * (h01 - h00);
      return cm / 100.0;
    }
    return fallback;
  }

  return { lights, mascots, sampleGroundHeight };
}

/**
 * Load LanternTown PBR manifest + packed *_ar.webp maps (RGB = sRGB albedo, A = linear roughness).
 */
export async function loadPbrLibrary(basePath = '../assets/pbr/') {
  const res = await fetch(`${basePath}pbr_manifest.json`);
  if (!res.ok) throw new Error(`Failed to fetch ${basePath}pbr_manifest.json`);
  const manifest = await res.json();

  const texLoader = new THREE.TextureLoader();
  const sets = new Map();

  await Promise.all(
    Object.entries(manifest.sets || {}).map(async ([setKey, info]) => {
      try {
        const tex = await texLoader.loadAsync(`${basePath}${info.ar}`);
        tex.wrapS = THREE.RepeatWrapping;
        tex.wrapT = THREE.RepeatWrapping;
        tex.anisotropy = 8;
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.needsUpdate = true;
        sets.set(setKey, {
          texture: tex,
          meanLum: info.mean_lum || 0.3,
        });
      } catch (err) {
        console.warn(`PBR map skipped (${info.ar}):`, err);
      }
    }),
  );

  const families = manifest.families || {};

  /**
   * Resolve a GLB material name like "ashlar__c8f8496" or "cobble__c303440" to its PBR family & texture.
   */
  function getFamily(materialName) {
    if (!materialName) return null;
    const prefix = materialName.split('__')[0].toLowerCase();
    const fam = families[prefix];
    if (!fam) return null;
    const set = sets.get(fam.set);
    if (!set) return null;
    return {
      family: prefix,
      texture: set.texture,
      invMeanLum: 1.0 / Math.max(set.meanLum, 0.04),
      tile: fam.tile || 2.0,
      albedoStrength: fam.albedo_strength ?? 0.8,
      roughnessStrength: fam.roughness_strength ?? 0.75,
      wetSheen: fam.wet_sheen ?? 0.0,
    };
  }

  return { manifest, sets, getFamily };
}
