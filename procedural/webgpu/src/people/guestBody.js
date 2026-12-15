// The guest's own body: one of the park's guest figures (guests.glb) on a real 17-bone skeleton, driven on
// the CPU from the baked guest clips (assets/anim/guests_anim.*) with procedural poses, arm IK and head
// gestures laid on top. The player walks it; holds pick it up, fold it, squash it and hang it by the arms.
//
// Root space: +Z is the way the body faces, +X its left, +Y up; root.position is the point between the feet.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { GUEST_CLOTH, PARENT, PARTS, bakePoses, fromGLB, loadMotion, skeleton, weigh } from './figures.js';
import { dressCloth } from './cloth.js';
import { twoBone } from './ik.js';
import { webURL } from './util.js';

const N = PARENT.length;
const [HIPS, SPINE, CHEST, NECK, HEAD] = [0, 1, 2, 3, 4];
// [upper, fore, hand] and [thigh, shin, foot]; L is the body's left (+X)
const ARM = { L: [5, 6, 7], R: [8, 9, 10] };
const LEG = { L: [11, 12, 13], R: [14, 15, 16] };
const CHILD = { 5: 6, 6: 7, 8: 9, 9: 10, 11: 12, 12: 13, 14: 15, 15: 16 };
const UPPER = new Set([5, 6, 7, 8, 9, 10]);

const smooth = (t) => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); };
const _q = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const _e = new THREE.Euler();
const _v = new THREE.Vector3();
const _g = new THREE.Vector3();
const _pole = new THREE.Vector3();

// ---------------------------------------------------------------- poses
// A pose is a function (t, g, p) -> { dirs: {bone: [x, y, z]}, rot: {bone: [ex, ey, ez]}, hips: 'rest' }.
// dirs aim a limb segment in root space; g is gravity in root space, so hanging limbs hang whichever way
// the body is being held. rot adds a rotation to a spine bone. Bones a pose does not name keep the clip.
const mix = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
const hang = (g, x, sway, t, phase) => [g.x + x + Math.sin(t * 2.3 + phase) * sway, g.y, g.z + Math.cos(t * 1.9 + phase) * sway];

export const POSES = {
  // arms pinned to the sides by someone much bigger, chin up out of the fleece
  hugged: (t) => ({
    dirs: { 5: [0.1, -1, 0.1], 6: [-0.35, -0.8, 0.5], 8: [-0.1, -1, 0.1], 9: [0.35, -0.8, 0.5] },
    rot: { [HEAD]: [-0.38 + Math.sin(t * 1.3) * 0.04, 0, 0], [CHEST]: [-0.08, 0, 0] },
  }),
  // "Arms up."
  armsUp: () => ({ dirs: { 5: [0.45, 0.9, 0.15], 6: [0.15, 1, 0.1], 8: [-0.45, 0.9, 0.15], 9: [-0.15, 1, 0.1] }, rot: { [HEAD]: [-0.25, 0, 0] } }),
  // across her arms: knees over one arm, head on the other
  cradle: (t, g) => ({
    hips: 'rest',
    dirs: {
      11: [0.08, 0.55, 0.85], 12: mix([0, -0.4, 0.9], [g.x, g.y, g.z], 0.75), 14: [-0.08, 0.6, 0.8], 15: mix([0, -0.4, 0.9], [g.x, g.y, g.z], 0.75),
      5: [0.25, -0.5, 0.8], 6: [-0.7, 0.1, 0.6], 8: hang(g, -0.15, 0.05, t, 1), 9: hang(g, -0.05, 0.08, t, 2),
    },
    rot: { [SPINE]: [0.25, 0, 0], [CHEST]: [0.2, 0, 0], [HEAD]: [0.25, 0, 0] },
  }),
  // the same, lying back with the knees over her forearm (a VRM's arms: people/vrmFit.js); the right arm is
  // IK'd round her neck by the hold, the left one lies in the lap
  cradled: (t, g) => ({
    hips: 'rest',
    dirs: {
      11: [0.07, -0.48, 0.76], 12: mix([0, -0.7, 0.3], [g.x, g.y, g.z], 0.8), 14: [-0.07, -0.42, 0.8], 15: mix([0, -0.7, 0.3], [g.x, g.y, g.z], 0.8),
      5: [0.2, -0.85, 0.35], 6: [-0.78, -0.35, 0.5], 8: [-0.3, 0.2, 0.6], 9: [0, 0.6, 0.5],
    },
    rot: { [SPINE]: [0.16, 0, 0], [CHEST]: [0.14, 0, 0], [HEAD]: [0.2, -0.25, 0] },
  }),
  // over a shoulder with the legs hanging down her front
  slung: (t, g) => ({
    hips: 'rest',
    dirs: {
      11: [0, 0.5, 0.85], 12: hang(g, 0, 0.04, t, 4), 14: [0, 0.46, 0.88], 15: hang(g, 0, 0.04, t, 5),
      5: hang(g, 0.12, 0.07, t, 0), 6: hang(g, 0.06, 0.1, t, 1), 8: hang(g, -0.12, 0.07, t, 2), 9: hang(g, -0.06, 0.1, t, 3),
    },
    rot: { [SPINE]: [0.2, 0, 0], [CHEST]: [0.15, 0, 0], [HEAD]: [-0.3, 0, 0] },
  }),
  // face up over two people's heads, arms out (a crew's carry-off): the calves and forearms hang a little
  surf: (t, g) => ({
    hips: 'rest',
    dirs: {
      11: mix([0.1, -1, 0.06], [g.x, g.y, g.z], 0.06), 12: mix([0.03, -1, -0.02], [g.x, g.y, g.z], 0.2), 14: mix([-0.1, -1, 0.06], [g.x, g.y, g.z], 0.06), 15: mix([-0.03, -1, -0.02], [g.x, g.y, g.z], 0.26),
      5: [0.95, 0.25 + Math.sin(t * 3.1) * 0.12, 0.1], 6: [0.75, 0.65 + Math.sin(t * 3.1 + 0.6) * 0.2, 0.15],
      8: [-0.95, 0.25 + Math.sin(t * 2.7 + 2) * 0.12, 0.1], 9: [-0.75, 0.65 + Math.sin(t * 2.7 + 2.6) * 0.2, 0.15],
    },
    rot: { [SPINE]: [0.06, 0, 0], [HEAD]: [0.22, Math.sin(t * 0.8) * 0.3, 0] },
  }),
  // folded over a shoulder: hips at the bend, everything else hangs
  fold: (t, g) => ({
    hips: 'rest',
    dirs: {
      11: [0.09, -0.05, 1], 12: [0, -0.25, 0.97], 14: [-0.09, -0.05, 1], 15: [0, -0.3, 0.95],
      5: hang(g, 0.12, 0.07, t, 0), 6: hang(g, 0.06, 0.1, t, 1), 8: hang(g, -0.12, 0.07, t, 2), 9: hang(g, -0.06, 0.1, t, 3),
    },
    rot: { [SPINE]: [0.2, 0, 0], [CHEST]: [0.15, 0, 0], [HEAD]: [-0.3, 0, 0] },
  }),
  // tucked under one arm like a parcel, or held up by the armpits: whatever is not held, hangs
  parcel: (t, g) => ({
    hips: 'rest',
    dirs: {
      5: hang(g, 0.1, 0.08, t, 0), 6: hang(g, 0.05, 0.12, t, 1), 8: hang(g, -0.1, 0.08, t, 2), 9: hang(g, -0.05, 0.12, t, 3),
      11: mix([0, -1, 0], [g.x, g.y, g.z], 0.35), 12: hang(g, 0, 0.1, t, 4), 14: mix([0, -1, 0], [g.x, g.y, g.z], 0.35), 15: hang(g, 0, 0.1, t, 5),
    },
    rot: { [HEAD]: [-0.5, Math.sin(t * 0.7) * 0.3, 0] },
  }),
  dangle: (t, g) => ({
    hips: 'rest',
    dirs: {
      5: [0.95, 0.12, 0.2], 6: hang(g, 0.1, 0.1, t, 0), 8: [-0.95, 0.12, 0.2], 9: hang(g, -0.1, 0.1, t, 2),
      11: hang(g, 0.06, 0.05, t, 1), 12: hang(g, 0, 0.12, t, 3), 14: hang(g, -0.06, 0.05, t, 4), 15: hang(g, 0, 0.12, t, 5),
    },
    rot: { [HEAD]: [0.12, 0, 0], [CHEST]: [0.05, 0, 0] },
  }),
  // flattened: on the ground or against an armrest, limbs out
  flat: (t) => ({
    hips: 'rest',
    dirs: { 5: [1, -0.15, 0.1], 6: [0.9, 0.35 + Math.sin(t * 3) * 0.1, 0.2], 8: [-1, -0.15, 0.1], 9: [-0.9, -0.3, 0.2], 11: [0.3, -1, 0.05], 12: [0.1, -1, 0], 14: [-0.3, -1, 0.05], 15: [-0.1, -1, 0] },
  }),
  // held up against her chest: arms pinned, legs off the ground
  lifted: (t, g) => ({
    dirs: { 5: [0.1, -1, 0.1], 6: [-0.35, -0.8, 0.5], 8: [-0.1, -1, 0.1], 9: [0.35, -0.8, 0.5],
      11: hang(g, 0.05, 0.04, t, 1), 12: hang(g, 0, 0.14, t, 3), 14: hang(g, -0.05, 0.04, t, 4), 15: hang(g, 0, 0.14, t, 5) },
    rot: { [HEAD]: [-0.3, 0, 0] },
    hips: 'rest',
  }),
  // sat on, leaned on: shoulders up, arms trapped in the lap
  squeezed: (t) => ({
    dirs: { 5: [0.05, -1, 0.3], 6: [-0.5, -0.4, 0.75], 8: [-0.05, -1, 0.3], 9: [0.5, -0.4, 0.75] },
    rot: { [CHEST]: [0, 0, 0], [HEAD]: [-0.15, Math.sin(t * 0.9) * 0.15, 0] },
  }),
  // towed by one wrist (the right arm is IK'd to her hand): heels in, body trailing
  dragged: () => ({ rot: { [SPINE]: [-0.2, 0, 0], [CHEST]: [-0.12, 0.25, 0], [HEAD]: [0.1, 0, 0] }, dirs: { 5: [0.5, -0.8, -0.3], 6: [0.35, -0.9, 0.1] } }),
  offer: () => ({ dirs: { 8: [-0.22, -0.45, 0.9], 9: [-0.02, 0.02, 1] }, rot: { [CHEST]: [0.06, 0.1, 0] } }),
  reach: () => ({ dirs: { 8: [-0.18, -0.12, 1], 9: [0, 0.12, 1] }, rot: { [CHEST]: [0.1, 0.12, 0] } }),
  bow: () => ({ rot: { [SPINE]: [0.45, 0, 0], [CHEST]: [0.4, 0, 0], [HEAD]: [0.25, 0, 0] }, dirs: { 5: [0.25, -0.95, -0.2], 8: [-0.3, -0.5, 0.75], 9: [0.75, -0.1, 0.6] } }),
  // under a hat or a cape: tucked in small
  tucked: (t) => ({
    dirs: { 5: [0.1, -1, 0.25], 6: [-0.45, -0.2, 0.85], 8: [-0.1, -1, 0.25], 9: [0.45, -0.2, 0.85] },
    rot: { [SPINE]: [0.12, 0, 0], [HEAD]: [0.1, Math.sin(t * 1.1) * 0.5, 0] },
  }),
  // an arm each way (both IK'd by the hold)
  pulled: (t) => ({ rot: { [HEAD]: [0, Math.sin(t * 1.6) * 0.6, 0] } }),
};

// ---------------------------------------------------------------- build

/** Dark cloth becomes a pale coat and slate trousers, so the guest reads from behind at night. */
function recolour(geometry, part, k) {
  const col = geometry.getAttribute('color');
  const pos = geometry.getAttribute('position');
  const coat = new THREE.Color('#e9dcc0');
  const legs = new THREE.Color('#31405e');
  const c = new THREE.Color();
  for (let i = 0; i < col.count; i++) {
    c.fromBufferAttribute(col, i);
    const h = pos.getY(i) / k;
    const skinny = c.r > 0.3 && c.r > c.b * 1.25;
    if (skinny || (part === 'body' && h > 1.5)) continue; // skin, hair
    const shade = 0.75 + Math.min(0.5, (c.r + c.g + c.b));
    const to = part.startsWith('leg') || (part === 'body' && h < 0.9) ? legs : coat;
    if (part.startsWith('leg') && h < 0.12) continue; // shoes
    col.setXYZ(i, to.r * shade, to.g * shade, to.b * shade);
  }
}

function buildMesh(parts, bones, paint = true) {
  const geos = PARTS.map((part) => {
    const g = parts[part].geometry.clone();
    if (paint) recolour(g, part, bones.k);
    const pos = g.getAttribute('position');
    const index = new Uint16Array(pos.count * 4);
    const weight = new Float32Array(pos.count * 4);
    for (let i = 0; i < pos.count; i++) {
      const [a, b, w] = weigh(part, pos.getX(i), pos.getY(i) / bones.k);
      index[i * 4] = a;
      index[i * 4 + 1] = b;
      weight[i * 4] = 1 - w;
      weight[i * 4 + 1] = w;
    }
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(index, 4));
    g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(weight, 4));
    return g;
  });
  const geometry = mergeGeometries(geos);
  const material = dressCloth(new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 0.78, metalness: 0 }), GUEST_CLOTH);
  const mesh = new THREE.SkinnedMesh(geometry, material);
  mesh.frustumCulled = false;
  mesh.castShadow = true;
  return mesh;
}

/** Local rotations and hip positions for every baked frame. */
function localFrames(baked, joints) {
  const { data, frames } = baked;
  const quats = new Float32Array(frames * N * 4);
  const hips = new Float32Array(frames * 3);
  const D = Array.from({ length: N }, () => new THREE.Quaternion());
  for (let f = 0; f < frames; f++) {
    for (let b = 0; b < N; b++) {
      const t = (f * N + b) * 8;
      D[b].set(data[t], data[t + 1], data[t + 2], data[t + 3]);
    }
    const t0 = f * N * 8;
    _v.copy(joints[HIPS]).applyQuaternion(D[HIPS]);
    hips.set([_v.x + data[t0 + 4], _v.y + data[t0 + 5], _v.z + data[t0 + 6]], f * 3);
    for (let b = 0; b < N; b++) {
      if (PARENT[b] < 0) _q.copy(D[b]);
      else _q.copy(D[PARENT[b]]).invert().multiply(D[b]);
      quats.set([_q.x, _q.y, _q.z, _q.w], (f * N + b) * 4);
    }
  }
  return { quats, hips };
}

// per figure type: the parts, skeleton and clip frames, worked out once (crowd figures share them)
const figureCache = new Map();
let figureTypes = null;
function figure(world, type) {
  if (!figureCache.has(type)) {
    figureCache.set(type, (async () => {
      if (!figureTypes) {
        figureTypes = world.load(webURL('assets/glb/guests.glb')).then((gltf) => fromGLB(gltf.scene));
      }
      const types = await figureTypes;
      if (!types.length) throw new Error('guests.glb has no figure');
      const parts = types[type % types.length];
      const bonesInfo = skeleton(parts);
      const motion = await loadMotion();
      return { parts, bonesInfo, motion, frames: localFrames(bakePoses(motion, bonesInfo, type % 3 === 1 ? 9 : 11), bonesInfo.joints) };
    })());
  }
  return figureCache.get(type);
}

/**
 * opts.type: which figure of guests.glb (0, the guest's own, by default); opts.paint = false keeps the crowd's
 * own colours instead of the guest's pale coat.
 */
export async function createGuestBody(world, root = new THREE.Group(), { type = 0, paint = true } = {}) {
  const { parts, bonesInfo, motion, frames } = await figure(world, type);
  const { joints } = bonesInfo;
  const clips = motion.meta.clips;
  const fps = motion.meta.fps;

  const squash = new THREE.Group(); // holds flatten the figure here, leaving root for where it is
  root.add(squash);
  const bones = joints.map((j, b) => {
    const bone = new THREE.Bone();
    bone.name = motion.meta.bones[b];
    bone.position.copy(j);
    if (PARENT[b] >= 0) bone.position.sub(joints[PARENT[b]]);
    return bone;
  });
  bones.forEach((bone, b) => { if (PARENT[b] >= 0) bones[PARENT[b]].add(bone); });
  const mesh = buildMesh(parts, bonesInfo, paint);
  squash.add(bones[HIPS], mesh);
  root.updateMatrixWorld(true);
  mesh.bind(new THREE.Skeleton(bones));
  const restDir = {};
  for (const b of Object.keys(CHILD)) restDir[b] = joints[CHILD[b]].clone().sub(joints[b]).normalize();

  // ------------------------------------------------------------ state
  const local = Array.from({ length: N }, () => new THREE.Quaternion()); // this frame, before IK
  const from = Array.from({ length: N }, () => new THREE.Quaternion()); // what we are blending away from
  const G = Array.from({ length: N }, () => new THREE.Quaternion()); // root-space rotations while posing
  const hipsNow = new THREE.Vector3().copy(joints[HIPS]);
  const hipsFrom = new THREE.Vector3().copy(joints[HIPS]);
  let blend = 1, blendTime = 0.25;
  let base = { name: 'idle', time: Math.random() * 4, rate: 1, loop: true };
  let over = null; // upper-body clip laid over the base: { name, time }
  let pose = null, poseParams = null;
  let time = 0;
  let stride = 0;
  let headNod = 0, headShake = 0; // seconds left of each gesture
  let lean = 0; // forward tilt while running
  const arms = {
    L: { target: new THREE.Vector3(), want: 0, weight: 0 },
    R: { target: new THREE.Vector3(), want: 0, weight: 0 },
  };
  let timedPose = null; // { name, left }

  function startBlend(seconds = 0.25) {
    for (let b = 0; b < N; b++) from[b].copy(bones[b].quaternion);
    hipsFrom.copy(bones[HIPS].position);
    blend = 0;
    blendTime = Math.max(0.01, seconds);
  }

  function sample(name, t, quatOut, hipsOut, only) {
    const clip = clips[name] || clips.idle;
    const f = (((t * fps) % clip.frames) + clip.frames) % clip.frames;
    const f0 = Math.floor(f), f1 = (f0 + 1) % clip.frames, k = f - f0;
    const a = (clip.start + f0) * N * 4, c = (clip.start + f1) * N * 4;
    for (let b = 0; b < N; b++) {
      if (only && !only.has(b)) continue;
      _q.fromArray(frames.quats, a + b * 4);
      _q2.fromArray(frames.quats, c + b * 4);
      quatOut[b].copy(_q).slerp(_q2, k);
    }
    if (hipsOut) {
      const h0 = (clip.start + f0) * 3, h1 = (clip.start + f1) * 3;
      hipsOut.set(
        frames.hips[h0] + (frames.hips[h1] - frames.hips[h0]) * k,
        frames.hips[h0 + 1] + (frames.hips[h1 + 1] - frames.hips[h0 + 1]) * k,
        frames.hips[h0 + 2] + (frames.hips[h1 + 2] - frames.hips[h0 + 2]) * k,
      );
      // clips are played on the spot
      hipsOut.x = joints[HIPS].x;
      hipsOut.z = name.startsWith('walk') ? joints[HIPS].z : hipsOut.z;
    }
  }

  function applyPose(spec) {
    if (spec.hips === 'rest') hipsNow.copy(joints[HIPS]);
    for (let b = 0; b < N; b++) {
      const p = PARENT[b];
      const r = spec.rot?.[b];
      if (r) local[b].multiply(_q.setFromEuler(_e.set(r[0], r[1], r[2])));
      if (p < 0) G[b].copy(local[b]);
      else G[b].copy(G[p]).multiply(local[b]);
      const d = spec.dirs?.[b];
      if (d) {
        _v.set(d[0], d[1], d[2]).normalize();
        G[b].setFromUnitVectors(restDir[b], _v);
        local[b].copy(G[p]).invert().multiply(G[b]);
      }
    }
  }

  const body = {
    root, squash, bones, mesh, joints,
    hipHeight: joints[HIPS].y,
    height: 1.78,
    get pose() { return pose; },
    get clip() { return base.name; },
    /** The arms or the head are doing something of their own (a wave, a pose, a hand held): not for the walk to swing. */
    get gesture() { return !!(over || pose || arms.L.want || arms.R.want || headNod > 0 || headShake > 0); },

    /** Loop a clip as the base motion: idle, walk_m, sit, talk, dance... (`time`: where in it to start) */
    play(name, { fade = 0.25, rate = 1, restart = false, time = 0 } = {}) {
      if (!clips[name]) name = 'idle';
      base.rate = rate;
      if (base.name === name && !restart) return;
      startBlend(fade);
      base = { name, time, rate, loop: true };
    },
    /** Walk or run on the spot at this ground speed (m/s); 0 goes back to idle. */
    locomote(speed, dt, running = false) {
      if (speed < 0.25) {
        if (base.name === 'walk_m') body.play('idle', { fade: 0.3 });
        lean += (0 - lean) * Math.min(1, dt * 8);
        return false;
      }
      if (base.name !== 'walk_m') { startBlend(0.2); base = { name: 'walk_m', time: stride, rate: 0, loop: true }; }
      // a runner takes longer strides rather than a blur of short ones
      const length = clips.walk_m.stride * (running ? 1.75 : 1.05);
      const before = Math.floor((stride * fps / clips.walk_m.frames) * 2);
      stride += (speed * dt / length) * (clips.walk_m.frames / fps);
      base.time = stride;
      lean += ((running ? 0.3 : 0.04) - lean) * Math.min(1, dt * 6);
      return Math.floor((stride * fps / clips.walk_m.frames) * 2) !== before; // a foot came down
    },
    /** A named pose from POSES laid over the base clip, or null to drop it. */
    setPose(name, params = null, fade = 0.3) {
      if (name === pose) { poseParams = params; return; }
      startBlend(fade);
      pose = name && POSES[name] ? name : null;
      poseParams = params;
      timedPose = null;
    },
    /** nod, shake, wave, offer, bow, reach. */
    emote(name) {
      if (name === 'nod') headNod = 0.62;
      else if (name === 'shake') headShake = 0.8;
      else if (name === 'wave') { startBlend(0.15); over = { name: 'wave', time: 0 }; } else if (POSES[name] && !pose) {
        startBlend(0.2);
        pose = name;
        timedPose = { name, left: name === 'bow' ? 1.3 : name === 'offer' ? 2.6 : 0.9 };
      }
    },
    /** Reach an arm ('L' | 'R') for a world point; null lets it go. */
    arm(side, target) {
      const a = arms[side];
      if (target) { a.target.copy(target); a.want = 1; } else a.want = 0;
    },
    /** Where an arm is reaching for, or null. */
    reach(side) { return arms[side].want ? arms[side].target : null; },
    /** How high the hips sit in a clip (metres above the root), for seats. */
    clipHips(name) {
      const clip = clips[name] || clips.idle;
      return frames.hips[(clip.start + Math.floor(clip.frames / 2)) * 3 + 1];
    },
    /** Put the body so that its hips are at a world point with this orientation (for being carried). */
    placeByHips(pos, quat) {
      root.quaternion.copy(quat);
      root.position.copy(_v.set(0, joints[HIPS].y * squash.scale.y, 0).applyQuaternion(quat)).negate().add(pos);
    },
    /** World position of: head, headTop, chest, hips, neck, handL/R, elbowL/R, shoulderL/R, armpitL/R, kneeL/R, footL/R. */
    point(name, out = new THREE.Vector3()) {
      const side = name.endsWith('L') ? 'L' : 'R';
      switch (name.replace(/[LR]$/, '')) {
        case 'head': return bones[HEAD].getWorldPosition(out);
        case 'headTop': return out.set(0, 0.2, 0).applyMatrix4(bones[HEAD].matrixWorld);
        case 'face': return out.set(0, 0.07, 0.1).applyMatrix4(bones[HEAD].matrixWorld);
        case 'neck': return bones[NECK].getWorldPosition(out);
        case 'chest': return bones[CHEST].getWorldPosition(out);
        case 'back': return out.set(0, 0.05, -0.14).applyMatrix4(bones[CHEST].matrixWorld);
        case 'hips': return bones[HIPS].getWorldPosition(out);
        case 'hand': return bones[ARM[side][2]].getWorldPosition(out);
        case 'elbow': return bones[ARM[side][1]].getWorldPosition(out);
        case 'shoulder': return bones[ARM[side][0]].getWorldPosition(out);
        case 'armpit': return out.set(side === 'L' ? 0.02 : -0.02, -0.1, 0).applyMatrix4(bones[ARM[side][0]].matrixWorld);
        case 'knee': return bones[LEG[side][1]].getWorldPosition(out);
        case 'foot': return bones[LEG[side][2]].getWorldPosition(out);
        default: return root.getWorldPosition(out);
      }
    },

    update(dt) {
      time += dt;
      base.time += dt * base.rate;
      sample(base.name, base.time, local, hipsNow);
      if (over) {
        over.time += dt;
        const clip = clips[over.name];
        if (over.time * fps >= clip.frames - 1) { over = null; startBlend(0.25); } else sample(over.name, over.time, local, null, UPPER);
      }
      if (timedPose && (timedPose.left -= dt) <= 0) { timedPose = null; pose = null; startBlend(0.3); }
      if (base.name === 'walk_m') {
        // the baked walk stoops (two thirds of a radian from hips to chest, chin up to make up for it):
        // stand it up, and let `lean` put back what a run wants
        local[HIPS].multiply(_q.setFromEuler(_e.set(-0.1, 0, 0)));
        local[SPINE].multiply(_q.setFromEuler(_e.set(-0.27, 0, 0)));
        local[CHEST].multiply(_q.setFromEuler(_e.set(-0.16, 0, 0)));
        local[HEAD].multiply(_q.setFromEuler(_e.set(0.3, 0, 0)));
      }
      if (lean > 0.01 && !pose) local[SPINE].multiply(_q.setFromEuler(_e.set(lean, 0, 0)));
      if (pose) {
        root.updateWorldMatrix(true, false);
        _g.set(0, -1, 0).applyQuaternion(root.getWorldQuaternion(_q).invert());
        applyPose(POSES[pose](time, _g, poseParams || {}));
      }
      // head gestures go on top of everything
      if (headNod > 0) {
        headNod -= dt;
        const k = 1 - headNod / 0.62;
        local[HEAD].multiply(_q.setFromEuler(_e.set(Math.sin(k * Math.PI * 2) * 0.34 * Math.sin(k * Math.PI) + 0.12 * Math.sin(k * Math.PI), 0, 0)));
      }
      if (headShake > 0) {
        headShake -= dt;
        const k = 1 - headShake / 0.8;
        local[NECK].multiply(_q.setFromEuler(_e.set(0, Math.sin(k * Math.PI * 3) * 0.5 * Math.sin(k * Math.PI), 0)));
      }
      blend = Math.min(1, blend + dt / blendTime);
      const w = smooth(blend);
      for (let b = 0; b < N; b++) {
        if (w < 1) bones[b].quaternion.copy(from[b]).slerp(local[b], w);
        else bones[b].quaternion.copy(local[b]);
      }
      if (w < 1) bones[HIPS].position.copy(hipsFrom).lerp(hipsNow, w);
      else bones[HIPS].position.copy(hipsNow);

      // arms that are being held or are holding on
      let any = false;
      for (const side of ['L', 'R']) {
        const a = arms[side];
        a.weight += (a.want - a.weight) * Math.min(1, dt * 9);
        if (a.weight > 0.01) any = true;
      }
      if (any) {
        root.updateMatrixWorld(true);
        for (const side of ['L', 'R']) {
          const a = arms[side];
          if (a.weight <= 0.01) continue;
          const [u, f, h] = ARM[side].map((i) => bones[i]);
          const before = [u.quaternion.clone(), f.quaternion.clone()];
          // elbows hang down and a little out
          _pole.set(side === 'L' ? 0.5 : -0.5, -0.8, -0.3).applyQuaternion(root.getWorldQuaternion(_q));
          twoBone(u, f, h, a.target, _pole);
          if (a.weight < 0.99) {
            u.quaternion.copy(before[0].slerp(u.quaternion, a.weight));
            f.quaternion.copy(before[1].slerp(f.quaternion, a.weight));
          }
        }
      }
      root.updateMatrixWorld(true);
    },
  };
  return body;
}
