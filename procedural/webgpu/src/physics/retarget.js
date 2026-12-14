// Poses a game skeleton from the 15 simulated bodies of a MimicKit humanoid (physics/assets/<kind>/<kind>.xml).
//
// Input, per character and frame: a Float32Array with 7 floats per body (position xyz, quaternion xyzw) in
// BODIES order, already in the game frame (Y-up, metres). A body's quaternion is identity in the MJCF zero
// pose: a T-pose facing +X (the body's left is -Z), arms out along the sides, legs straight, feet flat.
//
// Method: rotation retargeting. At bind time every driven bone gets a constant C so that
//   bone world rotation = body rotation * C,
// where C maps the body in a reference pose onto the bone in the skeleton's bind pose. The reference pose is
// the MJCF zero pose turned to face +Z (game models face +Z at yaw 0), with each limb body swung onto the
// direction its bone has in the bind pose (T-pose arms onto A-pose arms, a splayed leg onto its thigh), so
// the rest poses need not agree. Bones without a body of their own: the spine segments share the pelvis to
// torso turn, the neck takes half of the head's turn, clavicles ride the torso, and twist, share, toe and
// in-between bones keep their bind pose under their parent. Fingers, eyes and spring bones are left alone.
//
// The hips go where the pelvis is, its height above `ground` scaled by `scale` (the game skeleton's hip
// height over the MJCF root height), so the feet meet the ground whatever the proportions.
//
// Posture. The trained controllers hold the neck flexed 15-19 degrees down from the torso at all times and lean
// the torso 6-12 degrees further forward when they walk, so a straight copy looks at the ground. Two visual
// corrections, both about the character's own left-right axis: a constant upward pitch split between the
// neck and the head (KINDS neckLift), and a share (SPINE_SHARE) of the torso lean beyond the standing lean
// taken back on the chest bones (carried by the neck, head and clavicles, not by the arms). Both fade out over
// 0.3 s while the character is down or getting up, or its torso is tipped more than 35 degrees, so falls and
// get-ups stay as simulated.
// `weight` cross-fades between the pose already on the skeleton (the clips) and the physics pose; `upper`
// (upperTo()) hands the spine, neck, head and arms back to the clips on top of that, so a gesture can play
// over a simulated pelvis and legs.
//
// Usage:
//   const rig = rigActor(actor, 'mascot');      // people/actor.js GLB mascot; actor.layers.push(rig)
//   const rig = rigVrm(vrmActor, 'mascot');     // people/vrmActor.js: normalized bones, before humanoid.update()
//   const rig = rigGuest(guestBody, 'guest178'); // people/guestBody.js: rig.apply() after body.update(dt)
//   rig.set(data, offset); rig.fadeTo(1, 0.3); ... rig.apply(dt) each frame.
import * as THREE from 'three';

export const BODIES = [
  'pelvis', 'torso', 'head',
  'right_upper_arm', 'right_lower_arm', 'right_hand', 'left_upper_arm', 'left_lower_arm', 'left_hand',
  'right_thigh', 'right_shin', 'right_foot', 'left_thigh', 'left_shin', 'left_foot',
];
export const STRIDE = 7;
const B = Object.fromEntries(BODIES.map((n, i) => [n, i]));

// standing height of the pelvis body origin (the hip joints) in each trained body, metres
// standLean: the torso's forward lean when standing (degrees, measured on the stand clips); neckLift: the
// upward pitch given back to the neck and head (degrees)
export const KINDS = {
  mascot: { rootHeight: 1.14, standLean: 2.1, neckLift: 18 },
  guest178: { rootHeight: 0.9739, standLean: 1.7, neckLift: 19 },
};
const DEG = Math.PI / 180;
const SPINE_SHARE = 0.8;          // of the walking lean beyond standLean taken back on the chest
const SPINE_MAX = 12 * DEG;
const UPRIGHT_COS = Math.cos(35 * DEG); // torso tipped further than this: no corrections
const FIX_FADE = 0.3;             // seconds

// which way a limb body points in the MJCF zero pose, game frame (character facing +X, its left is -Z)
const LIMB_DIR = {
  right_upper_arm: [0, 0, 1], right_lower_arm: [0, 0, 1],
  left_upper_arm: [0, 0, -1], left_lower_arm: [0, 0, -1],
  right_thigh: [0, -1, 0], right_shin: [0, -1, 0], left_thigh: [0, -1, 0], left_shin: [0, -1, 0],
};

// game skeletons, by role (VRM humanoid names): mixamo-like (five of the mascots, the guest figure) and the
// AccuRig / CC style one (the valkyrie: Hip, Waist, L_Upperarm, twist and share bones)
const SIDES = [['left', 'Left', 'L_'], ['right', 'Right', 'R_']];
export const MIXAMO = { hips: 'Hips', spine: 'Spine', chest: 'Spine1', upperChest: 'Spine2', neck: 'Neck', head: 'Head' };
export const CC = { hips: 'Hip', spine: 'Waist', chest: 'Spine01', upperChest: 'Spine02', neck: 'NeckTwist01', head: 'Head' };
for (const [s, mix, cc] of SIDES) {
  Object.assign(MIXAMO, {
    [`${s}Shoulder`]: `${mix}Shoulder`, [`${s}UpperArm`]: `${mix}Arm`, [`${s}LowerArm`]: `${mix}ForeArm`, [`${s}Hand`]: `${mix}Hand`,
    [`${s}UpperLeg`]: `${mix}UpLeg`, [`${s}LowerLeg`]: `${mix}Leg`, [`${s}Foot`]: `${mix}Foot`, [`${s}Toes`]: `${mix}ToeBase`,
  });
  Object.assign(CC, {
    [`${s}Shoulder`]: `${cc}Clavicle`, [`${s}UpperArm`]: `${cc}Upperarm`, [`${s}LowerArm`]: `${cc}Forearm`, [`${s}Hand`]: `${cc}Hand`,
    [`${s}UpperLeg`]: `${cc}Thigh`, [`${s}LowerLeg`]: `${cc}Calf`, [`${s}Foot`]: `${cc}Foot`, [`${s}Toes`]: `${cc}ToeBase`,
  });
}
export const HUMANOID = Object.keys(MIXAMO);

// role -> [body, swing towards this role's bone (or the role whose swing it borrows), borrow]
const LIMBS = {};
for (const [s] of SIDES) {
  const side = s === 'left' ? 'left_' : 'right_';
  Object.assign(LIMBS, {
    [`${s}UpperArm`]: [`${side}upper_arm`, `${s}LowerArm`],
    [`${s}LowerArm`]: [`${side}lower_arm`, `${s}Hand`],
    [`${s}Hand`]: [`${side}hand`, `${s}LowerArm`, true],
    [`${s}UpperLeg`]: [`${side}thigh`, `${s}LowerLeg`],
    [`${s}LowerLeg`]: [`${side}shin`, `${s}Foot`],
    [`${s}Foot`]: [`${side}foot`, null],
    [`${s}Shoulder`]: ['torso', null],
  });
}

const BODY = 0, MIX = 1, REST = 2;
const EXTRA = /twist|share/i;
const FACE = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -Math.PI / 2); // +X facing -> +Z

const _q = new THREE.Quaternion();
const _qi = new THREE.Quaternion();
const _pq = new THREE.Quaternion();
const _armT = new THREE.Quaternion(), _armU = new THREE.Quaternion(), _armL = new THREE.Quaternion();
const _v = new THREE.Vector3();
const _w = new THREE.Vector3();
const _s = new THREE.Vector3();
const _m = new THREE.Matrix4();
const _fwd = new THREE.Vector3();
const _left = new THREE.Vector3();
const _up = new THREE.Vector3();
const _fixT = new THREE.Quaternion();

/** Bones of `root` by role, from a name table (MIXAMO, CC); a "mixamorig" or "prefix:" prefix is ignored. */
export function findRoles(root, table) {
  const byName = new Map();
  root.traverse((o) => {
    if (!o.isBone) return;
    // GLTFLoader drops the ':' of "mixamorig:Hips"
    const n = o.name.slice(o.name.lastIndexOf(':') + 1).replace(/^mixamorig\d*_?/, '');
    if (!byName.has(n)) byName.set(n, o);
  });
  const roles = {};
  for (const [role, name] of Object.entries(table)) if (byName.has(name)) roles[role] = byName.get(name);
  return roles;
}

/** Bind-pose world matrices of every skinned bone under `root` (from the inverse bind matrices). */
export function skinRest(root) {
  const rest = new Map();
  // from the top: whoever was moved since the last frame drawn would be measured from the wrong floor, and sink through it
  root.updateWorldMatrix(true, false);
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    const sk = o.skeleton;
    sk.bones.forEach((bone, i) => {
      if (rest.has(bone) || !sk.boneInverses[i]) return;
      // bindMatrixInverse follows matrixWorld every frame ("attached" mode): use the bind-time bindMatrix
      const m = new THREE.Matrix4().copy(o.bindMatrix).invert().premultiply(o.matrixWorld);
      rest.set(bone, m.multiply(_m.copy(sk.boneInverses[i]).invert()));
    });
  });
  return rest;
}

/** Game yaw (forward = (sin yaw, 0, cos yaw)) of the pelvis of one character's bodies. */
export function heading(data, offset = 0) {
  _q.fromArray(data, offset + 3);
  _v.set(1, 0, 0).applyQuaternion(_q);
  return Math.atan2(_v.x, _v.z);
}

export class PhysRig {
  /**
   * root: the character's frame (+Z forward, feet at y = 0); roles: role -> bone (see HUMANOID);
   * restOf(bone) -> { q, p } world bind rotation and position, or null to take the bone's current local.
   */
  constructor(root, roles, restOf, kind = 'mascot') {
    if (!roles.hips || !roles.leftUpperLeg || !roles.rightUpperLeg) throw new Error('retarget: no hips or legs');
    this.root = root;
    this.kind = kind;
    this.roles = roles;
    this.weight = 0;
    this.target = 0;
    this.rate = 0;
    this.ground = 0;
    this.data = null;
    this.offset = 0;
    this.flags = -1;
    this.runs = 0;          // apply() calls, so a caller can tell a rig nobody is posing
    this.upper = 0;         // share of the upper body given back to the clips
    this.upperTarget = 0;
    this.upperRate = 0;
    this.fix = 1;           // weight of the posture corrections (eased)
    this.Q = BODIES.map(() => new THREE.Quaternion());
    this.applied = false;

    root.updateMatrixWorld(true);
    const kInv = new THREE.Matrix4().copy(root.matrixWorld).invert();
    const kq = new THREE.Quaternion();
    root.matrixWorld.decompose(_v, kq, _s);
    const kqInv = kq.clone().invert();
    // bind pose in the character frame
    const restQ = new Map();
    const restP = new Map();
    const rest = (bone) => {
      if (!restQ.has(bone)) {
        const r = restOf(bone);
        if (r) {
          restQ.set(bone, r.q.clone().premultiply(kqInv));
          restP.set(bone, r.p.clone().applyMatrix4(kInv));
        } else {
          // no bind information: its current local under the parent's bind rotation
          const pq = bone.parent && bone.parent !== this.hipsParent ? rest(bone.parent).q : bone.parent.getWorldQuaternion(new THREE.Quaternion()).premultiply(kqInv);
          restQ.set(bone, pq.clone().multiply(bone.quaternion));
          restP.set(bone, bone.getWorldPosition(new THREE.Vector3()).applyMatrix4(kInv));
        }
      }
      return { q: restQ.get(bone), p: restP.get(bone) };
    };

    const hips = roles.hips;
    this.hips = hips;
    this.hipsParent = hips.parent;
    const driven = new Map(); // bone -> spec
    const spineChain = ['spine', 'chest', 'upperChest'].filter((r) => roles[r]);
    for (const [role, bone] of Object.entries(roles)) {
      let spec;
      if (role === 'hips') spec = { type: BODY, a: B.pelvis };
      else if (role === 'head') spec = { type: BODY, a: B.head };
      else if (role === 'neck') spec = { type: MIX, a: B.torso, b: B.head, t: 0.5 };
      else if (spineChain.includes(role)) spec = { type: MIX, a: B.pelvis, b: B.torso, t: (spineChain.indexOf(role) + 1) / spineChain.length };
      else if (LIMBS[role]) {
        const [body, toward, borrow] = LIMBS[role];
        spec = { type: BODY, a: B[body], toward, borrow };
      } else if (/Toes$/.test(role)) spec = { type: REST };
      else continue;
      spec.role = role;
      driven.set(bone, spec);
    }
    // bones between driven ones (CC Pelvis, NeckTwist02) keep their bind pose; so do twist and share bones
    for (const bone of [...driven.keys()]) {
      if (bone === hips) continue;
      const path = [];
      let n = bone.parent;
      while (n && !driven.has(n) && n !== this.hipsParent) { path.push(n); n = n.parent; }
      if (!n || n === this.hipsParent) { driven.delete(bone); continue; } // not under the hips
      for (const p of path) driven.set(p, { type: REST });
    }
    for (let grew = true; grew;) {
      grew = false;
      for (const bone of [...driven.keys()]) {
        for (const c of bone.children) {
          if (c.isBone && !driven.has(c) && EXTRA.test(c.name)) { driven.set(c, { type: REST }); grew = true; }
        }
      }
    }

    const depth = (o) => { let d = 0; while (o && o !== this.hipsParent) { o = o.parent; d++; } return d; };
    const list = [...driven.entries()].sort((a, b) => depth(a[0]) - depth(b[0]));
    const index = new Map(list.map(([bone], i) => [bone, i]));

    // reference pose of each body in the character frame: facing +Z, limbs swung onto the bind pose
    const swing = (role) => {
      const [body, toward] = LIMBS[role] || [];
      const child = roles[toward];
      if (!LIMB_DIR[body] || !child) return new THREE.Quaternion();
      const from = new THREE.Vector3().fromArray(LIMB_DIR[body]).applyQuaternion(FACE);
      const to = rest(child).p.clone().sub(rest(roles[role]).p).normalize();
      return new THREE.Quaternion().setFromUnitVectors(from, to);
    };

    this.entries = list.map(([bone, spec]) => {
      const parent = index.has(bone.parent) ? index.get(bone.parent) : -1;
      const e = { bone, type: spec.type, a: spec.a ?? 0, b: spec.b ?? 0, t: spec.t ?? 0, parent, C: new THREE.Quaternion(), rest: new THREE.Quaternion(), W: new THREE.Quaternion(), saved: new THREE.Quaternion(), role: spec.role };
      const r = rest(bone);
      if (spec.type === REST) {
        const pq = parent >= 0 ? rest(list[parent][0]).q : bone.parent.getWorldQuaternion(new THREE.Quaternion()).premultiply(kqInv);
        e.rest.copy(pq).invert().multiply(r.q);
      } else {
        const ref = spec.type === BODY && LIMBS[spec.role] ? swing(spec.borrow ? spec.toward : spec.role).multiply(FACE) : FACE.clone();
        e.C.copy(ref).invert().multiply(r.q);
      }
      return e;
    });

    // posture corrections: the share of the spine and neck lift each bone posed from the bodies carries (its
    // own share plus its corrected ancestors'); bones kept at rest under a parent inherit it by themselves
    const lifted = spineChain.slice(-2);
    const own = (role) => {
      if (lifted.includes(role)) return [1 / lifted.length, 0];
      if (role === 'neck') return [0, 0.5];
      if (role === 'head') return [0, roles.neck ? 0.5 : 1];
      return [0, 0];
    };
    // the upper body: the spine bone and everything under it
    for (const e of this.entries) e.upper = e.role === 'spine' || (e.parent >= 0 && this.entries[e.parent].upper);
    for (const e of this.entries) {
      e.fs = 0; e.fn = 0;
      if (e.type === REST || /(Upper|Lower)(Arm|Leg)$|Hand$|Foot$/.test(e.role)) continue;
      for (let n = e; n; n = n.parent >= 0 ? this.entries[n.parent] : null) {
        const [s, k] = own(n.role);
        e.fs += s; e.fn += k;
        if (n !== e && /(Upper|Lower)(Arm|Leg)$|Hand$|Foot$/.test(n.role)) break;
      }
    }
    this.standLean = KINDS[kind].standLean * DEG;
    this.neckLift = KINDS[kind].neckLift * DEG;

    // hips: where the hip joints' midpoint is (the pelvis body origin), plus the bind offset to the hips bone
    const mid = rest(roles.leftUpperLeg).p.clone().add(rest(roles.rightUpperLeg).p).multiplyScalar(0.5);
    this.hipHeight = mid.y;
    this.scale = mid.y / KINDS[kind].rootHeight;
    this.hipsOffset = rest(hips).p.clone().sub(mid).applyQuaternion(FACE.clone().invert());
    this.hipsSaved = new THREE.Vector3();

    // the other way (readPose): each body's rotation from the bone posed from it, its position from the bone
    // at its joint
    const top = this.entries.filter((e) => e.type === MIX && e.b === B.torso && e.t === 1)[0];
    this.from = BODIES.map((name, i) => {
      const e = (i === B.torso && top) || this.entries.find((x) => x.type === BODY && x.a === i);
      if (!e) throw new Error(`retarget: no bone for ${name}`);
      return { bone: e.bone, Cinv: e.C.clone().invert() };
    });
    const at = {
      torso: roles.spine || roles.chest, head: roles.neck || roles.head,
      right_upper_arm: roles.rightUpperArm, right_lower_arm: roles.rightLowerArm, right_hand: roles.rightHand,
      left_upper_arm: roles.leftUpperArm, left_lower_arm: roles.leftLowerArm, left_hand: roles.leftHand,
      right_thigh: roles.rightUpperLeg, right_shin: roles.rightLowerLeg, right_foot: roles.rightFoot,
      left_thigh: roles.leftUpperLeg, left_shin: roles.leftLowerLeg, left_foot: roles.leftFoot,
    };
    this.joints = BODIES.map((name) => at[name] || null);
  }

  /**
   * The bodies' poses (game frame, world) the skeleton shows now, as 13 floats per body from `stride` apart:
   * position 3 and quaternion 4 (the velocities after them are left to the caller). The pelvis is at the hip
   * joints' midpoint, the other bodies at the joint their bone starts from.
   */
  readPose(out, stride = 13) {
    this.root.updateMatrixWorld(true);
    for (let i = 0; i < 15; i++) {
      const f = this.from[i];
      f.bone.matrixWorld.decompose(_v, _q, _s);
      _q.multiply(f.Cinv);
      const o = i * stride;
      out[o + 3] = _q.x; out[o + 4] = _q.y; out[o + 5] = _q.z; out[o + 6] = _q.w;
      const j = this.joints[i];
      if (j) _v.setFromMatrixPosition(j.matrixWorld);
      else _v.setFromMatrixPosition(this.roles.leftUpperLeg.matrixWorld).add(_w.setFromMatrixPosition(this.roles.rightUpperLeg.matrixWorld)).multiplyScalar(0.5);
      out[o] = _v.x; out[o + 1] = _v.y; out[o + 2] = _v.z;
    }
    return out;
  }

  /**
   * The arms the skeleton shows now as the joint targets of phys.arms(): right shoulder x y z (exponential map,
   * physics frame), right elbow, the left ones after them. Call it on the clip's pose (apply() does, into
   * `armsOut`, while that is set and the upper body is the clips').
   */
  readArms(out) {
    const q = (i, to) => { const f = this.from[i]; f.bone.updateWorldMatrix(true, false); f.bone.matrixWorld.decompose(_v, to, _s); return to.multiply(f.Cinv); };
    const inv = q(B.torso, _armT).invert();
    for (let k = 0; k < 2; k++) {
      const u = q(k ? B.left_upper_arm : B.right_upper_arm, _armU);
      const l = q(k ? B.left_lower_arm : B.right_lower_arm, _armL);
      l.premultiply(_q.copy(u).invert());
      u.premultiply(inv);
      const sg = u.w < 0 ? -1 : 1;
      const s = Math.hypot(u.x, u.y, u.z);
      const a = s > 1e-6 ? (2 * Math.atan2(s, u.w * sg) * sg) / s : 0;
      const o = k * 4;
      out[o] = u.x * a; out[o + 1] = -u.z * a; out[o + 2] = u.y * a;
      // the elbow's hinge is z (physics), y here
      out[o + 3] = 2 * Math.atan2(l.y, Math.abs(l.w)) * (l.w < 0 ? -1 : 1);
    }
    return out;
  }

  /**
   * This character's bodies: `data` (Float32Array, STRIDE floats per body from `offset`), kept by reference.
   * `flags`: index in `data` of the down flag, gettingUp after it (physics.js OFF_DOWN), or -1 for none.
   */
  set(data, offset = 0, flags = -1) {
    this.data = data;
    this.offset = offset;
    this.flags = flags;
  }

  /** Ease `weight` to `to` (0 animation .. 1 physics) over `seconds`, as apply(dt) runs. */
  fadeTo(to, seconds = 0.3) {
    this.target = to;
    this.rate = seconds > 0 ? 1 / seconds : Infinity;
  }

  /** Ease the upper body's share of the clips to `to` (0 physics .. 1 clips) over `seconds`. */
  upperTo(to, seconds = 0.3) {
    this.upperTarget = to;
    this.upperRate = seconds > 0 ? 1 / seconds : Infinity;
  }

  /** Actor layer interface: put back what the last apply() changed. */
  restore() {
    if (!this.applied) return;
    for (const e of this.entries) e.bone.quaternion.copy(e.saved);
    this.hips.position.copy(this.hipsSaved);
    this.applied = false;
  }

  /** Pose the bones from the bodies, blended over the current pose by `weight`. */
  apply(dt = 0) {
    this.runs++;
    if (this.weight !== this.target) {
      const step = dt * this.rate;
      this.weight = this.weight < this.target ? Math.min(this.target, this.weight + step) : Math.max(this.target, this.weight - step);
    }
    if (this.upper !== this.upperTarget) {
      const step = dt * this.upperRate;
      this.upper = this.upper < this.upperTarget ? Math.min(this.upperTarget, this.upper + step) : Math.max(this.upperTarget, this.upper - step);
    }
    const w = this.weight * this.weight * (3 - 2 * this.weight);
    if (w <= 0 || !this.data) return;
    const wu = w * (1 - this.upper * this.upper * (3 - 2 * this.upper));
    if (this.armsOut && this.upperTarget > 0) this.readArms(this.armsOut);
    const d = this.data;
    const o = this.offset;
    const Q = this.Q;
    for (let i = 0; i < 15; i++) {
      const k = o + i * STRIDE + 3;
      Q[i].set(d[k], d[k + 1], d[k + 2], d[k + 3]);
    }
    const hp = this.hipsParent;
    hp.updateWorldMatrix(true, false);
    hp.matrixWorld.decompose(_v, _pq, _s);

    // posture corrections about the character's left (pelvis heading); a positive turn about it pitches down
    _fwd.set(1, 0, 0).applyQuaternion(Q[0]);
    _fwd.y = 0;
    if (_fwd.lengthSq() < 1e-6) _fwd.set(0, 0, 1);
    _fwd.normalize();
    _left.set(_fwd.z, 0, -_fwd.x);
    _up.set(0, 1, 0).applyQuaternion(Q[1]);
    const lean = Math.atan2(_up.x * _fwd.x + _up.z * _fwd.z, _up.y);
    const f = this.flags;
    const fallen = f >= 0 && (d[f] > 0 || d[f + 1] > 0);
    const fixTo = fallen || _up.y < UPRIGHT_COS ? 0 : 1;
    if (this.fix !== fixTo) {
      const step = dt / FIX_FADE;
      this.fix = this.fix < fixTo ? Math.min(fixTo, this.fix + step) : Math.max(fixTo, this.fix - step);
    }
    const fix = this.fix;
    const spineFix = fix * Math.min(SPINE_MAX, Math.max(0, (lean - this.standLean) * SPINE_SHARE));
    const neckFix = fix * this.neckLift;

    const entries = this.entries;
    for (let i = 0; i < entries.length; i++) {
      const e = entries[i];
      const bone = e.bone;
      e.saved.copy(bone.quaternion);
      const pw = e.parent >= 0 ? entries[e.parent].W : _pq;
      if (e.type === REST) {
        e.W.multiplyQuaternions(pw, e.rest);
        _q.copy(e.rest);
      } else {
        if (e.type === BODY) e.W.multiplyQuaternions(Q[e.a], e.C);
        else e.W.slerpQuaternions(Q[e.a], Q[e.b], e.t).multiply(e.C);
        if ((e.fs || e.fn) && fix > 0) {
          _fixT.setFromAxisAngle(_left, -(spineFix * e.fs + neckFix * e.fn));
          e.W.premultiply(_fixT);
        }
        _q.copy(pw).invert().multiply(e.W);
      }
      const we = e.upper ? wu : w;
      if (we >= 1) bone.quaternion.copy(_q);
      else if (we > 0) bone.quaternion.slerp(_q, we);
    }

    // hips: pelvis position with its height scaled, plus the bind offset turned with the pelvis
    const p = o;
    _w.copy(this.hipsOffset).applyQuaternion(Q[0]);
    _w.x += d[p];
    _w.y += this.ground + (d[p + 1] - this.ground) * this.scale;
    _w.z += d[p + 2];
    _w.applyMatrix4(_m.copy(hp.matrixWorld).invert());
    this.hipsSaved.copy(this.hips.position);
    if (w >= 1) this.hips.position.copy(_w);
    else this.hips.position.lerp(_w, w);
    this.applied = true;
  }
}

// ---------------------------------------------------------------- the game's three skeleton types

/** A people/actor.js mascot (GLB): mixamo-like or CC bone names, bind pose from the skin. */
export function rigActor(actor, kind = 'mascot') {
  const model = actor.holder || actor.root;
  let roles = findRoles(model, MIXAMO);
  if (!roles.hips || !roles.leftUpperArm) roles = findRoles(model, CC);
  const rest = skinRest(model);
  return new PhysRig(actor.root, roles, (bone) => {
    const m = rest.get(bone);
    if (!m) return null;
    const r = { q: new THREE.Quaternion(), p: new THREE.Vector3() };
    m.decompose(r.p, r.q, _s);
    return r;
  }, kind);
}

/**
 * A people/vrmActor.js VRM. Drives the normalized humanoid bones (identity in a T-pose, the ones the clips
 * play on); vrm.humanoid.update() carries them onto the raw bones, so apply() goes before that call.
 */
export function rigVrm(vrmActor, kind = 'mascot') {
  const humanoid = vrmActor.vrm.humanoid;
  const roles = {};
  const raw = new Map();
  for (const role of HUMANOID) {
    const node = humanoid.getNormalizedBoneNode(role);
    if (!node) continue;
    roles[role] = node;
    raw.set(node, humanoid.getRawBoneNode(role));
  }
  const rest = skinRest(vrmActor.vrm.scene);
  const normRoot = roles.hips.parent;
  normRoot.updateWorldMatrix(true, false);
  const q0 = normRoot.getWorldQuaternion(new THREE.Quaternion());
  return new PhysRig(vrmActor.root, roles, (node) => {
    const m = rest.get(raw.get(node));
    if (!m) return null;
    const r = { q: q0.clone(), p: new THREE.Vector3() };
    m.decompose(r.p, _q, _s);
    return r;
  }, kind);
}

/** The guest's 17-bone body (people/guestBody.js): bones are bound at rest with identity rotations. */
export function rigGuest(body, kind = 'guest178') {
  const roles = findRoles(body.squash || body.root, MIXAMO);
  const rest = skinRest(body.root);
  return new PhysRig(body.root, roles, (bone) => {
    const m = rest.get(bone);
    if (!m) return null;
    const r = { q: new THREE.Quaternion(), p: new THREE.Vector3() };
    m.decompose(r.p, r.q, _s);
    return r;
  }, kind);
}
