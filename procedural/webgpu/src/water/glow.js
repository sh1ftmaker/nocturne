// WebGPU-safe water glow module (no WebGL2 ShaderMaterial / WebGLRenderTarget stamp+blur passes).
import { extras } from '../core/lighting.js';
import { shared } from './shared.js';

if (extras?.uniforms) {
  Object.assign(extras.uniforms, {
    tWGlow: shared.tWGlow,
    tWNoise: shared.tWNoise,
    uWGlow: shared.uWGlow,
    uWPark: shared.uWPark,
    uWTime: shared.uWTime,
  });
}

export function createGlow() {
  const stamps = new Map();
  return {
    add(sheet, strength = 1) {
      stamps.set(sheet, strength);
    },
    remove(sheet) {
      stamps.delete(sheet);
    },
    bake() {
      // WebGL2 offscreen stamp/blur passes are disabled on WebGPU.
      shared.uWGlow.value.x = 0;
    },
  };
}
