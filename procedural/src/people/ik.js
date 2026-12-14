// World-space bone helpers shared by the guest body and the mascot rig: turn a bone, aim it, two-bone IK.
import * as THREE from 'three';

const _pq = new THREE.Quaternion();
const _q = new THREE.Quaternion();
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();
const _dir = new THREE.Vector3();
const _pole = new THREE.Vector3();
const _elbow = new THREE.Vector3();
const _end = new THREE.Vector3();

/** Rotate a bone by a world-space rotation. */
export function turnWorld(bone, q) {
  bone.parent.getWorldQuaternion(_pq);
  bone.quaternion.premultiply(_pq).premultiply(q).premultiply(_pq.invert());
  bone.updateWorldMatrix(false, true);
}

/** Turn `bone` so that `child` (a descendant) lies in the direction of `target` (world point). */
export function aimWorld(bone, child, target) {
  bone.getWorldPosition(_a);
  child.getWorldPosition(_b).sub(_a);
  _c.copy(target).sub(_a);
  if (_b.lengthSq() < 1e-8 || _c.lengthSq() < 1e-8) return;
  turnWorld(bone, _q.setFromUnitVectors(_b.normalize(), _c.normalize()));
}

/**
 * Two-bone IK in world space. upper -> mid -> end reach for `target`; `pole` is the way the middle joint
 * should bulge (world direction). Returns the distance still missing (0 when the target is in reach).
 */
export function twoBone(upper, mid, end, target, pole) {
  upper.updateWorldMatrix(true, true);
  upper.getWorldPosition(_a);
  const l1 = _a.distanceTo(mid.getWorldPosition(_b));
  const l2 = _b.distanceTo(end.getWorldPosition(_c));
  _dir.copy(target).sub(_a);
  const want = _dir.length();
  const d = THREE.MathUtils.clamp(want, Math.abs(l1 - l2) + 0.005, (l1 + l2) * 0.998);
  _dir.normalize();
  _pole.copy(pole).addScaledVector(_dir, -pole.dot(_dir));
  if (_pole.lengthSq() < 1e-6) _pole.set(0, -1, 0).addScaledVector(_dir, _dir.y);
  _pole.normalize();
  const x = (l1 * l1 - l2 * l2 + d * d) / (2 * d);
  const h = Math.sqrt(Math.max(0, l1 * l1 - x * x));
  _elbow.copy(_a).addScaledVector(_dir, x).addScaledVector(_pole, h);
  _end.copy(_a).addScaledVector(_dir, d);
  mid.getWorldPosition(_b);
  turnWorld(upper, _q.setFromUnitVectors(_b.sub(_a).normalize(), _c.copy(_elbow).sub(_a).normalize()));
  mid.getWorldPosition(_b);
  end.getWorldPosition(_c);
  turnWorld(mid, _q.setFromUnitVectors(_c.sub(_b).normalize(), _end.sub(_b).normalize()));
  return Math.max(0, want - d);
}
