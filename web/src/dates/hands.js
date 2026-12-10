// Hands that really meet: two-bone arm IK and a sitting pose laid over the mascot's clips, the
// guest's own hand, and the third-person avatar's arms.
import * as THREE from 'three';

const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();
const _d = new THREE.Vector3();
const _e = new THREE.Vector3();
const _f = new THREE.Vector3();
const _wrist = new THREE.Vector3();
const _pole = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _pq = new THREE.Quaternion();
const UP = new THREE.Vector3(0, 1, 0);

function boneLike(root, re) {
  let best = null;
  root.traverse((o) => {
    if (o.isBone && re.test(o.name) && (!best || o.name.length < best.name.length)) best = o;
  });
  return best;
}

/** Rotate a bone by a world-space rotation. */
function turnWorld(bone, q) {
  bone.parent.getWorldQuaternion(_pq);
  bone.quaternion.premultiply(_pq).premultiply(q).premultiply(_pq.invert());
  bone.updateWorldMatrix(false, true);
}

/**
 * One arm of a mascot, solved after her animation clip. Set `target` (where the palm should
 * be, world space) and `want` (0..1); the weight eases towards it.
 */
export class ArmLayer {
  constructor(actor, side) {
    this.actor = actor;
    this.side = side; // 'Right' | 'Left'
    this.sign = side === 'Right' ? -1 : 1; // x of that side in a model that faces +Z
    const find = (n) => boneLike(actor.root, new RegExp(`${side}${n}$`, 'i'));
    this.upper = find('Arm');
    this.fore = find('ForeArm');
    this.hand = find('Hand');
    this.finger = find('HandMiddle1') || find('HandIndex1') || this.hand?.children.find((c) => c.isBone) || null;
    this.ok = !!(this.upper && this.fore && this.hand);
    this.saved = this.ok ? [this.upper, this.fore, this.hand].map((b) => b.quaternion.clone()) : [];
    this.applied = false;
    this.weight = 0;
    this.want = 0;
    this.target = new THREE.Vector3();
    this.palm = new THREE.Vector3(); // where the palm really ended up
  }

  /** Shoulder joint in world space (a sensible guess on the stand-in body). */
  shoulder(out) {
    if (this.ok) return this.upper.getWorldPosition(out);
    const yaw = this.actor.root.rotation.y;
    const p = this.actor.root.position;
    return out.set(p.x + Math.cos(yaw) * 0.34 * this.sign, p.y + 1.5, p.z - Math.sin(yaw) * 0.34 * this.sign);
  }

  /** Shoulder to palm, fully stretched. */
  reach() {
    if (!this.ok) return 0.8;
    this.upper.getWorldPosition(_a);
    this.fore.getWorldPosition(_b);
    this.hand.getWorldPosition(_c);
    return _a.distanceTo(_b) + _b.distanceTo(_c) + this.palmLength();
  }

  palmLength() {
    if (!this.finger) return 0.09;
    return this.hand.getWorldPosition(_d).distanceTo(this.finger.getWorldPosition(_e)) * 0.8;
  }

  restore() {
    if (!this.applied) return;
    [this.upper, this.fore, this.hand].forEach((b, i) => b.quaternion.copy(this.saved[i]));
    this.applied = false;
  }

  apply(dt) {
    this.weight += (this.want - this.weight) * Math.min(1, dt * 6);
    if (!this.ok) {
      this.palm.copy(this.target);
      return;
    }
    if (this.weight < 0.002) return;
    const bones = [this.upper, this.fore, this.hand];
    bones.forEach((b, i) => this.saved[i].copy(b.quaternion));
    this.applied = true;
    this.upper.updateWorldMatrix(true, true);
    const a = this.upper.getWorldPosition(new THREE.Vector3());
    const l1 = a.distanceTo(this.fore.getWorldPosition(_b));
    const l2 = _b.distanceTo(this.hand.getWorldPosition(_c));
    // the wrist stops a palm short of the meeting point
    _f.copy(this.target).sub(a).normalize();
    _f.y -= 0.25;
    _f.normalize();
    _wrist.copy(this.target).addScaledVector(_f, -this.palmLength());
    const dir = _d.copy(_wrist).sub(a);
    const d = THREE.MathUtils.clamp(dir.length(), Math.abs(l1 - l2) + 0.01, (l1 + l2) * 0.995);
    dir.normalize();
    // elbow hangs down, back and a little out
    const yaw = this.actor.root.rotation.y;
    _pole.set(
      -Math.sin(yaw) * 0.6 + Math.cos(yaw) * this.sign * 0.5,
      -0.8,
      -Math.cos(yaw) * 0.6 - Math.sin(yaw) * this.sign * 0.5,
    );
    _pole.addScaledVector(dir, -_pole.dot(dir)).normalize();
    const x = (l1 * l1 - l2 * l2 + d * d) / (2 * d);
    const h = Math.sqrt(Math.max(0, l1 * l1 - x * x));
    const elbow = _e.copy(a).addScaledVector(dir, x).addScaledVector(_pole, h);
    const end = _wrist.copy(a).addScaledVector(dir, d);

    this.fore.getWorldPosition(_b);
    turnWorld(this.upper, _q.setFromUnitVectors(_b.sub(a).normalize(), elbow.sub(a).normalize()));
    this.fore.getWorldPosition(_b);
    this.hand.getWorldPosition(_c);
    turnWorld(this.fore, _q.setFromUnitVectors(_c.sub(_b).normalize(), end.sub(_b).normalize()));
    if (this.finger) {
      this.hand.getWorldPosition(_b);
      this.finger.getWorldPosition(_c);
      turnWorld(this.hand, _q.setFromUnitVectors(_c.sub(_b).normalize(), _f));
    }
    if (this.weight < 0.999) {
      bones.forEach((b, i) => b.quaternion.slerpQuaternions(this.saved[i], _q.copy(b.quaternion), this.weight));
      this.upper.updateWorldMatrix(false, true);
    }
    this.hand.getWorldPosition(this.palm).addScaledVector(_f, this.palmLength());
  }
}

/** Bends hips and knees for a seat when the model has no "sit" clip of its own. */
export class SitLayer {
  constructor(actor) {
    this.actor = actor;
    const f = (n) => boneLike(actor.root, new RegExp(`${n}$`, 'i'));
    this.thighs = [f('LeftUpLeg'), f('RightUpLeg')].filter(Boolean);
    this.shins = [f('LeftLeg'), f('RightLeg')].filter(Boolean);
    this.hips = f('Hips');
    this.bones = [...this.thighs, ...this.shins];
    this.saved = this.bones.map((b) => b.quaternion.clone());
    this.applied = false;
    this.on = false;
  }

  get clip() { return !!this.actor.actions.sit; }

  restore() {
    if (!this.applied) return;
    this.bones.forEach((b, i) => b.quaternion.copy(this.saved[i]));
    this.applied = false;
  }

  apply() {
    if (!this.on || this.clip || !this.bones.length) return;
    this.bones.forEach((b, i) => this.saved[i].copy(b.quaternion));
    this.applied = true;
    const root = this.actor.root;
    root.updateMatrixWorld(true);
    const right = _a.set(1, 0, 0).applyQuaternion(root.quaternion);
    for (const b of this.thighs) turnWorld(b, _q.setFromAxisAngle(right, -1.42));
    for (const b of this.shins) turnWorld(b, _q.setFromAxisAngle(right, 1.38));
  }

  /** Height of the hip joint above the model's feet in the current pose. */
  hipHeight() {
    if (!this.hips) return 0.62;
    this.actor.root.updateMatrixWorld(true);
    return this.hips.getWorldPosition(_a).y - this.actor.root.position.y;
  }
}

// ---------------------------------------------------------------- the guest's own hand

function character(color, roughness = 0.75, metalness = 0) {
  const m = new THREE.MeshStandardMaterial({ color, roughness, metalness });
  m.defines = { ...m.defines, NK_CHARACTER: '' };
  return m;
}

/**
 * A hand and a sleeve. set(from, palm) lays the sleeve from `from` (an elbow somewhere below
 * the view) to a hand whose palm sits at `palm`.
 */
export class GuestHand {
  constructor(scene) {
    this.group = new THREE.Group();
    this.group.name = 'guest_hand';
    const skin = character(0xc99a82, 0.65);
    const coat = character(0x2a1c44, 0.55, 0.15);
    const gold = character(0xe6b455, 0.3, 0.9);
    this.hand = new THREE.Group();
    const capsule = (r, len, mat) => new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 4, 10), mat);
    // local +Z runs from the wrist to the fingertips
    const palm = capsule(0.036, 0.04, skin);
    palm.rotation.x = Math.PI / 2;
    palm.scale.set(1.15, 1, 0.62);
    palm.position.z = -0.01;
    this.hand.add(palm);
    for (let i = 0; i < 4; i++) {
      const x = -0.03 + i * 0.02;
      const a = capsule(0.0095, 0.032, skin);
      a.rotation.x = Math.PI / 2 + 0.35;
      a.position.set(x, -0.006, 0.05);
      const b = capsule(0.0088, 0.024, skin);
      b.rotation.x = Math.PI / 2 + 1.45;
      b.position.set(x, -0.03, 0.07);
      this.hand.add(a, b);
    }
    const thumb = capsule(0.011, 0.036, skin);
    thumb.rotation.set(Math.PI / 2 - 0.2, 0, -0.55);
    thumb.position.set(0.045, 0.006, 0.012);
    this.hand.add(thumb);
    const cuff = new THREE.Mesh(new THREE.TorusGeometry(0.036, 0.007, 8, 20), gold);
    cuff.position.z = -0.062;
    this.hand.add(cuff);
    this.sleeve = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.058, 1, 14, 1, false), coat);
    this.group.add(this.hand, this.sleeve);
    this.group.visible = false;
    this.group.traverse((o) => { o.userData.nkCast = false; o.frustumCulled = false; });
    scene.add(this.group);
  }

  set(from, palm, { sleeve = true } = {}) {
    const dir = _a.copy(palm).sub(from);
    const len = dir.length();
    if (len < 0.05) return;
    dir.divideScalar(len);
    this.hand.position.copy(palm).addScaledVector(dir, -0.035);
    this.hand.lookAt(_b.copy(palm).add(dir));
    this.sleeve.visible = sleeve;
    if (sleeve) {
      const run = Math.max(0.05, len - 0.095);
      this.sleeve.position.copy(from).addScaledVector(dir, run / 2);
      this.sleeve.quaternion.setFromUnitVectors(UP, dir);
      this.sleeve.scale.set(1, run, 1);
    }
  }

  show(on) { this.group.visible = on; }
}

/** Point one of the avatar's arm groups (shoulder pivot, hanging down -Y) at a world point. */
export function aimLimb(limb, target, weight = 1) {
  if (!limb?.parent) return;
  limb.parent.updateWorldMatrix(true, false);
  const local = limb.parent.worldToLocal(_a.copy(target)).sub(limb.position);
  const len = local.length();
  if (len < 0.05) return;
  _q.setFromUnitVectors(_b.set(0, -1, 0), local.divideScalar(len));
  limb.quaternion.identity().slerp(_q, weight);
  limb.scale.y = 1 + (THREE.MathUtils.clamp(len / 0.64, 0.8, 1.35) - 1) * weight;
}

export function restLimbs(limbs) {
  for (const limb of Object.values(limbs || {})) {
    if (!limb) continue;
    limb.rotation.set(0, 0, 0);
    limb.scale.set(1, 1, 1);
  }
}
