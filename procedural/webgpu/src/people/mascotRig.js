// What a mascot's body does on top of her clips while she has hold of the guest: both arms reach by
// two-bone IK, the spine bends and leans, and she crouches or kneels with her feet left where they were.
// It is an Actor layer ({ restore(), apply(dt) }); holds set the wants, the weights ease.
// A body with fingers (people/vrmActor.js: actor.fingers(side, curl, weight)) has hands that take hold like a
// person's (handle()): the palm lies on the surface of what it holds (rig.body, the guest, set by holds/engine.js),
// the elbow is a hinge, the forearm does the turning over, the wrist bends no further than a wrist does, and where
// that is not enough the arm comes round to suit the hand. The fingers curl round it (arm.curl).
import * as THREE from 'three';
import { aimWorld as aimAt, turnWorld, twoBone } from './ik.js';

const _a = new THREE.Vector3();
const _b = new THREE.Vector3();
const _c = new THREE.Vector3();
const _f = new THREE.Vector3();
const _pole = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _right = new THREE.Vector3();
const _fwd = new THREE.Vector3();
const _el = new THREE.Vector3();
const _e = new THREE.Vector3();
const _w = new THREE.Vector3();
const _tip = new THREE.Vector3();
const _p = new THREE.Vector3();
const _n = new THREE.Vector3();
const _push = new THREE.Vector3();
const _x = new THREE.Vector3();
const _y = new THREE.Vector3();
const _z = new THREE.Vector3();
const _m = new THREE.Matrix4();
const _q2 = new THREE.Quaternion();
const _q3 = new THREE.Quaternion();
const X = new THREE.Vector3(1, 0, 0);
const _shoulder = new THREE.Vector3();
const _spot = new THREE.Vector3();
const _normal = new THREE.Vector3();
const _wrist = new THREE.Vector3();
const _face = new THREE.Vector3();
const wrapPi = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const MITTEN = 0.7; // radians a hand without fingers bends at the wrist
// the guest as her palms find it: bones of people/guestBody.js with the flesh round them (metres). The torso is wider
// than it is deep.
const PARTS = [['hips', 'neck', 0.16, 0.105], ['neck', 'headTop', 0.1], ['hips', 'kneeL', 0.08], ['hips', 'kneeR', 0.08], ['kneeL', 'footL', 0.055], ['kneeR', 'footR', 0.055],
  ['shoulderL', 'elbowL', 0.048], ['shoulderR', 'elbowR', 0.048], ['elbowL', 'handL', 0.036], ['elbowR', 'handR', 0.036]];
const TOUCH = 0.14;    // metres off the surface from which a palm is put on it
const DEG = Math.PI / 180;
// how far a wrist goes: towards the palm, towards the back of the hand, to the sides; and a forearm, either way
const WRIST = { palm: 62 * DEG, back: 48 * DEG, side: 20 * DEG, turn: 88 * DEG };
const TURN_SHARE = 0.6; // of the turning over, the forearm's; the rest shows at the cuff
/** Up to `max`, coming to it gently from two thirds of the way. */
const soft = (v, max) => { const k = max * 0.66, a = Math.abs(v); return a <= k ? v : Math.sign(v) * (k + (max - k) * Math.tanh((a - k) / (max - k))); };

const OTHER_NAMES = {
  Arm: '*_Upperarm', ForeArm: '*_Forearm', Hand: '*_Hand', HandMiddle1: '*_Mid1', UpLeg: '*_Thigh', Leg: '*_Calf', Foot: '*_Foot',
  Hips: 'Hip', Spine: 'Waist', Spine1: 'Spine01', Spine2: 'Spine02', Head: 'Head',
};

function boneLike(root, re) {
  let best = null;
  root.traverse((o) => {
    if (o.isBone && re.test(o.name) && (!best || o.name.length < best.name.length)) best = o;
  });
  return best;
}

const CURL = 0.3;     // fingers laid on a back or under a knee

class Arm {
  constructor(find, side) {
    this.side = side;
    this.sign = side === 'Right' ? -1 : 1; // x of that side in a model that faces +Z
    this.upper = find(`${side}Arm`);
    this.fore = find(`${side}ForeArm`);
    this.hand = find(`${side}Hand`);
    this.finger = find(`${side}HandMiddle1`) || find(`${side}HandIndex1`) || null;
    this.ok = !!(this.upper && this.fore && this.hand);
    this.target = new THREE.Vector3();
    this.palm = new THREE.Vector3();
    this.want = 0;
    this.weight = 0;
    this.elbow = null; // optional world direction for the elbow; default down, back and out
    this.elbowAt = new THREE.Vector3(); // wrap(): the world point the elbow goes out towards
    this.lay = null;
    this.wrapping = false;
    this.rate = 6;
    this.curl = CURL; // fingers, 0 flat to 1 a fist (only for a body that has them)
    this.grip = false; // closed round a wrist or a hand rather than laid on somebody
    // the hand as it is now, eased: turning over, bend towards the palm, bend to the side (radians); and which way its
    // fingers point and its palm faces, in her own frame
    this.turn = this.bend = this.tilt = 0;
    this.fresh = true;
    this.short = 0;
    this.along = new THREE.Vector3(0, 0, 1);
    this.face = new THREE.Vector3(0, -1, 0);
    this.normal = new THREE.Vector3();
  }

  /** Reach for a world point (the palm lands on it). */
  to(target, elbow = null) {
    this.target.copy(target);
    this.want = 1;
    this.elbow = elbow;
    this.lay = null;
    this.wrapping = false;
  }

  /**
   * Reach round something for a world point: the elbow bends out towards `elbowAt` (a world point beside
   * what is being held) and the hand comes in from there, along the forearm, rather than straight from the
   * shoulder through whatever is in between. lay: the way the fingers would like to point
   * (a body with fingers; a mitten ignores it).
   */
  wrap(target, elbowAt, lay = null) {
    this.target.copy(target);
    this.lay = lay ? (this.layAt ||= new THREE.Vector3()).copy(lay) : null;
    this.elbowAt.copy(elbowAt);
    this.want = 1;
    this.elbow = null;
    this.wrapping = true;
  }

  drop() { this.want = 0; }
}

export class MascotRig {
  constructor(actor, finder) {
    this.actor = actor;
    const first = finder || ((n) => boneLike(actor.root, new RegExp(`${n}$`, 'i')));
    // one of the cast is on a different skeleton (L_Upperarm, Spine01, ...): same joints, other names
    const find = (n) => first(n) || actor.root.getObjectByName(OTHER_NAMES[n.replace(/^(Left|Right)/, '')]?.replace('*', n.startsWith('Left') ? 'L' : 'R')) || null;
    this.R = new Arm(find, 'Right');
    this.L = new Arm(find, 'Left');
    this.hips = find('Hips');
    this.spine = [find('Spine'), find('Spine1'), find('Spine2')].filter(Boolean);
    this.head = find('Head');
    this.legs = ['Left', 'Right'].map((s) => ({ up: find(`${s}UpLeg`), low: find(`${s}Leg`), foot: find(`${s}Foot`), sign: s === 'Left' ? 1 : -1, back: 0 }))
      .filter((l) => l.up && l.low && l.foot);
    this.ok = !!(this.hips && this.spine.length && this.R.ok && this.L.ok);
    this.bones = [this.hips, ...this.spine, this.R.upper, this.R.fore, this.R.hand, this.L.upper, this.L.fore, this.L.hand,
      ...this.legs.flatMap((l) => [l.up, l.low, l.foot])].filter(Boolean);
    this.saved = this.bones.map((b) => b.quaternion.clone());
    this.savedHips = this.hips ? this.hips.position.clone() : null;
    this.applied = false;
    // wants (set by holds) and eased values
    // (kneel: one knee down; knees: both, sat up on them, for long legs that would otherwise be in the way)
    this.want = { bend: 0, lean: 0, twist: 0, crouch: 0, kneel: 0, knees: 0 };
    this.now = { bend: 0, lean: 0, twist: 0, crouch: 0, kneel: 0, knees: 0 };
    this.body = null; // { point(name, out) }: whose body her palms turn to
    this.rate = 4;
    this.drop = 0; // metres her hips are down right now
    this.keepOut = null; // the body her reaching arms must keep out of, while a hold has set one (see clear())
  }

  /** Stand up straight and let go. */
  rest() {
    this.keepOut = null;
    this.R.drop();
    this.L.drop();
    this.R.curl = this.L.curl = CURL;
    this.R.grip = this.L.grip = false;
    Object.assign(this.want, { bend: 0, lean: 0, twist: 0, crouch: 0, kneel: 0, knees: 0 });
  }

  get busy() {
    const n = this.now;
    return this.R.weight > 0.01 || this.L.weight > 0.01 || Math.abs(n.bend) + Math.abs(n.lean) + Math.abs(n.twist) + n.crouch + n.kneel + n.knees > 0.005;
  }

  /** World position of a named part: chest, hips, head, handL, handR, shoulderL, shoulderR. */
  point(name, out = new THREE.Vector3()) {
    const r = this.actor.root;
    const bone = {
      chest: this.spine[this.spine.length - 1], hips: this.hips, head: this.head,
      handL: this.L.hand, handR: this.R.hand, shoulderL: this.L.upper, shoulderR: this.R.upper,
    }[name];
    if (bone) return bone.getWorldPosition(out);
    const y = { chest: 1.55, hips: 1.0, head: 2.05, handL: 1.0, handR: 1.0, shoulderL: 1.65, shoulderR: 1.65 }[name] ?? 1.2;
    const x = name.endsWith('L') ? 0.4 : name.endsWith('R') ? -0.4 : 0;
    return out.set(x, y, 0).applyQuaternion(r.quaternion).add(r.position);
  }

  /** A point given in her own frame (x = her left, y up, z ahead), in metres from her feet. */
  local(x, y, z, out = new THREE.Vector3()) {
    const r = this.actor.root;
    return out.set(x, y, z).applyAxisAngle(THREE.Object3D.DEFAULT_UP, r.rotation.y).add(r.position);
  }

  /**
   * Holding something she must not reach through (keepOut, set by the hold, e.g. embrace.js around(); cleared
   * by rest(): prepare() once a frame, then depth(point, normalOut) -> metres inside, already padded by her
   * arm's thickness): wherever the arm is in it, move the elbow, or the wrist and the elbow, out
   * by that much and solve again. A few passes; what is left is her plush pressing on the guest.
   */
  clear(arm, shoulder, wrist, palm) {
    if (arm.wrapping) _el.copy(arm.elbowAt);
    else arm.fore.getWorldPosition(_el);
    for (let pass = 0; pass < 6; pass++) {
      arm.fore.getWorldPosition(_e);
      arm.hand.getWorldPosition(_w);
      if (this.actor.palm) _tip.copy(arm.dir);
      else _tip.copy(_w).sub(_e).normalize();
      _tip.multiplyScalar(palm).add(_w);
      let worst = 0, upper = false;
      for (const [a, b, isUpper] of [[shoulder, _e, true], [_e, _w, false], [_w, _tip, false]]) {
        if (b === _tip && this.actor.palm) continue; // (laid on them: handle())
        for (let i = 1; i <= 6; i++) {
          _p.lerpVectors(a, b, i / 6);
          const d = this.keepOut.depth(_p, _n);
          if (d > worst) { worst = d; upper = isUpper; _push.copy(_n).multiplyScalar(d * 1.15); }
        }
      }
      if (worst < 0.004) break;
      _el.add(_push);
      if (!upper) wrist.add(_push);
      _pole.copy(_el).sub(shoulder);
      twoBone(arm.upper, arm.fore, arm.hand, wrist, _pole);
    }
  }

  /**
   * Where her palm goes for a world point: onto the surface of the nearest part of the guest, if it is near one, with
   * `normal` the way the palm faces there (unit, into them). Returns false where there is nobody to touch.
   */
  touch(at, from, out, normal) {
    let best = Infinity;
    this.body.point('shoulderL', _x).sub(this.body.point('shoulderR', _y)).normalize(); // their left
    for (let [a, b, wide, deep] of PARTS) {
      this.body.point(a, _p);
      this.body.point(b, _e).sub(_p);
      const len = Math.max(1e-6, _e.lengthSq());
      const t = THREE.MathUtils.clamp(_c.copy(at).sub(_p).dot(_e) / len, 0, 1);
      _p.addScaledVector(_e, t);
      _n.copy(at).sub(_p);
      if (_n.lengthSq() < 4e-4) { // the point is the bone itself: from the side the arm comes from
        _n.copy(from).sub(_p);
        _n.addScaledVector(_e, -_n.dot(_e) / len);
      }
      const d = at.distanceTo(_p);
      _n.normalize();
      let r = wide;
      if (deep) {
        const squash = this.body.squash?.scale; // (a hug squeezes them)
        wide *= squash?.x ?? 1; deep *= squash?.z ?? 1; r = wide;
        const x = _n.dot(_x), z = Math.sqrt(Math.max(0, 1 - x * x));
        r = 1 / Math.sqrt((x / wide) ** 2 + (z / deep) ** 2);
        _z.copy(_n).addScaledVector(_x, -x).multiplyScalar(1 / (deep * deep)).addScaledVector(_x, x / (wide * wide)).normalize(); // square to the oval
      } else _z.copy(_n);
      if (d - r < best) { best = d - r; out.copy(_p).addScaledVector(_n, r); normal.copy(_z).negate(); }
    }
    return best < TOUCH;
  }

  /** One arm of a body with hands: shoulder to fingertips. */
  handle(arm, dt) {
    const sign = arm.sign; // her left arm points along +x in its rest pose, the right one along -x
    const yaw = this.actor.root.rotation.y, up = THREE.Object3D.DEFAULT_UP;
    const shoulder = _shoulder, spot = _spot, normal = _normal, wrist = _wrist;
    arm.upper.updateWorldMatrix(true, true);
    arm.upper.getWorldPosition(shoulder);
    const long = arm.hand.getWorldPosition(_b).distanceTo(arm.finger.getWorldPosition(_c));
    const palm = long * 0.62, thick = long * 0.24; // the middle of the palm, along from the wrist and down from the bones
    const onto = !!this.body && this.touch(arm.target, shoulder, spot, normal);
    if (!onto) {
      spot.copy(arm.target);
      // nothing there: the palm is turned down and in, as it hangs
      normal.copy(_right).multiplyScalar(-sign * 0.7).addScaledVector(up, -1).normalize();
    }
    // (eased in her own frame: the nearest part of somebody changes from one frame to the next)
    const k = arm.fresh ? 1 : Math.min(1, dt * 9);
    _c.copy(normal).applyAxisAngle(up, -yaw);
    if (arm.fresh) arm.normal.copy(_c); else if (arm.normal.lerp(_c, k).lengthSq() < 1e-4) arm.normal.copy(_c);
    normal.copy(arm.normal).normalize().applyAxisAngle(up, yaw);
    const dir = (arm.dir ||= new THREE.Vector3()), face = _face;
    if (arm.fresh) { dir.copy(spot).sub(arm.wrapping ? arm.elbowAt : shoulder).normalize(); face.copy(normal); } else { dir.copy(arm.along).applyAxisAngle(up, yaw); face.copy(arm.face).applyAxisAngle(up, yaw); }

    for (let pass = 0; pass < 2; pass++) {
      wrist.copy(spot).addScaledVector(dir, -palm).addScaledVector(face, -thick);
      if (arm.wrapping) _pole.copy(arm.elbowAt).sub(shoulder);
      else if (arm.elbow) _pole.copy(arm.elbow);
      else _pole.copy(_fwd).multiplyScalar(-0.5).addScaledVector(_right, sign * 0.55).addScaledVector(up, -0.8);
      twoBone(arm.upper, arm.fore, arm.hand, wrist, _pole);
      if (this.keepOut) this.clear(arm, shoulder, wrist, palm);

      // the elbow is a hinge: the upper arm turns until its hinge is square to the bend
      arm.fore.getWorldPosition(_e);
      arm.hand.getWorldPosition(_w);
      _x.copy(_e).sub(shoulder).normalize();
      _y.copy(_w).sub(_e).normalize();
      _z.crossVectors(_x, _y);
      const sin = _z.length();
      arm.upper.getWorldQuaternion(_q2);
      _n.set(0, -sign, 0).applyQuaternion(_q2);
      _n.addScaledVector(_x, -_n.dot(_x)).normalize();
      if (sin > 1e-3) {
        _z.divideScalar(sin);
        const roll = Math.atan2(_c.crossVectors(_n, _z).dot(_x), _n.dot(_z)) * THREE.MathUtils.smoothstep(sin, 0.08, 0.35);
        turnWorld(arm.upper, _q.setFromAxisAngle(_x, roll));
      }
      arm.fore.quaternion.setFromAxisAngle(_c.set(0, -sign, 0), Math.atan2(sin, _x.dot(_y)));
      arm.fore.updateWorldMatrix(false, true);
      aimAt(arm.fore, arm.hand, _w);

      // the hand: flat on them, its fingers going on the way the forearm comes, or as the hold lays them
      _f.copy(_y);
      if (arm.lay) _f.multiplyScalar(0.7).add(_c.copy(arm.lay).normalize());
      if (arm.grip) _f.addScaledVector(up, -0.25); // a fist closes askew
      _f.addScaledVector(normal, -_f.dot(normal));
      if (_f.lengthSq() < 0.02) _f.copy(_y).addScaledVector(normal, -0.9 * _y.dot(normal));
      _f.normalize();
      // the arm had to keep clear of something and the palm is off them (or in them): the hand leans in (or out)
      if (onto) {
        const gap = _c.copy(spot).sub(_w).dot(normal) - thick;
        _f.addScaledVector(normal, THREE.MathUtils.clamp(gap / palm, -0.4, 0.7)).normalize();
      }
      _m.makeBasis(_x.copy(_f).multiplyScalar(sign), _y.copy(normal).addScaledVector(_f, -normal.dot(_f)).normalize().negate(), _z.crossVectors(_x, _y));
      arm.fore.getWorldQuaternion(_q2);
      _q3.copy(_q2).invert().multiply(_q.setFromRotationMatrix(_m)); // from the forearm, not turned over, to the hand
      if (_q3.w < 0) _q3.set(-_q3.x, -_q3.y, -_q3.z, -_q3.w);
      const turn = 2 * Math.atan2(_q3.x, _q3.w);
      _q3.premultiply(_q.setFromAxisAngle(X, -turn));
      const half = Math.acos(Math.min(1, Math.abs(_q3.w))), by = half > 1e-4 ? (2 * half) / Math.sin(half) * Math.sign(_q3.w || 1) : 2;
      // (bending towards the palm is a turn about -z on the left, about +z on the right)
      const bend = -sign * _q3.z * by, tilt = _q3.y * by;
      const e = arm.fresh ? 1 : 1 - Math.sqrt(1 - Math.min(1, dt * 10)); // (two passes)
      arm.turn += (soft(wrapPi(turn), WRIST.turn) - arm.turn) * e;
      arm.bend += (soft(bend, bend > 0 ? WRIST.palm : WRIST.back) - arm.bend) * e;
      arm.tilt += (soft(tilt, WRIST.side) - arm.tilt) * e;
      arm.hand.quaternion.setFromAxisAngle(X, arm.turn).multiply(_q.setFromAxisAngle(_c.set(0, arm.tilt, -sign * arm.bend).normalize(), Math.hypot(arm.tilt, arm.bend)));
      arm.hand.updateWorldMatrix(false, true);
      arm.hand.getWorldQuaternion(_q);
      dir.set(sign, 0, 0).applyQuaternion(_q);
      face.set(0, -1, 0).applyQuaternion(_q);
    }
    arm.along.copy(dir).applyAxisAngle(up, -yaw);
    arm.face.copy(face).applyAxisAngle(up, -yaw);
    arm.fresh = false;
    // out of reach: what is missing, for a hold that can take hold nearer (embrace.js)
    const off = arm.hand.getWorldPosition(_w).distanceTo(wrist);
    arm.short = THREE.MathUtils.clamp(arm.short + (off > 0.03 ? Math.min(0.3, off * 2) : off < 0.005 ? -0.15 : 0) * dt, 0, 0.3);
    // most of the turning over is the forearm's
    _q.setFromAxisAngle(X, arm.turn * TURN_SHARE);
    arm.fore.quaternion.multiply(_q);
    arm.hand.quaternion.premultiply(_q.invert());
    arm.fore.updateWorldMatrix(false, true);
    arm.palm.copy(spot);
  }

  /** An arm on its way to a hold or back: between what the clip has it do (`before`) and the hold. */
  ease(arm, before) {
    if (arm.weight >= 0.995) return;
    const k = arm.weight * arm.weight * (3 - 2 * arm.weight);
    [arm.upper, arm.fore, arm.hand].forEach((b, i) => b.quaternion.copy(before[i].slerp(b.quaternion, k)));
    arm.upper.updateWorldMatrix(false, true);
  }

  restore() {
    if (!this.applied) return;
    this.bones.forEach((b, i) => b.quaternion.copy(this.saved[i]));
    this.hips.position.copy(this.savedHips);
    this.applied = false;
  }

  apply(dt) {
    const k = Math.min(1, dt * this.rate);
    for (const key of Object.keys(this.now)) this.now[key] += (this.want[key] - this.now[key]) * k;
    for (const arm of [this.R, this.L]) arm.weight += (arm.want - arm.weight) * Math.min(1, dt * arm.rate);
    if (this.actor.fingers) {
      this.actor.fingers('L', this.L.curl, this.L.weight);
      this.actor.fingers('R', this.R.curl, this.R.weight);
    }
    if (!this.ok || !this.busy) { this.drop = 0; this.R.fresh = this.L.fresh = true; return; }
    this.bones.forEach((b, i) => this.saved[i].copy(b.quaternion));
    this.savedHips.copy(this.hips.position);
    this.applied = true;

    const root = this.actor.root;
    root.updateMatrixWorld(true);
    const yaw = root.rotation.y;
    _right.set(Math.cos(yaw), 0, -Math.sin(yaw)); // her left, in fact: +X of a model facing +Z
    _fwd.set(Math.sin(yaw), 0, Math.cos(yaw));
    const n = this.now;

    // crouch and kneel: the hips come down, the feet stay where the clip had them
    let drop = 0;
    if (n.crouch + n.kneel + n.knees > 0.005 && this.legs.length) {
      const feet = this.legs.map((l) => l.foot.getWorldPosition(new THREE.Vector3()));
      // she is mostly head and body: her legs are short, and a crouch cannot be deeper than they are
      const l0 = this.legs[0];
      const leg = l0.up.getWorldPosition(_a).distanceTo(l0.low.getWorldPosition(_b)) + _b.distanceTo(feet[0]);
      drop = Math.min(n.crouch + n.kneel * leg * 0.5, leg * 0.62);
      const shin = _b.distanceTo(feet[0]);
      // both knees: the thighs stay upright, so she comes down by her shins, less the knee she kneels on
      if (n.knees > 0.005) drop = Math.max(drop, n.knees * (shin + Math.min(0.2, feet[0].y - root.position.y) - 0.1));
      this.drop = drop;
      // kneeling: the right foot slides back and that knee goes to the ground
      feet.forEach((p, i) => { if (this.legs[i].sign < 0) p.addScaledVector(_fwd, -leg * 0.55 * n.kneel).y += 0.08 * n.kneel; else p.addScaledVector(_fwd, leg * 0.2 * n.kneel); });
      if (n.knees > 0.005) {
        // the feet slide back under her, side by side
        const lift = Math.sin(Math.PI * Math.min(1, n.knees)) * 0.08;
        this.hips.getWorldPosition(_a);
        feet.forEach((p, i) => {
          _c.copy(_a).addScaledVector(_right, this.legs[i].sign * 0.14).addScaledVector(_fwd, -shin * 0.95);
          _c.y = root.position.y + 0.12;
          p.lerp(_c, n.knees).y += lift;
        });
      }
      this.hips.getWorldPosition(_a);
      _a.y -= drop;
      _a.addScaledVector(_fwd, -0.1 * n.kneel);
      this.hips.position.copy(this.hips.parent.worldToLocal(_a));
      this.hips.updateWorldMatrix(false, true);
      this.legs.forEach((l, i) => {
        const kneeDown = Math.max(l.sign < 0 ? n.kneel : 0, n.knees);
        _pole.copy(_fwd).addScaledVector(_right, l.sign * 0.25);
        _pole.y = -1.6 * kneeDown;
        const footQ = l.foot.getWorldQuaternion(new THREE.Quaternion());
        twoBone(l.up, l.low, l.foot, feet[i], _pole);
        // keep the sole flat (toes down when that knee is on the ground)
        l.foot.getWorldQuaternion(_q).invert();
        turnWorld(l.foot, footQ.multiply(_q));
        if (kneeDown > 0.01) turnWorld(l.foot, _q.setFromAxisAngle(_right, 1.0 * kneeDown));
      });
    }

    // spine: bend forward, lean sideways, twist
    if (Math.abs(n.bend) + Math.abs(n.lean) + Math.abs(n.twist) > 0.002) {
      const share = 1 / this.spine.length;
      for (const b of this.spine) {
        if (n.bend) turnWorld(b, _q.setFromAxisAngle(_right, n.bend * share));
        if (n.lean) turnWorld(b, _q.setFromAxisAngle(_fwd, n.lean * share));
        if (n.twist) turnWorld(b, _q.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, n.twist * share));
      }
    }

    if (this.keepOut) this.keepOut.prepare();
    for (const arm of [this.R, this.L]) {
      if (arm.weight < 0.005) { arm.fresh = true; arm.short = 0; continue; }
      const before = [arm.upper.quaternion.clone(), arm.fore.quaternion.clone(), arm.hand.quaternion.clone()];
      if (this.actor.palm && arm.finger) {
        this.handle(arm, dt);
        this.ease(arm, before);
        continue;
      }
      arm.upper.updateWorldMatrix(true, true);
      arm.upper.getWorldPosition(_a);
      const palm = arm.finger ? arm.hand.getWorldPosition(_b).distanceTo(arm.finger.getWorldPosition(_c)) * 0.8 : 0.09;
      // the wrist stops a palm short of the point, coming at it from the shoulder (wrapping: from the elbow)
      _f.copy(arm.target).sub(arm.wrapping ? arm.elbowAt : _a).normalize();
      _c.copy(arm.target).addScaledVector(_f, -palm);
      if (arm.wrapping) _pole.copy(arm.elbowAt).sub(_a);
      else if (arm.elbow) _pole.copy(arm.elbow);
      else _pole.copy(_fwd).multiplyScalar(-0.6).addScaledVector(_right, arm.sign * 0.5).setY(-0.8);
      twoBone(arm.upper, arm.fore, arm.hand, _c, _pole);
      if (this.keepOut) this.clear(arm, _a, _c, palm);
      if (arm.finger) {
        arm.hand.getWorldPosition(_b);
        arm.finger.getWorldPosition(_c);
        // (a mitten bends at the wrist no more than a hand does)
        arm.fore.getWorldPosition(_e);
        _e.subVectors(_b, _e).normalize();
        const off = _f.angleTo(_e);
        if (off > MITTEN) _f.lerpVectors(_e, _f, MITTEN / off).normalize();
        turnWorld(arm.hand, _q.setFromUnitVectors(_c.sub(_b).normalize(), _f));
      }
      this.ease(arm, before);
      arm.hand.getWorldPosition(arm.palm).addScaledVector(_f, palm);
    }
  }
}
