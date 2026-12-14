// WebGPU-safe sky-visibility stub (replaces WebGL2 top-down ShaderMaterial + HalfFloat WebGLRenderTarget pass).
import * as THREE from 'three';

export function createSkyVis(_ctx) {
  const none = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
  none.needsUpdate = true;
  return {
    texture: none,
    bake() {},
  };
}
