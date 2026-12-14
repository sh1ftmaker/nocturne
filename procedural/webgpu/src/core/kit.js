// The asset kit's models (parkgen/backends/kitexport.py): a land's lamps, windows, roofs, houses, trees by the thousand.
// WebGPU port: replaces WebGL2 BatchedMesh (_multiDrawStarts / gl_DrawID) with native Three.js r175 THREE.InstancedMesh
// grouped by (geoIndex, partIndex) at LOD-0 (q.n === 0), with MeshStandardNodeMaterial and HDR emissive preserved.
import * as THREE from 'three';
import { lod, setLod, NB } from './lod.js';
import { isTouch } from './touch.js';
import { isLeaf, leafTime } from './leaves.js';

const QUALITY = { high: 1.3, medium: 1, low: 0.66 };
const KEEP = isTouch() ? 3 : 99;                       // lands whose models a phone holds at a time, nearest first
const NEAR = 60;                                       // metres from its border at which a land's models are fetched
const THRIFT = { above: 430e3, below: 370e3, least: 0.45, rate: 0.2 };
const LAYER = 7;                                       // only the visitor's camera sees it
const uKit = { value: new THREE.Vector4(1, 0, 0, 0) }; // x scale of the distances, y seconds

const glowOf = (m) => (/window/.test(m.name) ? Math.min(1.1, m.strength) : Math.min(3, m.strength));

function materialOf(ctx, zone, m, none) {
  if (isLeaf(m.name)) {
    const mat = new THREE.MeshStandardNodeMaterial({
      name: m.name,
      color: m.color,
      roughness: 0.85,
      metalness: 0,
      side: THREE.DoubleSide,
    });
    return { mat, leaf: true };
  }
  let mat = new THREE.MeshStandardNodeMaterial({
    name: m.name,
    color: m.color,
    roughness: m.rough ?? 0.7,
    metalness: m.metal ?? 0,
  });
  if (m.emit) {
    mat.emissive.set(m.emit);
    mat.emissiveIntensity = glowOf(m);
  }
  const probe = new THREE.Mesh(none, mat);
  ctx.surfaces?.apply?.(probe, zone); // the same paint, stone and metal as the land round it
  mat = probe.material;
  if (m.emit) {
    if (mat.emissive) mat.emissive.set(m.emit);
    mat.emissiveIntensity = glowOf(m);
  }
  return { mat, leaf: false };
}

function buildPartGeometry(posRaw, nrmRaw, idxRaw, kitRaw, v, c, start, count) {
  // Filter to LOD-0 triangles (aKit.x === 0): merged cell geos (q.n === 0) also pack
  // LOD-1 (aKit.x = 18..19) and LOD-2 (aKit.x = 47..49) simplified triangles that
  // WebGL2 discards at close range via the FADE shader.
  const kept = [];
  for (let k = 0; k < count; k += 3) {
    const i0 = idxRaw[start + k];
    const i1 = idxRaw[start + k + 1];
    const i2 = idxRaw[start + k + 2];
    if (kitRaw[i0 * 4] !== 0 || kitRaw[i1 * 4] !== 0 || kitRaw[i2 * 4] !== 0) continue;
    kept.push(i0 - v, i1 - v, i2 - v);
  }
  if (!kept.length) return null;

  // Compact to only referenced LOD-0 vertices so bounding boxes and GPU buffers stay tight.
  const remap = new Int32Array(c).fill(-1);
  let used = 0;
  for (let k = 0; k < kept.length; k++) {
    const old = kept[k];
    let nw = remap[old];
    if (nw === -1) {
      nw = used++;
      remap[old] = nw;
    }
    kept[k] = nw;
  }

  const pos = new Float32Array(used * 3);
  const nrm = new Float32Array(used * 3);
  const invPos = 1 / 32767;
  const invNrm = 1 / 127;
  for (let old = 0; old < c; old++) {
    const nw = remap[old];
    if (nw === -1) continue;
    const src = (v + old) * 4;
    const dst = nw * 3;
    pos[dst] = posRaw[src] * invPos;
    pos[dst + 1] = posRaw[src + 1] * invPos;
    pos[dst + 2] = posRaw[src + 2] * invPos;
    nrm[dst] = nrmRaw[src] * invNrm;
    nrm[dst + 1] = nrmRaw[src + 1] * invNrm;
    nrm[dst + 2] = nrmRaw[src + 2] * invNrm;
  }
  const idx = used <= 65535 ? new Uint16Array(kept) : new Uint32Array(kept);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
  geo.setIndex(new THREE.BufferAttribute(idx, 1));
  geo.computeBoundingBox();
  geo.computeBoundingSphere();
  return geo;
}

async function loadSet(ctx, set) {
  const { zone, file } = set;
  const [J, B] = await Promise.all([
    fetch(`assets/kit/${file}.json`, { cache: 'no-cache' }).then((r) => r.json()),
    fetch(`assets/kit/${file}.bin`, { cache: 'no-cache' }).then((r) => r.arrayBuffer()),
  ]);

  const n = J.verts;
  const posRaw = new Int16Array(B, J.at.pos, n * 4);
  const nrmRaw = new Int8Array(B, J.at.nrm, n * 4);
  const kitRaw = new Uint8Array(B, J.at.kit, n * 4);
  const idxRaw = new Uint32Array(B, J.at.idx, J.index);

  const none = new THREE.BufferGeometry();
  const looks = J.materials.map((m) => materialOf(ctx, zone, m, none));
  none.dispose();

  // Filter to LOD-0 (q.n === 0) so LOD1/LOD2 merged tiles never Z-fight with LOD0 props.
  let filtered = J.inst.filter(([g]) => J.geo[g] && J.geo[g].n === 0);
  if (!filtered.length) filtered = J.inst;

  const byGeo = new Map();
  for (const inst of filtered) {
    const g = inst[0];
    let bucket = byGeo.get(g);
    if (!bucket) { bucket = []; byGeo.set(g, bucket); }
    bucket.push(inst);
  }

  const root = new THREE.Group();
  root.name = `zone_kit_${file}`;
  const meshes = [];
  const mat4 = new THREE.Matrix4();
  let totalTris = 0;

  for (const [g, instList] of byGeo.entries()) {
    const q = J.geo[g];
    if (!q?.p?.length || !instList.length) continue;

    for (let pi = 0; pi < q.p.length; pi++) {
      const [m, v, c, start, count] = q.p[pi];
      if (c <= 0 || count <= 0 || !looks[m]) continue;

      const partGeo = buildPartGeometry(posRaw, nrmRaw, idxRaw, kitRaw, v, c, start, count);
      if (!partGeo) continue;
      const mesh = new THREE.InstancedMesh(partGeo, looks[m].mat, instList.length);
      mesh.name = `prop_kit_${zone}_${J.materials[m]?.name || m}`;
      mesh.layers.set(LAYER);
      mesh.castShadow = false;
      mesh.receiveShadow = true;
      mesh.userData.nkCast = false;

      for (let i = 0; i < instList.length; i++) {
        const [, x, y, z, yaw, s] = instList[i];
        const k = q.k * s;
        const cs = Math.cos(yaw);
        const sn = Math.sin(yaw);
        mat4.set(
          cs * k, 0, sn * k, x,
          0, k, 0, y,
          -sn * k, 0, cs * k, z,
          0, 0, 0, 1,
        );
        mesh.setMatrixAt(i, mat4);
      }
      mesh.instanceMatrix.needsUpdate = true;
      mesh.computeBoundingBox();
      mesh.computeBoundingSphere();

      totalTris += (partGeo.index.count / 3) * instList.length;
      root.add(mesh);
      meshes.push(mesh);
    }
  }

  if (set.stand) ctx.scene.remove(set.stand);
  ctx.scene.add(root);

  const glow = ctx.light?.glow;
  if (glow && !set.lit && Array.isArray(J.glows)) {
    set.lit = true;
    const b = glow.land(zone);
    J.glows.forEach(([x, y, z, cls, r, m], i) => {
      const def = J.materials[m] || {};
      const seed = (i * 0.618) % 1;
      if (cls === 'lamp') glow.add(b, { pos: [x, y, z], color: def.emit || '#ffd27a', size: Math.min(1, 0.5 + r * 1.2), intensity: 0.4, pattern: 'twinkle', seed });
      else if (cls === 'bulb') glow.add(b, { pos: [x, y, z], color: def.emit || '#ffd27a', size: Math.min(1, Math.max(0.3, r * 5)), intensity: 0.7, pattern: 'twinkle', seed });
      else glow.add(b, { pos: [x, y, z], color: def.emit || '#ffffff', size: 0.85, intensity: 0.15, pattern: 'steady' });
    });
  }

  return {
    zone,
    J,
    meshes,
    root,
    places: filtered.length,
    count: filtered.length,
    tris: totalTris,
    drop() {
      ctx.scene.remove(root);
      for (const mesh of meshes) {
        mesh.geometry?.dispose();
        mesh.dispose?.();
      }
      for (const l of looks) l.mat?.dispose?.();
    },
  };
}

/** sets: [land, '' or '_sky', its rectangle x0, x1, z0, z1] */
export async function createKit(ctx, sets) {
  const list = sets.map(([zone, end, rect]) => ({ zone, file: zone + end, always: !!end, rect, data: null, busy: false }));
  const lands = [];
  const eye = new THREE.Vector3();
  ctx.camera.layers.enable(LAYER);

  if (sets.length > 12) {
    Object.assign(lod.presets.low, { d2: 50, w2: 9 });
    Object.assign(lod.presets.medium, { d2: 74, w2: 12 });
    Object.assign(NB, { grace: 2, slope: 5, shell0: 3, shell1: 6 });
    setLod();
  }

  const away = (s, p) => Math.hypot(Math.max(s.rect[0] - p.x, 0, p.x - s.rect[1]), Math.max(s.rect[2] - p.z, 0, p.z - s.rect[3]));

  async function load(s) {
    s.busy = true;
    try {
      s.data = await loadSet(ctx, s);
      lands.push(s.data);
    } catch (e) {
      s.failed = true;
      console.error(`[kit] ${s.file} not loaded`, e);
    }
    s.busy = false;
  }

  function drop(s) {
    const idx = lands.indexOf(s.data);
    if (idx >= 0) lands.splice(idx, 1);
    s.data?.drop();
    s.data = null;
  }

  function tend() {
    if (list.some((s) => s.busy)) return false;
    ctx.camera.getWorldPosition(eye);
    const up = Math.max(0, eye.y - ctx.world.ground(eye.x, eye.z) - 9) * 7;
    for (const s of list) s.away = s.always ? -1 : away(s, eye);
    const want = list.filter((s) => s.always || KEEP > 10 || s.away - up < NEAR).sort((a, b) => a.away - b.away);
    const few = want.filter((s) => !s.always).slice(0, KEEP);
    const next = want.find((s) => !s.data && !s.failed && (s.always || few.includes(s)));
    if (!next) return true;
    if (!next.always && list.filter((s) => s.data && !s.always).length >= KEEP) {
      const victim = list.filter((s) => s.data && !few.includes(s) && !s.always).sort((a, b) => b.away - a.away)[0];
      if (victim) drop(victim);
    }
    load(next);
    return false;
  }

  for (const s of list) s.away = away(s, ctx.player.position);
  const order = [...list].sort((a, b) => a.away - b.away || b.always - a.always);
  if (order.length) {
    // Desktop: preload all lands upfront so there is zero pop-in; touch devices keep streaming to protect RAM.
    const initial = isTouch() ? order.filter((s) => s.zone === order[0].zone) : order;
    await Promise.all(initial.map(load));
  }

  let timer = 0;
  const open = ctx.world.vis.open = new Map(list.filter((s) => !s.always).map((s) => [s.zone, s.data ? 1 : 0]));
  const unfold = (dt) => {
    for (const s of list) if (!s.always && !s.failed) open.set(s.zone, s.data ? Math.min(1, open.get(s.zone) + dt / 0.8) : 0);
  };

  let thrift = 1, set_ = 1, drawn = 0;
  const info = ctx.renderer?.info;
  if (info && typeof info.reset === 'function') {
    const reset = info.reset;
    info.reset = function () {
      drawn = info.render?.triangles || 0;
      reset.call(info);
    };
  }
  const { d1, d2 } = lod.presets.low;
  function save(dt) {
    const n = drawn;
    if (lod.preset !== 'low') thrift = 1;
    else if (n > THRIFT.above) thrift = Math.max(THRIFT.least, thrift - THRIFT.rate * Math.min(dt, 0.1));
    else if (n && n < THRIFT.below) thrift = Math.min(1, thrift + 0.5 * THRIFT.rate * Math.min(dt, 0.1));
    if (Math.abs(thrift - set_) < 0.02 && (thrift === set_ || (thrift > THRIFT.least && thrift < 1))) return;
    set_ = thrift;
    lod.presets.low.d1 = d1 * (0.3 + 0.7 * thrift);
    lod.presets.low.d2 = d2 * (0.5 + 0.5 * thrift);
    setLod();
  }

  let seen = null;
  const waters = () => {
    const S = ctx.water?.sheets;
    if (!S || !ctx.world.vis.occ) return;
    if (seen?.length !== S.length) {
      seen = [...S];
      for (const s of seen) {
        let on = s.mesh.visible;
        s.mesh.geometry.computeBoundingBox();
        s.area = s.mesh.geometry.boundingBox.clone();
        s.area.min.y -= 0.1; s.area.max.y += 0.3;
        Object.defineProperty(s.mesh, 'visible', { get: () => on && !s.behind, set: (v) => { on = v; }, configurable: true });
      }
    }
    for (const s of seen) s.behind = (lod.preset === 'low' && s.area.distanceToPoint(eye) > 45 + s.radius * 4) || ctx.world.vis.occ.occluded(s.area, eye);
  };

  const kit = {
    lands,
    list,
    uniforms: uKit,
    ready: !list.length || list.every((s) => !!s.data),
    get thrift() { return thrift; },
    update(dt, t) {
      unfold(dt);
      if ((timer -= dt) <= 0) {
        timer = 0.5;
        kit.ready = tend() || kit.ready;
        waters();
      }
      save(dt);
      uKit.value.x = (QUALITY[lod.preset] || 1) * lod.scale * thrift;
      uKit.value.y = leafTime.value = Number.isFinite(t) ? t : performance.now() / 1000;
    },
    count: () => Object.fromEntries(
      list.filter((s) => s.data).map((s) => [s.file, {
        places: s.data.count,
        batches: s.data.meshes.length,
        ranges: s.data.meshes.length,
        tris: s.data.tris,
      }]),
    ),
  };
  return kit;
}
