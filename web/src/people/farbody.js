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
import * as THREE from 'three';

const FAR = 14, NEAR = 11; // metres at the walking lens: the copy from FAR on, the body again within NEAR
const GRID = 40; // cells along the body's longest side
const UVQ = 48; // texture coordinates closer than about a 48th of the texture may merge
const SMALLEST = 900; // triangles: a part smaller than this (a label, a blob shadow) is left alone
const bodies = new WeakMap();
let builtAt = -1e9;
const _v = new THREE.Vector3(), _n = new THREE.Vector3(), _size = new THREE.Vector3();

/** The geometry with its vertices merged per grid cell (and per leading bone and material, so that legs and
 *  fingers that touch in the bind pose do not weld into one). */
function coarse(geo, cell) {
  const pos = geo.attributes.position, nor = geo.attributes.normal, uv = geo.attributes.uv, col = geo.attributes.color;
  const si = geo.attributes.skinIndex, sw = geo.attributes.skinWeight;
  const index = geo.index, count = index ? index.count : pos.count;
  const at = index ? (i) => index.getX(i) : (i) => i;
  const groups = geo.groups.length ? geo.groups : [{ start: 0, count, materialIndex: 0 }];
  const cells = new Map(); // grid cell -> [x, y, z, n]: where all its vertices come to lie
  const made = new Map(); // cell + bone + material -> new vertex
  const P = [], N = [], U = [], C = [], SI = [], SW = [], cellOf = [], out = [], outGroups = [];
  const bone = (i) => {
    if (!si) return 0;
    let best = 0, w = -1;
    for (let k = 0; k < 4; k++) { const x = sw.getComponent(i, k); if (x > w) { w = x; best = si.getComponent(i, k); } }
    return best;
  };
  const vertex = (i, material) => {
    _v.fromBufferAttribute(pos, i);
    const ck = `${Math.floor(_v.x / cell)},${Math.floor(_v.y / cell)},${Math.floor(_v.z / cell)}`;
    let c = cells.get(ck);
    if (!c) cells.set(ck, c = [0, 0, 0, 0]);
    // texture seams stay apart: vertices only merge when their texture coordinates are close as well (they
    // still share the cell's position, so no cracks open), else one cell's texture spot smears over her
    const key = uv ? `${ck},${bone(i)},${material},${Math.round(uv.getX(i) * UVQ)},${Math.round(uv.getY(i) * UVQ)}`
      : `${ck},${bone(i)},${material}`;
    let v = made.get(key);
    if (v === undefined) {
      v = cellOf.length;
      made.set(key, v);
      cellOf.push(c);
      N.push(0, 0, 0);
      if (uv) U.push(uv.getX(i), uv.getY(i));
      if (col) for (let k = 0; k < col.itemSize; k++) C.push(col.getComponent(i, k));
      if (si) for (let k = 0; k < 4; k++) { SI.push(si.getComponent(i, k)); SW.push(sw.getComponent(i, k)); }
    }
    c[0] += _v.x; c[1] += _v.y; c[2] += _v.z; c[3]++;
    if (nor) { N[v * 3] += nor.getX(i); N[v * 3 + 1] += nor.getY(i); N[v * 3 + 2] += nor.getZ(i); }
    return v;
  };
  for (const g of groups) {
    const start = out.length, seen = new Set(), old = new Map();
    const end = Math.min(count, g.start + g.count);
    for (let t = g.start; t + 2 < end; t += 3) {
      const tri = [0, 0, 0];
      for (let k = 0; k < 3; k++) {
        const i = at(t + k);
        let v = old.get(i);
        if (v === undefined) old.set(i, v = vertex(i, g.materialIndex ?? 0));
        tri[k] = v;
      }
      const [a, b, c] = tri;
      if (a === b || b === c || a === c) continue;
      if (cellOf[a] === cellOf[b] || cellOf[b] === cellOf[c] || cellOf[a] === cellOf[c]) continue; // no area left
      // one of each, facing each way (two layers that became one sheet stay visible from both sides)
      const key = a < b && a < c ? `${a},${b},${c}` : b < c ? `${b},${c},${a}` : `${c},${a},${b}`;
      if (seen.has(key)) continue;
      seen.add(key);
      out.push(a, b, c);
    }
    outGroups.push({ start, count: out.length - start, materialIndex: g.materialIndex ?? 0 });
  }
  const n = cellOf.length;
  for (let v = 0; v < n; v++) {
    const c = cellOf[v];
    P.push(c[0] / c[3], c[1] / c[3], c[2] / c[3]);
    _n.set(N[v * 3], N[v * 3 + 1], N[v * 3 + 2]);
    if (_n.lengthSq() < 1e-8) _n.set(0, 1, 0);
    _n.normalize();
    N[v * 3] = _n.x; N[v * 3 + 1] = _n.y; N[v * 3 + 2] = _n.z;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  if (nor) g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  if (uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  if (col) g.setAttribute('color', new THREE.Float32BufferAttribute(C, col.itemSize));
  if (si) {
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(SI, 4));
    g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(SW, 4));
  }
  g.setIndex(n > 65535 ? new THREE.Uint32BufferAttribute(out, 1) : new THREE.Uint16BufferAttribute(out, 1));
  if (geo.groups.length) for (const x of outGroups) g.addGroup(x.start, x.count, x.materialIndex);
  g.boundingSphere = geo.boundingSphere?.clone() ?? null;
  g.boundingBox = geo.boundingBox?.clone() ?? null;
  return g;
}

function build(root) {
  const parts = [];
  root.traverse((o) => {
    if (!o.isMesh || o.isInstancedMesh || !o.geometry?.attributes.position) return;
    const tris = (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3;
    if (tris >= SMALLEST) parts.push(o);
  });
  const pairs = [];
  for (const full of parts) {
    const geo = full.geometry;
    if (!geo.boundingBox) geo.computeBoundingBox();
    // the grid is in the meshes' own units: a share of the largest part's longest side (her height or span)
    const side = Math.max(...geo.boundingBox.getSize(_size).toArray());
    pairs.push({ full, far: null, side });
  }
  const longest = Math.max(0, ...pairs.map((p) => p.side));
  for (const p of pairs) {
    const { full } = p;
    let far;
    try {
      const geo = coarse(full.geometry, longest / GRID);
      if (full.isSkinnedMesh) {
        far = new THREE.SkinnedMesh(geo, full.material);
        far.bindMode = full.bindMode;
        far.bind(full.skeleton, full.bindMatrix);
        if (full.boundingSphere) far.boundingSphere = full.boundingSphere.clone();
        if (full.boundingBox) far.boundingBox = full.boundingBox.clone();
      } else far = new THREE.Mesh(geo, full.material);
    } catch (e) {
      console.warn('[mascots] no far version of', full.name, e);
      continue;
    }
    far.name = `${full.name}_farbody`;
    far.position.copy(full.position);
    far.quaternion.copy(full.quaternion);
    far.scale.copy(full.scale);
    far.castShadow = full.castShadow;
    far.receiveShadow = full.receiveShadow;
    far.frustumCulled = full.frustumCulled;
    far.renderOrder = full.renderOrder;
    far.layers.mask = full.layers.mask;
    far.visible = false;
    full.parent.add(far);
    p.far = far;
  }
  return { pairs: pairs.filter((p) => p.far), far: false };
}

/** Call every frame for every mascot: `dist` metres from the camera (anything when she is not drawn), `scale`
 *  the lens (1 = walking). The copies are made in the first frames, one body at a time (some 50 ms each). */
export function farBody(root, dist, scale = 1) {
  let body = bodies.get(root);
  const k = Math.max(1, scale || 1);
  if (!body) {
    const now = performance.now();
    if (now - builtAt < 150) return;
    bodies.set(root, body = build(root));
    builtAt = performance.now();
  }
  const far = dist > (body.far ? NEAR : FAR) * k;
  if (far === body.far) return;
  body.far = far;
  for (const p of body.pairs) {
    if (far) p.shown = p.full.visible;
    p.far.visible = far && p.shown;
    p.full.visible = !far && p.shown;
  }
}

/** For the triangle report: [full, far] triangles of a body that has its far version. */
export function farBodyCost(root) {
  const body = bodies.get(root);
  if (!body) return null;
  const tris = (m) => (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3;
  return [body.pairs.reduce((s, p) => s + tris(p.full), 0), body.pairs.reduce((s, p) => s + tris(p.far), 0)];
}
