// What a mascot's body does on top of her clips while she has hold of the guest: both arms reach by
// two-bone IK, the spine bends and leans, and she crouches or kneels with her feet left where they were.
// It is an Actor layer ({ restore(), apply(dt) }); holds set the wants, the weights ease.
// A body with fingers (people/vrmActor.js: actor.fingers(side, curl, weight)) also turns its palms to what it
// holds (rig.body, the guest, set by holds/engine.js) and curls its fingers round it (arm.curl).
import * as THREE from 'three';
import { turnWorld, twoBone } from './ik.js';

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
// the guest as her palms see it (points of people/guestBody.js)
const PARTS = [['hips', 'neck'], ['neck', 'headTop'], ['hips', 'kneeL'], ['hips', 'kneeR'], ['shoulderL', 'elbowL'], ['shoulderR', 'elbowR']];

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
const ROLL_MAX = 2.2;  // radians the palm may turn from where the reach left it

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
    this.roll = 0;    // radians the palm is turned about the forearm right now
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
   * shoulder through whatever is in between. lay: the way the fingers point, for a hand that bends at the wrist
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
      if (arm.lay && this.actor.fingers) _tip.copy(arm.lay).normalize();
      else _tip.copy(_w).sub(_e).normalize();
      _tip.multiplyScalar(palm).add(_w);
      let worst = 0, upper = false;
      for (const [a, b, isUpper] of [[shoulder, _e, true], [_e, _w, false], [_w, _tip, false]]) {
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

  /** Turn the palm (and the forearm with it) to the nearest part of the body she is holding. */
  facePalm(arm, side, k) {
    const palm = this.actor.palm?.(side, _n); // the way her palm faces now, world
    if (!palm || !this.body) return;
    arm.hand.getWorldPosition(_w);
    arm.finger.getWorldPosition(_tip);
    _f.copy(_tip).sub(_w).normalize();
    _tip.lerp(_w, 0.3);
    let best = Infinity;
    for (const [a, b] of PARTS) {
      this.body.point(a, _p);
      this.body.point(b, _e).sub(_p);
      const t = THREE.MathUtils.clamp(_c.copy(_tip).sub(_p).dot(_e) / Math.max(1e-6, _e.lengthSq()), 0, 1);
      _p.addScaledVector(_e, t);
      const d = _p.distanceTo(_tip);
      if (d < best) { best = d; _push.copy(_p).sub(_tip); }
    }
    // the turn about the hand's own length that brings one onto the other
    _push.addScaledVector(_f, -_push.dot(_f));
    _n.addScaledVector(_f, -_n.dot(_f));
    let want = 0;
    if (best > 0.02 && _push.lengthSq() > 1e-6 && _n.lengthSq() > 1e-6) {
      want = Math.atan2(_c.crossVectors(_n, _push).dot(_f), _n.dot(_push));
      if (Math.abs(want) > ROLL_MAX) want = Math.sign(arm.roll || want) * ROLL_MAX;
    }
    arm.roll += (want - arm.roll) * k;
    const roll = arm.roll * arm.weight;
    // a wrist does not turn by itself: half of it comes from the forearm
    arm.fore.getWorldPosition(_e);
    _c.copy(_w).sub(_e).normalize();
    turnWorld(arm.fore, _q.setFromAxisAngle(_c, roll * 0.5));
    turnWorld(arm.hand, _q.setFromAxisAngle(_f, roll * 0.5));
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
    if (!this.ok || !this.busy) { this.drop = 0; return; }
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
      if (arm.weight < 0.005) continue;
      const before = [arm.upper.quaternion.clone(), arm.fore.quaternion.clone(), arm.hand.quaternion.clone()];
      arm.upper.updateWorldMatrix(true, true);
      arm.upper.getWorldPosition(_a);
      const palm = arm.finger ? arm.hand.getWorldPosition(_b).distanceTo(arm.finger.getWorldPosition(_c)) * 0.8 : 0.09;
      // the wrist stops a palm short of the point, coming at it from the shoulder (wrapping: from the elbow)
      _f.copy(arm.target).sub(arm.wrapping ? arm.elbowAt : _a).normalize();
      if (arm.lay && this.actor.fingers) _f.copy(arm.lay).normalize();
      _c.copy(arm.target).addScaledVector(_f, -palm);
      if (arm.wrapping) _pole.copy(arm.elbowAt).sub(_a);
      else if (arm.elbow) _pole.copy(arm.elbow);
      else _pole.copy(_fwd).multiplyScalar(-0.6).addScaledVector(_right, arm.sign * 0.5).setY(-0.8);
      twoBone(arm.upper, arm.fore, arm.hand, _c, _pole);
      if (this.keepOut) this.clear(arm, _a, _c, palm);
      if (arm.finger) {
        arm.hand.getWorldPosition(_b);
        arm.finger.getWorldPosition(_c);
        turnWorld(arm.hand, _q.setFromUnitVectors(_c.sub(_b).normalize(), _f));
      }
      if (arm.weight < 0.995) {
        [arm.upper, arm.fore, arm.hand].forEach((b, i) => b.quaternion.copy(before[i].slerp(b.quaternion, arm.weight)));
        arm.upper.updateWorldMatrix(false, true);
      }
      if (arm.finger && this.body && this.actor.palm) this.facePalm(arm, arm === this.R ? 'R' : 'L', Math.min(1, dt * 8));
      arm.hand.getWorldPosition(arm.palm).addScaledVector(_f, palm);
    }
  }
}
