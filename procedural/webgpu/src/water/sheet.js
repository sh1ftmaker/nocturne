// WebGPU-native water sheet using MeshStandardNodeMaterial (replaces WebGL2 ShaderMaterial + bed bake RTs).
import * as THREE from 'three';
import { positionWorld, sin, cos, mix, float, color, time } from 'three/tsl';
import { shared, blackTexture, MAX_LIGHTS, MOON_DIR } from './shared.js';

// Safe stubs kept for any module that imports fullscreen / drawQuad / withBedScene
const tri = new THREE.BufferGeometry();
tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));

export function fullscreen() {
  const m = new THREE.Mesh(tri, new THREE.MeshBasicNodeMaterial({ depthTest: false, depthWrite: false }));
  m.frustumCulled = false;
  return m;
}
export function drawQuad() {}
export function withBedScene(ctx, fn) {
  if (typeof fn === 'function') fn();
}

function flatGeometry(poly, y) {
  const contour = poly.map(([x, z]) => new THREE.Vector2(x, z));
  if (THREE.ShapeUtils.isClockWise(contour)) contour.reverse();
  const faces = THREE.ShapeUtils.triangulateShape(contour, []);
  const pos = new Float32Array(contour.length * 3);
  const nrm = new Float32Array(contour.length * 3);
  contour.forEach((p, i) => {
    pos[i * 3] = p.x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = p.y;
    nrm[i * 3] = 0; nrm[i * 3 + 1] = 1; nrm[i * 3 + 2] = 0;
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
  g.setIndex(faces.flatMap(([a, b, c]) => [a, c, b]));
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

let serial = 0;
export function createSheet(ctx, { poly, y, zone, style, depth = 1.6, foam = 1, bake = true, deepen = 3, name }) {
  const xs = poly.map((p) => p[0]), zs = poly.map((p) => p[1]);
  const pad = 0.6;
  const box = { x0: Math.min(...xs) - pad, x1: Math.max(...xs) + pad, z0: Math.min(...zs) - pad, z1: Math.max(...zs) + pad };
  const w = box.x1 - box.x0, h = box.z1 - box.z0;

  const uniforms = {
    ...shared,
    uBox: { value: new THREE.Vector4(box.x0, box.z0, 1 / w, 1 / h) },
    tBed: { value: blackTexture }, tShore: { value: blackTexture },
    uP: { value: new THREE.Vector4(style.wave, style.sigma, style.glow, 0) },
    uQ: { value: new THREE.Vector4(style.enclosure, style.mirror, foam, depth) },
    uShallow: { value: style.shallow }, uMid: { value: style.mid }, uDeep: { value: style.deep },
    uFoam: { value: style.foam }, uAccent: { value: style.accent },
    uLPos: { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector4()) },
    uLCol: { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector3()) },
    uLCount: { value: 0 }, uMoon: { value: MOON_DIR }, uD: { value: new THREE.Vector4(deepen, style.fresnel ?? 1, 0, 0) },
  };

  const material = new THREE.MeshStandardNodeMaterial({
    name: 'nk_water',
    color: style.mid || new THREE.Color(0x0c2238),
    roughness: 0.1,
    metalness: 0.18,
    transparent: true,
    opacity: 0.88,
    depthWrite: true,
    polygonOffset: true,
    polygonOffsetFactor: 1,
    polygonOffsetUnits: 4,
  });

  // Subtle animated nocturnal caustic shimmer in TSL
  const wp = positionWorld;
  const wave1 = sin(wp.x.mul(1.7).add(time.mul(1.1))).mul(cos(wp.z.mul(1.4).sub(time.mul(0.8))));
  const wave2 = sin(wp.x.mul(0.8).sub(wp.z.mul(1.1)).add(time.mul(0.65)));
  const shimmer = wave1.mul(0.5).add(wave2.mul(0.5)).mul(0.5).add(0.5);
  const deepCol = color(style.deep || 0x06101d);
  const midCol = color(style.mid || 0x0d263f);
  const accentCol = color(style.accent || 0x1e8899);
  material.colorNode = mix(deepCol, midCol, shimmer.mul(0.65));
  material.emissiveNode = accentCol.mul(float((style.glow || 0.25) * 0.35).mul(shimmer.mul(0.5).add(0.5)));

  const mesh = new THREE.Mesh(flatGeometry(poly, y), material);
  mesh.name = name || `water_sheet_${serial++}`;
  mesh.renderOrder = -2;
  mesh.matrixAutoUpdate = false;
  mesh.userData.nkWater = true;
  mesh.userData.nkWaterY = y;
  mesh.userData.nkCast = false;

  const sheet = {
    mesh, material, uniforms, poly, y, zone, style, box, depth, bakes: bake,
    centre: new THREE.Vector3((box.x0 + box.x1) / 2, y, (box.z0 + box.z1) / 2),
    radius: Math.hypot(w, h) / 2,
    get bed() { return null; },
    setTier() {},
    setLights(all, unit) {
      const n = Math.min(MAX_LIGHTS, all?.length || 0);
      uniforms.uLCount.value = n;
    },
    bake() {},
    dispose() { mesh.geometry.dispose(); material.dispose(); mesh.removeFromParent(); },
  };
  return sheet;
}
