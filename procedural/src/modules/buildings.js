// LanternTown models (assets/glb/lt/, see catalog.json) placed by the zones with nk.building().
// Each model is loaded once; every placement is an instance. Instances are grouped by model and area so that
// whole blocks drop out of the frustum. Materials and textures are shared across all files (a material name
// means the same material in every model).
// Near the camera a building is always the full-detail build. From the first boundary of core/lod.js on it
// is LanternTown's own reduced level (<name>.lod.glb, listed in lod.json, written by blender/scripts/
// lt_lod.py), with the same materials; beyond the second it is part of its land's far mesh (modules/far.js).
// The change is a per-pixel cross-fade in the shaders. A model without a reduced file stays full.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { PHONE, SCENERY, capTextures } from '../core/phone.js';
import { BASE_FOV } from '../core/player.js';
import { OUT1, IN1, OUT2, lodVariant, setLod } from '../core/lod.js';
import { initFar } from './far.js';
import { placeHouses, plots, isHouse } from '../gen/place.js';

const BASE = 'assets/glb/lt/';
const CELL = 20; // metres: a street block, so buildings behind the camera leave the frustum
const PARALLEL = PHONE ? 2 : 6;

const chunks = [];
const materials = new Map();
let ctxRef = null;
let timer = 0;
const seen = { preset: '', height: 0, fov: 0 };

function sharedLoader() {
  const images = new Map(); // uri -> Promise<Texture>
  const loader = capTextures(new GLTFLoader(), SCENERY);
  loader.register((parser) => {
    const load = parser.loadImageSource.bind(parser);
    parser.loadImageSource = (index, imageLoader) => {
      const uri = parser.json.images[index].uri;
      if (!uri) return load(index, imageLoader);
      if (!images.has(uri)) images.set(uri, load(index, imageLoader));
      return images.get(uri).then((t) => t.clone()); // clones share one GPU upload
    };
    return { name: 'nk_shared_images' };
  });
  return loader;
}

// ---------------------------------------------------------------- materials

// All of these share one shader edit: a roughness floor. A lamp sits inside its own lantern, and a mirror-smooth
// surface that close to a point light overflows the half-float frame buffer (bloom smears it into blue blotches).
function patch(material, key, edit) {
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <roughnessmap_fragment>',
      '#include <roughnessmap_fragment>\n\troughnessFactor = max(roughnessFactor, 0.3);');
    edit?.(shader);
  };
  material.customProgramCacheKey = () => key;
}

// light a surface a little by its own colour, so it does not go black in the twilight
const selfLit = (amount) => (shader) => {
  shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>',
    `#include <emissivemap_fragment>\n\ttotalEmissiveRadiance += diffuseColor.rgb * ${amount.toFixed(3)};`);
};

// COLOR_0 carries each window's brightness
const windowGlow = (shader) => {
  shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>',
    '#include <emissivemap_fragment>\n\t#ifdef USE_COLOR\n\ttotalEmissiveRadiance *= vColor.rgb * 1.2;\n\t#endif');
};

// reduced models: all their small lights are one material, COLOR_0 is each one's colour (lt_lod.py)
const vertexGlow = (shader) => {
  shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>',
    '#include <emissivemap_fragment>\n\t#ifdef USE_COLOR\n\ttotalEmissiveRadiance *= vColor.rgb;\n\t#endif');
};

// leaf cards carry the normals of the crown as a volume: do not flip them on the back face
const leafCard = (shader) => {
  shader.fragmentShader = shader.fragmentShader
    .replace('#include <normal_fragment_begin>',
      THREE.ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', ''))
    .replace('#include <emissivemap_fragment>',
      '#include <emissivemap_fragment>\n\ttotalEmissiveRadiance += diffuseColor.rgb * 0.2;');
};

function tune(m, anisotropy) {
  const name = m.name || '';
  for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap']) {
    if (m[k]) m[k].anisotropy = anisotropy;
  }
  m.envMapIntensity = 1;
  let key = 'lt', edit = null;
  if (name.startsWith('lt:window:')) {
    key = 'lt-window'; edit = windowGlow;
    m.envMapIntensity = 0.7;
  } else if (name === 'lt:lodglow') {
    key = 'lt-lodglow'; edit = vertexGlow;
  } else if (name.startsWith('lt:leafcard')) {
    key = 'lt-leafcard'; edit = leafCard;
  } else if (name.startsWith('lt:leaf') || name.startsWith('lt:hedge')) {
    key = 'lt-leaf'; edit = selfLit(0.14);
  } else if (name.startsWith('lt:brass')) {
    key = 'lt-brass'; edit = selfLit(0.1); // gilding
    m.envMapIntensity = 1.6;
  } else if (name.startsWith('lt:window_dark') || name.startsWith('lt:glass')) {
    m.envMapIntensity = 1.5;
  } else if (name === 'lt:water') {
    m.depthWrite = true;
    m.envMapIntensity = 1.6;
  }
  patch(m, key, edit);
  return m;
}

function share(m, anisotropy) {
  // the texture transform is part of the identity: a model with very long UVs keeps unquantised ones
  const key = `${m.name}|${m.map?.repeat.x ?? m.emissiveMap?.repeat.x ?? 0}|${m.vertexColors ? 1 : 0}`;
  let out = materials.get(key);
  if (!out) {
    out = tune(m, anisotropy);
    materials.set(key, out);
  }
  return out;
}

// ---------------------------------------------------------------- placement

function distanceLimit(entry) {
  const size = Math.max(entry.width, entry.depth, entry.height);
  if (size < 2.5) return 55;
  if (size < 6) return 85;
  if (size < 9) return 130;
  return Infinity;
}

function place(holder, name, entry, parts, marks, lodParts) {
  const vis = ctxRef.world.vis;
  const cells = new Map();
  for (const m of marks) {
    const key = `${m.zone}|${m.props.vis || ''}|${Math.floor(m.pos.x / CELL)}|${Math.floor(m.pos.z / CELL)}`;
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push(m);
  }
  const q = new THREE.Quaternion(), s = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
  const base = new THREE.Matrix4(), tmp = new THREE.Matrix4();
  const limit = distanceLimit(entry);
  const instances = (list, partList, mode, label, zone) => {
    const meshes = [];
    const box = new THREE.Box3();
    // where the shader measures a building's distance from: the origin of its instance matrix (core/lod.js)
    const points = list.map((m) => {
      q.setFromAxisAngle(Y, m.yaw);
      s.setScalar(m.props.scale || 1);
      base.compose(m.pos, q, s);
      return new THREE.Vector3().setFromMatrixPosition(tmp.multiplyMatrices(base, partList[0].matrix));
    });
    const hasTint = list.some((m) => m.props.tint);
    const tc = new THREE.Color();
    for (const part of partList) {
      const inst = new THREE.InstancedMesh(part.geometry, lodVariant(part.material, mode, zone), list.length);
      const mname = part.material.name || '';
      const tintable = hasTint && !mname.startsWith('lt:window:') && mname !== 'lt:lodglow';
      list.forEach((m, i) => {
        q.setFromAxisAngle(Y, m.yaw);
        s.setScalar(m.props.scale || 1);
        base.compose(m.pos, q, s);
        inst.setMatrixAt(i, tmp.multiplyMatrices(base, part.matrix));
        if (tintable) inst.setColorAt(i, tc.set(m.props.tint || '#ffffff'));
      });
      inst.instanceMatrix.needsUpdate = true;
      if (tintable && inst.instanceColor) inst.instanceColor.needsUpdate = true;
      inst.computeBoundingBox();
      inst.computeBoundingSphere();
      box.union(inst.boundingBox);
      inst.name = `${label}_${name}`;
      inst.matrixAutoUpdate = false;
      holder.add(inst);
      meshes.push(inst);
    }
    return { meshes, box, points };
  };
  for (const list of cells.values()) {
    // which land it belongs to decides what stands in for it far away (core/world.js vis)
    const zone = list[0].zone;
    if (list[0].props.vis === 'sky') { // skyline pieces are never anything but themselves
      vis.register({ ...instances(list, parts, 0, 'lt'), limit, zone, sky: true });
      continue;
    }
    const isLtOverlay = Boolean(list[0].props.lt);
    const far = !isLtOverlay && vis.farZones.has(zone);
    const midLimit = isLtOverlay ? Math.max(limit, 350) : limit;
    if (!lodParts) {
      vis.register({ ...instances(list, parts, far ? OUT2 : 0, 'lt', far ? zone : undefined), tier: 'full', hasMid: false, limit: midLimit, zone, sky: isLtOverlay });
      continue;
    }
    // both give way at the land's own far boundary, which is nearer than D1 when the camera is in another land
    const full = vis.register({ ...instances(list, parts, OUT1 | (far ? OUT2 : 0), 'lt', far ? zone : undefined), tier: 'full', hasMid: true, limit, zone });
    const mid = instances(list, lodParts, IN1 | (far ? OUT2 : 0), 'ltmid', far ? zone : undefined);
    // the reduced model neither casts the moon's shadow nor masks the wet ground: the full one does both
    for (const m of mid.meshes) { m.userData.nkCast = false; m.castShadow = false; }
    mid.box.union(full.box);
    vis.register({ ...mid, tier: 'mid', limit: midLimit, zone, sky: isLtOverlay });
  }
}

export default {
  id: 'buildings',

  async init(ctx) {
    ctxRef = ctx;
    const all = ctx.world.marks('BUILDING'), isGen = (m) => !m.props.lt && isHouse(m.id), made = all.filter(isGen), marks = all.filter((m) => !isGen(m));
    plots(made);
    let catalog = null;
    try {
      const r = await fetch(`${BASE}catalog.json`, { cache: 'no-cache' });
      if (r.ok) catalog = await r.json();
    } catch (e) { console.warn('[buildings] catalog unreadable', e); }
    if (!catalog) { console.warn('[buildings] assets/glb/lt/catalog.json missing: no buildings'); return; }
    ctx.buildings = { catalog };
    initFar(ctx); // the far lands load beside the buildings; nothing waits for them
    const holder = new THREE.Group();
    holder.name = 'buildings';
    ctx.scene.add(holder);
    if (made.length) {
      const town = await placeHouses(ctx, made, holder);
      Object.assign(ctx.buildings, { entryOf: (m) => town.entries.get(m), signs: town.signs, stats: town.stats });
    }
    if (!marks.length) return;
    // reduced models: optional. Without the list every building is full at every distance, as before.
    let lodCatalog = {};
    if (!ctx.world.vis.lodOff) try {
      const r = await fetch(`${BASE}lod.json`, { cache: 'no-cache' });
      if (r.ok) lodCatalog = await r.json();
      else console.warn('[buildings] assets/glb/lt/lod.json missing: no reduced models (blender/scripts/lt_lod.py)');
    } catch (e) { console.warn('[buildings] lod.json unreadable', e); }

    const byName = new Map();
    const missing = new Set();
    for (const m of marks) {
      if (!catalog[m.id]) { missing.add(m.id); continue; }
      if (!byName.has(m.id)) byName.set(m.id, []);
      byName.get(m.id).push(m);
    }
    if (missing.size) console.warn('[buildings] not in the catalogue:', [...missing].join(', '));

    const loader = sharedLoader();
    const anisotropy = Math.min(8, ctx.renderer.capabilities.getMaxAnisotropy());
    // nearest the gate first, so what the visitor sees appears first
    const spawn = ctx.world.mark('SPAWN', 'player')?.pos ?? new THREE.Vector3(0, 0, 140);
    const nearest = (list) => Math.min(...list.map((m) => m.pos.distanceToSquared(spawn)));
    const queue = [...byName].sort((a, b) => nearest(a[1]) - nearest(b[1]));

    const worker = async () => {
      for (let job = queue.shift(); job; job = queue.shift()) {
        const [name, list] = job;
        try {
          const read = async (file) => {
            const gltf = await loader.loadAsync(BASE + file);
            gltf.scene.updateMatrixWorld(true);
            const parts = [];
            gltf.scene.traverse((o) => {
              if (!o.isMesh) return;
              const material = share(o.material, anisotropy);
              // the material library adds land palette, broad variation and a foot gradient by name (web/src/materials/catalogue.js)
              try { ctx.materials?.catalogue?.(material, o.geometry, o.matrixWorld); } catch (e) { /* the building keeps its own look */ }
              parts.push({ geometry: o.geometry, material, matrix: o.matrixWorld.clone() });
            });
            return parts;
          };
          const everySky = list.every((m) => m.props.vis === 'sky');
          const [parts, lodParts] = await Promise.all([
            read(catalog[name].file),
            lodCatalog[name] && !everySky
              ? read(lodCatalog[name].file).catch((e) => { console.warn(`[buildings] no reduced ${name}: ${e?.message || e}`); return null; })
              : null,
          ]);
          place(holder, name, catalog[name], parts, list, lodParts);
        } catch (e) {
          console.warn(`[buildings] could not load ${name}: ${e?.message || e}`);
        }
      }
    };
    await Promise.all(Array.from({ length: PARALLEL }, worker));
    timer = 0;
  },

  update(dt) {
    void dt; void timer; void chunks; // visibility is world.vis's job (core/world.js)
    // the boundaries follow the quality preset, the size of the picture and the lens
    if (!ctxRef) return;
    const preset = ctxRef.post?.quality || 'medium';
    const height = ctxRef.renderer.domElement.height; // the full picture, not the adaptive render scale
    const fov = ctxRef.camera.fov;
    if (preset !== seen.preset || height !== seen.height || fov !== seen.fov) {
      Object.assign(seen, { preset, height, fov });
      setLod(preset, { height, fov, baseFov: BASE_FOV });
    }
  },
};
