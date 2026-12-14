// WebGPU-safe water ripples module (no WebGL2 WebGLRenderTarget / ShaderMaterial offscreen pass).
import { shared } from './shared.js';

export function createRipples() {
  const sources = new Set();
  const tracked = new Map();

  return {
    get active() { return false; },
    ring() {},
    foam() {},
    source(s) {
      const src = { ...s };
      sources.add(src);
      return { remove: () => sources.delete(src) };
    },
    track(object, opts = {}) {
      if (!tracked.has(object)) tracked.set(object, opts);
    },
    untrack(object) { tracked.delete(object); },
    setSize() {
      shared.uWRipple.value.w = 0;
    },
    update() {},
  };
}
