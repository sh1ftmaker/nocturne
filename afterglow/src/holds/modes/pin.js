// Mitten pin: one huge mitten flat on the guest's head (or chest, or one finger on the forehead) keeps them
// where they are while she finishes what she is saying. Walking does nothing: you walk on the spot.
export default {
  kind: 'pin',
  warmth: 2,
  styles: {
    default: { where: 'headTop', gap: 0.72, lines: 2, bend: 0.15 },
    valkyrie: { where: 'headTop', gap: 0.72, lines: 3, bend: 0.1, pats: 2, untilStill: true },
    knight: { where: 'chest', gap: 0.75, lines: 3, bend: 0.2 },
    witch: { where: 'face', gap: 0.8, lines: 3, bend: 0.25 },
  },

  async run(h) {
    const { m, rig, guest, style, ctx } = h;
    if (!await h.approach({ reach: style.gap })) { h.result.fled = true; return; }
    h.cam = {
      pivot: (out) => guest.point('head', out).lerp(rig.point('chest'), 0.45),
      yaw: () => m.yaw + Math.PI / 2 + 0.25, pitch: -0.06, dist: 3.7, fov: 52, free: 1.1,
    };
    rig.want.bend = style.bend;
    const spot = guest.root.position.clone();
    const yaw = m.yaw + Math.PI;
    let pushing = 0;
    const press = { now: 0 };
    h.attach((tr) => {
      // leaning into her hand, getting nowhere
      tr.pos.copy(spot);
      tr.quat.setFromAxisAngle(guest.root.up, yaw);
    }, 0.2);
    h.tick = (dt) => {
      press.now = Math.min(1, press.now + dt * 3);
      const walking = ctx.player.keys.size > 0;
      pushing += ((walking ? 1 : 0) - pushing) * Math.min(1, dt * 6);
      if (walking) guest.locomote(2.2 + h.struggle.level * 2, dt);
      else guest.locomote(0, dt);
      const p = guest.point(style.where);
      if (style.where === 'headTop') p.y += 0.02 + (1 - press.now) * 0.5;
      rig.R.to(p);
      h.squash(1 + 0.03 * press.now, 1 - 0.05 * press.now - 0.03 * pushing, 1 + 0.03 * press.now);
    };
    await h.say('pin_start');
    let nagged = 0;
    for (let i = 0; i < style.lines; i++) {
      if (h.struggled() && nagged < 2) { nagged++; await h.say('pin_wriggle'); }
      await h.say('pin_mid', { text: ctx.together.lines[m.id].pin_mid?.[i] });
      await h.wait(0.3);
    }
    // the one on duty waits until you actually stop
    if (style.untilStill) await h.until(() => ctx.player.keys.size === 0 && h.struggle.level < 0.1, 5);
    h.say('pin_end');
    for (let i = 0; i < (style.pats || 0); i++) {
      const tap = (lift) => { h.tick = () => { const p = guest.point('headTop'); p.y += lift; rig.R.to(p); }; };
      tap(0.22);
      await h.wait(0.2);
      tap(0.01);
      await h.wait(0.2);
    }
    h.tick = null;
    h.squash(1, 1, 1);
    guest.locomote(0, 0.016);
    rig.rest();
    await h.wait(1.3);
  },
};
