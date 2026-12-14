// Faceless adult guest figures, hand-rigged: guests.glb (or the procedural fallback) is merged into one
// mesh per figure, weighted here to a 17-bone skeleton, and posed on the GPU from Mixamo clips
// (baked by blender/scripts/bake_guest_anim.py). One draw call per figure type, whatever the crowd does.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { webURL } from './util.js';
import { dressCloth } from './cloth.js';

export const PARTS = ['body', 'legL', 'legR', 'armL', 'armR'];
const PART_RE = /^(body|leg[LR]|arm[LR])_(\d+)$/;

/** Copy of `source` with only position, normal and a flat vertex colour (times any existing one). */
function painted(source, color, matrix) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', source.getAttribute('position').clone());
  if (source.getAttribute('normal')) g.setAttribute('normal', source.getAttribute('normal').clone());
  const n = g.getAttribute('position').count;
  const existing = source.getAttribute('color');
  const colors = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    colors[i * 3] = color.r * (existing ? existing.getX(i) : 1);
    colors[i * 3 + 1] = color.g * (existing ? existing.getY(i) : 1);
    colors[i * 3 + 2] = color.b * (existing ? existing.getZ(i) : 1);
  }
  g.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  g.setIndex(source.index ? Array.from(source.index.array) : Array.from({ length: n }, (_, i) => i));
  if (matrix) g.applyMatrix4(matrix);
  if (!g.getAttribute('normal')) g.computeVertexNormals();
  return g;
}

export function fromGLB(scene) {
  scene.updateMatrixWorld(true);
  const found = new Map(); // index -> { part: node }
  scene.traverse((o) => {
    const hit = PART_RE.exec(o.name);
    if (!hit) return;
    if (!found.has(hit[2])) found.set(hit[2], {});
    found.get(hit[2])[hit[1]] = o;
  });
  const types = [];
  for (const nodes of found.values()) {
    if (PARTS.some((p) => !nodes[p])) continue;
    const a = nodes.legL.getWorldPosition(new THREE.Vector3());
    const b = nodes.legR.getWorldPosition(new THREE.Vector3());
    const origin = new THREE.Vector3((a.x + b.x) / 2, 0, (a.z + b.z) / 2);
    const type = {};
    for (const part of PARTS) {
      const node = nodes[part];
      const geos = [];
      const visit = (o) => {
        if (o !== node && PART_RE.test(o.name)) return; // a limb parented to the body
        if (o.isMesh) {
          const mat = [].concat(o.material)[0];
          geos.push(painted(o.geometry, mat?.color || new THREE.Color('#665a70'), o.matrixWorld));
        }
        o.children.forEach(visit);
      };
      visit(node);
      if (!geos.length) break;
      const geometry = mergeGeometries(geos);
      const pivot = node.getWorldPosition(new THREE.Vector3()).sub(origin);
      geometry.translate(-origin.x, 0, -origin.z); // feet at the origin
      type[part] = { geometry, pivot };
    }
    if (PARTS.every((p) => type[p])) types.push(type);
  }
  return types;
}

const SKIN = ['#b98a74', '#8d5f4b', '#d2a98f'];

function procedural() {
  const looks = [
    { top: '#3d3656', bottom: '#27232f', hair: '#2a1c18', kind: 'coat' },
    { top: '#6d3f5e', bottom: '#4a2c46', hair: '#4a2a1c', kind: 'gown' },
    { top: '#334a58', bottom: '#2b2b33', hair: '#17141a', kind: 'hat' },
  ];
  return looks.map((look, i) => {
    const part = (list, at) => mergeGeometries(list.map(([geo, color, x = 0, y = 0, z = 0, s]) => {
      if (s) geo.scale(...s);
      geo.translate(x + at.x, y + at.y, z + at.z);
      return painted(geo, new THREE.Color(color));
    }));
    const cyl = (r1, r2, h, seg = 8) => new THREE.CylinderGeometry(r1, r2, h, seg, 4);
    const ball = (r) => new THREE.SphereGeometry(r, 10, 7);
    const body = [
      [cyl(0.2, 0.15, 0.58), look.top, 0, 0.27, 0, [1, 1, 0.68]],
      [ball(0.2), look.top, 0, 0.52, 0, [1.1, 0.55, 0.7]],
      [cyl(0.055, 0.06, 0.1, 6), SKIN[i], 0, 0.65, 0],
      [ball(0.125), SKIN[i], 0, 0.76, 0, [0.95, 1.1, 1]],
      [ball(0.138), look.hair, 0, 0.8, -0.025, [1, 0.92, 1]],
    ];
    if (look.kind === 'gown') body.push([cyl(0.15, 0.34, 0.62, 10), look.bottom, 0, -0.27, 0]);
    else body.push([cyl(0.16, 0.2, 0.3), look.top, 0, -0.1, 0, [1, 1, 0.7]]);
    const leg = () => [
      [cyl(0.082, 0.058, 0.86, 7), look.bottom, 0, -0.43, 0],
      [new THREE.BoxGeometry(0.12, 0.08, 0.24), '#171319', 0, -0.88, 0.05],
    ];
    const arm = () => [
      [cyl(0.056, 0.04, 0.6, 6), look.top, 0, -0.29, 0],
      [ball(0.045), SKIN[i], 0, -0.63, 0],
    ];
    const at = (list, x, y) => {
      const pivot = new THREE.Vector3(x, y, 0);
      return { geometry: part(list, pivot), pivot };
    };
    return {
      body: at(body, 0, 0.93),
      legL: at(leg(), 0.095, 0.93),
      legR: at(leg(), -0.095, 0.93),
      armL: at(arm(), 0.23, 1.43),
      armR: at(arm(), -0.23, 1.43),
    };
  });
}

// ---------------------------------------------------------------- skeleton and skin

// order matches the baked file: every parent comes before its children
export const PARENT = [-1, 0, 1, 2, 3, 2, 5, 6, 2, 8, 9, 0, 11, 12, 0, 14, 15];
const [HIPS, SPINE, CHEST, NECK, HEAD] = [0, 1, 2, 3, 4];
const ARM = { 1: [5, 6, 7], [-1]: [8, 9, 10] };
const LEG = { 1: [11, 12, 13], [-1]: [14, 15, 16] };

export function skeleton(parts) {
  const k = parts.armL.pivot.y / 1.425; // figures are built 1.78 m tall
  const sx = Math.abs(parts.armL.pivot.x);
  const hx = Math.abs(parts.legL.pivot.x);
  const v = (x, y, z = 0) => new THREE.Vector3(x, y * k, z);
  const joints = [v(0, 0.95), v(0, 1.08), v(0, 1.25), v(0, 1.48), v(0, 1.575)];
  for (const s of [1, -1]) joints.push(v(s * sx, 1.41), v(s * (sx + 0.045), 1.12), v(s * (sx + 0.072), 0.87));
  for (const s of [1, -1]) joints.push(v(s * hx, 0.93), v(s * hx, 0.5), v(s * hx, 0.09));
  return { k, joints };
}

const smooth = (lo, hi, x) => {
  const t = Math.min(1, Math.max(0, (x - lo) / (hi - lo)));
  return t * t * (3 - 2 * t);
};

/** Two bones and the weight of the second, for one rest-pose vertex of one part. `h` is height / k. */
export function weigh(part, x, h) {
  if (part === 'body') {
    if (h > 1.52) return [NECK, HEAD, smooth(1.52, 1.57, h)];
    if (h > 1.44) return [CHEST, NECK, smooth(1.47, 1.51, h)];
    if (h > 1.14) return [SPINE, CHEST, smooth(1.14, 1.26, h)];
    if (h > 0.97) return [HIPS, SPINE, smooth(1.01, 1.13, h)];
    // skirts and coat tails go with the thigh on their side, so they sit and stride with the legs
    const side = x >= 0 ? 1 : -1;
    const follow = smooth(0.97, 0.62, h) * (0.55 + 0.4 * Math.min(1, Math.abs(x) / 0.12));
    return [HIPS, LEG[side][0], follow];
  }
  const side = part.endsWith('L') ? 1 : -1;
  if (part.startsWith('leg')) {
    const [up, low, foot] = LEG[side];
    if (h > 0.72) return [up, HIPS, smooth(0.84, 0.98, h)];
    if (h > 0.3) return [low, up, smooth(0.44, 0.57, h)];
    return [foot, low, smooth(0.08, 0.14, h)];
  }
  const [upper, fore, hand] = ARM[side];
  if (h > 1.27) return [upper, CHEST, smooth(1.39, 1.48, h)];
  if (h > 0.98) return [fore, upper, smooth(1.06, 1.18, h)];
  return [hand, fore, smooth(0.85, 0.9, h)];
}

function skinned(parts, k) {
  const geos = PARTS.map((part) => {
    const g = parts[part].geometry;
    const pos = g.getAttribute('position');
    const bones = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) bones.set(weigh(part, pos.getX(i), pos.getY(i) / k), i * 3);
    g.setAttribute('aBones', new THREE.BufferAttribute(bones, 3));
    return g;
  });
  return mergeGeometries(geos);
}

// ---------------------------------------------------------------- poses

/** Every frame of every clip, posed for one figure: texel pairs (rotation, translation) per bone. */
export function bakePoses(motion, { joints, k }, clearDeg) {
  const clear = THREE.MathUtils.degToRad(clearDeg);
  const { meta, data } = motion;
  const bones = meta.bones.length;
  const stride = bones * 4 + 4;
  const frames = data.length / stride;
  const out = new Float32Array(frames * bones * 8);

  const dirTo = (a, b) => joints[b].clone().sub(joints[a]).normalize();
  const childOf = { 5: 6, 6: 7, 8: 9, 9: 10, 11: 12, 12: 13, 14: 15, 15: 16 };
  const align = meta.bones.map((name, b) => {
    const src = meta.dirs[name];
    const q = new THREE.Quaternion();
    if (!src) return q;
    // a hand carries on along its forearm
    const dir = childOf[b] ? dirTo(b, childOf[b]) : dirTo(PARENT[b], b);
    return q.setFromUnitVectors(dir, new THREE.Vector3().fromArray(src));
  });
  const armDir = { 1: dirTo(5, 6), [-1]: dirTo(8, 9) };
  const hipY = joints[HIPS].y;
  const footRest = joints[13].y;

  const D = Array.from({ length: bones }, () => new THREE.Quaternion());
  const P = Array.from({ length: bones }, () => new THREE.Vector3());
  const spread = new THREE.Quaternion();
  const Z = new THREE.Vector3(0, 0, 1);
  const v = new THREE.Vector3();

  for (let f = 0; f < frames; f++) {
    const at = f * stride;
    for (let b = 0; b < bones; b++) {
      D[b].set(data[at + b * 4], data[at + b * 4 + 1], data[at + b * 4 + 2], data[at + b * 4 + 3]).normalize().multiply(align[b]);
    }
    // the clips were spaced for an armoured character: draw hanging arms in, leave raised ones alone
    for (const side of [1, -1]) {
      v.copy(armDir[side]).applyQuaternion(D[ARM[side][0]]);
      const hanging = smooth(0.35, 0.85, -v.y);
      const out = Math.atan2(side * v.x, -v.y);
      if (hanging > 0 && out > clear) {
        spread.setFromAxisAngle(Z, -side * (out - clear) * 0.75 * hanging);
        for (const b of ARM[side]) D[b].premultiply(spread);
      }
    }
    const o = at + bones * 4;
    P[HIPS].set(data[o], data[o + 1], data[o + 2]).multiplyScalar(hipY / 10000).add(joints[HIPS]);
    for (let b = 1; b < bones; b++) {
      const p = PARENT[b];
      P[b].copy(joints[b]).sub(joints[p]).applyQuaternion(D[p]).add(P[p]);
    }
    // plant the lower foot where the source's was
    const lift = footRest + (data[o + 3] / 10000) * hipY - Math.min(P[13].y, P[16].y);
    for (let b = 0; b < bones; b++) {
      v.copy(joints[b]).applyQuaternion(D[b]);
      const t = (f * bones + b) * 8;
      out[t] = D[b].x;
      out[t + 1] = D[b].y;
      out[t + 2] = D[b].z;
      out[t + 3] = D[b].w;
      out[t + 4] = P[b].x - v.x;
      out[t + 5] = P[b].y + lift - v.y;
      out[t + 6] = P[b].z - v.z;
    }
  }
  const texture = new THREE.DataTexture(out, bones * 2, frames, THREE.RGBAFormat, THREE.FloatType);
  texture.needsUpdate = true;
  return { data: out, bones, frames, texture };
}

let motionCache = null;
export function loadMotion() {
  if (!motionCache) motionCache = readMotion();
  return motionCache;
}
async function readMotion() {
  const [meta, buffer] = await Promise.all([
    fetch(webURL('assets/anim/guests_anim.json')).then((r) => r.json()),
    fetch(webURL('assets/anim/guests_anim.bin')).then((r) => r.arrayBuffer()),
  ]);
  const raw = new Int16Array(buffer);
  const data = Float32Array.from(raw);
  const stride = meta.bones.length * 4 + 4;
  for (let i = 0; i < data.length; i++) if (i % stride < meta.bones.length * 4) data[i] /= 32767;
  return { meta, data };
}

export const SKIN_PARS = /* glsl */`
uniform sampler2D uPose;
attribute vec3 aBones;
attribute vec3 aAnim; // pose row now, pose row of the clip being left, how much of it remains
vec3 nkTurn( vec4 q, vec3 v ) { return v + 2.0 * cross( q.xyz, cross( q.xyz, v ) + q.w * v ); }
vec3 nkBone( int bone, int row, vec3 v, float isPoint ) {
  return nkTurn( texelFetch( uPose, ivec2( bone * 2, row ), 0 ), v ) + texelFetch( uPose, ivec2( bone * 2 + 1, row ), 0 ).xyz * isPoint;
}
vec3 nkAt( int row, vec3 v, float isPoint ) {
  return mix( nkBone( int( aBones.x ), row, v, isPoint ), nkBone( int( aBones.y ), row, v, isPoint ), aBones.z );
}
vec3 nkSkin( vec3 v, float isPoint ) {
  vec3 p = nkAt( int( aAnim.x ), v, isPoint );
  return aAnim.z > 0.001 ? mix( p, nkAt( int( aAnim.y ), v, isPoint ), aAnim.z ) : p;
}
`;

/** The crowd, its physical copies and the guest's own body (people/guestBody.js) are of the same cloth, so that one can
 *  stand in for another. */
export const GUEST_CLOTH = { nap: 0.5, fuzz: 0.9, face: 0.2 };

export function figureMaterial(pose) {
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0 });
  return dressCloth(material, { ...GUEST_CLOTH, before: function nkPosed(shader) {
    shader.uniforms.uPose = { value: pose.texture };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\n${SKIN_PARS}`)
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = nkSkin( normal, 0.0 );')
      .replace('#include <begin_vertex>', 'vec3 transformed = nkSkin( position, 1.0 );');
  } });
}

/** @returns {Promise<{types: object[], clips: object, fps: number}>} */
export async function loadFigures(world) {
  let parts = [];
  try {
    const gltf = await world.load(webURL('assets/glb/guests.glb'));
    if (gltf?.scene) parts = fromGLB(gltf.scene);
    if (!parts.length) console.warn('[guests] guests.glb has no body_i/legL_i... sets');
  } catch (e) {
    console.warn('[guests] guests.glb failed:', e);
  }
  if (!parts.length) parts = procedural();
  const motion = await loadMotion();
  const types = parts.map((p, i) => {
    const bones = skeleton(p);
    return {
      female: i % 3 !== 0,
      hipY: bones.joints[HIPS].y,
      joints: bones.joints,
      geometry: skinned(p, bones.k),
      pose: bakePoses(motion, bones, i % 3 === 1 ? 9 : 11),
    };
  });
  return { types, clips: motion.meta.clips, fps: motion.meta.fps };
}
