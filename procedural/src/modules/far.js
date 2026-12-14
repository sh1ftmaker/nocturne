// The far lands: assets/glb/far/<zone>.glb, written by blender/scripts/build_far.py.
//
// Beyond the far boundary of core/lod.js a land is not its scenery any more but this: per 34 m cell ONE
// vertex-coloured mesh that holds the solid things and everything that glows (windows, bulbs, neon, lamps;
// their light is a per-vertex emissive strength), plus the water where there is any.
// The file holds the land's own geometry per material NAME, without colours: those are taken here from
// modules/surfaces.js (texture means included), so a far land has the colours of the near one whatever the
// palette says today. LanternTown buildings come with their colours baked (materials "far:solid" and
// "far:light"). Lit, fogged and shadowed like everything else; the lights of the grid reach it too, which is
// what makes a distant land read as a lit place.
//
// The file's node "shell_<zone>" is the land's SHELL: one mesh of some 12,000 triangles that is all that is
// drawn of a land while the camera is in another one and away from its border (core/lod.js NB, core/world.js
// `vis` tier 'shell'): the far cells then give way to it, and so do the ride parts it holds at rest (the
// node's extras.dyn). A far file without that node (made before shells) works as it did.
//
// Also set up here, for every land that has a far version: its own meshes give way at the far boundary
// (a variant of each material, core/lod.js) and are registered with world.vis one by one, so they are culled
// by distance and by occlusion instead of being drawn whenever the land is.
// A land without a current far file is left exactly as it was (core/world.js decides that while loading, and
// warns once); the far GLBs themselves are loaded there too, so nothing here can fail half way.
import * as THREE from 'three';
import { inHouse } from '../gen/place.js';
import { IN2, OUT2, OUT3, IN3, lodVariant, lodVariantOf } from '../core/lod.js';

const baseName = (n) => String(n || '').replace(/[._]\d{3}$/, '');
const luma = (c) => c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722;
// paving that surfaces.js darkens with puddles and tonal drift: its far colour is a little under the texture mean
const WET = { cobble: 0.86, plaza_stone: 0.88, marble: 0.95, marble_dark: 0.9 };

const means = new Map();
function texMean(tex) {
  if (means.has(tex.uuid)) return means.get(tex.uuid);
  const out = new THREE.Color(1, 1, 1);
  try {
    const c = document.createElement('canvas');
    c.width = c.height = 16;
    const g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(tex.image, 0, 0, 16, 16);
    const d = g.getImageData(0, 0, 16, 16).data;
    const srgb = tex.colorSpace === THREE.SRGBColorSpace;
    const px = new THREE.Color();
    let r = 0, gg = 0, b = 0;
    for (let i = 0; i < d.length; i += 4) {
      px.setRGB(d[i] / 255, d[i + 1] / 255, d[i + 2] / 255, srgb ? THREE.SRGBColorSpace : THREE.LinearSRGBColorSpace);
      r += px.r; gg += px.g; b += px.b;
    }
    out.setRGB(r / (d.length / 4), gg / (d.length / 4), b / (d.length / 4));
  } catch { /* an image that cannot be read back: use the material colour alone */ }
  means.set(tex.uuid, out);
  return out;
}

// what a material of the land looks like from afar: { bucket: 'solid' | 'glow' | 'water' | null, color, rme }
function describe(ctx, own, cache) {
  const name = baseName(own.name);
  if (cache.has(name)) return cache.get(name);
  const m = ctx.surfaces?.material(name) || own;
  const color = m.color ? m.color.clone() : new THREE.Color(0.5, 0.5, 0.5);
  if (m.map?.image) color.multiply(texMean(m.map));
  if (WET[name]) color.multiplyScalar(WET[name]);
  const glow = m.emissive ? m.emissive.clone().multiplyScalar(m.emissiveIntensity ?? 1) : new THREE.Color(0, 0, 0);
  if (m.emissiveMap?.image) glow.multiply(texMean(m.emissiveMap));
  let out;
  if (name === 'water' || /_water$/.test(name)) out = { bucket: 'water' };
  else {
    if (/waterfall|foam/.test(name)) glow.multiplyScalar(0.3);
    if (m.transparent && m.opacity < 0.3 && luma(glow) < 0.2) out = { bucket: null }; // clear glass
    else if (luma(glow) > 0.22) out = { bucket: 'glow', color: glow.add(color.multiplyScalar(0.04)) };
    else {
      out = {
        bucket: 'solid', color,
        rme: [m.roughnessMap ? 0.6 : m.roughness ?? 0.8, m.metalness ?? 0, Math.min(1, luma(glow) / Math.max(luma(color), 0.02))],
      };
    }
  }
  cache.set(name, out);
  return out;
}

const EMIT = 16; // emissive = vertex colour x E x EMIT, with E in 8 bits

// vertex colour, and roughness / metalness / emissive strength per vertex (like the kit props' material)
function farMaterial() {
  const m = new THREE.MeshStandardMaterial({ name: 'far_land', vertexColors: true, envMapIntensity: 1 });
  m.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec3 aRME;\nvarying vec3 vRME;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRME = aRME;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vRME;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vRME.x;')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vRME.y;')
      .replace('#include <emissivemap_fragment>', `totalEmissiveRadiance += diffuseColor.rgb * vRME.z * ${EMIT.toFixed(1)};`);
  };
  m.customProgramCacheKey = () => 'nk-far-land';
  return m;
}

class Bucket {
  constructor() { this.pos = []; this.nrm = []; this.col = []; this.rme = []; this.idx = []; this.count = 0; }

  /**
   * color: one colour for the whole mesh, or null = its COLOR_0 x gain. rme: [rough, metal, emissive share of
   * the colour], or null = its _RME, or 'glow' = the colour IS light (may be brighter than 1).
   */
  add(mesh, color, rme, gain = 1, without = null) {
    const g = mesh.geometry, mw = mesh.matrixWorld;
    const P = g.attributes.position, N = g.attributes.normal, C = g.attributes.color, R = g.attributes._rme;
    const v = new THREE.Vector3();
    const base = this.count;
    for (let i = 0; i < P.count; i++) {
      v.fromBufferAttribute(P, i).applyMatrix4(mw);
      this.pos.push(v.x, v.y, v.z);
      if (N) this.nrm.push(N.getX(i), N.getY(i), N.getZ(i)); else this.nrm.push(0, 1, 0);
      let r, g2, b;
      if (color) { r = color.r; g2 = color.g; b = color.b; } else { r = C.getX(i) * gain; g2 = C.getY(i) * gain; b = C.getZ(i) * gain; }
      if (rme === 'glow') {
        const k = Math.min(EMIT, Math.max(1, r, g2, b));
        this.col.push(r / k, g2 / k, b / k);
        this.rme.push(1, 0, k / EMIT);
      } else {
        this.col.push(r, g2, b);
        if (rme) this.rme.push(rme[0], rme[1], rme[2] / EMIT);
        else if (R) this.rme.push(R.getX(i), R.getY(i), R.getZ(i) / EMIT);
        else this.rme.push(0.8, 0, 0);
      }
    }
    const I = g.index;
    if (without) { // leave out triangles that stand where something else is drawn now (gen/place.js)
      const n = I ? I.count : P.count, at = (i) => base + (I ? I.getX(i) : i), q = this.pos;
      for (let i = 0; i < n; i += 3) { const a = at(i), b = at(i + 1), c = at(i + 2); if (!without((q[a * 3] + q[b * 3] + q[c * 3]) / 3, (q[a * 3 + 1] + q[b * 3 + 1] + q[c * 3 + 1]) / 3, (q[a * 3 + 2] + q[b * 3 + 2] + q[c * 3 + 2]) / 3)) this.idx.push(a, b, c); }
    } else if (I) for (let i = 0; i < I.count; i++) this.idx.push(base + I.getX(i));
    else for (let i = 0; i < P.count; i++) this.idx.push(base + i);
    this.count += P.count;
  }

  geometry(withColor, withRme) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.pos), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(Int8Array.from(this.nrm, (x) => Math.round(x * 127)), 3, true));
    if (withColor) g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(this.col), 3));
    if (withRme) g.setAttribute('aRME', new THREE.BufferAttribute(Uint8Array.from(this.rme, (x) => Math.round(Math.min(1, Math.max(0, x)) * 255)), 3, true));
    g.setIndex(this.count > 65535 ? new THREE.BufferAttribute(new Uint32Array(this.idx), 1) : new THREE.BufferAttribute(new Uint16Array(this.idx), 1));
    g.computeBoundingBox();
    g.computeBoundingSphere();
    return g;
  }
}

// the land's own meshes: give way at the far boundary, and are culled one by one
function claimZone(ctx, zone, shellDyn) {
  const root = ctx.world.zoneRoots[zone];
  if (!root) return;
  root.updateMatrixWorld(true);
  const sphere = new THREE.Sphere();
  for (const child of root.children) {
    if (child.name.startsWith('SKY__')) continue;
    if (child.name.startsWith('DYN__')) {
      // the moving parts of rides are never anything but themselves; they are only dropped when they are too
      // small to see or behind something (world.vis, tier 'dyn')
      const b = new THREE.Box3().setFromObject(child);
      if (b.isEmpty() || !child.visible) continue;
      b.getBoundingSphere(sphere);
      ctx.world.vis.register({
        meshes: [child], node: child, zone, tier: 'dyn', inShell: shellDyn.has(child.name),
        local: child.worldToLocal(sphere.center.clone()), radius: sphere.radius * 1.15,
      });
      continue;
    }
    let any = false;
    child.traverse((o) => {
      if (!o.isMesh) return;
      o.material = lodVariantOf(o.material, OUT2, zone);
      any = true;
    });
    if (!any) continue;
    const box = new THREE.Box3().setFromObject(child);
    if (box.isEmpty()) continue;
    ctx.world.vis.register({ meshes: [child], box, zone, tier: 'zone' });
  }
}

function buildZone(ctx, zone, gltf, waterBase, holder) {
  const cache = new Map();
  gltf.scene.updateMatrixWorld(true);
  let tris = 0, shellTris = 0;
  // one material pair per land: the same programs everywhere, the land's own boundaries (core/lod.js lodZone)
  const farBase = farMaterial();
  const materials = { solid: lodVariant(farBase, IN2 | OUT3, zone), water: lodVariant(waterBase, IN2 | OUT3, zone), shell: lodVariant(farBase, IN2 | IN3, zone) };
  for (const node of gltf.scene.children) {
    const isShell = node.name.startsWith('shell_');
    const solid = new Bucket(), water = new Bucket();
    node.traverse((o) => {
      if (!o.isMesh) return;
      const name = baseName(o.material.name);
      if (name === 'far:solid') solid.add(o, null, null, 1, inHouse);
      else if (name === 'far:light') solid.add(o, null, 'glow', o.material.userData?.gain || 8, inHouse);
      else {
        const d = describe(ctx, o.material, cache);
        if (d.bucket === 'solid') solid.add(o, d.color, d.rme);
        else if (d.bucket === 'glow') solid.add(o, d.color, 'glow');
        else if (d.bucket === 'water' && isShell) solid.add(o, SHELL_WATER, [0.12, 0, 0]);
        else if (d.bucket === 'water') water.add(o, new THREE.Color(1, 1, 1), [0, 0, 0]);
      }
    });
    const meshes = [];
    const box = new THREE.Box3();
    const put = (bucket, geometry, material, label) => {
      if (!bucket.count) return;
      const mesh = new THREE.Mesh(geometry, material);
      mesh.name = isShell ? `shell_${zone}` : `far_${zone}_${label}`;
      mesh.matrixAutoUpdate = false;
      mesh.userData.nkCast = false; // the moon's shadow map is drawn from the real scenery
      mesh.visible = false;
      box.union(geometry.boundingBox);
      if (isShell) shellTris += geometry.index.count / 3; else tris += geometry.index.count / 3;
      holder.add(mesh);
      meshes.push(mesh);
    };
    put(solid, solid.count ? solid.geometry(true, true) : null, isShell ? materials.shell : materials.solid, 'land');
    put(water, water.count ? water.geometry(false, false) : null, materials.water, 'water');
    if (meshes.length) ctx.world.vis.register({ meshes, box, zone, tier: isShell ? 'shell' : 'far' });
  }
  return [tris, shellTris];
}

// a shell's water is part of its one mesh: the colour of the sheets at night, smooth enough to catch the lights
const SHELL_WATER = new THREE.Color(0.02, 0.09, 0.11);
const shellDynOf = (gltf) => new Set(gltf?.scene.children.flatMap((n) => (n.name.startsWith('shell_') ? n.userData?.dyn || [] : [])));

export async function initFar(ctx) {
  const vis = ctx.world?.vis;
  if (!vis?.farZones?.size) return;
  try {
    const zones = [...vis.farZones.keys()];
    for (const z of zones) claimZone(ctx, z, shellDynOf(vis.farZones.get(z).gltf));
    const waterBase = ctx.surfaces?.material('water') || new THREE.MeshStandardMaterial({ name: 'water', color: 0x0f7f96, roughness: 0.05 });
    const holder = new THREE.Group();
    holder.name = 'far_lands';
    ctx.scene.add(holder);
    const ready = [], shells = [];
    const stats = {}, shellStats = {};
    for (const z of zones) {
      const e = vis.farZones.get(z);
      try {
        [stats[z], shellStats[z]] = buildZone(ctx, z, e.gltf, waterBase, holder);
        ready.push(z);
        if (shellStats[z]) shells.push(z);
      } catch (err) {
        console.warn(`[far] could not build the far ${z}: ${err?.message || err}`);
      }
      delete e.gltf; // its geometry has been merged into the chunks
    }
    vis.enableFar(ready, shells);
    ctx.far = { zones: ready, tris: stats, shells: shellStats, holder };
    const sum = (o) => Object.values(o).reduce((a, b) => a + b, 0);
    console.info(`[far] ${ready.length} far lands, ${sum(stats)} triangles; ${shells.length} shells, ${sum(shellStats)} triangles`);
    const none = ready.filter((z) => !shells.includes(z));
    if (none.length) console.warn(`[far] no shell of ${none.join(', ')}: drawn as the far mesh from every other land (re-export the land, or run blender/scripts/build_far.py)`);
  } catch (e) {
    console.warn('[far] far lands unavailable', e);
  }
}
