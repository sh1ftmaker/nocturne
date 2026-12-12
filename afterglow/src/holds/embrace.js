// Her arms round the guest, for every hold that is a hug (hug, the knight's rise, the pirate's cling, an arm
// round the shoulders under a cape or for a selfie). Worked
// out in the guest's own frame each frame: each of her hands lands on its own side of the guest's back (her
// right hand on her right), a little either side of the spine, so the mittens may meet there but the forearms
// never cross; each elbow goes out wide of the guest's shoulders and pinned arms, a little behind them and a
// little below the hand, so the upper arm comes forward round the guest and the forearm lies across the back.
// Whatever of her arm still ends up inside the guest (torso, head, their pinned arms) is pushed back out by the
// rig (MascotRig.clear) against the volumes below.
import * as THREE from 'three';

const _q = new THREE.Quaternion();
const _gl = new THREE.Vector3();
const _gf = new THREE.Vector3();
const _hr = new THREE.Vector3();
const _c = new THREE.Vector3();
const _t = new THREE.Vector3();
const _e = new THREE.Vector3();
const _d = new THREE.Vector3();
const _s = new THREE.Vector3();
const UP = new THREE.Vector3(0, 1, 0);

// metres, in the guest's frame (they are 1.78 m; the torso is about 0.32 wide and 0.22 deep, the pinned arms
// make it 0.55 wide)
export const EMBRACE = {
  y: 0.05, // where on the back, up from the guest's chest bone
  depth: 0.17, // how far the palms are from the chest bone, through the body (the back is at 0.11)
  w: 0.07, // each hand this far to its own side of the spine
  high: 0.06, // her right hand this much higher than y
  low: -0.08, // her left hand this much (lower)
  out: 0.38, // the elbows this far out from the guest's middle
  behind: 0.02, // and this far towards the guest's back from their middle
  drop: 0.1, // and this far below the hand
  thick: 0.07, // her arm's radius (the sleeves and mittens are plush)
};

// the guest's body as her arms see it: an elliptic capsule for the torso, a ball for the head, a capsule per
// arm bone; all in world space, refreshed once a frame
class GuestVolumes {
  constructor(guest) {
    this.guest = guest;
    this.pad = 0.07;
    this.hips = new THREE.Vector3();
    this.neck = new THREE.Vector3();
    this.left = new THREE.Vector3();
    this.fwd = new THREE.Vector3();
    this.head = new THREE.Vector3();
    this.arms = Array.from({ length: 4 }, () => [new THREE.Vector3(), new THREE.Vector3()]);
  }

  prepare() {
    const g = this.guest;
    g.root.getWorldQuaternion(_q);
    this.left.set(1, 0, 0).applyQuaternion(_q);
    this.fwd.set(0, 0, 1).applyQuaternion(_q);
    const k = g.squash.scale;
    this.a = 0.16 * k.x;
    this.b = 0.11 * k.z;
    g.point('hips', this.hips);
    g.point('neck', this.neck);
    g.point('head', this.head).lerp(g.point('headTop', _t), 0.45);
    let i = 0;
    for (const side of ['L', 'R']) {
      g.point(`shoulder${side}`, this.arms[i][0]);
      g.point(`elbow${side}`, this.arms[i][1]);
      this.arms[i + 1][0].copy(this.arms[i][1]);
      g.point(`hand${side}`, this.arms[i + 1][1]);
      i += 2;
    }
  }

  /** How far p is inside (metres, padded by her arm's thickness), and the way out (unit, into `out`). */
  depth(p, out) {
    let best = 0;
    // torso: an elliptic capsule from hips to neck
    const axis = _s.copy(this.neck).sub(this.hips);
    const t = THREE.MathUtils.clamp(_d.copy(p).sub(this.hips).dot(axis) / axis.lengthSq(), 0, 1);
    _d.copy(p).sub(this.hips).addScaledVector(axis, -t); // from the axis to p
    const A = this.a + this.pad, B = this.b + this.pad;
    const x = _d.dot(this.left), z = _d.dot(this.fwd);
    const y = Math.sqrt(Math.max(0, _d.lengthSq() - x * x - z * z));
    const e = Math.sqrt((x / A) ** 2 + (z / B) ** 2 + (y / B) ** 2);
    if (e < 1) {
      const len = _d.length();
      if (len < 1e-4) { best = B; out.copy(this.fwd).negate(); } else { best = len * (1 / Math.max(e, 0.05) - 1); out.copy(_d).divideScalar(len); }
    }
    // head
    const r = 0.115 + this.pad;
    const dh = r - p.distanceTo(this.head);
    if (dh > best) { best = dh; out.copy(p).sub(this.head).normalize(); }
    // their arms, pinned at their sides
    for (const [a, b] of this.arms) {
      _s.copy(b).sub(a);
      const u = THREE.MathUtils.clamp(_d.copy(p).sub(a).dot(_s) / Math.max(1e-6, _s.lengthSq()), 0, 1);
      _d.copy(a).addScaledVector(_s, u);
      const da = 0.045 + this.pad - p.distanceTo(_d);
      if (da > best) { best = da; out.copy(p).sub(_d).normalize(); }
    }
    return best;
  }
}
const volumes = new WeakMap();

/**
 * Both her arms round the guest, every frame of the hold. `o` is EMBRACE or a copy of it with some changed
 * (`{ ...EMBRACE, ...mine }`, made once): at 'back' when she faces them (a hug), 'front' when she holds them
 * from behind; `lift` raises both hands and elbows (metres).
 */
export function embrace(rig, guest, o = EMBRACE) {
  guest.root.getWorldQuaternion(_q);
  _gl.set(1, 0, 0).applyQuaternion(_q); // the guest's left
  _gf.set(0, 0, 1).applyQuaternion(_q); // the way the guest faces
  const yaw = rig.actor.root.rotation.y;
  _hr.set(-Math.cos(yaw), 0, Math.sin(yaw)); // her right
  // her right hand goes on her right: that is the guest's left when she faces them, their right from behind
  const s = _hr.dot(_gl) >= 0 ? 1 : -1;
  const n = o.at === 'front' ? 1 : -1; // the side of the guest her hands are on
  guest.point('chest', _c).addScaledVector(UP, o.y + (o.lift || 0));
  for (const [arm, side, dy] of [[rig.R, s, o.high], [rig.L, -s, o.low]]) {
    // (arms that do not go all the way round take hold further up and out: the shoulder blade, then the shoulder)
    const short = arm.short || 0;
    _t.copy(_c).addScaledVector(_gf, n * (o.depth - short * 0.35)).addScaledVector(_gl, side * (o.w + short * 0.6)).addScaledVector(UP, dy + short * 0.5);
    _e.copy(_c).addScaledVector(_gl, side * o.out).addScaledVector(_gf, n * o.behind).addScaledVector(UP, dy - o.drop);
    // fingers lie across the back, towards the spine and a little up
    _s.copy(_gl).multiplyScalar(-side).addScaledVector(UP, 0.25).addScaledVector(_gf, -n * (o.press || 0)); // (press: into the curve of it)
    arm.wrap(_t, _e, _s);
  }
  around(rig, guest, o.thick);
}

/** From now until rig.rest(), her wrapping arms (Arm.wrap) keep out of the guest's body. */
export function around(rig, guest, thick = EMBRACE.thick) {
  let v = volumes.get(rig);
  if (!v || v.guest !== guest) volumes.set(rig, (v = new GuestVolumes(guest)));
  v.pad = thick;
  rig.keepOut = v;
}

// an arm round the shoulders: the elbow this far behind the guest's neck and this far below it, the mitten
// this far above and in front of their far shoulder
export const SHOULDERS = { back: 0.24, down: 0.1, top: 0.12, front: 0.04, thick: 0.08 };

/**
 * An arm round the guest's shoulders from beside them (side by side, facing the same way): the elbow goes
 * behind their neck and the mitten lands on top of the far shoulder. side: 'L' or 'R', the guest's shoulder.
 */
export function shoulders(rig, arm, guest, side, o = SHOULDERS) {
  guest.root.getWorldQuaternion(_q);
  _gf.set(0, 0, 1).applyQuaternion(_q);
  guest.point(`shoulder${side}`, _t).addScaledVector(_gf, o.front).addScaledVector(UP, o.top);
  guest.point('neck', _e).addScaledVector(_gf, -o.back).addScaledVector(UP, -o.down);
  arm.wrap(_t, _e);
  around(rig, guest, o.thick);
}
