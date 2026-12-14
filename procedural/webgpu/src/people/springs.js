// Soft spring motion for extra bones (ponytail, cape, coat tails, ribbons) on mascot GLBs.
import * as THREE from 'three';

const SOFT = /pony|hair|cape|coat|tail|skirt|ribbon|curl|train|spring|brim|hat_/i;
const HARD = /mixamorig|head$|headtop|hips|spine|neck|shoulder|arm|hand|leg|foot|toe/i;

const _pos = new THREE.Vector3();
const _rest = new THREE.Vector3();
const _next = new THREE.Vector3();
const _dir = new THREE.Vector3();
const _pq = new THREE.Quaternion();
const _pqi = new THREE.Quaternion();
const _d = new THREE.Quaternion();

export function findSprings(root) {
  const out = [];
  root.updateMatrixWorld(true);
  root.traverse((b) => {
    if (!b.isBone || !SOFT.test(b.name)) return;
    // "HeadTop_End" and standard humanoid bones never spring
    if (HARD.test(b.name) && !/pony|hair|cape|coat|skirt|ribbon|curl|train|spring/i.test(b.name)) return;
    const child = b.children.find((c) => c.isBone);
    const axis = child && child.position.lengthSq() > 1e-8
      ? child.position.clone().normalize() : new THREE.Vector3(0, 1, 0);
    const scale = b.getWorldScale(new THREE.Vector3()).y || 1;
    const len = Math.max(0.08, child ? child.position.length() * scale : 0.2);
    let depth = 0;
    for (let p = b.parent; p; p = p.parent) depth++;
    out.push({ bone: b, axis, len, depth, saved: b.quaternion.clone(), tail: null, prev: null });
  });
  out.sort((a, b) => a.depth - b.depth);
  return out;
}

/** Undo last frame's offsets before the mixer runs (the mixer only writes changed values). */
export function restoreSprings(springs) {
  for (const s of springs) s.bone.quaternion.copy(s.saved);
}

export function updateSprings(springs, dt) {
  const step = Math.min(dt, 1 / 30);
  for (const s of springs) {
    const b = s.bone;
    s.saved.copy(b.quaternion);
    b.parent.updateWorldMatrix(true, false);
    b.updateWorldMatrix(false, false);
    b.parent.getWorldQuaternion(_pq);
    _pos.setFromMatrixPosition(b.matrixWorld);
    _rest.copy(s.axis).applyQuaternion(b.quaternion).applyQuaternion(_pq).normalize();
    if (!s.tail || s.tail.distanceToSquared(_pos) > 4) {
      s.tail = _pos.clone().addScaledVector(_rest, s.len);
      s.prev = s.tail.clone();
    }
    _next.copy(s.tail).sub(s.prev).multiplyScalar(0.82).add(s.tail)
      .addScaledVector(_rest, step * 2.4 * s.len * 4);
    _next.y -= step * step * 3;
    _dir.copy(_next).sub(_pos).normalize();
    // never swing more than about 50 degrees from rest
    if (_dir.dot(_rest) < 0.64) _dir.lerp(_rest, 0.5).normalize();
    s.prev.copy(s.tail);
    s.tail.copy(_pos).addScaledVector(_dir, s.len);
    _d.setFromUnitVectors(_rest, _dir);
    _pqi.copy(_pq).invert();
    b.quaternion.premultiply(_pq).premultiply(_d).premultiply(_pqi);
    b.updateWorldMatrix(false, false);
  }
}
