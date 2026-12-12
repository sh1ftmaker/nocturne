// The long hug: she kneels or bends, wraps the guest up with their arms pinned, and the camera pushes in.
// It lasts until she is done. Per character the count, the restarts, and what struggling does differ.

import { EMBRACE, embrace } from '../embrace.js';

export default {
  kind: 'hug',
  limp: true,
  warmth: 3,
  lets: true,
  styles: {
    // seconds: how long she means it to last; struggle: what wriggling does (seconds added per burst, or
    // 'forget': she only notices you at all when you wriggle); again: how many times she restarts it.
    // gap, aside, lift, kneel, crouch, bend, lean, twist put her shoulders where her short arms can go right
    // round the guest (elbows outside their shoulders and pinned arms, a mitten each side of the spine);
    // arms: changes to EMBRACE (embrace.js), e.g. y, how high on the guest's back her hands go
    default: { seconds: 10, kneel: 0, bend: 0.3, lift: 0, gap: 0.48, struggle: 0, max: 20, fleece: 0.35 },
    knight: { seconds: 12, kneel: 1, bend: 0.1, gap: 0.52, struggle: 3, max: 21, count: true, fleece: 0.25, arms: { y: 0.08 } },
    roxy: { seconds: 26, bend: 0.1, gap: 0.5, struggle: 'forget', lean: 0.06, fleece: 0.3, arms: { y: 0.18 } },
    witch: { seconds: 16, bend: 0.25, gap: 0.44, struggle: 0, fleece: 0.6, colour: '#1c0a2e', arms: { y: 0.12 } },
    pirate: { seconds: 11, bend: 0.25, gap: 0.42, struggle: 3, max: 22, squeeze: true, fleece: 0.5, colour: '#2a0710', arms: { y: 0.12 } },
    princess: { aside: 0.17, seconds: 20, bend: 0.45, lift: 0.3, gap: 0.5, struggle: 5, max: 35, again: 2, fleece: 0.75, colour: '#3a1226', arms: { y: 0.05 } },
    valkyrie: { aside: 0.05, seconds: 13, bend: 0.45, gap: 0.52, struggle: -2, pat: true, fleece: 0.15, arms: { y: 0.12 } },
  },

  async run(h) {
    const { m, rig, guest, style } = h;
    if (!await h.approach({ reach: 1.2 })) { h.result.fled = true; return; }
    const side = style.side ?? 1.3;
    let push = 0;
    h.cam = {
      pivot: (out) => guest.point('head', out).lerp(rig.point('chest'), 0.3),
      yaw: () => m.yaw + Math.PI + side,
      pitch: -0.05, dist: () => 3.4 - 1.6 * push, fov: 50, free: 0.9, clear: 1.0,
    };
    h.say('hug_start');
    rig.want.kneel = style.kneel;
    rig.want.knees = style.knees || 0;
    rig.want.bend = style.bend;
    rig.want.lean = style.lean || 0;
    rig.want.crouch = style.crouch || 0;
    rig.want.twist = style.twist || 0;
    await h.wait(0.5);

    // in
    guest.setPose(style.pose || 'hugged');
    const squeeze = { now: 0 };
    let closer = 0; // arms that do not go all the way round: she steps in (people/mascotRig.js Arm.short)
    const arms = { ...EMBRACE, ...style.arms };
    h.attach((tr) => {
      h.at((style.aside || 0) * push, style.lift * push, style.gap - squeeze.now * 0.06 - closer, tr.pos); // aside: chin over her shoulder, so her face is not behind your head
      tr.quat.setFromAxisAngle(guest.root.up, m.yaw + Math.PI);
    }, 0.5);
    h.tick = (dt) => {
      push = Math.min(1, push + dt / 2.2);
      closer += (Math.min(0.12, Math.max(rig.R.short || 0, rig.L.short || 0)) - closer) * Math.min(1, dt * 3);
      squeeze.now += ((h.struggle.level > 0.3 && style.squeeze ? 1 : 0) - squeeze.now) * Math.min(1, dt * 6);
      // her arms go right round: elbows out past the guest's shoulders, each mitten on its own side of the back
      embrace(rig, guest, arms);
      h.squash(1 - 0.12 * push - 0.08 * squeeze.now, 1 + 0.03 * push, 1 - 0.1 * push);
      h.vignette(style.fleece * push, style.colour);
    };

    let left = style.seconds, total = 0, again = style.again || 0, forgot = 0, counted = 0, mid = 0;
    const nextMid = () => 3.5 + mid * 4.5;
    await h.until(() => {
      left -= h.dt;
      total += h.dt;
      const n = h.struggled();
      const busy = h.ctx.together.caption.busy;
      if (n && h.struggle.level > 0.45) {
        if (style.struggle === 'forget') {
          // she had forgotten she was holding anybody: three reminders and she lets go
          if (!busy && ++forgot <= 3) h.say('hug_wriggle');
          if (forgot >= 3) left = Math.min(left, 1.6);
        } else if (style.struggle && !busy) {
          const cap = style.max ?? 99;
          left = Math.min(Math.max(1.5, left + style.struggle), Math.max(1.5, cap - total));
          h.say('hug_wriggle');
          if (style.count) counted = 0;
        } else if (!busy) h.say('hug_wriggle');
        h.struggle.level = 0;
      }
      if (style.count && left < 3.3 - counted * 1.1 && counted < 3 && !busy) {
        h.say('hug_count', { text: h.ctx.together.lines[m.id].hug_count?.[counted] });
        counted++;
      } else if (!busy && total > nextMid() && left > 3.5) { mid++; h.say('hug_mid'); }
      if (h.no) return true;
      if (left <= 0 && again > 0) { again--; left = 6; h.say('hug_again'); }
      return left <= 0 || total > 60;
    }, 90);

    if (style.pat && !h.no) {
      // two pats on the head, exactly
      for (let i = 0; i < 2; i++) {
        h.tick = () => rig.R.to(guest.point('headTop').setY(guest.point('headTop').y + 0.2));
        await h.wait(0.22);
        h.tick = () => rig.R.to(guest.point('headTop'));
        await h.wait(0.22);
      }
    }
    // out
    h.phase = 'out';
    h.tick = () => { push = Math.max(0, push - h.dt * 2); h.vignette(style.fleece * push); };
    h.say(h.no ? 'let_go' : 'hug_end');
    rig.rest();
    h.squash(1, 1, 1);
    guest.setPose(null);
    h.stand(h.at(0, 0, 1.0), m.yaw + Math.PI, 0.5);
    await h.wait(1.6);
  },
};
