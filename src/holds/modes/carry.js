// Carry-off: she scoops the guest up and takes them across the park to her own corner (the DATE nook with
// her id in the manifest), talking on the way. The guest can look around and wriggle. It ends when she sets
// them down there, or where they are if the guest shakes their head.
import { yawTo } from '../../people/util.js';
import { around } from '../embrace.js';
import { LEGS } from '../engine.js';

// how each grip holds the body: hips in her frame [left, up, ahead], which way the head and chest point,
// the guest's pose, and what her hands hold (points on the guest); into: her hands go in between the guest's
// arms and body, so they are not kept out of it
// limp: where she has hold of the guest; whatever else there is of them dangles (engine.js)
const GRIPS = {
  // across both arms, head at her left shoulder
  bridal: { hips: [-0.06, 1.34, 0.5], up: [0.9, 0.42, 0.05], front: [-0.15, 0.75, 0.6], pose: 'cradle', limp: ['pelvis', 'torso', 'right_shin', 'left_shin'], R: 'kneeR', L: 'back', bend: 0.06, bob: 0.03, camSide: 0.75 },
  // over her right shoulder, head down her back
  shoulder: { hips: [-0.36, 1.98, 0.02], up: [0, -0.93, -0.36], front: [0, -0.36, 0.93], pose: 'fold', limp: ['pelvis', 'right_shin', 'left_shin'], R: 'kneeR', L: null, bend: 0.1, bob: 0.06, camSide: -2.3 },
  // under her right arm like a parcel, face down, head first
  underarm: { hips: [-0.5, 1.2, 0.02], up: [0, 0.1, 1], front: [0.25, -1, 0.1], pose: 'parcel', limp: ['torso', 'pelvis'], R: 'chest', L: null, bend: 0.04, bob: 0.05, camSide: -0.9 },
  // by the armpits at arm's length, face to face
  armpits: { hips: [0, 1.52, 0.8], up: [0, 1, 0], front: [0, 0, -1], pose: 'dangle', limp: ['torso'], R: 'armpitL', L: 'armpitR', bend: 0, bob: 0.02, camSide: 1.25, into: true },
};

export default {
  kind: 'carry',
  limp: true,
  warmth: 4,
  lets: true,
  GRIPS,
  styles: {
    default: { grip: 'bridal', speed: 2.6, lift: 'armsUp' },
    knight: { grip: 'bridal', speed: 2.5 },
    princess: { grip: 'bridal', speed: 2.2 },
    roxy: { grip: 'shoulder', speed: 4.4, lift: null },
    pirate: { grip: 'underarm', speed: 4.8, lift: null },
    witch: { grip: 'underarm', speed: 2.3, lift: null },
    valkyrie: { grip: 'armpits', speed: 2.4 },
  },

  async run(h) {
    const { m, rig, guest, style, ctx } = h;
    const grip = { ...GRIPS[style.grip], ...style.fit };
    const nook = h.opts.to || m.corner?.() || ctx.together.nookOf(m.id);
    if (!nook) return;
    if (!await h.approach({ reach: 1.15, speed: style.speed + 1 })) { h.result.fled = true; return; }

    h.cam = {
      pivot: (out) => rig.point('chest', out).lerp(guest.point('chest'), 0.5),
      yaw: () => m.yaw + Math.PI + grip.camSide,
      pitch: -0.12, dist: 4.4, fov: 56, free: 1.5,
    };
    h.say('carry_start');
    if (style.lift) guest.setPose(style.lift);
    rig.want.bend = 0.55;
    rig.want.crouch = 0.28;
    await h.wait(0.7);

    // up
    guest.setPose(grip.pose, null, 0.5);
    h.carry(grip.hips, grip.up, grip.front, 0.7, grip.bob);
    h.limp = grip.limp;
    const held = (what) => (typeof what === 'function' ? what(guest, rig) : guest.point(what)); // (a fitted grip works its point out)
    h.tick = () => {
      if (grip.hold) grip.hold(rig, guest);
      else if (grip.R) rig.R.to(held(grip.R));
      if (grip.L) rig.L.to(held(grip.L));
      if (grip.neck) guest.arm('R', h.at(grip.neck[0], grip.neck[1] - rig.drop, grip.neck[2])); // an arm round her neck
      // her arms go round the guest's body, not through it (by the armpits her hands are meant to be in there)
      if (!grip.into) around(rig, guest, m.actor.body ? 0.03 : undefined); // (a person's sleeves are no plush)
    };
    await h.wait(0.45);
    rig.want.bend = grip.bend;
    rig.want.crouch = 0;
    await h.wait(0.6);

    // across the park
    const goal = nook.stand(1.15);
    const path = await h.guard(ctx.together.way(m.pos, goal));
    const speed0 = Math.min(LEGS - 0.4, Math.max(style.speed, path.length / 22));
    let hurry = 0, said = 0, wriggles = 0, hitch = 0;
    const marks = [0.22, 0.52, 0.8];
    let travelled = 0;
    const walking = h.herAlong(path, () => {
      travelled += (speed0 + hurry) * h.dt;
      hurry = Math.max(0, hurry - h.dt * 0.6);
      if (said < marks.length && travelled > path.length * marks[said] && path.length > 12) { said++; h.say('carry_mid'); }
      if (h.struggled() && h.struggle.level > 0.5 && wriggles < 3 && !ctx.together.caption.busy) {
        wriggles++;
        h.say('carry_wriggle');
        // she takes a better grip and steps out
        hitch = h.t + 0.5;
        hurry = 0.4;
      }
      rig.want.bend = grip.bend + (h.t < hitch ? 0.25 : 0);
      return speed0 + hurry;
    });
    await walking;

    // down, at her corner
    if (!h.no) await h.herTurn(yawTo(m.pos, nook.pos) + Math.PI, 0.5);
    rig.want.bend = 0.5;
    rig.want.crouch = 0.25;
    await h.wait(0.35);
    guest.setPose(null, null, 0.5);
    if (grip.neck) { grip.neck = null; guest.arm('R', null); }
    const spot = h.at(0, 0, 1.0);
    h.stand(spot, m.yaw + Math.PI, 0.6);
    h.say(h.no ? 'let_go' : 'carry_down');
    await h.wait(0.6);
    h.tick = null;
    rig.rest();
    await h.wait(1.3);
    if (!h.no) h.result.at = 'nook';
  },
};
