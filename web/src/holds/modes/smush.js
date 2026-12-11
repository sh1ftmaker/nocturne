// Smush: on the bench in her corner she sits down next to the guest and leans until they are squashed
// against the armrest, or sits half on their lap; anywhere else she just sits on them where they stand. The guest's body
// squashes, the camera goes low. Getting up is her decision.
import * as THREE from 'three';
import { flatDist } from '../../people/util.js';
import { makeTricorn } from '../props.js';

const UP = new THREE.Vector3(0, 1, 0);

/** A bench the two of them could be on: the one in her own corner, if the guest is near it. */
function findSeat(ctx, m) {
  const nook = ctx.together.nookOf(m.id);
  if (!nook || flatDist(nook.pos, ctx.player.position) > 12 || Math.abs(nook.pos.y - ctx.player.position.y) > 1.5) return null;
  // the guest gets the end by the armrest
  return { pos: nook.local(-0.66, 0, -0.56).setY(nook.pos.y), yaw: nook.yaw, height: 0.6 };
}

export default {
  kind: 'smush',
  warmth: 3,
  styles: {
    // how: lean (tips onto you), lap (half on your lap), flop (sits on you, no bench needed)
    default: { how: 'flop', seconds: 14, lean: 0.3, tries: 1 },
    valkyrie: { how: 'lean', seconds: 24, lean: 0.42, slow: true, tries: 1, wake: true },
    pirate: { how: 'lean', seconds: 22, lean: 0.36, tries: 2, hat: true },
    princess: { how: 'lap', seconds: 20, lean: 0.12, tries: 99 },
    roxy: { how: 'flop', seconds: 13, tries: 2 },
  },

  async run(h) {
    const { m, rig, guest, style, ctx } = h;
    const seat = style.how === 'flop' || h.opts.flop ? null : h.opts.seat || findSeat(ctx, m);
    if (!await h.approach({ reach: 1.3 })) { h.result.fled = true; return; }
    if (seat) await bench(h, seat);
    else await flop(h);

    async function bench(h, seat) {
      const fwd = new THREE.Vector3(Math.sin(seat.yaw), 0, Math.cos(seat.yaw));
      const left = new THREE.Vector3(Math.cos(seat.yaw), 0, -Math.sin(seat.yaw));
      const top = seat.pos.y + seat.height;
      const lap = style.how === 'lap';
      // she takes the guest's left; the armrest is on their right
      const mine = seat.pos.clone();
      const hers = seat.pos.clone().addScaledVector(left, lap ? 0.36 : 0.7).addScaledVector(fwd, lap ? 0.16 : 0);
      const mid = mine.clone().lerp(hers, 0.5);
      h.cam = {
        pivot: (out) => out.copy(mid).setY(top + 0.55),
        yaw: seat.yaw + Math.PI + 0.3, pitch: 0.02, dist: 3.3, fov: 54, free: 0.8,
      };
      h.say('smush_start');
      // the guest is sat down first
      guest.play('sit', { fade: 0.4 });
      const sitY = top - guest.clipHips('sit');
      const lean = { now: 0, extra: 0 };
      h.attach((tr) => {
        tr.pos.copy(mine).addScaledVector(left, -0.16 * lean.now).setY(sitY);
        tr.quat.setFromAxisAngle(UP, seat.yaw).multiply(new THREE.Quaternion().setFromAxisAngle(fwd.clone().applyAxisAngle(UP, -seat.yaw), -0.3 * lean.now));
      }, 0.6);
      await h.wait(0.5);
      // then she arrives next to them, all of her
      await h.herTo(hers.clone().addScaledVector(fwd, 1.0), 2.6, 0.15);
      await h.herTurn(seat.yaw, 0.35);
      m.actor.play('sit', { seconds: 1e6 });
      const from = m.pos.clone();
      await h.over(0.6, (k) => { m.pos.lerpVectors(from, hers, k); });
      await h.wait(0.25);
      const drop = rig.point('hips').y - m.pos.y; // how high her hips are in her sitting clip
      m.pos.y = top + 0.08 - drop;
      guest.setPose('squeezed');

      let hat = null;
      h.tick = (dt) => {
        const want = Math.min(1, lean.extra + (style.slow ? Math.min(1, h.t / 14) : 1));
        lean.now += (want - lean.now) * Math.min(1, dt * (style.slow ? 1.2 : 2.5));
        // she tips over sideways onto the guest (their side is her right)
        m.root.rotation.z = (lap ? 0.5 : 1) * style.lean * lean.now;
        rig.want.lean = style.lean * 0.6 * lean.now;
        h.squash(1 - 0.3 * lean.now, 1 - 0.06 * lean.now, 1 + 0.08 * lean.now);
        if (lap) h.vignette(0.35 * lean.now, '#3a1226');
        if (hat) { guest.point('headTop', hat.position); hat.quaternion.copy(guest.bones[4].getWorldQuaternion(hat.quaternion)); }
      };

      let left$ = style.seconds, tries = 0, mid$ = 0, waved = false;
      const off = ctx.bus.on('guest:verb', (e) => { if (e.verb === 'wave') waved = true; });
      await h.until(() => {
        left$ -= h.dt;
        const busy = ctx.together.caption.busy;
        if (style.hat && !hat && h.t > 5) hat = h.prop(makeTricorn());
        if (h.struggled() && h.struggle.level > 0.5 && !busy) {
          h.struggle.level = 0;
          tries++;
          if (tries >= style.tries) left$ = Math.min(left$, 1.2);
          else { lean.extra = 0.35; h.say('smush_wriggle'); }
        }
        if (!busy && h.t > 4 + mid$ * 5.5 && left$ > 4) { mid$++; h.say('smush_mid'); }
        // waving a hand in front of her face is the only thing that works on the one who "isn't asleep"
        if (style.wake && waved) left$ = Math.min(left$, 0.3);
        return left$ <= 0;
      }, 60);
      off();

      // up she gets
      h.say('smush_end');
      h.tick = (dt) => {
        lean.now = Math.max(0, lean.now - dt * 2);
        m.root.rotation.z = style.lean * lean.now;
        h.squash(1 - 0.3 * lean.now, 1, 1);
        h.vignette(0);
      };
      rig.rest();
      m.actor.play('idle');
      const out = hers.clone().addScaledVector(fwd, 1.0);
      out.y = ctx.world.ground(out.x, out.z, seat.pos.y);
      const back = m.pos.clone();
      await h.over(0.7, (k) => { m.pos.lerpVectors(back, out, k); });
      // and the guest peels off the bench
      guest.setPose(null);
      guest.play('idle', { fade: 0.5 });
      h.stand(mine.clone().addScaledVector(fwd, 0.75).setY(seat.pos.y), seat.yaw, 0.7);
      await h.wait(1.5);
    }

    async function flop(h) {
      // no bench: she turns round and sits on the guest, who ends up flat on the ground under her
      const here = guest.root.position.clone();
      const yaw = m.yaw + Math.PI; // the way the guest was facing: at her
      const fwd = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
      h.cam = {
        pivot: (out) => out.copy(here).addScaledVector(fwd, -0.5).setY(here.y + 0.55),
        yaw: yaw + Math.PI + 0.7, pitch: -0.02, dist: 3.6, fov: 54, free: 0.9,
      };
      h.say('smush_start');
      await h.herTurn(m.yaw + Math.PI, 0.5);
      // down goes the guest: on their back, head away from her
      guest.setPose('flat', null, 0.4);
      const lie = new THREE.Quaternion().setFromAxisAngle(UP, yaw).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2));
      const flat = { now: 0 };
      h.attach((tr) => {
        tr.pos.copy(here).addScaledVector(fwd, -0.45).setY(here.y + 0.16 * (1 - 0.4 * flat.now));
        tr.quat.copy(lie);
        tr.byHips = true;
      }, 0.5);
      // and down comes she, onto their middle
      m.actor.play('sit', { seconds: 1e6 });
      const from = m.pos.clone();
      const on = here.clone().addScaledVector(fwd, -0.4);
      await h.over(0.55, (k) => { m.pos.lerpVectors(from, on, k); });
      await h.wait(0.2);
      const drop = rig.point('hips').y - m.pos.y;
      const sat = here.y + 0.36 - drop;
      h.tick = (dt) => {
        flat.now = Math.min(1, flat.now + dt * 4);
        m.pos.y = sat + (1 - flat.now) * 0.25 + Math.sin(h.t * 2.2) * 0.012;
        h.squash(1 + 0.22 * flat.now, 1, 1 - 0.5 * flat.now); // the body lies along its own Y: thinner front to back
      };
      let left = style.seconds, tries = 0, mid = 0;
      await h.until(() => {
        left -= h.dt;
        const busy = ctx.together.caption.busy;
        if (h.struggled() && h.struggle.level > 0.5 && !busy) {
          h.struggle.level = 0;
          if (++tries >= style.tries + 1) left = Math.min(left, 1);
          else h.say('smush_wriggle');
        }
        if (!busy && h.t > 4 + mid * 5 && left > 3.5) { mid++; h.say('smush_mid'); }
        return left <= 0;
      }, 60);
      h.say('smush_end');
      h.tick = null;
      m.actor.play('idle');
      const up = on.clone().addScaledVector(fwd, -1.1);
      up.y = ctx.world.ground(up.x, up.z, here.y);
      const back = m.pos.clone();
      await h.over(0.6, (k) => { m.pos.lerpVectors(back, up, k); });
      h.squash(1, 1, 1, 3);
      await h.herTurn(yaw, 0.4);
      guest.setPose(null, null, 0.6);
      h.stand(here, yaw + Math.PI, 0.8);
      await h.wait(1.6);
    }
  },
};
