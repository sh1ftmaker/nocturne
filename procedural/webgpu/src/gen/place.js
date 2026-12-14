// Puts the generated houses (gen/houses.js) where the lands' BUILDING marks stand.
// Near: one mesh a house. Beyond the first boundary of core/lod.js: ALL reduced houses in one mesh, so the town is one
// draw call; a vertex whose house is still shown in full is thrown away before it costs a pixel. The reduced town is
// never swapped for the far land's copy of the old models: gen/place.js `inHouse` lets modules/far.js leave those out.
import * as THREE from 'three';
import { HOUSES } from './houses.js';
import { building } from './building.js';
import { genMaterial, houseUniforms, MAX_HOUSES } from './material.js';
import { pool } from '../core/pool.js';

export const GENERATED = new URLSearchParams(location.search).get('gen') !== '0';
export const isHouse = (id) => GENERATED && !!HOUSES[id];
const seedOf = (m) => Math.abs(Math.round(m.pos.x * 7.3 + m.pos.z * 13.1)) + 1;
const Y = new THREE.Vector3(0, 1, 0);
let boxes = [];

/** is this point (world) inside a generated house's plot? */
export function inHouse(x, y, z, pad = 0.7) {
  for (const b of boxes) {
    const dx = x - b.x, dz = z - b.z; if (Math.abs(dx) > 12 || Math.abs(dz) > 12 || y < b.y - 0.5) continue;
    const u = dx * b.c - dz * b.s, w = dx * b.s + dz * b.c;
    if (u > b.x0 - pad && u < b.x1 + pad && w > b.z0 - pad && w < b.z1 + pad) return true;
  }
  return false;
}
/** known before anything is built: far.js asks while the houses are still in the workers */
export function plots(marks) {
  boxes = marks.map((m) => { const q = HOUSES[m.id]; let { x0, x1, z0, z1 } = q.box; if (q.gallery) z1 = q.gallery.z; for (const t of q.turrets || []) { x0 = Math.min(x0, t.x - t.r); x1 = Math.max(x1, t.x + t.r); z1 = Math.max(z1, t.z + t.r); } return { x: m.pos.x, y: m.pos.y, z: m.pos.z, c: Math.cos(m.yaw), s: Math.sin(m.yaw), x0, x1, z0, z1 }; });
}

function geometry(o) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(o.pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(o.nor, 4, true));
  g.setAttribute('aUv', new THREE.BufferAttribute(o.uv, 2)); g.setAttribute('aCol', new THREE.BufferAttribute(o.col, 4, true)); g.setAttribute('aMat', new THREE.BufferAttribute(o.mat, 4, true));
  g.setIndex(new THREE.BufferAttribute(o.index, 1)); g.computeBoundingBox(); g.computeBoundingSphere(); return g;
}

/** many houses -> one set of arrays, in world space */
function join(list) {
  const n = list.reduce((a, q) => a + q.o.pos.length / 3, 0), ni = list.reduce((a, q) => a + q.o.index.length, 0);
  const out = { pos: new Float32Array(n * 3), nor: new Int8Array(n * 4), uv: new Float32Array(n * 2), col: new Uint8Array(n * 4), mat: new Uint8Array(n * 4), index: new Uint32Array(ni) };
  let v = 0, k = 0; const p = new THREE.Vector3();
  for (const { o, m } of list) {
    const c = Math.cos(m.yaw), s = Math.sin(m.yaw), N = o.pos.length / 3; out.uv.set(o.uv, v * 2); out.col.set(o.col, v * 4); out.mat.set(o.mat, v * 4);
    for (let i = 0; i < N; i++) { p.set(o.pos[i * 3], o.pos[i * 3 + 1], o.pos[i * 3 + 2]).applyAxisAngle(Y, m.yaw).add(m.pos); p.toArray(out.pos, (v + i) * 3); const x = o.nor[i * 4], z = o.nor[i * 4 + 2]; out.nor[(v + i) * 4] = Math.round(x * c + z * s); out.nor[(v + i) * 4 + 1] = o.nor[i * 4 + 1]; out.nor[(v + i) * 4 + 2] = Math.round(z * c - x * s); }
    for (let i = 0; i < o.index.length; i++) out.index[k + i] = o.index[i] + v;
    v += N; k += o.index.length;
  }
  return out;
}

export async function placeHouses(ctx, marks, holder) {
  const t0 = performance.now(), vis = ctx.world.vis, noise = ctx.materials?.shared?.uNkmNoise;
  if (!noise) throw new Error('the material library is not there');
  const jobs = pool(new URL('./worker.js', import.meta.url), { fallback: (j) => building(HOUSES[j.name], j) });
  const near = genMaterial(noise, 0), far = genMaterial(noise, 1), entries = new Map(), signs = [];
  marks = marks.slice(0, MAX_HOUSES);
  const build = (m, i, detail) => jobs.run({ name: m.id, seed: seedOf(m), house: i, detail });
  const [full, reduced] = await Promise.all([Promise.all(marks.map((m, i) => build(m, i, 0))), Promise.all(marks.map((m, i) => build(m, i, 1)))]);
  jobs.close();
  let tris = 0;
  marks.forEach((m, i) => {
    const o = full[i], mesh = new THREE.Mesh(geometry(o), near); mesh.name = `gen_${m.id}`; mesh.position.copy(m.pos); mesh.rotation.y = m.yaw; mesh.updateMatrix(); mesh.matrixAutoUpdate = false; mesh.updateMatrixWorld(true); holder.add(mesh);
    houseUniforms.uGenHouse.value[i].set(m.pos.x, m.pos.y, m.pos.z, 1); tris += o.index.length / 3;
    vis.register({ meshes: [mesh], box: new THREE.Box3().copy(mesh.geometry.boundingBox).applyMatrix4(mesh.matrix), points: [m.pos.clone()], tier: 'full', hasMid: true });  // no zone: a generated house never gives way to a far land
    entries.set(m, { lights: o.lights.map((l) => l.pos), light_info: o.lights.map((l) => ({ color: l.color, intensity: l.intensity, range: l.range })) });
    for (const s of o.signs) { const p = new THREE.Vector3(...s.pos).applyAxisAngle(Y, m.yaw).add(m.pos); signs.push({ ...s, pos: p, yaw: m.yaw + Math.atan2(s.n[0], s.n[2]) }); }
  });
  // one mesh for the whole town from further away
  const town = new THREE.Mesh(geometry(join(marks.map((m, i) => ({ m, o: reduced[i] })))), far);
  town.name = 'gen_town'; town.matrixAutoUpdate = false; town.userData.nkCast = false; holder.add(town);
  const stats = { houses: marks.length, tris, reduced: town.geometry.index.count / 3, ms: Math.round(performance.now() - t0), workers: jobs.size };
  console.info(`[gen] ${stats.houses} houses, ${stats.tris} triangles (${stats.reduced} from afar) in ${stats.ms} ms on ${stats.workers} workers`);
  return { entries, signs, stats };
}
