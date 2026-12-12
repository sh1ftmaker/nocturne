// A far version of a mascot's body, made when she is first seen.
//
// A mascot is 50,000 to 85,000 triangles, and she is drawn up to 95 m away, where she stands a dozen pixels
// tall; three of them in the parade were a quarter of a million triangles in a frame that had no room for
// them (tools/check_park.mjs, the teleport sweep). From FAR metres on she is drawn as a coarse copy of
// herself: the same skeleton, materials and textures, her vertices merged on a grid of a fortieth of her
// height (some 4 cm, two pixels at that distance; side by side with the body at 5 m the two are hard to tell
// apart), which leaves about a seventh of the triangles. The copy
// has no morph targets (no face is read from there) and moves with the same bones, so nothing else has to
// know of it.
//
// One of a crew (people/vrmCast.js count: a heavy file, several bodies) also has a middle version from MID metres
// on, with a finer grid and for the parts without a face; all bodies of one file share the copies' geometry.
import * as THREE from 'three';
import { attribute, job } from '../core/backroom.js';
import { coarse } from './coarse.js';

const FAR = 14, NEAR = 11; // metres at the walking lens: the copy from FAR on, the body again within NEAR
const GRID = 40; // cells along the body's longest side
const MID = 6, MID_IN = 4.8, GRID_MID = 120;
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
export async function readyFar(root, lean = 1) {
  const parts = partsOf(root);
  let longest = 0;
  for (const o of parts) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); longest = Math.max(longest, ...o.geometry.boundingBox.getSize(_size).toArray()); }
  for (const o of parts) {
    try {
      // (both asked for at once: a phone lets go of the full part's arrays as soon as the first is there)
      await Promise.all([GRID, ...(lean && !o.geometry.morphAttributes.position ? [GRID_MID] : [])].map((g) => makeCopy(o.geometry, longest, g)));
    } catch (e) { console.warn('[mascots] no far version of', o.name, e); }
  }
  bodies.set(root, build(root, lean));
}

function build(root, lean) {
  const pairs = partsOf(root).map((full) => ({ full, far: null }));
  const twin = (full, grid) => {
    const geo = copies.get(full.geometry)?.[grid];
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
    p.far = twin(p.full, GRID);
    p.mid = lean && !p.full.geometry.morphAttributes.position ? twin(p.full, GRID_MID) : null;
  }
  return { pairs: pairs.filter((p) => p.far), level: 0 };
}

/** Call every frame for every mascot: `dist` metres from the camera (anything when she is not drawn), `scale`
 *  the lens (1 = walking), `lean` for one of a crew (a number: her distances are multiplied by it). The copies
 *  are made when she is first seen. */
export function farBody(root, dist, scale = 1, lean = 0) {
  let body = bodies.get(root);
  const k = Math.max(1, scale || 1) * (lean || 1);
  if (!body) {
    if (!coming.has(root)) { coming.add(root); readyFar(root, lean); } // (she is drawn in full until they are there)
    return;
  }
  const level = dist > (body.level === 2 ? NEAR : FAR) * k ? 2 : lean && dist > (body.level ? MID_IN : MID) * k ? 1 : 0;
  if (level === body.level) return;
  for (const p of body.pairs) {
    if (body.level === 0) p.shown = p.full.visible;
    const mid = level === 1 && p.mid;
    p.far.visible = level === 2 && p.shown;
    if (p.mid) p.mid.visible = !!mid && p.shown;
    p.full.visible = level < 2 && !mid && p.shown;
  }
  body.level = level;
}

/** The parts of a body's far version, for her shadow (people/cast.js): geometry, and shown() -> the mesh that is drawn for
 *  that part just now (its place is up to date), or null. Null while there is no far version. */
export function coarseParts(root) {
  const body = bodies.get(root);
  return body ? body.pairs.map((p) => ({ geometry: p.far.geometry, shown: () => (p.full.visible ? p.full : p.mid?.visible ? p.mid : p.far.visible ? p.far : null) })) : null;
}

/** For the triangle report: [full, far, middle] triangles of a body that has its far version. */
export function farBodyCost(root) {
  const body = bodies.get(root);
  if (!body) return null;
  const tris = (m) => (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3;
  return [body.pairs.reduce((s, p) => s + tris(p.full), 0), body.pairs.reduce((s, p) => s + tris(p.far), 0),
    body.pairs.reduce((s, p) => s + tris(p.mid || p.full), 0)];
}
