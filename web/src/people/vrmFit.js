// Holds fitted to a VRM mascot. The modes' own numbers (holds/modes/*.js styles, carry.js GRIPS) are for the
// plush mascots: short arms, big round bodies. A VRM has a person's proportions at park height, so each number
// that depends on her shape is worked out here from what people/vrmActor.js measured (actor.body, metres).
// fitHolds(body, def) -> { kind: style }, laid over the mode's default style by holds/engine.js (m.styles).

import * as THREE from 'three';

const _h = new THREE.Vector3();
const _t = new THREE.Vector3(), _e = new THREE.Vector3(), _l = new THREE.Vector3();
// points on the guest her hands take hold of, worked out each frame
// an arm under both legs, just short of the knees: the hand comes up round the far one
const underKnees = (rig, guest) => {
  const yaw = rig.actor.root.rotation.y, fx = Math.sin(yaw), fz = Math.cos(yaw);
  guest.point('kneeR', _t).lerp(guest.point('hips', _h), 0.25);
  guest.point('kneeL', _e).lerp(_h, 0.25);
  const low = Math.min(_t.y, _e.y);
  if ((_e.x - _t.x) * fx + (_e.z - _t.z) * fz > 0) _t.copy(_e); // the far one
  _t.y = Math.min(_t.y, low + 0.04) - 0.1;
  _t.x += fx * 0.03; _t.z += fz * 0.03;
  rig.point('shoulderR', _e).add(_h.set(-fz * 0.18 - fx * 0.05, -0.4, fx * 0.18 - fz * 0.05));
  rig.R.wrap(_t, _e, _l.set(fx, 0.25, fz));
};
// and one across the back to the far side of it
const acrossBack = (rig, guest) => {
  const yaw = rig.actor.root.rotation.y, fx = Math.sin(yaw), fz = Math.cos(yaw);
  guest.point('chest', _t).lerp(guest.point('hips', _h), 0.15).add(_h.set(fx * 0.06, -0.16, fz * 0.06));
  rig.point('shoulderL', _e).add(_h.set(fz * 0.18 - fx * 0.05, -0.4, -fx * 0.18 - fz * 0.05));
  rig.L.wrap(_t, _e, _l.set(fx, 0.25, fz));
};
// the legs of somebody on her right shoulder: the elbow goes out past them and the forearm crosses in front,
// just above the knees, so they stay there
const roundLegs = (rig, guest) => {
  const yaw = rig.actor.root.rotation.y;
  const fx = Math.sin(yaw), fz = Math.cos(yaw); // ahead; her right is (-fz, fx)
  guest.point('kneeR', _t).add(guest.point('kneeL', _h)).multiplyScalar(0.5).lerp(guest.point('hips', _h), 0.12);
  _t.add(_h.set(fx * 0.1, 0.02, fz * 0.1));
  rig.point('shoulderR', _e).add(_h.set(-fz * 0.4 + fx * 0.12, -0.2, fx * 0.4 + fz * 0.12));
  rig.R.wrap(_t, _e, _l.set(fz, -0.1, -fx));
};
// the flanks under the guest's arms, from outside (her right hand has their left side when face to face)
const flank = (side) => (guest, rig) => {
  const yaw = rig.actor.root.rotation.y;
  const out = side === 'R' ? -1 : 1;
  return guest.point(`armpit${side === 'R' ? 'L' : 'R'}`)
    .add(_h.set(Math.cos(yaw) * out * 0.05 - Math.sin(yaw) * 0.05, -0.05, -Math.sin(yaw) * out * 0.05 - Math.cos(yaw) * 0.05));
};

// the guest (people/guestBody.js), standing
const GUEST = { chest: 1.22, shoulder: 1.41, hips: 0.92, half: 0.11, armpit: 0.39 };

export function fitHolds(b, def) {
  const reach = b.arm + b.hand * 0.6;
  // two bodies pressed together: her front and the guest's half depth, less what gives
  const gap = Math.max(b.chest, b.belly) + GUEST.half - 0.06;
  // her arms are slimmer than a plush sleeve, and shorter for her size: the elbows stay closer in
  const arms = { out: Math.min(0.36, b.half + b.arm * 0.27), thick: 0.03, depth: 0.12, w: 0.125, drop: 0.06, press: 0.3 };
  const hug = {
    kneel: { knees: 1, bend: 0.04, gap, aside: 0.1, arms: { ...arms, y: 0.04 } },
    lift: { bend: 0.08, gap, aside: 0.09, lift: b.shoulder - 0.16 - GUEST.shoulder, pose: 'lifted', arms: { ...arms, y: 0.06 } },
    stand: { bend: 0.5, crouch: 0.14, gap: gap + 0.06, arms: { ...arms, y: 0.17 } },
  }[def.hug] || {};

  // where the guest's hips go in her frame: [left, up, ahead]
  const grips = {
    bridal: {
      hips: [-0.1, b.shoulder - 0.36, b.chest + 0.13], pose: 'cradled', R: null, L: null, hold: (rig, guest) => { underKnees(rig, guest); acrossBack(rig, guest); },
      neck: [b.half * 0.8, b.shoulder + 0.04, 0.06], // the guest's right hand, on her far shoulder
    },
    shoulder: { hips: [-b.half - 0.12, b.shoulder + 0.16, 0], pose: 'slung', hold: roundLegs, into: true },
    // (underarm suits short wide arms: a person's do not go round a grown guest)
    underarm: { hips: [-b.half - 0.24, b.shoulder - 0.5, 0] },
    armpits: { hips: [0, b.shoulder - 0.12 - GUEST.armpit, Math.min(reach - 0.12, b.chest + 0.34)], R: flank('R'), L: flank('L') },
  };
  return {
    hug: { seconds: 11, struggle: 2, max: 18, fleece: 0.12, ...hug },
    carry: { grip: def.grip, speed: def.hurry, lift: def.grip === 'bridal' ? 'armsUp' : null, fit: grips[def.grip] },
    place: { fit: grips.armpits },
    drag: { speed: 3.2, back: 0.6, gripY: b.shoulder - 0.52 },
    pin: { where: 'headTop', gap: Math.min(0.62, reach - 0.2), lines: 2, bend: 0.12 },
    selfie: { beside: b.half + 0.22, arm: { top: 0.06, front: 0, thick: 0.05, back: 0.2 } },
    dance: { apart: Math.min(0.48, (b.chest + GUEST.half + 0.34) / 2), claspOut: 0.36, claspY: b.shoulder - 0.45 },
  };
}
