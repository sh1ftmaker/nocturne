// Block: she plants herself in the guest's way, arms out. The guest is not held: they can walk, and walking
// into her bounces them back. She wants a nod. Yes gets what she was after; no gets it anyway, mostly.
import * as THREE from 'three';
import { yawTo } from '../../people/util.js';

export default {
  kind: 'block',
  asks: true, // a shake is an answer to her, not a way out
  warmth: 1,
  only: true, // not everybody does this
  styles: {
    roxy: { yes: 'drag', no: 'carry', patience: 14 },
    witch: { yes: 'hug', no: null, patience: 16 },
    princess: { yes: 'place', no: 'carry', patience: 14 },
  },
  can: (ctx, id) => ['roxy', 'witch', 'princess'].includes(id),

  async run(h) {
    const { m, rig, style, ctx } = h;
    const player = ctx.player;
    const p = player.position;
    const dir = new THREE.Vector3();
    const want = new THREE.Vector3();
    const heading = () => {
      // the way the guest is trying to go: their feet if they are moving, else the way they face
      if (player.speed > 0.6) dir.set(Math.sin(player.heading), 0, Math.cos(player.heading));
      else if (dir.lengthSq() === 0) dir.set(m.pos.x - p.x, 0, m.pos.z - p.z).normalize();
      return dir;
    };
    // she gets in front, quickly
    await h.until(() => {
      want.copy(p).addScaledVector(heading(), 1.9);
      return ctx.mascots.walk(m, want, 5.5, h.dt, 0.3) || m.stuck > 0.8;
    }, 4);
    if (Math.hypot(p.x - m.pos.x, p.z - m.pos.z) > 5) { h.result.fled = true; return; }
    let bounces = 0, lastBounce = -9;
    h.tick = (dt) => {
      // arms out; she sidesteps to stay between the guest and wherever they are heading
      rig.R.to(h.at(-0.95, 1.5, 0.1));
      rig.L.to(h.at(0.95, 1.5, 0.1));
      want.copy(p).addScaledVector(heading(), 1.7);
      if (Math.hypot(want.x - m.pos.x, want.z - m.pos.z) > 0.35) ctx.mascots.walk(m, want, 4.2, dt, 0.2);
      m.yaw = yawTo(m.pos, p);
      const dx = p.x - m.pos.x, dz = p.z - m.pos.z;
      const d = Math.hypot(dx, dz);
      if (d < 1.05 && h.t - lastBounce > 0.7) {
        lastBounce = h.t;
        bounces++;
        player.push((dx / d) * 5.5, (dz / d) * 5.5);
        ctx.audio?.sfx?.('bump');
        m.actor.play('giggle');
        if (bounces <= 3) h.say('block_bounce');
      }
    };
    let answer = await h.ask('block_start', style.patience);
    if (answer === 'ignored' && Math.hypot(p.x - m.pos.x, p.z - m.pos.z) < 8) answer = 'no';
    h.tick = null;
    rig.rest();
    if (answer === 'leave' || answer === 'ignored') return;
    const yes = answer === 'yes' || answer === 'love';
    await h.say(yes ? 'block_yes' : 'block_no');
    const then = yes ? style.yes : style.no;
    if (then && ctx.holds.mode(then)) h.next = { kind: ctx.together.director.inOrder(then, m.id) };
    else await h.wait(yes ? 0.3 : 2.5);
  },
};
