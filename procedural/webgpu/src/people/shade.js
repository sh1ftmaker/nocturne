// Soft contact shadows at everybody's feet: one instanced quad per person, shaded in TSL (zero GLSL ShaderMaterial).
import * as THREE from 'three';
import { uv, vec2, vec3, dot, exp } from 'three/tsl';

const _m = new THREE.Matrix4();
const _q = new THREE.Quaternion();
const _p = new THREE.Vector3();
const _s = new THREE.Vector3();

function shadowMaterial() {
  const mat = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const p = uv().sub(vec2(0.5, 0.5)).mul(2.0);
  mat.colorNode = vec3(0.012, 0.004, 0.022);
  mat.opacityNode = exp(dot(p, p).negate().mul(2.8)).mul(0.52);
  return mat;
}

/** Shadows for up to `most` people: begin(), put(...) for each one drawn, end(). */
export function createShade(ctx, most, name) {
  const cap = Math.max(1, most | 0);
  const geometry = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
  const mesh = new THREE.InstancedMesh(geometry, shadowMaterial(), cap);
  mesh.name = name;
  mesh.frustumCulled = false;
  mesh.renderOrder = 1;
  mesh.count = 0;
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  ctx.scene.add(mesh);

  return {
    mesh,
    begin() {
      mesh.count = 0;
    },
    put(x, y, z, tall, wide = 0.35, near = 1) {
      if (near <= 0.02 || mesh.count >= cap) return;
      const r = Math.max(0.2, wide * 2.4);
      _m.compose(_p.set(x, y + 0.01, z), _q, _s.set(r, 1, r));
      mesh.setMatrixAt(mesh.count++, _m);
    },
    end() {
      mesh.instanceMatrix.needsUpdate = true;
    },
    update() {},
  };
}
