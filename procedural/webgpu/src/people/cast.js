// Planar character cast-shadow stub for WebGPU (replaces raw GLSL ShaderMaterial / WebGL MaxEquation render targets).
// Exposes safe no-op exports so guests.js, lights.js, mascots.js, shade.js and post.js never throw.
import * as THREE from 'three';

export const cast = { on: false };

export const castUniforms = {
  tCast: { value: null },
  uCast: { value: new THREE.Vector4() },
  tOwn: { value: null },
  uOwn: { value: new THREE.Vector4() },
  uOwnFeet: { value: new THREE.Vector2() },
};

export const tCast = castUniforms.tCast;
export const tOwn = castUniforms.tOwn;
export const CAST_PARS = '';

export function startCast() {}
export function crowd() {}
export function put() { return 0; }
export function render() {}
export function update() {}
export function begin() {}
