// The dark country round a high park: woods and a few villages on the plain, so that a view down over the edge ends in something.
// Two draw calls; nothing here moves or is ever near.
import * as THREE from 'three';

const PLAIN = -14;

export function country(scene, [x0, x1, z0, z1], { from = 66, to = 330, trees = 1100, villages = 13 } = {}) {
  let s = 20477;
  const R = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const w = x1 - x0, d = z1 - z0;
  // a place `far` metres outside the park's outline
  const at = (far) => {
    const round = 2 * (w + d) + 2 * Math.PI * far;
    let t = R() * round;
    for (const [len, x, z, ux, uz] of [[w, x0, z0, 1, 0], [d, x1, z0, 0, 1], [w, x1, z1, -1, 0], [d, x0, z1, 0, -1]]) {
      if (t < len) return [x + ux * t + uz * far, z + uz * t - ux * far];
      t -= len;
      if (t < far * Math.PI / 2) { const a = t / far; return [x + ux * len + (uz * Math.cos(a) + ux * Math.sin(a)) * far, z + uz * len + (-ux * Math.cos(a) + uz * Math.sin(a)) * far]; }
      t -= far * Math.PI / 2;
    }
    return [x0 - far, z0];
  };
  const depth = () => from + (to - from) * R() ** 1.4;

  const towns = Array.from({ length: villages }, () => at(from + 40 + (to - from - 70) * R()));
  const woods = new THREE.InstancedMesh(new THREE.ConeGeometry(1, 1, 5, 1, true).translate(0, .5, 0), new THREE.MeshLambertMaterial({ color: 0x1d1636 }), trees);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  for (let i = 0, n = 0; i < trees; n--) {
    const [cx, cz] = at(depth());                     // a wood: many trees close together
    for (n = 12 + R() * 34; n > 0 && i < trees; n--) {
      const a = R() * 6.283, r = 26 * Math.sqrt(R()), h = 6 + 9 * R(), x = cx + Math.cos(a) * r * 1.5, z = cz + Math.sin(a) * r;
      const out = Math.max(x0 - x, x - x1, z0 - z, z - z1), open = towns.every(([u, v]) => Math.hypot(x - u, z - v) > 17);
      m.compose(new THREE.Vector3(x, PLAIN - .5, z), q.setFromAxisAngle(up, a), new THREE.Vector3(h * .34, out > 58 && open ? h : 0, h * .34));
      woods.setMatrixAt(i++, m);
    }
  }
  woods.name = 'country_woods';

  const P = [], C = [], warm = [new THREE.Color(1.5, .85, .35), new THREE.Color(1.3, .6, .28), new THREE.Color(.75, .7, 1.2)];
  for (const [u, v] of towns) {
    const turn = R() * 3.14;
    for (let n = 9 + R() * 16; n > 0; n--) {
      const a = (R() - .5) * 34, b = (R() - .5) * 13;
      P.push(u + Math.cos(turn) * a - Math.sin(turn) * b, PLAIN + 1.5 + 3 * R(), v + Math.sin(turn) * a + Math.cos(turn) * b);
      C.push(...warm[R() < .55 ? 0 : R() < .7 ? 1 : 2].toArray());
    }
  }
  const lights = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ size: 1.1, vertexColors: true, transparent: true, depthWrite: false }));
  lights.geometry.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  lights.geometry.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
  lights.name = 'country_lights';
  for (const o of [woods, lights]) { o.frustumCulled = false; o.matrixAutoUpdate = false; scene.add(o); }
}
