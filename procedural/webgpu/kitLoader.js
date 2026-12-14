// Nocturne WebGPU + TSL Kit Prop Loader & GLB Emissive HDR Upgrader
// Loads all 5 lands' kit assets (JSON + gzipped binary) into MeshStandardNodeMaterial InstancedMeshes
// and upgrades both kit and static GLB emissive materials for crisp HDR Bloom.
import * as THREE from 'three/webgpu';
import { vec3 } from 'three/tsl';
import { fetchDecompressedBuffer } from './assets.js';

export const KIT_LAND_IDS = ['arrival', 'market', 'foundry', 'cyber', 'garden'];

const WINDOW_AMBER = new THREE.Color('#ffb347');
const LAMP_WARM = new THREE.Color('#ffd27a');
const FLAME_WARM = new THREE.Color('#ff9a3c');

const RE_SKIP_EMISSIVE = /window_dark|glass|waterfall|water|foam|leaf|blossom|wisteria|puddle|mirror/i;
const RE_NEON = /neon/i;
const RE_BULB_LAMP = /bulb|lantern|lamp|tungsten|candle|park_bulb|park_lantern/i;
const RE_FLAME = /flame|guide_flame|torch|ember/i;
const RE_WINDOW = /window|lit_pane/i;
const RE_SCREEN = /screen|holo/i;
const RE_GLOW = /glow/i;
const RE_GOLD = /gold|gilt/i;

/**
 * Classify a material name and determine its target HDR emissive color & intensity.
 * Matches procedural/src/light/emissive.js conventions:
 *   - neon / bulbs / lanterns / flames -> 2.2 - 4.0 HDR (crisp bloom)
 *   - windows / lit panes              -> 1.4 - 2.0 HDR (warm amber / cyber hue, reads cleanly)
 *   - screens / glows                  -> 1.5 - 2.4 HDR
 *   - gold / gilt without m.emit       -> subtle 0.22 warm rim sheen (metallic, no blowout)
 */
export function resolveEmissiveProfile(name, { emitHex = null, baseColor = null, existingEmissive = null, strength = null } = {}) {
  const n = String(name || '');
  if (!emitHex && RE_SKIP_EMISSIVE.test(n)) return null;

  const hasExplicitEmit = Boolean(emitHex) || (existingEmissive && (existingEmissive.r + existingEmissive.g + existingEmissive.b) > 0.01);
  const isNeon = RE_NEON.test(n);
  const isBulbLamp = RE_BULB_LAMP.test(n);
  const isFlame = RE_FLAME.test(n);
  const isWindow = RE_WINDOW.test(n);
  const isScreen = RE_SCREEN.test(n);
  const isGlow = RE_GLOW.test(n);
  const isGold = RE_GOLD.test(n);

  if (!hasExplicitEmit && !isNeon && !isBulbLamp && !isFlame && !isWindow && !isScreen && !isGlow && !isGold) {
    return null;
  }

  // Determine emissive color
  const color = new THREE.Color();
  if (emitHex) {
    color.set(emitHex);
  } else if (existingEmissive && (existingEmissive.r + existingEmissive.g + existingEmissive.b) > 0.01) {
    color.copy(existingEmissive);
  } else if (baseColor) {
    color.copy(baseColor);
  } else if (isFlame) {
    color.copy(FLAME_WARM);
  } else if (isWindow) {
    color.copy(WINDOW_AMBER);
  } else {
    color.copy(LAMP_WARM);
  }

  // Normalize pale/white windows toward warm Nocturne amber while preserving colored cyber windows
  if (isWindow && !emitHex) {
    const minC = Math.min(color.r, color.g, color.b);
    const maxC = Math.max(color.r, color.g, color.b);
    if (maxC < 0.02 || minC > 0.72) {
      color.copy(WINDOW_AMBER);
    } else if (color.r >= color.g && color.g >= color.b) {
      color.lerp(WINDOW_AMBER, 0.55);
    }
  }

  // Pick HDR intensity per category
  const rawStr = typeof strength === 'number' && Number.isFinite(strength) ? strength : null;
  let intensity = 0;
  let category = 'glow';

  if (isNeon) {
    category = 'neon';
    intensity = rawStr !== null ? Math.min(4.0, Math.max(2.4, rawStr * 0.72)) : 3.4;
  } else if (isFlame) {
    category = 'flame';
    intensity = rawStr !== null ? Math.min(3.8, Math.max(2.4, rawStr)) : 3.0;
  } else if (isBulbLamp) {
    category = 'bulb';
    intensity = rawStr !== null ? Math.min(3.6, Math.max(2.2, rawStr)) : 2.8;
  } else if (isWindow) {
    category = 'window';
    intensity = rawStr !== null ? Math.min(2.0, Math.max(1.4, rawStr * 0.85)) : 1.7;
  } else if (isScreen) {
    category = 'screen';
    intensity = rawStr !== null ? Math.min(2.4, Math.max(1.3, rawStr * 1.5)) : 1.6;
  } else if (isGlow || hasExplicitEmit) {
    category = 'glow';
    intensity = rawStr !== null ? Math.min(3.2, Math.max(1.8, rawStr)) : 2.2;
  } else if (isGold) {
    // Gilt/gold trim without explicit emission: warm metallic sheen without blinding bloom
    category = 'gold';
    intensity = 0.22;
  }

  return { category, color, intensity, isBright: intensity >= 1.2 };
}

/**
 * Extract a clean Float32 BufferGeometry for one (geo, part) slice from a decompressed kit binary.
 */
function buildPartGeometry(posInt16, nrmInt8, idxUint32, vStart, vCount, iStart, iCount) {
  const positions = new Float32Array(vCount * 3);
  const normals = new Float32Array(vCount * 3);

  const invPos = 1.0 / 32767.0;
  const invNrm = 1.0 / 127.0;

  for (let i = 0; i < vCount; i++) {
    const src = (vStart + i) * 4;
    const dst = i * 3;

    positions[dst + 0] = posInt16[src + 0] * invPos;
    positions[dst + 1] = posInt16[src + 1] * invPos;
    positions[dst + 2] = posInt16[src + 2] * invPos;

    let nx = nrmInt8[src + 0] * invNrm;
    let ny = nrmInt8[src + 1] * invNrm;
    let nz = nrmInt8[src + 2] * invNrm;
    const len = Math.hypot(nx, ny, nz);
    if (len > 1e-5) {
      nx /= len;
      ny /= len;
      nz /= len;
    } else {
      ny = 1.0;
    }
    normals[dst + 0] = nx;
    normals[dst + 1] = ny;
    normals[dst + 2] = nz;
  }

  const IndexArray = vCount <= 65535 ? Uint16Array : Uint32Array;
  const indices = new IndexArray(iCount);
  for (let i = 0; i < iCount; i++) {
    indices[i] = idxUint32[iStart + i] - vStart;
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
  geo.setIndex(new THREE.BufferAttribute(indices, 1));
  geo.computeBoundingSphere();
  geo.computeBoundingBox();
  return geo;
}

/**
 * Create a MeshStandardNodeMaterial for a kit material definition.
 */
function createKitMaterial(m, { upgradeMaterial = null } = {}) {
  const baseColor = new THREE.Color(m.color || '#ffffff');
  const profile = resolveEmissiveProfile(m.name, {
    emitHex: m.emit || null,
    baseColor,
    strength: typeof m.strength === 'number' ? m.strength : null,
  });

  const mat = new THREE.MeshStandardNodeMaterial({
    name: m.name || 'kit_mat',
    color: baseColor,
    roughness: typeof m.rough === 'number' ? m.rough : 0.65,
    metalness: typeof m.metal === 'number' ? m.metal : 0.0,
  });

  if (profile) {
    mat.emissive.copy(profile.color);
    mat.emissiveIntensity = profile.intensity;
    if (profile.isBright) {
      // Explicit HDR emissiveNode so WebGPU TSL Bloom picks it up crisply
      mat.emissiveNode = vec3(
        profile.color.r * profile.intensity,
        profile.color.g * profile.intensity,
        profile.color.b * profile.intensity,
      );
      mat.roughness = Math.min(mat.roughness, 0.35);
      return { material: mat, isEmissive: true };
    }
  }

  // Optionally pass non-emissive kit materials through Compute GI + PBR upgrader
  if (typeof upgradeMaterial === 'function') {
    const upgraded = upgradeMaterial(mat);
    if (upgraded) return { material: upgraded, isEmissive: false };
  }

  return { material: mat, isEmissive: false };
}

/**
 * Load a single land's kit (.json + gzipped .bin) into InstancedMeshes grouped by (geo, part).
 */
export async function loadLandKit(landId, { basePath = '../assets/kit/', upgradeMaterial = null } = {}) {
  const [jsonRes, binBuf] = await Promise.all([
    fetch(`${basePath}${landId}.json`).then((r) => {
      if (!r.ok) throw new Error(`Kit JSON fetch failed: ${basePath}${landId}.json (${r.status})`);
      return r.json();
    }),
    fetchDecompressedBuffer(`${basePath}${landId}.bin`),
  ]);

  const J = jsonRes;
  const posInt16 = new Int16Array(binBuf, J.at.pos, J.verts * 4);
  const nrmInt8 = new Int8Array(binBuf, J.at.nrm, J.verts * 4);
  const idxUint32 = new Uint32Array(binBuf, J.at.idx, J.index);

  // Build materials once per kit
  const matEntries = (J.materials || []).map((m) => createKitMaterial(m, { upgradeMaterial }));

  // Group LOD-0 instances (J.geo[g].n === 0) by geometry index so mid/far LODs never overlap
  const instByGeo = new Map();
  for (const inst of J.inst || []) {
    const gIdx = inst[0];
    const q = J.geo[gIdx];
    if (!q || q.n > 0) continue;
    let arr = instByGeo.get(gIdx);
    if (!arr) {
      arr = [];
      instByGeo.set(gIdx, arr);
    }
    arr.push(inst);
  }

  const group = new THREE.Group();
  group.name = `kit_${landId}`;

  const mat4 = new THREE.Matrix4();
  let meshCount = 0;
  let instanceCount = 0;
  let triCount = 0;

  for (const [gIdx, instList] of instByGeo) {
    const q = J.geo[gIdx];
    const count = instList.length;
    if (!count || !q.p?.length) continue;

    instanceCount += count;

    for (let pIdx = 0; pIdx < q.p.length; pIdx++) {
      const [matIdx, vStart, vCount, iStart, iCount] = q.p[pIdx];
      if (!vCount || !iCount) continue;

      const entry = matEntries[matIdx] || matEntries[0];
      const partGeo = buildPartGeometry(posInt16, nrmInt8, idxUint32, vStart, vCount, iStart, iCount);
      const imesh = new THREE.InstancedMesh(partGeo, entry.material, count);
      imesh.name = `kit_${landId}_g${gIdx}_p${pIdx}_${entry.material.name || matIdx}`;

      for (let i = 0; i < count; i++) {
        const [, x, y, z, yaw, s] = instList[i];
        const k = q.k * s;
        const c = Math.cos(yaw);
        const e = Math.sin(yaw);
        // Exact column-major transform matching procedural/src/core/kit.js
        mat4.fromArray([
          c * k, 0, -e * k, 0,
          0,     k,  0,     0,
          e * k, 0,  c * k, 0,
          x,     y,  z,     1,
        ]);
        imesh.setMatrixAt(i, mat4);
      }

      imesh.instanceMatrix.needsUpdate = true;
      imesh.castShadow = !entry.isEmissive;
      imesh.receiveShadow = !entry.isEmissive;
      imesh.computeBoundingSphere();

      group.add(imesh);
      meshCount++;
      triCount += (iCount / 3) * count;
    }
  }

  // Optional glowing orbs for kit glow points (e.g., Cyber's 94 lamp/bulb glows)
  let glowCount = 0;
  if (Array.isArray(J.glows) && J.glows.length > 0) {
    const glowGeo = new THREE.SphereGeometry(1, 8, 6);
    const glowMat = new THREE.MeshBasicNodeMaterial({ toneMapped: false });
    const glowMesh = new THREE.InstancedMesh(glowGeo, glowMat, J.glows.length);
    glowMesh.name = `kit_${landId}_glows`;

    const col = new THREE.Color();
    for (let i = 0; i < J.glows.length; i++) {
      const [x, y, z, cls, r, mIdx] = J.glows[i];
      const def = J.materials?.[mIdx];
      const radius = cls === 'bulb'
        ? Math.min(0.28, Math.max(0.10, (r || 0.12) * 1.15))
        : Math.min(0.36, Math.max(0.14, (r || 0.18) * 1.1));
      mat4.makeScale(radius, radius, radius);
      mat4.setPosition(x, y, z);
      glowMesh.setMatrixAt(i, mat4);

      col.set(def?.emit || def?.color || '#ffd27a').multiplyScalar(2.6);
      glowMesh.setColorAt(i, col);
    }
    glowMesh.instanceMatrix.needsUpdate = true;
    if (glowMesh.instanceColor) glowMesh.instanceColor.needsUpdate = true;
    glowMesh.castShadow = false;
    glowMesh.receiveShadow = false;
    group.add(glowMesh);
    glowCount = J.glows.length;
  }

  return {
    landId,
    group,
    stats: {
      meshes: meshCount,
      instances: instanceCount,
      tris: Math.round(triCount),
      glows: glowCount,
    },
  };
}

/**
 * Load ALL 5 lands' kit files in parallel and attach them to the scene (if provided).
 */
export async function loadAllKits({
  scene = null,
  lands = KIT_LAND_IDS,
  basePath = '../assets/kit/',
  upgradeMaterial = null,
} = {}) {
  const landIds = lands.map((l) => (typeof l === 'string' ? l : l.id));
  const root = new THREE.Group();
  root.name = 'nocturne_kits';

  const stats = {
    landsLoaded: 0,
    meshes: 0,
    instances: 0,
    tris: 0,
    glows: 0,
  };

  const results = await Promise.all(
    landIds.map(async (id) => {
      try {
        const res = await loadLandKit(id, { basePath, upgradeMaterial });
        root.add(res.group);
        stats.landsLoaded++;
        stats.meshes += res.stats.meshes;
        stats.instances += res.stats.instances;
        stats.tris += res.stats.tris;
        stats.glows += res.stats.glows;
        return res;
      } catch (err) {
        console.warn(`[kitLoader] Skipped kit for ${id}:`, err);
        return null;
      }
    }),
  );

  if (scene) scene.add(root);

  return {
    root,
    kits: results.filter(Boolean),
    stats,
  };
}

const upgradedEmissiveMats = new WeakSet();

/**
 * Traverse a scene (or land root) and upgrade all static GLB emissive materials
 * (*_neon_*, *_window_*, park_bulb, park_lantern, guide_flame, etc.) to crisp HDR glow.
 * Works seamlessly whether called before OR after Compute GI material upgrading.
 */
export function upgradeEmissiveGLB(scene) {
  let upgradedCount = 0;

  const upgradeMat = (mat) => {
    if (!mat || upgradedEmissiveMats.has(mat)) return false;

    const profile = resolveEmissiveProfile(mat.name, {
      baseColor: mat.color || null,
      existingEmissive: mat.emissive || null,
      strength: typeof mat.emissiveIntensity === 'number' && mat.emissiveIntensity > 0.1
        ? mat.emissiveIntensity
        : null,
    });

    if (!profile) return false;
    upgradedEmissiveMats.add(mat);

    if (mat.emissive) {
      mat.emissive.copy(profile.color);
    }
    mat.emissiveIntensity = profile.intensity;

    // For MeshStandardNodeMaterial (already upgraded by Compute GI), override emissiveNode
    // directly with HDR radiance so neon, windows, bulbs, lanterns & flames trigger TSL Bloom!
    if (profile.isBright && (mat.isNodeMaterial || 'emissiveNode' in mat)) {
      mat.emissiveNode = vec3(
        profile.color.r * profile.intensity,
        profile.color.g * profile.intensity,
        profile.color.b * profile.intensity,
      );
      mat.needsUpdate = true;
    }

    upgradedCount++;
    return profile.isBright;
  };

  scene.traverse((obj) => {
    if (!obj.isMesh) return;
    if (Array.isArray(obj.material)) {
      let anyBright = false;
      for (const m of obj.material) {
        if (upgradeMat(m)) anyBright = true;
      }
      if (anyBright) obj.castShadow = false;
    } else if (obj.material) {
      if (upgradeMat(obj.material)) obj.castShadow = false;
    }
  });

  return { upgradedCount };
}
