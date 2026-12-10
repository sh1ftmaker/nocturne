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

export function glowSprite(color, size, opacity = 0.8) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial(additive(color, opacity)));
  s.scale.setScalar(size);
  return s;
}

/** Fake light pool lying on the floor. */
export function glowPool(color, size, opacity = 0.5) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size),
    new THREE.MeshBasicMaterial({ ...additive(color, opacity), side: THREE.DoubleSide }));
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

/** A named PATH from the manifest, or a stand-in made from fallback points. */
export function pathOr(ctx, id, fallbackPoints, closed = true) {
  const p = safe('path', () => ctx.world.path(id), null);
  if (p && p.curve && p.curve.points && p.curve.points.length > 2) {
    return { curve: p.curve, closed: p.closed ?? closed, fallback: false };
  }
  console.warn(`[nocturne] path "${id}" missing, using a stand-in`);
  const curve = new THREE.CatmullRomCurve3(fallbackPoints.map((q) => v3(...q)), closed, 'centripetal');
  return { curve, closed, fallback: true };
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
      ctx.audio?.sfx('stamp');
      ctx.ui?.toast(`Passport stamped: ${name} in gold`);
    }
  });
}
