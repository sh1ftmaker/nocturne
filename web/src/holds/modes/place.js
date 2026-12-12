// Pick up and place: she lifts the guest by the armpits and puts them where she would rather they were:
// out of the way, in the front row, next to her.
import * as THREE from 'three';
import { flatDist, yawTo } from '../../people/util.js';
import carry from './carry.js';

/** Where she wants you: the front row of a show close by, else a few steps to one side. */
function preferred(ctx, m) {
  const p = ctx.player.position;
  let show = null;
  for (const s of ctx.world.marks('SHOW') || []) {
    const d = flatDist(s.pos, p);
    if (d < 20 && d > 2.5 && Math.abs(s.pos.y - p.y) < 2 && (!show || d < show.d)) show = { s, d };
  }
  if (show) return { pos: show.s.pos.clone(), yaw: show.s.yaw };
  const side = Math.random() < 0.5 ? 1 : -1;
  for (const a of [1.4 * side, -1.4 * side, 2.4 * side, 0.6 * side]) {
    const to = new THREE.Vector3(m.pos.x + Math.sin(m.yaw + a) * 4.2, p.y, m.pos.z + Math.cos(m.yaw + a) * 4.2);
    if (!ctx.world.blocked(to, 0.5) && Math.abs(ctx.world.ground(to.x, to.z, p.y) - p.y) < 0.5) return { pos: to, yaw: null };
  }
  return { pos: p.clone(), yaw: null };
}

export default {
  kind: 'place',
  limp: true,
  warmth: 2,
  styles: { default: { speed: 1.9 } },

  async run(h) {
    const { m, rig, guest, ctx, style } = h;
    const grip = { ...carry.GRIPS.armpits, ...style.fit };
    if (!await h.approach({ reach: 1.0 })) { h.result.fled = true; return; }
    const goal = h.opts.to ? { pos: h.opts.to.clone(), yaw: h.opts.yaw ?? null } : preferred(ctx, m);
    h.cam = {
      pivot: (out) => rig.point('chest', out).lerp(guest.point('chest'), 0.5),
      yaw: () => m.yaw + Math.PI + 1.2, pitch: -0.08, dist: 4.3, fov: 55, free: 1.3,
    };
    h.say('place_start');
    rig.want.bend = 0.4;
    const held = (what) => (typeof what === 'function' ? what(guest, rig) : guest.point(what)); // (as in carry.js)
    h.tick = () => { rig.R.to(held(grip.R)); rig.L.to(held(grip.L)); };
    await h.wait(0.6);
    guest.setPose('dangle', null, 0.4);
    h.carry(grip.hips, grip.up, grip.front, 0.5, 0.02);
    h.limp = grip.limp;
    rig.want.bend = 0.05;
    await h.wait(0.7);
    // she walks you there at arm's length
    const stop = goal.pos.clone();
    const away = stop.clone().sub(m.pos).setY(0);
    const d = away.length();
    if (d > 1.2) {
      away.normalize();
      await h.herTo(stop.clone().addScaledVector(away, -0.85), style.speed, 0.15);
    }
    if (goal.yaw !== null) await h.herTurn(goal.yaw + Math.PI, 0.5);
    rig.want.bend = 0.4;
    await h.wait(0.3);
    guest.setPose(null, null, 0.4);
    const down = h.at(0, 0, 0.85);
    h.stand(down, goal.yaw ?? yawTo(down, m.pos), 0.5);
    await h.wait(0.5);
    // one pat to make it stay
    h.tick = () => { const p = guest.point('headTop'); p.y += 0.03 + Math.max(0, Math.sin(h.t * 9)) * 0.12; rig.R.to(p); rig.L.drop(); };
    h.say('place_end');
    await h.wait(0.9);
    h.tick = null;
    rig.rest();
    await h.wait(1.0);
  },
};
