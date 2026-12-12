// Tug of war: two of them, one of you. Each has an arm. They pull in turn and bicker; the guest goes back
// and forth between them and can lean one way with the movement keys. Whoever gets the guest over the line
// keeps them, and hugs them to prove it.
import * as THREE from 'three';
import { yawTo } from '../../people/util.js';

const UP = new THREE.Vector3(0, 1, 0);

export default {
  kind: 'tug',
  limp: true,
  warmth: 3,
  can: (ctx, id, opts) => !!(opts?.other ? ctx.mascots.get(opts.other) : true),

  async run(h) {
    const { m, rig, guest, ctx } = h;
    const otherId = h.opts.other || ['knight', 'roxy', 'witch', 'pirate', 'princess', 'valkyrie']
      .filter((id) => id !== m.id && ctx.mascots.get(id))
      .sort((a, b) => ctx.mascots.get(a).pos.distanceTo(m.pos) - ctx.mascots.get(b).pos.distanceTo(m.pos))[0];
    const o = ctx.mascots.get(otherId);
    if (!o) return;
    if (!await h.approach({ reach: 1.05 })) { h.result.fled = true; return; }
    const rig2 = h.also(o);
    if (!rig2) { h.result.fled = true; return; }
    const centre = guest.root.position.clone();
    // the first one has the guest's left side; the other comes round to the right
    const yaw = yawTo(centre, m.pos) - Math.PI / 2; // the guest faces square to the rope
    const line = new THREE.Vector3(Math.sin(yaw + Math.PI / 2), 0, Math.cos(yaw + Math.PI / 2)); // towards her
    const spotA = centre.clone().addScaledVector(line, 1.15);
    const spotB = centre.clone().addScaledVector(line, -1.15);
    h.cam = {
      pivot: (out) => out.copy(centre).setY(centre.y + 1.35),
      yaw: yaw + Math.PI, pitch: -0.1, dist: 5.2, fov: 54, free: 0.7,
    };
    h.say('tug_mine');
    guest.setPose('pulled');
    const fromA = m.pos.clone();
    h.over(0.5, (k) => { m.pos.lerpVectors(fromA, spotA, k); m.yaw = yawTo(m.pos, centre); }).catch(() => {});
    // the other one arrives at a run
    if (o.pos.distanceTo(centre) > 14) o.pos.copy(centre).addScaledVector(line, -9).setY(ctx.world.ground(centre.x - line.x * 9, centre.z - line.z * 9, centre.y));
    await h.until(() => ctx.mascots.walk(o, spotB, 5.5, h.dt, 0.2) || o.stuck > 0.8, 5);
    const fromB = o.pos.clone();
    await h.over(0.3, (k) => { o.pos.lerpVectors(fromB, spotB, k); o.yaw = yawTo(o.pos, centre); });

    let x = 0; // -1 the other one has you, +1 she has
    let pulling = 1, pullT = 0, says = 0;
    const lean = new THREE.Quaternion();
    const push = new THREE.Vector3();
    const bias = (ctx.heart.warmth(m.id) - ctx.heart.warmth(o.id)) * 0.002;
    h.attach((tr) => {
      tr.pos.copy(centre).addScaledVector(line, x * 0.42);
      tr.quat.setFromAxisAngle(UP, yaw).multiply(lean.setFromAxisAngle(new THREE.Vector3(0, 0, 1), -x * 0.32));
    }, 0.3);
    h.limp = ['left_hand', 'right_hand'];
    h.tick = (dt) => {
      pullT += dt;
      if (pullT > 0.85) { pullT = 0; pulling = -pulling; }
      const heave = Math.sin(Math.min(1, pullT / 0.35) * Math.PI) * 1.5;
      const mine = h.push(push).dot(line);
      x = THREE.MathUtils.clamp(x + (pulling * heave * 0.55 + mine * 0.5 + bias + (h.t > 9 ? Math.sign(x || 1) * 0.3 : 0)) * dt, -1.05, 1.05);
      // each has an arm and leans back on it
      const ga = guest.point('handL'), gb = guest.point('handR');
      rig.R.to(ga); rig.L.to(ga);
      rig2.R.to(gb); rig2.L.to(gb);
      guest.arm('L', rig.point('handR').lerp(rig.point('handL'), 0.5));
      guest.arm('R', rig2.point('handR').lerp(rig2.point('handL'), 0.5));
      rig.want.bend = -0.12 - (pulling > 0 ? 0.14 * heave : 0);
      rig2.want.bend = -0.12 - (pulling < 0 ? 0.14 * heave : 0);
      m.pos.copy(spotA).addScaledVector(line, x * 0.3 + (pulling > 0 ? heave * 0.06 : 0));
      o.pos.copy(spotB).addScaledVector(line, x * 0.3 - (pulling < 0 ? heave * 0.06 : 0));
      m.yaw = yawTo(m.pos, centre);
      o.yaw = yawTo(o.pos, centre);
      h.squash(1 + 0.1 * Math.abs(heave) * 0.4, 1 - 0.03 * heave * 0.4, 1);
      if (!ctx.together.caption.busy && h.t > 2 + says * 2.6 && says < 5) { says++; h.say('tug_mine', { who: says % 2 ? o : m }); }
    };
    await h.until(() => Math.abs(x) >= 1, 15);
    const won = x >= 0 ? m : o;
    const lost = won === m ? o : m;
    h.tick = null;
    h.limp = ['pelvis', 'torso'];
    (won === m ? rig2 : rig).rest();
    guest.arm(won === m ? 'R' : 'L', null);
    h.squash(1, 1, 1);
    lost.actor.play('shy');
    await h.say('tug_lose', { who: lost });
    await h.say('tug_win', { who: won });
    h.result.winner = won.id;
    ctx.heart.warm(won.id, 2);
    if (ctx.holds.mode('hug')) h.next = { kind: 'hug', id: won.id };
  },
};
