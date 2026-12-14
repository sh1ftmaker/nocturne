// Opening a VRM file. A crew (people/vrmCast.js count) is one file and several bodies: the file is fetched and
// read once, and every further body is another pass of the same parser over it, which makes new bones, springs,
// expressions and morph weights but hands out the same geometries and textures (GLTFLoader keeps both); the
// materials are the first body's as well. What people/vrmActor.js works out on the first body (clips at her
// proportions, her measurements) is kept on the pack for the others.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { VRMLoaderPlugin, VRMUtils } from 'three-vrm';
import { CHARACTER, PHONE, capTextures, phoneFile } from '../core/phone.js';
import { scaledPicture } from '../core/backroom.js';
import { plushOf } from './cloth.js';

const packs = new Map(); // url -> { parser, materials, queue, ...what the first body found out }
export const frame = () => new Promise((r) => setTimeout(r, 16));

const LARGEST = 2048; // pixels: the fine grain comes from the nap (people/cloth.js), and a 4096 picture is 90 MB on the card

/** Her pictures are decoded and made smaller in the back room (a phone has its own way: core/phone.js). */
class Pictures extends THREE.ImageBitmapLoader {
  load(url, done, progress, fail) {
    this.manager.itemStart(url);
    fetch(this.manager.resolveURL((this.path || '') + url)).then((r) => r.blob())
      .then((blob) => scaledPicture(blob, { ...this.options, colorSpaceConversion: 'none' }, LARGEST))
      .then((b) => done?.(b), (e) => { fail?.(e); this.manager.itemError(url); }).finally(() => this.manager.itemEnd(url));
  }
}

function loaderOf() {
  const loader = capTextures(new GLTFLoader(), CHARACTER);
  if (!PHONE) loader.register((parser) => { if (parser.textureLoader.isImageBitmapLoader) parser.textureLoader = new Pictures(parser.textureLoader.manager); return { name: 'nk_pictures' }; });
  loader.register((parser) => new VRMLoaderPlugin(parser));
  return loader;
}

// on a phone the reduced copy (tools/phone_vrm.py); the file itself if there is none yet
const loadFile = (url) => {
  const small = phoneFile(url);
  return small === url ? loaderOf().loadAsync(url) : loaderOf().loadAsync(small).catch(() => loaderOf().loadAsync(url));
};

const meshes = (root) => {
  const out = [];
  root.traverse((o) => { if (o.isMesh) out.push(o); });
  return out;
};

/** The same file again: the parser's caches of nodes, names and reference counts start over, its geometries stay. */
async function another(pack) {
  const p = pack.parser;
  p.nodeNamesUsed = {};
  for (const c of ['meshCache', 'cameraCache', 'lightCache']) p[c] = { refs: {}, uses: {} };
  const gltf = await new Promise((resolve, reject) => p.parse(resolve, reject));
  meshes(gltf.scene).forEach((o, i) => { o.material = pack.materials[i]; });
  return gltf;
}

/** combineSkeletons numbers the bones of all her parts in one list and writes the new numbers where the old ones were, often
 *  bytes. Erza has 421: her eyes (419 and 420) became 163 and 164, two strands of hair, and swung about over her head. */
function roomForBones(root) {
  const skinned = meshes(root).filter((o) => o.isSkinnedMesh);
  if (new Set(skinned.flatMap((o) => o.skeleton.bones)).size < 256) return;
  const wide = new Map();
  for (const { geometry: g } of skinned) {
    const a = g.attributes.skinIndex;
    if (!wide.has(a)) {
      const to = new Uint16Array(a.count * 4);
      for (let i = 0; i < a.count; i++) for (let k = 0; k < 4; k++) to[i * 4 + k] = a.getComponent(i, k);
      wide.set(a, new THREE.BufferAttribute(to, 4));
    }
    g.setAttribute('skinIndex', wide.get(a));
  }
}

/** -> { vrm, pack }. shared: more bodies of this file are coming; pack is null without it. */
export async function openVRM(url, shared = false) {
  if (!shared) {
    const gltf = await loadFile(url);
    const vrm = check(gltf);
    VRMUtils.removeUnnecessaryVertices(gltf.scene);
    roomForBones(gltf.scene);
    VRMUtils.combineSkeletons(gltf.scene);
    VRMUtils.rotateVRM0(vrm);
    return { vrm, pack: null };
  }
  let pack = packs.get(url);
  if (!pack) packs.set(url, (pack = { parser: null, materials: null, queue: Promise.resolve() }));
  // one at a time: they share the parser
  const turn = pack.queue.then(async () => {
    if (pack.parser) return another(pack);
    const gltf = await loadFile(url);
    pack.parser = gltf.parser;
    pack.materials = meshes(gltf.scene).map((o) => o.material);
    return gltf;
  });
  pack.queue = turn.catch(() => {});
  const vrm = check(await turn);
  VRMUtils.rotateVRM0(vrm);
  return { vrm, pack };
}

function check(gltf) {
  const vrm = gltf.userData.vrm;
  if (!vrm?.humanoid) throw new Error('not a VRM with a humanoid rig');
  return vrm;
}

/** Her textures go to the graphics card one a frame, before she is first drawn, so she does not stop the park. */
export async function uploadTextures(renderer, root) {
  const seen = new Set();
  for (const o of meshes(root)) {
    for (const m of [].concat(o.material)) {
      for (const v of Object.values(m)) if (v?.isTexture && v.image && !v.isRenderTargetTexture && v !== m.envMap) seen.add(v);
    }
  }
  for (const t of seen) {
    const big = t.image, k = LARGEST / Math.max(big.width || 0, big.height || 0);
    if (k < 1 && typeof createImageBitmap === 'function') {
      try {
        t.image = await createImageBitmap(big, { resizeWidth: Math.round(big.width * k), resizeHeight: Math.round(big.height * k), resizeQuality: 'high', premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
        big.close?.();
      } catch { t.image = big; }
    }
    renderer.initTexture(t);
    await frame();
  }
}

/** Her shaders are compiled in the background before she steps out (at first sight they would stop the park for
 *  some 400 ms). root: everything of hers that will ever be drawn, coarse copies included; not in the scene yet. */
export async function compileShaders({ renderer, scene, camera }, root) {
  // the park is drawn into a render target (modules/post.js), and that is part of what a shader is compiled for
  const target = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType });
  // without this extension nobody can ask whether a shader is done: give them a moment instead
  const askable = !!renderer.getContext().getExtension('KHR_parallel_shader_compile');
  const ready = [], known = renderer.info.programs.length;
  for (const mesh of meshes(root)) {
    const was = renderer.getRenderTarget();
    renderer.setRenderTarget(target);
    try {
      if (askable) ready.push(renderer.compileAsync(mesh, camera, scene));
      else renderer.compile(mesh, camera, scene);
    } finally { renderer.setRenderTarget(was); }
    await frame();
  }
  const moment = (ms) => new Promise((r) => setTimeout(r, ms));
  // (they share a handful: after the first few mascots there is nothing left to wait for)
  if (renderer.info.programs.length > known) await (askable ? Promise.race([Promise.all(ready), moment(8000)]) : moment(1500));
  target.dispose();
}

// ------------------------------------------------------------------ materials

let reflections = null;
/**
 * Something for gold, steel and gems to reflect: a small dim room of softboxes. core/lighting.js dims and tints it
 * to the place she stands in.
 */
function studio(renderer) {
  if (reflections) return reflections;
  const room = new THREE.Scene();
  room.add(new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), new THREE.MeshBasicMaterial({ color: 0x3a3640, side: THREE.BackSide })));
  for (const [color, power, w, h, x, y, z] of [
    [0xfff4ec, 5, 4, 5, 5, 4, 5], [0xf0ecff, 3, 3, 6, -6, 2, 4], [0xffffff, 3, 6, 3, 0, 8, 0],
    [0xffc4e4, 5, 2, 6, -5, 2, -6], [0xffffff, 5, 2, 6, 6, 2, -5],
  ]) {
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    panel.position.set(x, y, z);
    panel.lookAt(0, 0, 0);
    room.add(panel);
  }
  const maker = new THREE.PMREMGenerator(renderer);
  reflections = maker.fromScene(room, 0.03).texture;
  maker.dispose();
  room.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
  return reflections;
}

/** Her materials become plush (people/cloth.js), whatever the file brought: glTF or MToon, whose outlines go. own:
 *  her entry's `cloth`. */
export function dressMesh(mesh, renderer, own) {
  const list = [].concat(mesh.material);
  if (list.length > 1 && list.some((m) => m.isOutline)) mesh.geometry.clearGroups();
  const plush = list.filter((m) => !m.isOutline).map((m) => plushOf(m, own, studio(renderer)));
  mesh.material = plush.length > 1 ? plush : plush[0];
}
