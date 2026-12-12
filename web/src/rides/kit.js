// Shared helpers for the rides and shows modules.
import * as THREE from 'three';

export const TAU = Math.PI * 2;
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, k) => a + (b - a) * k;
export const smooth = (a, b, v) => { const k = clamp((v - a) / (b - a), 0, 1); return k * k * (3 - 2 * k); };
export const rand = (a, b) => a + Math.random() * (b - a);
export const pick = (a) => a[Math.floor(Math.random() * a.length)];
export const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
export const UP = Object.freeze(v3(0, 1, 0));

/** Run fn, log instead of throwing. */
export function safe(label, fn, fallback) {
  try { return fn(); } catch (e) { console.warn(`[${label}]`, e); return fallback; }
}

// ---------------------------------------------------------------- materials

/** Unlit material; boost > 1 gives HDR colour that the bloom pass picks up. */
export function glowMat(color, boost = 1, extra = {}) {
  const m = new THREE.MeshBasicMaterial({ color, ...extra });
  m.color.multiplyScalar(boost);
  return m;
}

export function stdMat(color, extra = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.05, ...extra });
}

export function goldMat() {
  return stdMat(0xe6b455, { metalness: 0.85, roughness: 0.28, emissive: 0x3a2405 });
}

export function mesh(geo, mat, x = 0, y = 0, z = 0, parent = null) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  if (parent) parent.add(m);
  return m;
}

export const box = (w, h, d, mat, x, y, z, parent) => mesh(new THREE.BoxGeometry(w, h, d), mat, x, y, z, parent);
export const cyl = (r1, r2, h, mat, x, y, z, parent, seg = 14) =>
  mesh(new THREE.CylinderGeometry(r1, r2, h, seg), mat, x, y, z, parent);
export const ball = (r, mat, x, y, z, parent, seg = 14) =>
  mesh(new THREE.SphereGeometry(r, seg, Math.max(6, seg - 4)), mat, x, y, z, parent);

// ---------------------------------------------------------------- textures and sprites

export function canvasTex(w, h, draw) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

let _glow = null;
export function glowTexture() {
  if (!_glow) {
    _glow = canvasTex(64, 64, (g) => {
      const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      r.addColorStop(0, 'rgba(255,255,255,1)');
      r.addColorStop(0.25, 'rgba(255,255,255,0.65)');
      r.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = r;
      g.fillRect(0, 0, 64, 64);
    });
  }
  return _glow;
}

const additive = (color, opacity) => ({
  map: glowTexture(), color, opacity, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
});

// All halos of the park are one draw call. A halo is an ordinary node (move it, hang it on something, set .visible,
// .scale, .material.opacity and .material.color as on a Sprite); once a frame, when the scene's matrices are known and
// before anything is drawn, those that show are written into one instanced mesh.
const halos = [];
let flock = null;
class Glow extends THREE.Object3D {
  constructor(color, opacity) { super(); this.name = 'glow'; this.matrixAutoUpdate = true; this.material = { color: new THREE.Color(color), opacity, dispose() {} }; halos.push(this); }
}
function gather(scene, camera) {
  const { mesh: m, at, tint } = flock, eye = flock.eye.setFromMatrixPosition(camera.matrixWorld), A = at.array, C = tint.array; let n = 0;
  for (const h of halos) {
    if (n >= flock.max || !h.visible || h.material.opacity <= 0.004) continue;
    let p = h.parent; while (p && p !== scene) { if (!p.visible) break; p = p.parent; }
    if (p !== scene) continue;
    const e = h.matrixWorld.elements, size = Math.hypot(e[0], e[1], e[2]), d = Math.hypot(e[12] - eye.x, e[13] - eye.y, e[14] - eye.z);
    if (d > size * 420) continue; // under two pixels
    A[n * 4] = e[12]; A[n * 4 + 1] = e[13]; A[n * 4 + 2] = e[14]; A[n * 4 + 3] = size;
    const { color: c, opacity: o } = h.material; C[n * 3] = c.r * o; C[n * 3 + 1] = c.g * o; C[n * 3 + 2] = c.b * o; n++;
  }
  m.geometry.instanceCount = n;
  for (const [a, k] of [[at, 4], [tint, 3]]) { a.clearUpdateRanges(); a.addUpdateRange(0, n * k); a.needsUpdate = n > 0; }
}
/** Once, by the rides module: the mesh that draws every halo. */
export function drawGlows(scene, max = 512) {
  if (flock) return;
  const quad = new THREE.PlaneGeometry(1, 1), g = new THREE.InstancedBufferGeometry(); g.index = quad.index; g.setAttribute('position', quad.getAttribute('position')); g.setAttribute('uv', quad.getAttribute('uv'));
  const attr = (k) => new THREE.InstancedBufferAttribute(new Float32Array(max * k), k).setUsage(THREE.DynamicDrawUsage), at = attr(4), tint = attr(3); g.setAttribute('aAt', at); g.setAttribute('aTint', tint); g.instanceCount = 0;
  const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'glows', transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { map: { value: glowTexture() } },
    vertexShader: 'attribute vec4 aAt; attribute vec3 aTint; varying vec2 vUv; varying vec3 vTint; void main() { vUv = uv; vTint = aTint; vec4 p = viewMatrix * vec4( aAt.xyz, 1.0 ); p.xy += position.xy * aAt.w; gl_Position = projectionMatrix * p; }',
    fragmentShader: 'uniform sampler2D map; varying vec2 vUv; varying vec3 vTint; void main() { vec4 t = texture2D( map, vUv ); gl_FragColor = vec4( t.rgb * vTint * t.a, 1.0 );\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' }));
  m.name = 'glows'; m.frustumCulled = false; flock = { mesh: m, at, tint, max, eye: new THREE.Vector3() }; scene.add(m);
  const before = scene.onBeforeRender; scene.onBeforeRender = (r, s, camera, t) => { before.call(scene, r, s, camera, t); gather(scene, camera); };
}

export function glowSprite(color, size, opacity = 0.8) {
  const s = new Glow(color, opacity);
  s.scale.setScalar(size);
  return s;
}

/** Fake light pool lying on the floor. */
export function glowPool(color, size, opacity = 0.5) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size),
    new THREE.MeshBasicMaterial({
      ...additive(color, opacity), side: THREE.DoubleSide,
      // pulled toward the eye in depth, so it never fights with the carpet or paving it lies on
      polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4,
    }));
  m.rotation.x = -Math.PI / 2;
  m.renderOrder = 2;
  return m;
}

/** A cloud of glowing points sharing one material. */
export function glowPoints(positions, color, size, opacity = 1) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(positions.flatMap((p) => [p.x, p.y, p.z]), 3));
  return new THREE.Points(g, new THREE.PointsMaterial({ ...additive(color, opacity), size, sizeAttenuation: true }));
}

export function textTexture(text, { w = 512, h = 128, color = '#ffe3a3', bg = null, size = 64, border = null } = {}) {
  return canvasTex(w, h, (g) => {
    if (bg) { g.fillStyle = bg; g.fillRect(0, 0, w, h); }
    if (border) { g.strokeStyle = border; g.lineWidth = 6; g.strokeRect(8, 8, w - 16, h - 16); }
    let s = size;
    const font = () => `${s}px Didot, Cochin, Baskerville, Georgia, serif`;
    g.font = font();
    while (g.measureText(text).width > w - 36 && s > 12) { s -= 3; g.font = font(); }
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.shadowColor = color;
    g.shadowBlur = 12;
    g.fillStyle = color;
    g.fillText(text, w / 2, h / 2);
  });
}

export function heartPoint(t, s = 1) {
  return [
    s * Math.pow(Math.sin(t), 3),
    s * (13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)) / 16,
  ];
}

export function starShape(r = 1, inner = 0.45) {
  const s = new THREE.Shape();
  for (let i = 0; i <= 10; i++) {
    const a = Math.PI / 2 + (i / 10) * TAU;
    const rr = i % 2 ? r * inner : r;
    if (i === 0) s.moveTo(Math.cos(a) * rr, Math.sin(a) * rr);
    else s.lineTo(Math.cos(a) * rr, Math.sin(a) * rr);
  }
  return s;
}

// ---------------------------------------------------------------- world access (all defensive)

export function markOf(ctx, kind, id) {
  return safe('mark', () => ctx.world.mark(kind, id), null) || null;
}

export function markPos(ctx, kind, id, fallback) {
  const m = markOf(ctx, kind, id);
  return m && m.pos ? v3().copy(m.pos) : v3(...fallback);
}

export function nodeOf(ctx, name) {
  return safe('node', () => ctx.world.node(name), null) || null;
}

/** A named PATH from the manifest ({ curve, closed, props }), or null. */
export function pathOf(ctx, id, closed = true) {
  const p = safe('path', () => ctx.world.path(id), null);
  if (!(p && p.curve && p.curve.points && p.curve.points.length > 2)) return null;
  return { curve: p.curve, closed: p.closed ?? closed, props: p.props || {}, fallback: false };
}

/**
 * A named PATH from the manifest, or a stand-in through `standIn` (points worked out from other world data:
 * [[x, y, z], ...] or Vector3s). Null when there is neither, and the caller then does without.
 */
export function pathOr(ctx, id, standIn, closed = true) {
  const p = pathOf(ctx, id, closed);
  if (p) return p;
  if (!standIn || standIn.length < 3) return null;
  console.warn(`[nocturne] path "${id}" missing, using a stand-in`);
  const curve = new THREE.CatmullRomCurve3(standIn.map((q) => (q.isVector3 ? q.clone() : v3(...q))), closed, 'centripetal');
  return { curve, closed, props: {}, fallback: true };
}

// ---------------------------------------------------------------- where things are (from the world data)
// Nothing in rides, shows or ambience holds a park coordinate: positions come from marks, PATHs and DYN
// pivots, heights from world.ground and the WATER marks, landmarks without a mark from the land's own meshes.

/** Walkable height at (x, z). `level` picks the surface where several overlap (a mark's own height). */
export function groundAt(ctx, x, z, level) {
  const g = safe('ground', () => ctx.world.ground(x, z, level), null);
  return Number.isFinite(g) ? g : (level ?? 0);
}

/** Puts a point on the ground under (or, where surfaces overlap, nearest below) it, plus `lift`. */
export function onGround(ctx, p, lift = 0, level = p.y) {
  p.y = groundAt(ctx, p.x, p.z, level) + lift;
  return p;
}

function inPoly(poly, x, z) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i], b = poly[j];
    if ((a[1] > z) !== (b[1] > z) && x < ((b[0] - a[0]) * (z - a[1])) / (b[1] - a[1]) + a[0]) inside = !inside;
  }
  return inside;
}

/** The sheets of water (WATER marks): { y (surface), poly [[x, z]], zone, x0, x1, z0, z1, centre, has(x, z) }. */
export function waters(ctx) {
  const marks = safe('water', () => ctx.world.marks('WATER'), []) || [];
  return marks.filter((m) => m.props?.poly?.length > 2).map((m) => {
    const poly = m.props.poly;
    const xs = poly.map((q) => q[0]), zs = poly.map((q) => q[1]);
    const s = { y: m.pos.y, poly, zone: m.zone, x0: Math.min(...xs), x1: Math.max(...xs), z0: Math.min(...zs), z1: Math.max(...zs) };
    s.centre = v3((s.x0 + s.x1) / 2, s.y, (s.z0 + s.z1) / 2);
    s.has = (x, z) => x >= s.x0 && x <= s.x1 && z >= s.z0 && z <= s.z1 && inPoly(poly, x, z);
    return s;
  });
}

/** The sheet of water at (x, z); with `reach`, failing that the nearest one within that many metres. */
export function waterAt(ctx, x, z, reach = 0, sheets = waters(ctx)) {
  let best = null, d = reach;
  for (const s of sheets) {
    if (s.has(x, z)) return s;
    const e = Math.hypot(Math.max(s.x0 - x, 0, x - s.x1), Math.max(s.z0 - z, 0, z - s.z1));
    if (e < d) { d = e; best = s; }
  }
  return best;
}

/** Open water at (x, z): inside a sheet and deep enough that nothing stands there (no hull, quay or bank). */
export function afloat(ctx, x, z, sheets = waters(ctx)) {
  if (!sheets.some((s) => s.has(x, z))) return false;
  return !!safe('inWater', () => ctx.world.inWater(x, z, ctx.world.ground(x, z)), false);
}

/**
 * A landmark that has no mark, found in a land's own model by name. The lands' still geometry is merged by
 * material, so a mesh is called static_<material> (static_waterfall, static_lagoon_sail ...).
 * Returns { box, centre, meshes } in world space, or null.
 */
export function landmark(ctx, zone, pattern) {
  const root = safe('zone', () => ctx.world.zoneRoots[zone], null);
  if (!root) return null;
  const meshes = [];
  root.traverse((o) => { if (o.isMesh && o.geometry && pattern.test(o.name)) meshes.push(o); });
  if (!meshes.length) return null;
  root.updateWorldMatrix(true, true);
  const box = new THREE.Box3();
  const one = new THREE.Box3();
  for (const m of meshes) {
    if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
    box.union(one.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld));
  }
  return { box, centre: box.getCenter(v3()), meshes };
}

/** Hide the model a DYN group is copied from, whatever turns the group itself back on (world.vis does). */
export function stow(node) {
  node.visible = false;
  node.traverse((o) => { if (o.isMesh) o.visible = false; });
}

/** Evenly spaced samples of a curve, with lookup by distance in metres. */
export function sampleCurve(curve, closed, spacing = 0.75) {
  curve.arcLengthDivisions = Math.max(600, curve.points.length * 12);
  curve.updateArcLengths();
  const length = Math.max(1, curve.getLength());
  const n = Math.max(16, Math.ceil(length / spacing));
  const ds = length / n;
  const count = closed ? n : n + 1;
  const pts = [];
  for (let i = 0; i < count; i++) pts.push(curve.getPointAt(Math.min(1, i / n)));
  const wrap = (i) => (closed ? ((i % count) + count) % count : clamp(i, 0, count - 1));
  const tans = pts.map((_, i) => pts[wrap(i + 1)].clone().sub(pts[wrap(i - 1)]).normalize());
  const index = (s) => {
    const f = (closed ? ((s % length) + length) % length : clamp(s, 0, length)) / ds;
    const i = Math.floor(f);
    return [wrap(i), wrap(i + 1), f - i];
  };
  return {
    length, ds, count, pts, tans, wrap, index, closed,
    point(s, out = v3()) { const [a, b, k] = index(s); return out.copy(pts[a]).lerp(pts[b], k); },
    tangent(s, out = v3()) { const [a, b, k] = index(s); return out.copy(tans[a]).lerp(tans[b], k).normalize(); },
    nearest(p) {
      let best = 0, d = Infinity;
      pts.forEach((q, i) => { const e = Math.hypot(q.x - p.x, q.z - p.z); if (e < d) { d = e; best = i; } });
      return best * ds;
    },
  };
}

/** Clone a DYN node so that it can be driven freely in world space. */
export function cloneDyn(node) {
  const c = node.clone(true);
  c.traverse((o) => { o.matrixAutoUpdate = true; o.visible = true; });
  return c;
}

/**
 * `count` copies of a DYN node that are driven like cloneDyn() copies (position, quaternion, scale, visible,
 * children of their own) but drawn together: ONE InstancedMesh per mesh of the model, with the model's own
 * materials (shared, never cloned), instead of count x meshes draw calls. Twelve wheel cabins of six
 * materials are 6 draws, not 72. The copies are added to `parent` and must stay its direct children; the
 * instance matrices follow them every time the scene's matrices are updated, i.e. once per render.
 * Anything in the model that is not a plain mesh (a light's glow, a sprite) stays a real child of each copy.
 */
export function cloneDynMany(node, count, parent) {
  node.updateWorldMatrix(true, true);
  const inv = node.matrixWorld.clone().invert();
  const parts = [];
  const plain = (o) => o.isMesh && !o.isInstancedMesh && !o.isSkinnedMesh && !Array.isArray(o.material) && o.children.length === 0;
  node.traverse((o) => { if (o !== node && plain(o)) parts.push({ src: o, rel: new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld) }); });
  const items = [];
  for (let i = 0; i < count; i++) {
    const c = cloneDyn(node);
    const drop = [];
    c.traverse((o) => { if (o !== c && plain(o)) drop.push(o); });
    for (const o of drop) o.removeFromParent();
    parent.add(c);
    items.push(c);
  }
  const meshes = parts.map(({ src }) => {
    const inst = new THREE.InstancedMesh(src.geometry, src.material, count);
    inst.name = src.name;
    inst.castShadow = src.castShadow;
    inst.receiveShadow = src.receiveShadow;
    inst.renderOrder = src.renderOrder;
    inst.userData = { ...src.userData, nkDynCopies: count };
    inst.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    parent.add(inst);
    return inst;
  });
  const m = new THREE.Matrix4(), none = new THREE.Matrix4().makeScale(0, 0, 0);
  const sync = new THREE.Object3D();
  sync.name = 'dyn_copies_sync';
  sync.updateMatrixWorld = () => {
    for (let i = 0; i < count; i++) {
      const c = items[i];
      const shown = c.visible && c.parent === parent;
      if (shown) c.updateMatrix();
      for (let k = 0; k < parts.length; k++) meshes[k].setMatrixAt(i, shown ? m.multiplyMatrices(c.matrix, parts[k].rel) : none);
    }
    for (const inst of meshes) {
      inst.instanceMatrix.needsUpdate = true;
      inst.boundingSphere = null; // measured again when the renderer culls it
      inst.boundingBox = null;
    }
  };
  parent.add(sync);
  return items;
}

export function thaw(node) {
  node.traverse((o) => { o.matrixAutoUpdate = true; });
  return node;
}

/** Bounding box of a node's geometry in the node's own coordinates. */
export function localBox(node) {
  node.updateWorldMatrix(true, true);
  const inv = node.matrixWorld.clone().invert();
  const out = new THREE.Box3();
  const tmp = new THREE.Box3();
  const m = new THREE.Matrix4();
  node.traverse((o) => {
    if (!o.isMesh || !o.geometry) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    tmp.copy(o.geometry.boundingBox).applyMatrix4(m.multiplyMatrices(inv, o.matrixWorld));
    out.union(tmp);
  });
  return out;
}

const _m = new THREE.Matrix4();
const _x = new THREE.Vector3();
const _y = new THREE.Vector3();
const _z = new THREE.Vector3();

/** Orientation for a model (faces +Z) travelling along fwd with the given up. */
export function modelQuat(fwd, up, out = new THREE.Quaternion()) {
  _z.copy(fwd).normalize();
  _x.crossVectors(up, _z);
  if (_x.lengthSq() < 1e-6) _x.set(1, 0, 0);
  _x.normalize();
  _y.crossVectors(_z, _x);
  return out.setFromRotationMatrix(_m.makeBasis(_x, _y, _z));
}

/** Orientation for a camera (looks down -Z). */
export function cameraQuat(fwd, up, out = new THREE.Quaternion()) {
  modelQuat(fwd, up, out);
  return out.multiply(_flip);
}
const _flip = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);

export function stamp(ctx, id, name) {
  safe('stamp', () => {
    if (ctx.passport && ctx.passport.stamp(id)) {
      // the journal logs it for the pause sheet (bus 'stamp')
      ctx.audio?.sfx('stamp');
    }
  });
}
