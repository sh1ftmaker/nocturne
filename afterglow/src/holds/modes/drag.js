// Drag: she takes the guest's wrist and tows them to her ride, a show or the quest board at her pace. The
// guest's own legs do the walking (player.autopilot) and the guest's own camera stays, but steering is
// ignored; pulling back only makes her pull harder, a shake of the head makes her let go. Ends when you are there, and if "there" is a ride, you
// are on it, and so is she (modules/rides.js).
import * as THREE from 'three';
import { RIDE_OF } from '../director.js';

function target(ctx, id) {
  const own = ctx.mascots.get(id).dragTo?.(); // a wanderer has no land of her own: somewhere near
  if (own) return own;
  const ride = RIDE_OF[id] && ctx.world.mark('RIDE', RIDE_OF[id]);
  if (ride) return { pos: ride.pos.clone(), ride: RIDE_OF[id] };
  if (id === 'princess') { const s = ctx.world.mark('SHOW', 'cabaret'); if (s) return { pos: s.pos.clone() }; }
  const stamp = ctx.world.mark('STAMP', ctx.world.zoneAt(ctx.mascots.get(id).home));
  const home = ctx.mascots.get(id).home;
  return { pos: (stamp ? stamp.pos : home).clone() };
}

export default {
  kind: 'drag',
  warmth: 3,
  lets: true,
  target,
  styles: {
    default: { speed: 3.0 },
    roxy: { speed: 4.2 },
    pirate: { speed: 3.8 },
    witch: { speed: 2.4 },
    princess: { speed: 2.9 },
  },

  async run(h) {
    const { m, rig, guest, style, ctx } = h;
    const player = ctx.player;
    const goal = h.opts.to ? { pos: h.opts.to.clone(), ride: h.opts.ride } : target(ctx, m.id);
    // she comes and gets the wrist; the guest keeps their own camera
    const p = player.position;
    const got = await h.until(() => h.no || ctx.mascots.walk(m, p, 3.6, h.dt, 1.25) || m.stuck > 1, 7);
    const letGo = async () => {
      h.tick = null;
      player.autopilot = null;
      h.limp = null;
      rig.rest();
      guest.arm('R', null);
      guest.setPose(null, null, 0.4);
      h.say('let_go');
      await h.wait(1.2);
    };
    if (h.no) { await letGo(); return; }
    const far = () => Math.hypot(p.x - m.pos.x, p.z - m.pos.z);
    if (!got && far() > 4.5) { h.result.fled = true; return; }
    if (far() > 1.6 || Math.abs(m.pos.y - p.y) > 0.5) {
      // something was in her way; she is not having that
      const from = m.pos.clone();
      const to = p.clone().addScaledVector(from.clone().sub(p).setY(0).normalize(), 1.2);
      to.y = ctx.world.ground(to.x, to.z, p.y);
      await h.over(0.4, (k) => { m.pos.lerpVectors(from, to, k); });
    }
    h.say('drag_start');
    guest.setPose('dragged');
    rig.L.curl = 0.8; // fingers closed on the wrist
    rig.L.grip = true;
    const trail = [m.pos.clone()];
    const behind = new THREE.Vector3().copy(p);
    const grip = new THREE.Vector3();
    let slow = 0, heels = 0, said = 0;
    player.autopilot = () => behind;
    h.limp = ['right_hand'];
    h.tick = () => {
      // her left hand has the right wrist; the arm between them is straight
      grip.copy(rig.point('shoulderL')).lerp(guest.point('shoulderR'), 0.5);
      grip.y = guest.root.position.y + (style.gripY || 1.12);
      if (player.legs?.held) rig.local(0.3, style.gripY || 1.12, -0.38, grip); // limp: the guest comes along behind her hand
      rig.L.to(grip);
      guest.arm('R', grip);
      rig.want.twist = 0.25;
      // the guest follows the path she took, a pace and a bit behind
      if (trail[trail.length - 1].distanceTo(m.pos) > 0.25) trail.push(m.pos.clone());
      let back = (style.back || 0.8) + slow * 0.3;
      let i = trail.length - 1;
      behind.copy(m.pos);
      while (i >= 0 && back > 0) {
        const d = behind.distanceTo(trail[i]);
        if (d >= back) { behind.lerp(trail[i], back / d); back = 0; } else { back -= d; behind.copy(trail[i]); i--; }
      }
      if (trail.length > 40) trail.shift();
    };
    await h.wait(0.5);
    const path = await h.guard(ctx.together.way(p, goal.pos));
    const stop = Math.max(0, path.length - 2.2);
    await h.herAlong(path, () => {
      slow = Math.max(0, slow - h.dt * 0.8);
      const busy = ctx.together.caption.busy;
      if (h.struggle.back > heels && !busy && heels < 3) {
        heels = h.struggle.back;
        slow = 1;
        h.say('drag_heels');
      }
      h.struggled();
      if (!busy && h.t > 3.5 + said * 5 && said < 3) { said++; h.say('drag_mid'); }
      // she waits for nobody, but a rope has two ends
      const gap = Math.hypot(player.position.x - m.pos.x, player.position.z - m.pos.z);
      return style.speed * (1 - 0.55 * slow) * (gap > 3 ? 0.4 : 1);
    }, 0, stop);
    if (h.no) { await letGo(); return; }
    h.say('drag_end');
    await h.wait(1.4);
    h.result.at = goal.ride || 'there';
    if (goal.ride) {
      h.result.ride = goal.ride;
      // in the front row before you can turn round
      setTimeout(() => ctx.rides?.board(goal.ride, m.id), 50);
    }
  },
};
