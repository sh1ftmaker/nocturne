// A far version of a mascot's body, made when she is first seen.
//
// A mascot is 25,000 to 85,000 triangles, drawn up to 95 m away. Up close and at any distance where her face can be made
// out she is drawn as she is (the user, 2026-12-12: the coarse bodies, then shown from 14 m on, "are terrifying"). From
// FAR metres on, where she is some 50 pixels tall, she is a copy of herself: the same skeleton, materials and textures,
// her vertices merged on a grid of 2 cm (GRID_FAR cells along her longest side), less than half a pixel there. The copy has
// no morph targets and moves with the same bones, so nothing else has to know of it.
//
// A much coarser one (GRID, 5 cm) is never looked at: it only casts her shadow (people/cast.js).
//
// One of a crew (people/vrmCast.js count: a heavy file, several bodies) has the far version from MID metres on for the
// parts without a face; all bodies of one file share the copies' geometry.
import * as THREE from 'three';
import { attribute, job } from '../core/backroom.js';
import { coarse } from './coarse.js';

const FAR = 45, NEAR = 41; // metres at the walking lens: the copy from FAR on, the body again within NEAR
const MID = 20, MID_IN = 17;
const GRID = 40, GRID_FAR = 120; // cells along the body's longest side: for her shadow, and to be seen
const SMALLEST = 900; // triangles: a part smaller than this (a label, a blob shadow) is left alone
const bodies = new WeakMap();
const copies = new WeakMap(); // geometry -> { grid: its coarse copy }
const coming = new WeakSet();
const _size = new THREE.Vector3();

/** Has this body part's far copy been made (core/phone.js lets go of the full part's vertex arrays then)? */
export const hasCopy = (geo) => !!copies.get(geo)?.[GRID];

/** Makes the copy of one part with its vertices merged per grid cell (and per leading bone and material, so that legs
 *  and fingers that touch in the bind pose do not weld into one): some 50 ms, in the back room. */
async function makeCopy(geo, longest, grid) {
  let made = copies.get(geo);
  if (!made) copies.set(geo, (made = {}));
  if (made[grid]) return;
  const a = geo.attributes, what = { index: geo.index?.array || null, groups: geo.groups.map(({ start, count, materialIndex }) => ({ start, count, materialIndex })), cell: longest / grid };
  for (const k of ['position', 'normal', 'uv', 'color', 'skinIndex', 'skinWeight']) what[k] = attribute(a[k]);
  const d = await job('coarse', what).catch(() => coarse(what));
  const g = new THREE.BufferGeometry();
  for (const [k, size] of [['position', 3], ['normal', 3], ['uv', 2], ['color', d.colorSize], ['skinIndex', 4], ['skinWeight', 4]]) if (d[k]) g.setAttribute(k, new THREE.BufferAttribute(d[k], size));
  g.setIndex(new THREE.BufferAttribute(d.index, 1));
  for (const x of d.groups) g.addGroup(x.start, x.count, x.materialIndex);
  g.boundingSphere = geo.boundingSphere?.clone() ?? null;
  g.boundingBox = geo.boundingBox?.clone() ?? null;
  made[grid] ||= g;
}

function partsOf(root) {
  const parts = [];
  root.traverse((o) => {
    if (!o.isMesh || o.isInstancedMesh || o.userData.fine || !o.geometry?.attributes.position) return;
    const tris = (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3;
    if (tris >= SMALLEST) parts.push(o);
  });
  return parts;
}

/** Every copy of a body made ahead; for a crew, before the first of them steps out. */
export async function readyFar(root) {
  const parts = partsOf(root);
  let longest = 0;
  for (const o of parts) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); longest = Math.max(longest, ...o.geometry.boundingBox.getSize(_size).toArray()); }
  for (const o of parts) {
    try {
      // (both asked for at once: a phone lets go of the full part's arrays as soon as the first is there)
      await Promise.all([GRID, GRID_FAR].map((g) => makeCopy(o.geometry, longest, g)));
    } catch (e) { console.warn('[mascots] no far version of', o.name, e); }
  }
  bodies.set(root, build(root));
}

function build(root) {
  const pairs = partsOf(root).map((full) => ({ full, far: null }));
  const twin = (full) => {
    const geo = copies.get(full.geometry)?.[GRID_FAR];
    if (!geo) return null;
    let copy;
    if (full.isSkinnedMesh) {
      copy = new THREE.SkinnedMesh(geo, full.material);
      copy.bindMode = full.bindMode;
      copy.bind(full.skeleton, full.bindMatrix);
      if (full.boundingSphere) copy.boundingSphere = full.boundingSphere.clone();
      if (full.boundingBox) copy.boundingBox = full.boundingBox.clone();
    } else copy = new THREE.Mesh(geo, full.material);
    copy.name = `${full.name}_farbody`;
    copy.position.copy(full.position);
    copy.quaternion.copy(full.quaternion);
    copy.scale.copy(full.scale);
    copy.castShadow = full.castShadow;
    copy.receiveShadow = full.receiveShadow;
    copy.frustumCulled = full.frustumCulled;
    copy.renderOrder = full.renderOrder;
    copy.layers.mask = full.layers.mask;
    copy.visible = false;
    full.parent.add(copy);
    return copy;
  };
  for (const p of pairs) {
    p.far = twin(p.full);
    p.shade = copies.get(p.full.geometry)?.[GRID];
    p.face = !!p.full.geometry.morphAttributes.position;
  }
  return { pairs: pairs.filter((p) => p.far && p.shade), level: 0 };
}

/** Call every frame for every mascot: `dist` metres from the camera (anything when she is not drawn), `scale`
 *  the lens (1 = walking), `lean` for one of a crew (a number: her distances are multiplied by it). The copies
 *  are made when she is first seen. */
export function farBody(root, dist, scale = 1, lean = 0) {
  let body = bodies.get(root);
  const k = Math.max(1, scale || 1) * (lean || 1);
  if (!body) {
    if (!coming.has(root)) { coming.add(root); readyFar(root); } // (she is drawn in full until they are there)
    return;
  }
  const level = dist > (body.level === 2 ? NEAR : FAR) * k ? 2 : lean && dist > (body.level ? MID_IN : MID) * k ? 1 : 0;
  if (level === body.level) return;
  for (const p of body.pairs) {
    if (body.level === 0) p.shown = p.full.visible;
    const far = level === 2 || (level === 1 && !p.face);
    p.far.visible = far && p.shown;
    p.full.visible = !far && p.shown;
  }
  body.level = level;
}

/** The parts of a body's far version, for her shadow (people/cast.js): geometry, and shown() -> the mesh that is drawn for
 *  that part just now (its place is up to date), or null. Null while there is no far version. */
export function coarseParts(root) {
  const body = bodies.get(root);
  return body ? body.pairs.map((p) => ({ geometry: p.shade, shown: () => (p.full.visible ? p.full : p.far.visible ? p.far : null) })) : null;
}

/** For the triangle report: [full, far, middle] triangles of a body that has its far version. */
export function farBodyCost(root) {
  const body = bodies.get(root);
  if (!body) return null;
  const tris = (m) => (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3;
  return [body.pairs.reduce((s, p) => s + tris(p.full), 0), body.pairs.reduce((s, p) => s + tris(p.far), 0),
    body.pairs.reduce((s, p) => s + tris(p.face ? p.full : p.far), 0)];
}
