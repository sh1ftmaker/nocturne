// Wrap: under the knight's cape, under the witch's cape, inside the pirate's coat. She pulls the guest in
// against her side, the cloth closes round them, and she walks with them inside. The view is from inside:
// mostly cloth, a slot of park ahead, sound muffled.
import * as THREE from 'three';
import { makeWrap } from '../props.js';
import { SHOULDERS, shoulders } from '../embrace.js';

export default {
  kind: 'wrap',
  warmth: 3,
  styles: {
    // side: how far out at her left you are tucked in; arm: changes to SHOULDERS (embrace.js)
    default: { colour: '#b3122f', lining: '#3a0a14', seconds: 13, walk: 9, speed: 1.25, out: 0, side: 0.5 },
    knight: { colour: '#b3122f', lining: '#3a0a14', seconds: 13, walk: 9, speed: 1.3, out: 2, side: 0.64 }, // two steps back and you are out
    witch: { colour: '#4b2a86', lining: '#160a26', seconds: 14, walk: 8, speed: 1.0, side: 0.52 },
    pirate: { colour: '#8d1530', lining: '#2a0a10', seconds: 15, walk: 12, speed: 1.7, side: 0.6 },
  },

  async run(h) {
    const { m, rig, guest, style, ctx } = h;
    if (!await h.approach({ reach: 1.15 })) { h.result.fled = true; return; }
    const cloth = h.prop(makeWrap(style.colour, style.lining));
    const shut = { now: 0, want: 0 };
    let pulled = 0;
    let inside = 0; // 0 the camera watches from outside, 1 it is in there with you
    const fwd = new THREE.Vector3();
    h.cam = {
      // from outside while it closes; then from where your eyes are
      pivot: (out) => (inside > 0.5 ? guest.point('face', out).addScaledVector(fwd.set(Math.sin(m.yaw), 0, Math.cos(m.yaw)), 0.1) : guest.point('chest', out).lerp(rig.point('chest'), 0.4)),
      yaw: () => (inside > 0.5 ? m.yaw : m.yaw + Math.PI + 0.6),
      pitch: -0.04, dist: () => (inside > 0.5 ? 0.12 : 3.9), fov: 62, free: 0.7, clear: 0, rate: 3.5,
    };
    h.say('wrap_start');
    // she turns side-on and tucks the guest in at her left, both facing the same way
    await h.herTurn(m.yaw + Math.PI / 2, 0.45);
    guest.setPose('tucked');
    h.attach((tr) => {
      h.at(style.side, 0, 0.12, tr.pos); // far enough out that your head clears her shoulder
      tr.quat.setFromAxisAngle(guest.root.up, m.yaw);
    }, 0.5);
    const arm = { ...SHOULDERS, ...style.arm };
    h.tick = (dt) => {
      shut.now += (shut.want - shut.now) * Math.min(1, dt * 3);
      cloth.set(shut.now);
      pulled += (inside - pulled) * Math.min(1, dt * 4);
      cloth.scale.y = 1 + 0.3 * pulled; // over your head once you are in
      cloth.position.copy(guest.root.position);
      cloth.rotation.y = m.yaw + 0.35 * (1 - shut.now);
      // her arm holds it shut round the far shoulder: behind the guest's neck, the mitten on top of it
      shoulders(rig, rig.L, guest, 'L', arm);
      rig.want.lean = -0.12 * shut.now;
      if (m.moving) guest.locomote(m.moving, dt); else guest.locomote(0, dt);
      h.vignette(inside * 0.82, style.lining);
    };
    shut.want = 1;
    await h.wait(1.3);
    inside = 1;
    await h.wait(0.45);
    ctx.player.avatar.visible = false; // your own head is not in your way
    ctx.audio.duck?.(true);
    await h.wait(0.8);

    // a walk, you inside
    const ahead = h.at(0, 0, style.walk);
    const path = await h.guard(ctx.together.way(m.pos, ahead));
    let said = 0, outs = 0, early = false;
    const length = Math.min(path.length, style.walk * 1.6);
    const walking = h.herAlong(path, () => {
      if (h.struggle.back >= style.out && style.out) early = true;
      if (h.struggled() && h.struggle.level > 0.5 && !ctx.together.caption.busy && outs < 2) { outs++; h.say('wrap_wriggle'); }
      if (!ctx.together.caption.busy && h.t > 4 + said * 4.5) { said++; h.say('wrap_mid'); }
      return early ? 99 : style.speed;
    }, 0, length);
    await walking;
    if (!early) await h.until(() => h.struggle.back >= style.out && style.out > 0, Math.max(0.5, style.seconds - h.t));

    // open
    ctx.audio.duck?.(false);
    ctx.player.avatar.visible = true;
    inside = 0;
    h.say('wrap_end');
    await h.wait(0.5);
    shut.want = 0;
    await h.wait(1.0);
    guest.setPose(null);
    rig.rest();
    h.stand(h.at(1.05, 0, 0.1), m.yaw - Math.PI / 2, 0.6);
    await h.herTurn(m.yaw + Math.PI / 2, 0.5);
    await h.wait(0.8);
  },
};
