// Puts the mascots' baked clips (the Mixamo-named skeleton inside assets/glb/mascot_<id>.glb) onto a VRM's
// normalized humanoid rig. Same method as dance-demo/retarget.js in its "align" mode:
//   * source bones are matched to VRM humanoid bones by name;
//   * the reference pose is the source skeleton's bind pose (an A-pose); for every limb the VRM bone is first
//     swung from its own T-pose onto the direction the source bone has there, so the rest poses need not agree;
//   * each frame, a bone's world rotation away from the reference pose is re-based into the VRM's axes and
//     turned into a local rotation under its VRM humanoid parent;
//   * the hips travel is scaled by the leg-length ratio, the lowest foot is kept at the height it has in the
//     source, root motion is taken out (the brain moves her, not the clip) and the tail is eased into the
//     first frame so loops do not pop.
// Call it while vrm.scene still has an identity world transform (before she is scaled and parented).
//
// The sum takes some 200 ms, so it is done in a worker: fitClips() writes the two skeletons and the clips down as plain
// data, core/backroom.worker.js makes them up again and runs retargetPlain(), and the tracks come back.
import * as THREE from '../../../../vendor/three.module.js'; // (by path: a worker has no import map; it is the same file)
import { job } from '../core/backroom.js';

const CENTER_PARTS = {
  hips: 'hips', pelvis: 'hips', spine: 'spine', chest: 'chest', upperchest: 'upperChest',
  spine1: 'chest', spine2: 'upperChest', neck: 'neck', head: 'head',
};
const SIDE_PARTS = {
  shoulder: 'Shoulder', clavicle: 'Shoulder', upperarm: 'UpperArm', arm: 'UpperArm',
  lowerarm: 'LowerArm', forearm: 'LowerArm', hand: 'Hand',
  upperleg: 'UpperLeg', upleg: 'UpperLeg', thigh: 'UpperLeg', lowerleg: 'LowerLeg', leg: 'LowerLeg', calf: 'LowerLeg',
  foot: 'Foot', toebase: 'Toes', toes: 'Toes', toe: 'Toes',
  thumb1: 'ThumbMetacarpal', thumb2: 'ThumbProximal', thumb3: 'ThumbDistal',
};
for (const finger of ['Index', 'Middle', 'Ring', 'Little']) {
  const key = finger.toLowerCase();
  SIDE_PARTS[key + '1'] = finger + 'Proximal';
  SIDE_PARTS[key + '2'] = finger + 'Intermediate';
  SIDE_PARTS[key + '3'] = finger + 'Distal';
}
SIDE_PARTS.pinky1 = 'LittleProximal';
SIDE_PARTS.pinky2 = 'LittleIntermediate';
SIDE_PARTS.pinky3 = 'LittleDistal';

/** "mixamorig:LeftArm" / "mixamorigLeftArm" / "L_Upperarm" -> VRM humanoid bone name, or null. */
export function humanBoneFromName(rawName) {
  if (!rawName) return null;
  let name = rawName.replace(/^.*[:|]/, '').replace(/^mixamorig\d*_?/i, '');
  let side = null;
  let part = name;
  let m;
  if ((m = /^([LRC])_(.+)$/.exec(name))) {
    side = m[1] === 'C' ? null : m[1];
    part = m[2];
  } else if ((m = /^(left|right)[_ ]?(.+)$/i.exec(name))) {
    side = m[1][0].toUpperCase();
    part = m[2];
  } else if ((m = /^(.+)[._]([LR])$/.exec(name))) {
    side = m[2];
    part = m[1];
  }
  part = part.toLowerCase().replace(/[^a-z0-9]/g, '');
  if (part.startsWith('hand') && part.length > 4) part = part.slice(4); // Mixamo "HandThumb1"
  if (side) {
    const suffix = SIDE_PARTS[part];
    return suffix ? (side === 'L' ? 'left' : 'right') + suffix : null;
  }
  return CENTER_PARTS[part] ?? null;
}

const LIMB_NEXT = {};
for (const side of ['left', 'right']) {
  LIMB_NEXT[side + 'UpperArm'] = side + 'LowerArm';
  LIMB_NEXT[side + 'LowerArm'] = side + 'Hand';
  LIMB_NEXT[side + 'UpperLeg'] = side + 'LowerLeg';
  LIMB_NEXT[side + 'LowerLeg'] = side + 'Foot';
  LIMB_NEXT[side + 'Foot'] = side + 'Toes';
}
const isFinger = (hb) => /(Thumb|Index|Middle|Ring|Little)/.test(hb);
const smoothstep = (x) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };

/**
 * @param gltf    a loaded mascot GLB ({scene, animations})
 * @param vrm     the VRM (vrm.scene at identity)
 * @param opts    { names: clip names wanted, loops: names that repeat, fps, armDrop: degrees the upper arms are
 *                brought in towards the body (the plush mascots carry theirs wide) }
 * @returns {{ clips: Object<string, THREE.AnimationClip>, walkSpeed: number, info: object }}
 *          walkSpeed is how fast the walk clip's planted foot slides back, in the VRM's own units per second.
 */
export function retargetClips(gltf, vrm, { parents, names, loops = ['idle', 'walk', 'dance', 'sit'], fps = 30, armDrop = 0 } = {}) {
  const src = gltf.scene;
  const humanoid = vrm.humanoid;
  let skeleton = null;
  if (gltf.skeleton) skeleton = gltf.skeleton;
  else src.traverse((o) => { if (!skeleton && o.isSkinnedMesh) skeleton = o.skeleton; });
  if (!skeleton) throw new Error('motion source has no skinned mesh');

  // ---- match bones
  const srcBones = {};
  for (const bone of skeleton.bones) {
    const hb = humanBoneFromName(bone.name);
    if (hb && !srcBones[hb]) srcBones[hb] = bone;
  }
  const bones = Object.keys(srcBones).filter((hb) => humanoid.getNormalizedBoneNode(hb) && !isFinger(hb));
  if (!bones.includes('hips')) throw new Error('no hips bone in common');
  const used = new Set(bones);
  const parentOf = {};
  for (const hb of bones) {
    let p = parents[hb];
    while (p && !used.has(p)) p = parents[p];
    parentOf[hb] = p ?? null;
  }
  const depth = (hb) => (parentOf[hb] ? depth(parentOf[hb]) + 1 : 0);
  bones.sort((a, b) => depth(a) - depth(b));

  // ---- reference pose: the bind pose
  src.updateMatrixWorld(true);
  const inv = new THREE.Matrix4();
  skeleton.bones.forEach((bone, i) => {
    bone.matrixWorld.copy(skeleton.boneInverses[i]).invert();
  });
  for (const bone of skeleton.bones) {
    if (bone.parent) bone.matrix.copy(inv.copy(bone.parent.matrixWorld).invert()).multiply(bone.matrixWorld);
    else bone.matrix.copy(bone.matrixWorld);
    bone.matrix.decompose(bone.position, bone.quaternion, bone.scale);
  }
  src.updateMatrixWorld(true);
  const restQInv = {};
  const restPos = {};
  for (const hb of bones) {
    restQInv[hb] = srcBones[hb].getWorldQuaternion(new THREE.Quaternion()).invert();
    restPos[hb] = srcBones[hb].getWorldPosition(new THREE.Vector3());
  }

  const q = new THREE.Quaternion();
  const v = new THREE.Vector3();

  // which way is her left / up / forward in the file's space
  const pair = ['UpperLeg', 'UpperArm', 'Shoulder'].find((s) => restPos['left' + s] && restPos['right' + s]);
  const topBone = ['head', 'neck', 'upperChest', 'chest', 'spine'].find((b) => restPos[b]);
  const left = new THREE.Vector3(1, 0, 0);
  const up = new THREE.Vector3(0, 1, 0);
  if (pair) left.subVectors(restPos['left' + pair], restPos['right' + pair]);
  if (topBone) {
    const guess = new THREE.Vector3().subVectors(restPos[topBone], restPos.hips).normalize();
    if (guess.y < 0.9) up.copy(guess);
  }
  left.addScaledVector(up, -left.dot(up)).normalize();
  const forward = new THREE.Vector3().crossVectors(left, up).normalize();
  const toVrm = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(left, up, forward)).invert();
  const toVrmInv = toVrm.clone().invert();

  // ---- avatar rest measurements (normalized rig: T-pose, +Y up, +Z forward)
  humanoid.resetNormalizedPose();
  vrm.scene.updateMatrixWorld(true);
  const node = Object.fromEntries(bones.map((hb) => [hb, humanoid.getNormalizedBoneNode(hb)]));
  const worldY = (n) => n.getWorldPosition(new THREE.Vector3()).y;
  const hipsRest = node.hips.position.clone();
  const vrmPos = Object.fromEntries(bones.map((hb) => [hb, node.hips.parent.worldToLocal(node[hb].getWorldPosition(new THREE.Vector3()))]));

  let scale = 1;
  {
    let vrmLeg = 0;
    let srcLeg = 0;
    for (const side of ['left', 'right']) {
      const chain = [side + 'UpperLeg', side + 'LowerLeg', side + 'Foot'];
      if (!chain.every((b) => used.has(b))) continue;
      for (let k = 0; k < 2; k++) {
        vrmLeg += vrmPos[chain[k]].distanceTo(vrmPos[chain[k + 1]]);
        srcLeg += restPos[chain[k]].distanceTo(restPos[chain[k + 1]]);
      }
    }
    if (vrmLeg > 1e-4 && srcLeg > 1e-4) scale = vrmLeg / srcLeg;
  }
  const contactBones = ['leftFoot', 'rightFoot', 'leftToes', 'rightToes'].filter((b) => used.has(b));
  const contactRestY = Object.fromEntries(contactBones.map((b) => [b, worldY(node[b])]));

  // ---- how far each avatar bone is from its T-pose in the reference pose
  const refDelta = Object.fromEntries(bones.map((hb) => [hb, new THREE.Quaternion()]));
  {
    const srcDir = (a, b) => new THREE.Vector3().subVectors(restPos[b], restPos[a]).applyQuaternion(toVrm);
    const vrmDir = (a, b) => new THREE.Vector3().subVectors(vrmPos[b], vrmPos[a]);
    const frame = (upward, leftward) => {
      const y = upward.normalize();
      const x = leftward.addScaledVector(y, -leftward.dot(y)).normalize();
      return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, new THREE.Vector3().crossVectors(x, y)));
    };
    const top = ['neck', 'upperChest', 'chest', 'head', 'spine'].find((b) => used.has(b));
    if (top && used.has('leftUpperLeg') && used.has('rightUpperLeg')) {
      refDelta.hips.copy(frame(srcDir('hips', top), srcDir('rightUpperLeg', 'leftUpperLeg')))
        .multiply(frame(vrmDir('hips', top), vrmDir('rightUpperLeg', 'leftUpperLeg')).invert());
    }
    for (const hb of bones) {
      if (hb === 'hips') continue;
      const base = parentOf[hb] ? refDelta[parentOf[hb]] : refDelta.hips;
      refDelta[hb].copy(base);
      const next = LIMB_NEXT[hb];
      if (!next || !used.has(next)) continue;
      const from = vrmDir(hb, next).applyQuaternion(base);
      const to = srcDir(hb, next);
      if (from.length() < 1e-5 || to.length() < 1e-5) continue;
      refDelta[hb].premultiply(q.setFromUnitVectors(from.normalize(), to.normalize()));
    }
  }

  // arms closer to the body: a turn about her forward axis, strongest while the arm hangs
  const drop = THREE.MathUtils.degToRad(armDrop);
  const armAxis = new THREE.Vector3(0, 0, 1);
  const armQ = new THREE.Quaternion();
  const armDir = new THREE.Vector3();

  const out = {};
  const info = { scale: +scale.toFixed(4), bones: bones.length, clips: {} };
  let walkSpeed = 0;

  for (const srcClip of gltf.animations || []) {
    const name = srcClip.name.split('|').pop().toLowerCase().replace(/[\s_.-]?\d+$/, '');
    if ((names && !names.includes(name)) || out[name]) continue;
    const bindings = [];
    for (const track of srcClip.tracks) {
      const parsed = THREE.PropertyBinding.parseTrackName(track.name);
      const target = THREE.PropertyBinding.findNode(src, parsed.nodeName);
      if (!target || !['quaternion', 'position', 'scale'].includes(parsed.propertyName)) continue;
      bindings.push({ target, prop: parsed.propertyName, interpolant: track.createInterpolant() });
    }
    const evaluate = (t) => {
      for (const b of bindings) b.target[b.prop].fromArray(b.interpolant.evaluate(t));
      src.updateMatrixWorld(true);
    };
    const duration = srcClip.duration;
    const frameCount = Math.max(2, Math.round(duration * fps) + 1);
    const times = new Float32Array(frameCount);
    const rot = Object.fromEntries(bones.map((hb) => [hb, new Float32Array(frameCount * 4)]));
    const hipsPos = new Float32Array(frameCount * 3);
    const srcHeight = Object.fromEntries(contactBones.map((b) => [b, new Float32Array(frameCount)]));
    const vrmLow = new Float32Array(frameCount);
    const worldDelta = Object.fromEntries(bones.map((hb) => [hb, new THREE.Quaternion()]));

    for (let i = 0; i < frameCount; i++) {
      times[i] = i / fps;
      evaluate(Math.min(i / fps, duration));
      for (const hb of bones) {
        srcBones[hb].getWorldQuaternion(q).multiply(restQInv[hb]);
        worldDelta[hb].copy(toVrm).multiply(q).multiply(toVrmInv).multiply(refDelta[hb]);
        if (drop && /UpperArm$/.test(hb)) {
          const next = hb.replace('UpperArm', 'LowerArm');
          armDir.subVectors(vrmPos[next] || v.set(hb[0] === 'l' ? 1 : -1, 0, 0).add(vrmPos[hb]), vrmPos[hb]).normalize().applyQuaternion(worldDelta[hb]);
          // hanging: full; raised to the side or overhead: none
          const hang = THREE.MathUtils.clamp((-armDir.y - 0.2) / 0.6, 0, 1);
          const sideways = Math.abs(armDir.x);
          const amount = Math.min(drop, Math.asin(Math.min(1, sideways))) * hang;
          armQ.setFromAxisAngle(armAxis, (hb[0] === 'l' ? -1 : 1) * amount);
          worldDelta[hb].premultiply(armQ);
        }
        const local = parentOf[hb] ? q.copy(worldDelta[parentOf[hb]]).invert().multiply(worldDelta[hb]) : q.copy(worldDelta[hb]);
        local.normalize().toArray(rot[hb], i * 4);
        node[hb].quaternion.copy(local);
      }
      srcBones.hips.getWorldPosition(v).sub(restPos.hips).applyQuaternion(toVrm).multiplyScalar(scale).add(hipsRest);
      v.toArray(hipsPos, i * 3);
      node.hips.position.copy(v);
      if (contactBones.length) {
        let low = Infinity;
        node.hips.updateWorldMatrix(true, true);
        for (const b of contactBones) {
          srcHeight[b][i] = srcBones[b].getWorldPosition(v).dot(up);
          low = Math.min(low, worldY(node[b]) - contactRestY[b]);
        }
        vrmLow[i] = low;
      }
    }

    // standing height of each contact bone in the source: the height it keeps returning to
    for (const kind of ['Foot', 'Toes']) {
      const sides = ['left' + kind, 'right' + kind].filter((b) => used.has(b));
      let standing = Infinity;
      for (const b of sides) standing = Math.min(standing, Float32Array.from(srcHeight[b]).sort()[Math.floor(frameCount * 0.02)]);
      for (const b of sides) srcHeight[b].base = standing;
    }
    // keep the lowest foot where the source has it
    const correction = new Float32Array(frameCount);
    for (let i = 0; i < frameCount; i++) {
      let low = Infinity;
      for (const b of contactBones) low = Math.min(low, srcHeight[b][i] - srcHeight[b].base);
      correction[i] = contactBones.length ? low * scale - vrmLow[i] : 0;
    }
    for (let i = 0; i < frameCount; i++) {
      let sum = 0;
      let n = 0;
      for (let k = Math.max(0, i - 3); k <= Math.min(frameCount - 1, i + 3); k++) { sum += correction[k]; n++; }
      hipsPos[i * 3 + 1] += sum / n;
    }
    // no root motion: a steady drift is taken out, an in-place sway stays
    for (const a of [0, 2]) {
      const d = hipsPos[(frameCount - 1) * 3 + a] - hipsPos[a];
      if (Math.abs(d) < hipsRest.y * 0.15) continue;
      for (let i = 0; i < frameCount; i++) hipsPos[i * 3 + a] -= (d * i) / (frameCount - 1);
    }

    // ease the tail into the first frame
    const loop = loops.includes(name);
    const blendFrames = Math.min(Math.round((loop ? 0.5 : 0.2) * fps), Math.floor(frameCount / 4));
    const q0 = new THREE.Quaternion();
    for (let k = 0; k < blendFrames; k++) {
      const i = frameCount - blendFrames + k;
      const w = smoothstep((k + 1) / blendFrames);
      for (const hb of bones) {
        q0.fromArray(rot[hb], 0);
        q.fromArray(rot[hb], i * 4).slerp(q0, w).toArray(rot[hb], i * 4);
      }
      for (let a = 0; a < 3; a++) hipsPos[i * 3 + a] += (hipsPos[a] - hipsPos[i * 3 + a]) * w;
    }

    if (name === 'walk') {
      // how fast the planted foot slides back under her: the speed at which the walk does not skate
      const feet = ['leftFoot', 'rightFoot'].filter((b) => used.has(b));
      if (feet.length === 2) {
        const pos = feet.map(() => new Float32Array(frameCount * 3));
        for (let i = 0; i < frameCount; i++) {
          for (const hb of bones) node[hb].quaternion.fromArray(rot[hb], i * 4);
          node.hips.position.fromArray(hipsPos, i * 3);
          node.hips.updateWorldMatrix(true, true);
          feet.forEach((b, f) => node[b].getWorldPosition(v).toArray(pos[f], i * 3));
        }
        let sum = 0;
        let n = 0;
        for (let i = 0; i + 1 < frameCount; i++) {
          const f = pos[0][i * 3 + 1] <= pos[1][i * 3 + 1] ? 0 : 1;
          const g = pos[0][i * 3 + 4] <= pos[1][i * 3 + 4] ? 0 : 1;
          if (f !== g) continue;
          sum += -(pos[f][i * 3 + 5] - pos[f][i * 3 + 2]) * fps;
          n++;
        }
        if (n) walkSpeed = sum / n;
      }
    }

    const tracks = [];
    for (const hb of bones) {
      const values = rot[hb];
      for (let i = 1; i < frameCount; i++) { // neighbouring keys in the same hemisphere
        const a = (i - 1) * 4;
        const b = i * 4;
        if (values[a] * values[b] + values[a + 1] * values[b + 1] + values[a + 2] * values[b + 2] + values[a + 3] * values[b + 3] < 0) {
          values[b] *= -1; values[b + 1] *= -1; values[b + 2] *= -1; values[b + 3] *= -1;
        }
      }
      tracks.push(new THREE.QuaternionKeyframeTrack(`${node[hb].uuid}.quaternion`, times, values));
    }
    tracks.push(new THREE.VectorKeyframeTrack(`${node.hips.uuid}.position`, times, hipsPos));
    out[name] = new THREE.AnimationClip(name, (frameCount - 1) / fps, tracks);
    info.clips[name] = +out[name].duration.toFixed(2);
  }
  humanoid.resetNormalizedPose();
  info.walkSpeed = +walkSpeed.toFixed(3);
  return { clips: out, walkSpeed, info };
}

/** Relaxed, slightly curled fingers (the plush mascots have mittens, so their clips carry no finger acting). */
export function curlFingers(humanoid) {
  const fingers = [];
  for (const side of ['left', 'right']) {
    const sign = side === 'left' ? -1 : 1; // curl towards the palm, which faces down in the T-pose
    for (const finger of ['Index', 'Middle', 'Ring', 'Little']) {
      for (const [segment, degrees] of [['Proximal', 20], ['Intermediate', 24], ['Distal', 14]]) {
        const n = humanoid.getNormalizedBoneNode(side + finger + segment);
        if (!n) continue;
        const bend = THREE.MathUtils.degToRad(degrees + (finger === 'Little' ? 6 : finger === 'Index' ? -6 : 0));
        fingers.push({ node: n, q: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), sign * bend) });
      }
    }
    for (const [segment, axis, degrees] of [['Metacarpal', [0, 1, 0], 16], ['Proximal', [0, 1, 0], 10]]) {
      const n = humanoid.getNormalizedBoneNode(side + 'Thumb' + segment);
      if (n) fingers.push({ node: n, q: new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(...axis), -sign * THREE.MathUtils.degToRad(degrees)) });
    }
  }
  for (const f of fingers) f.node.quaternion.copy(f.q);
}

// ------------------------------------------------------------------ as plain data, and back

const treeOf = (nodes) => {
  const at = new Map(nodes.map((n, i) => [n, i]));
  return nodes.map((n) => ({ name: n.name, uuid: n.uuid, parent: at.get(n.parent) ?? -1, bone: !!n.isBone, trs: [...n.position.toArray(), ...n.quaternion.toArray(), ...n.scale.toArray()] }));
};
const grow = (tree) => {
  const nodes = tree.map((t) => {
    const n = t.bone ? new THREE.Bone() : new THREE.Object3D();
    n.name = t.name; n.uuid = t.uuid;
    n.position.fromArray(t.trs, 0); n.quaternion.fromArray(t.trs, 3); n.scale.fromArray(t.trs, 7);
    return n;
  });
  tree.forEach((t, i) => { if (t.parent >= 0) nodes[t.parent].add(nodes[i]); });
  nodes[0].updateMatrixWorld(true);
  return nodes;
};

function writeSource(gltf, names) {
  const nodes = [];
  let skeleton = null;
  gltf.scene.traverse((o) => { nodes.push(o); if (!skeleton && o.isSkinnedMesh) skeleton = o.skeleton; });
  if (!skeleton) throw new Error('motion source has no skinned mesh');
  const at = new Map(nodes.map((n, i) => [n, i]));
  return {
    tree: treeOf(nodes), bones: skeleton.bones.map((b) => at.get(b)), inverses: skeleton.boneInverses.map((m) => m.toArray()),
    clips: (gltf.animations || []).map((c) => ({ name: c.name, duration: c.duration, tracks: c.tracks.map((t) => ({ name: t.name, type: t.ValueTypeName, times: t.times, values: t.values })) }))
      .filter((c) => names.some((n) => c.name.toLowerCase().includes(n))),
  };
}

function writeRig(vrm) {
  const { humanoid, scene } = vrm, human = {}, nodes = [];
  const root = humanoid.getNormalizedBoneNode('hips').parent;
  for (let n = root; n; n = n === scene ? null : n.parent) nodes.unshift(n);
  root.traverse((o) => { if (o !== root) nodes.push(o); });
  const at = new Map(nodes.map((n, i) => [n, i]));
  for (const hb of Object.keys(humanoid.humanBones)) { const i = at.get(humanoid.getNormalizedBoneNode(hb)); if (i !== undefined) human[hb] = i; }
  return { tree: treeOf(nodes), human };
}

const TRACK = { quaternion: THREE.QuaternionKeyframeTrack, vector: THREE.VectorKeyframeTrack };
const trackOf = (t) => new (TRACK[t.type] || THREE.NumberKeyframeTrack)(t.name, t.times, t.values);

/** The worker's side of fitClips(). */
export function retargetPlain(source, rig, opts) {
  const nodes = grow(source.tree);
  const gltf = {
    scene: nodes[0], skeleton: { bones: source.bones.map((i) => nodes[i]), boneInverses: source.inverses.map((m) => new THREE.Matrix4().fromArray(m)) },
    animations: source.clips.map((c) => new THREE.AnimationClip(c.name, c.duration, c.tracks.map(trackOf))),
  };
  const hers = grow(rig.tree);
  const reset = () => hers.forEach((n, i) => { const t = rig.tree[i].trs; n.position.fromArray(t, 0); n.quaternion.fromArray(t, 3); n.scale.fromArray(t, 7); });
  const r = retargetClips(gltf, { scene: hers[0], humanoid: { getNormalizedBoneNode: (hb) => hers[rig.human[hb]] || null, resetNormalizedPose: reset } }, opts);
  for (const [name, c] of Object.entries(r.clips)) r.clips[name] = { name, duration: c.duration, tracks: c.tracks.map((t) => ({ name: t.name, type: t.ValueTypeName, times: t.times, values: t.values })) };
  return r;
}

const sent = new Set();
/** retargetClips() in the back room. key: what the motion file is called (it is sent there once). */
export async function fitClips(gltf, vrm, opts, key) {
  vrm.humanoid.resetNormalizedPose();
  let r;
  try {
    const source = sent.has(key) ? null : writeSource(gltf, opts.names);
    sent.add(key);
    r = await job('retarget', { key, source, rig: writeRig(vrm), opts });
    for (const [name, c] of Object.entries(r.clips)) r.clips[name] = new THREE.AnimationClip(c.name, c.duration, c.tracks.map(trackOf));
  } catch (e) {
    sent.delete(key);
    r = retargetClips(gltf, vrm, opts);
  }
  curlFingers(vrm.humanoid);
  return r;
}
