// Hair and cloth worked out in a worker (people/swing.worker.js): she sends where the bones they hang from are, and
// takes how far each has swung a frame later. The turns are each bone's own, so she may have moved on meanwhile.
import * as THREE from 'three';

let worker = null, dead = typeof Worker === 'undefined' || /[?&]backroom=0\b/.test(globalThis.location?.search || '');
let last = 0;
const all = new Map();

function give(e) {
  if (!dead) console.warn('[swing] no worker, hair and cloth are done in the park:', e?.message || e);
  dead = true;
  worker?.terminate();
  worker = null;
}
function open() {
  if (worker || dead) return;
  try { worker = new Worker(new URL('./swing.worker.js', import.meta.url), { type: 'module' }); } catch (e) { give(e); return; }
  worker.onerror = give;
  worker.onmessage = ({ data: m }) => all.get(m.id)?.take(m);
}

/** Everything the worker must know of her springs, or null when it has no answer for them (plane colliders). */
export function writeDown(springs) {
  const joints = springs._sortedJoints, of = new Map(joints.map((j) => [j.bone, j]));
  const nodes = new Map(), anchors = [], still = [], after = new Map();
  const hanging = (n) => { for (let p = n.parent; p; p = p.parent) if (of.has(p)) return p; return null; };
  const need = (n) => {
    if (nodes.has(n)) return nodes.get(n);
    const on = hanging(n), joint = of.has(n);
    const parent = joint || on ? need(n.parent) : -1;
    const at = nodes.size;
    nodes.set(n, at);
    if (!joint && !on) anchors.push(n);
    else if (!joint) { n.updateMatrix(); if (!after.has(on)) after.set(on, []); after.get(on).push({ node: at, parent, local: n.matrix.toArray() }); }
    return at;
  };
  const colliders = new Map(), list = [];
  const hit = (c) => {
    if (colliders.has(c)) return colliders.get(c);
    const s = c.shape, at = list.length;
    list.push({ node: need(c), shape: { offset: s.offset.toArray(), tail: s.type === 'capsule' ? s.tail.toArray() : null, radius: s.radius, inside: !!s.inside } });
    colliders.set(c, at);
    return at;
  };
  for (const j of joints) for (const g of j.colliderGroups) for (const c of g.colliders) if (c.shape.type !== 'sphere' && c.shape.type !== 'capsule') return null;
  const pos = [], scale = [], rest = [], child = [], axis = [];
  const out = joints.map((j) => {
    const { bone, settings: s } = j;
    pos.push(...bone.position.toArray()); scale.push(...bone.scale.toArray()); rest.push(...j._initialLocalRotation.toArray());
    child.push(...j._initialLocalChildPosition.toArray()); axis.push(...j._boneAxis.toArray());
    return {
      node: need(bone), parent: need(bone.parent), center: j.center ? need(j.center) : -1, hits: j.colliderGroups.flatMap((g) => g.colliders.map(hit)), bone,
      stiff: s.stiffness, weight: s.gravityPower, down: s.gravityDir.toArray(), drag: s.dragForce, radius: s.hitRadius,
    };
  });
  for (const j of out) { j.after = after.get(j.bone) || []; delete j.bone; }
  return { def: { count: nodes.size, anchors: anchors.map((n) => nodes.get(n)), still, joints: out, colliders: list, pos, scale, rest, child, axis }, anchors };
}

export class Swing {
  /** null when there is no worker: the caller runs the library's own springs. */
  static of(vrm, root) {
    open();
    if (dead) return null;
    const known = writeDown(vrm.springBoneManager);
    return known && new Swing(vrm.springBoneManager, root, known);
  }

  constructor(springs, root, { def, anchors }) {
    this.id = ++last;
    this.root = root;
    this.anchors = anchors;
    this.bones = springs._sortedJoints.map((j) => j.bone);
    this.at = new Float32Array(anchors.length * 16);
    this.q = new Float32Array(this.bones.length * 4);
    this.owed = 0;
    this.fresh = 2;
    this.was = new THREE.Vector3();
    this.yaw = 0;
    // (a centre's matrix tells the library of every change through a Proxy: nobody asks any more)
    for (const j of springs.joints) if (j.center) j.center = null;
    all.set(this.id, this);
    worker.postMessage({ add: { id: this.id, ...def } });
  }

  get gone() { return dead; }

  /** Hair and cloth at rest from here on (twice: what is sent is where she was when last drawn). */
  wake() { this.fresh = 2; }

  /** wind: the m/s of her own travel that they feel. The matrices are those of the last picture drawn. */
  step(dt, wind, send = true) {
    this.owed += dt;
    if (!send || !this.at || dead) return; // (the last answer is not here yet: it adds up)
    const e = this.root.matrixWorld.elements, t = this.owed;
    this.owed = 0;
    const x = e[12] - this.was.x, y = e[13] - this.was.y, z = e[14] - this.was.z, far = Math.hypot(x, y, z);
    const yaw = Math.atan2(e[8], e[10]), turned = Math.abs(Math.atan2(Math.sin(yaw - this.yaw), Math.cos(yaw - this.yaw)));
    this.was.set(e[12], e[13], e[14]);
    this.yaw = yaw;
    const reset = this.fresh > 0 || far > Math.max(0.8, 9 * t) || turned > Math.max(1.2, 14 * t);
    if (this.fresh > 0) this.fresh--;
    // running with somebody under her arm would stand her hair on end: the tips are carried along by whatever she
    // travels beyond the wind (they are kept in world space, or their centre's)
    const k = far > wind * t ? 1 - (wind * t) / far : 0;
    const { at, q } = this;
    this.anchors.forEach((n, i) => at.set(n.matrixWorld.elements, i * 16));
    this.at = this.q = null;
    const h = Math.min(0.05, t);
    // the solver is per step, not per second: keep the step near 1/60 s whatever the frame rate
    worker.postMessage({ id: this.id, at, q, reset, dt: h, steps: Math.max(1, Math.min(3, Math.round(h * 60))), shift: k ? [x * k, y * k, z * k] : null }, [at.buffer, q.buffer]);
  }

  take({ at, q, reset }) {
    this.at = at;
    this.q = q;
    if (this.still || (this.fresh > 0 && !reset)) return; // (put to rest meanwhile)
    for (let i = 0; i < this.bones.length; i++) {
      const b = this.bones[i];
      b.quaternion.set(q[i * 4], q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3]);
      b.updateMatrix(); // (the library has taken them out of the automatic update)
    }
  }
}
