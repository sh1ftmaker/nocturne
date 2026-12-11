// Cloth and felt that only exist while a hold needs them: a cape or coat that closes round the guest, the
// witch's hat at the size it would need to be, a tricorn for the guest's head.
import * as THREE from 'three';

function cloth(colour, opts = {}) {
  const m = new THREE.MeshStandardMaterial({ color: colour, roughness: 0.85, metalness: 0, side: THREE.DoubleSide, ...opts });
  m.defines = { NK_CHARACTER: '' };
  return m;
}

/**
 * A wrap: part of a tall cloth tube, open at the front. Its origin is at the ground under the person
 * inside; +Z is the opening. set(k) closes it from flat-ish (0) to right round (1).
 */
export function makeWrap(colour, lining = '#1b0b1e') {
  const group = new THREE.Group();
  const height = 1.46; // to the chin: the head stays out
  const outer = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.47, height, 28, 6, true, 0, Math.PI * 2), cloth(colour));
  const inner = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.46, height, 28, 6, true, 0, Math.PI * 2), cloth(lining, { side: THREE.BackSide }));
  outer.position.y = inner.position.y = height / 2 + 0.02;
  group.add(outer, inner);
  const base = outer.geometry.getAttribute('position').clone();
  group.set = (k) => {
    // sweep: how much of the circle the cloth covers, centred on the back
    const sweep = (0.35 + 0.57 * k) * Math.PI * 2;
    for (const mesh of [outer, inner]) {
      const pos = mesh.geometry.getAttribute('position');
      const shrink = mesh === inner ? 0.97 : 1;
      for (let i = 0; i < pos.count; i++) {
        const x = base.getX(i), y = base.getY(i), z = base.getZ(i);
        const r = Math.hypot(x, z) * shrink;
        const a = Math.atan2(x, -z); // 0 at the back
        const b = (a / Math.PI) * (sweep / 2);
        const flare = 1 + (1 - k) * 0.5 * Math.abs(a / Math.PI);
        pos.setXYZ(i, Math.sin(b) * r * flare, y, -Math.cos(b) * r * flare);
      }
      pos.needsUpdate = true;
      mesh.geometry.computeVertexNormals();
    }
  };
  group.set(0);
  group.traverse((o) => { o.frustumCulled = false; });
  return group;
}

/** The witch's hat, big enough to cover a guest to the knees. Origin at the middle of the brim. */
export function makeHat(colour = '#5b2a8c', band = '#e6b455') {
  const group = new THREE.Group();
  const felt = cloth(colour);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.62, 1.7, 24, 5, true), felt);
  cone.position.y = 0.85;
  // the tip flops over
  const pos = cone.geometry.getAttribute('position');
  for (let i = 0; i < pos.count; i++) {
    const t = Math.max(0, pos.getY(i) / 0.85);
    pos.setX(i, pos.getX(i) + t * t * 0.3);
  }
  const brim = new THREE.Mesh(new THREE.RingGeometry(0.6, 1.15, 40, 2), felt);
  brim.rotation.x = -Math.PI / 2;
  const trim = new THREE.Mesh(new THREE.TorusGeometry(0.625, 0.045, 8, 32), cloth(band, { metalness: 0.6, roughness: 0.35 }));
  trim.rotation.x = Math.PI / 2;
  trim.position.y = 0.06;
  const dark = new THREE.Mesh(new THREE.ConeGeometry(0.6, 1.66, 24, 1, true), cloth('#12061c', { side: THREE.BackSide }));
  dark.position.y = 0.83;
  group.add(cone, brim, trim, dark);
  group.traverse((o) => { o.frustumCulled = false; });
  return group;
}

/** A tricorn the right size for a guest. Origin where it sits on the head. */
export function makeTricorn(colour = '#7a1626', trim = '#e6b455') {
  const group = new THREE.Group();
  const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.13, 0.1, 14), cloth(colour));
  crown.position.y = 0.05;
  const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.22, 0.07, 3), cloth(colour));
  brim.position.y = 0.035;
  const edge = new THREE.Mesh(new THREE.TorusGeometry(0.245, 0.012, 6, 3), cloth(trim, { metalness: 0.7, roughness: 0.3 }));
  edge.rotation.x = Math.PI / 2;
  edge.position.y = 0.075;
  group.add(crown, brim, edge);
  return group;
}
