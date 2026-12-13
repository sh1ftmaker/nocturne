// One of her own for each of them (bible/v3/cast.md):
//   witch     hat      puts her hat over you; step out and she drops it on you again
//   pirate    cling    hides behind you and holds on (she is afraid of heights, and of looking afraid)
//   princess  preen    takes your chin and fixes your hair; look away and she turns your face back
//   valkyrie  inspect  holds you up at arm's length and turns you round to check you over
import * as THREE from 'three';
import { carriedQuat } from '../engine.js';
import { makeHat } from '../props.js';
import { EMBRACE, embrace } from '../embrace.js';

const UP = new THREE.Vector3(0, 1, 0);
const fwdOf = (yaw, out = new THREE.Vector3()) => out.set(Math.sin(yaw), 0, Math.cos(yaw));
// the pirate's cling from behind (see embrace.js)
const CLING = { ...EMBRACE, at: 'front', y: -0.02 };
const one = (kind, id, warmth, run, style = {}) => ({ kind, warmth, only: true, styles: { [id]: style }, can: (ctx, who) => who === id, run });

const hat = one('hat', 'witch', 3, async (h) => {
  const { m, rig, guest } = h;
  if (!await h.approach({ reach: 1.25 })) { h.result.fled = true; return; }
  const cover = h.prop(makeHat());
  const spot = guest.root.position.clone();
  const gyaw = m.yaw + Math.PI;
  let down = 0, wobble = 0, away = 0;
  h.cam = {
    pivot: (out) => out.copy(guest.root.position).setY(spot.y + 1.2).lerp(rig.point('chest'), 0.35),
    yaw: () => m.yaw + Math.PI / 2 + 0.5, pitch: -0.1, dist: 4.4, fov: 54, free: 1.2,
  };
  h.say('special_start');
  rig.R.to(h.at(-0.2, 2.5, 0.3));
  h.attach((tr) => {
    tr.pos.copy(spot).addScaledVector(fwdOf(gyaw + Math.PI / 2), away);
    tr.quat.setFromAxisAngle(UP, gyaw);
  }, 0.2);
  guest.setPose('tucked');
  const walkOnSpot = (dt) => { if (h.ctx.player.keys.size) guest.locomote(2.4, dt); else guest.locomote(0, dt); };
  h.tick = (dt) => {
    wobble = Math.max(0, wobble - dt * 2);
    cover.position.copy(guest.root.position);
    cover.position.y = spot.y + 0.42 + (1 - down) * 2.3;
    cover.rotation.set(Math.sin(h.t * 13) * 0.07 * wobble, gyaw, Math.cos(h.t * 11) * 0.07 * wobble);
    h.vignette(down * 0.5, '#12061c');
    h.squash(1, 1 - 0.05 * down, 1);
    walkOnSpot(dt);
    if (down > 0.9) rig.R.to(guest.point('headTop').setY(spot.y + 2.1));
  };
  await h.wait(0.6);
  await h.over(0.45, (k) => { down = k; });
  h.ctx.audio.duck?.(true);
  let steps = 0, escaped = false, said = 0;
  await h.until(() => {
    if (h.struggled()) { wobble = 1; steps++; }
    if (!h.ctx.together.caption.busy && h.t > 3 + said * 3.2 && said < 2) { said++; h.say('special_mid'); }
    if (steps >= 5 && !escaped) return true;
    return false;
  }, 9);
  if (steps >= 5) {
    // out from under it, for about a second
    escaped = true;
    await h.over(0.5, (k) => { down = 1 - k; away = 0.9 * k; });
    h.say('special_again');
    m.actor.play('giggle');
    await h.wait(0.9);
    await h.over(0.35, (k) => { down = k; });
    await h.wait(4.5);
  }
  h.ctx.audio.duck?.(false);
  h.say('special_end');
  await h.over(0.6, (k) => { down = 1 - k; });
  cover.visible = false;
  guest.setPose(null);
  h.vignette(0);
  // and she flattens your hair for you
  h.tick = () => { const p = guest.point('headTop'); p.y += Math.max(0, Math.sin(h.t * 8)) * 0.1; rig.R.to(p); };
  const from = m.pos.clone();
  const to = guest.root.position.clone().addScaledVector(fwdOf(gyaw), 0.8);
  await h.over(0.4, (k) => { m.pos.lerpVectors(from, to, k); });
  await h.wait(0.9);
  h.tick = null;
  rig.rest();
  await h.wait(0.9);
});

const cling = one('cling', 'pirate', 3, async (h) => {
  const { m, rig, guest, ctx } = h;
  if (!await h.approach({ reach: 1.0 })) { h.result.fled = true; return; }
  const spot = guest.root.position.clone();
  let gyaw = m.yaw + Math.PI;
  let turn = 0;
  h.cam = {
    pivot: (out) => guest.point('chest', out),
    yaw: () => gyaw + Math.PI + 0.55, pitch: -0.06, dist: 3.6, fov: 54, free: 0.5,
  };
  h.say('special_start');
  // round the back of the guest in two quick steps
  const a0 = m.yaw + Math.PI; // angle from the guest to her, as a yaw
  await h.over(0.6, (k) => {
    const a = a0 + Math.PI * k + Math.PI;
    m.pos.set(spot.x + Math.sin(a) * (1.0 - 0.45 * k), spot.y, spot.z + Math.cos(a) * (1.0 - 0.45 * k));
    m.yaw = a + Math.PI;
    m.moving = 3;
  });
  const st = h.style;
  const arms = { ...CLING, ...st.arms };
  rig.want.crouch = st.crouch;
  rig.want.bend = st.bend;
  guest.setPose('hugged');
  let squeeze = 0, said = 0;
  h.attach((tr) => { tr.pos.copy(spot); tr.quat.setFromAxisAngle(UP, gyaw + turn); }, 0.2);
  h.tick = (dt) => {
    // you are her shield: whichever way you turn, she is behind you
    turn += (THREE.MathUtils.clamp(h.look.yaw, -0.5, 0.5) * 0.8 - turn) * Math.min(1, dt * 3);
    const back = gyaw + turn + Math.PI;
    // (aside: her face over one of your shoulders, not in the back of your head)
    m.pos.set(spot.x + Math.sin(back) * st.dist + Math.cos(back) * st.aside, spot.y, spot.z + Math.cos(back) * st.dist - Math.sin(back) * st.aside);
    m.yaw = back + Math.PI;
    squeeze = Math.max(0, squeeze - dt);
    if (h.struggled()) squeeze = 1;
    // both arms round the front of the guest, each mitten on its own side of their chest
    embrace(rig, guest, arms);
    // she peeks round one side, then thinks better of it
    rig.want.lean = Math.sin(h.t * 0.9) > 0.6 ? st.peek : 0;
    h.squash(1 - 0.12 * squeeze - 0.04, 1 + 0.03 * squeeze, 1 - 0.08 * squeeze);
    if (!ctx.together.caption.busy && h.t > 3.2 + said * 3.6 && said < 3) { said++; h.say('special_mid'); }
  };
  await h.wait(12.5);
  h.say('special_end');
  h.tick = null;
  rig.rest();
  guest.setPose(null);
  h.squash(1, 1, 1);
  await h.wait(1.6);
}, { dist: 0.58, aside: 0, crouch: 0.25, bend: 0, peek: 0.3, arms: { y: -0.02, thick: 0.09 } }); // how far behind you she is, and how low

const preen = one('preen', 'princess', 3, async (h) => {
  const { m, rig, guest, ctx } = h;
  if (!await h.approach({ reach: 0.78 })) { h.result.fled = true; return; }
  // close: what the guest sees is mostly her face
  h.cam = {
    pivot: (out) => guest.point('head', out).lerp(rig.point('head'), 0.4),
    yaw: () => m.yaw + Math.PI + 0.42, pitch: 0.12, dist: 1.75, fov: 46, free: 1.0, clear: 0.5, shoulder: 0.25,
  };
  rig.want.bend = 0.22;
  h.say('special_start');
  let looked = 0, strays = 0, away = 0;
  h.tick = (dt) => {
    // one hand has your chin, the other is doing something to your hair
    const face = guest.point('face');
    rig.R.to(face.setY(face.y - 0.13));
    const top = guest.point('headTop');
    top.x += Math.sin(h.t * 5) * 0.06;
    top.y += 0.02 + Math.max(0, Math.sin(h.t * 5)) * 0.04;
    rig.L.to(top);
    const off = Math.abs(h.look.yaw) > 0.3 || Math.abs(h.look.pitch) > 0.3;
    if (off) away += dt; else { away = 0; looked += dt; }
    if (away > 0.7) {
      // she turns your face back
      strays++;
      away = -1.2;
      if (!ctx.together.caption.busy) h.say('special_mid');
    }
    if (away < 0) { h.look.yaw *= Math.exp(-6 * dt); h.look.pitch *= Math.exp(-6 * dt); away = Math.min(0, away + dt); }
    if (h.struggled()) looked = Math.max(0, looked - 1);
  };
  await h.until(() => looked > 7.5, 22);
  h.result.strays = strays;
  h.say('special_end');
  h.tick = () => { const p = guest.point('headTop'); p.y += Math.max(0, Math.sin(h.t * 9)) * 0.09; rig.L.to(p); rig.R.drop(); };
  await h.wait(0.9);
  h.tick = null;
  rig.rest();
  await h.wait(1.3);
});

const inspect = one('inspect', 'valkyrie', 3, async (h) => {
  const { m, rig, guest, ctx } = h;
  if (!await h.approach({ reach: 1.0 })) { h.result.fled = true; return; }
  h.cam = {
    pivot: (out) => rig.point('chest', out).lerp(guest.point('chest'), 0.5),
    yaw: () => m.yaw + Math.PI + 1.2, pitch: -0.06, dist: 4.1, fov: 54, free: 1.2,
  };
  h.say('special_start');
  rig.want.bend = 0.4;
  h.tick = () => { rig.R.to(guest.point('armpitL')); rig.L.to(guest.point('armpitR')); };
  await h.wait(0.6);
  guest.setPose('dangle', null, 0.4);
  let spin = 0;
  h.attach((tr) => {
    const [, up, ahead] = m.styles?.place?.fit?.hips || [0, 1.5, 0.78]; // (as far as her arms go)
    rig.local(0, up - rig.drop + Math.sin(h.t * 1.6) * 0.008, ahead, tr.pos);
    carriedQuat([0, 1, 0], [Math.sin(spin), 0, -Math.cos(spin)], m.yaw, tr.quat);
    tr.byHips = true;
  }, 0.5);
  rig.want.bend = 0.04;
  h.tick = () => {
    // her hands stay where they are; you turn between them
    rig.R.to(h.at(-0.2, 0, 0).sub(m.pos).add(guest.point('chest')));
    rig.L.to(h.at(0.2, 0, 0).sub(m.pos).add(guest.point('chest')));
    if (h.struggled()) h.squash(0.94, 1.04, 0.94); else h.squash(1, 1, 1, 2);
  };
  await h.wait(1.0);
  await h.say('special_mid', { text: ctx.together.lines.valkyrie.special_mid[0] });
  h.say('special_mid', { text: ctx.together.lines.valkyrie.special_mid[1] });
  await h.over(2.6, (k) => { spin = k * Math.PI * 2; });
  spin = 0;
  await h.say('special_mid', { text: ctx.together.lines.valkyrie.special_mid[2] });
  h.say('special_end');
  rig.want.bend = 0.4;
  await h.wait(0.3);
  guest.setPose(null, null, 0.4);
  h.stand(h.at(0, 0, 0.85), m.yaw + Math.PI, 0.5);
  await h.wait(0.6);
  h.tick = null;
  rig.rest();
  await h.wait(1.1);
});

export default [hat, cling, preen, inspect];
