// The gentler ones, which she proposes and the guest agrees to: a selfie, a dance, and an evening out (what
// used to be a date): hand in hand to her own corner, the wheel, the boats, the carousel, a dance or a
// photograph, with the scene's lines from data/dates.json answered by nod and shake, and its keepsake.
import * as THREE from 'three';
import { yawTo } from '../../people/util.js';
import { SHOULDERS, shoulders } from '../embrace.js';

const UP = new THREE.Vector3(0, 1, 0);
const fwdOf = (yaw, out = new THREE.Vector3()) => out.set(Math.sin(yaw), 0, Math.cos(yaw));
const YES = ['yes', 'love'];
const RIDES = { carousel: 'carousel', wheel: 'ferris', boat: 'boat' };

/** Hand in hand: the guest walks at her side on their own legs, a hand in hers. Returns stop(). */
export function handInHand(h, { back = 0.25, side = 0.62 } = {}) {
  const { m, rig, guest, ctx } = h;
  const at = new THREE.Vector3();
  const grip = new THREE.Vector3();
  rig.R.curl = 0.8;
  rig.R.grip = true;
  ctx.player.autopilot = () => at;
  h.tick = () => {
    // the guest is on her right, half a pace behind
    h.at(-side, 0, -back, at);
    at.y = ctx.player.position.y;
    grip.copy(rig.point('shoulderR')).lerp(guest.point('shoulderL'), 0.5);
    grip.y = guest.root.position.y + 0.98;
    rig.R.to(grip);
    guest.arm('L', grip);
  };
  return () => { ctx.player.autopilot = null; h.tick = null; rig.R.drop(); guest.arm('L', null); };
}

async function selfieShot(h) {
  const { m, rig, guest, ctx } = h;
  if (!await h.approach({ reach: 1.0 })) { h.result.fled = true; return false; }
  // side by side, both looking the way the guest's camera was
  const spot = guest.root.position.clone();
  ctx.camera.getWorldDirection(_dir).setY(0).normalize();
  const yaw = Math.atan2(-_dir.x, -_dir.z); // facing the lens
  // close enough for her arm to go round your shoulders
  const hers = spot.clone().addScaledVector(fwdOf(yaw + Math.PI / 2), h.style.beside ?? 0.62);
  const lens = spot.clone().lerp(hers, 0.5);
  h.cam = {
    pivot: (out) => out.copy(lens).setY(spot.y + 1.55),
    yaw: yaw + Math.PI, pitch: 0, dist: 2.9, fov: 44, free: 0.3, clear: 0.4,
  };
  h.stand(spot, yaw, 0.4);
  const from = m.pos.clone();
  const y0 = m.yaw;
  await h.over(0.6, (k) => { m.pos.lerpVectors(from, hers, k); m.yaw = y0 + (yaw - y0) * k; });
  m.yaw = yaw;
  // her arm round the guest's shoulders: behind their neck, the mitten on the far shoulder
  const arm = { ...SHOULDERS, top: 0.17, front: -0.04, thick: 0.1, ...h.style.arm }; // the mitten on top of the shoulder
  h.tick = () => { shoulders(rig, rig.R, guest, 'R', arm); rig.want.lean = -0.16; m.holdLook = null; };
  m.actor.play('pose', { seconds: 4 });
  await h.say('selfie');
  guest.emote('wave');
  await h.wait(0.7);
  h.flash();
  ctx.audio?.sfx?.('shutter');
  ctx.bus.emit('photo:selfie', { id: m.id });
  await h.wait(1.3);
  h.tick = null;
  rig.rest();
  return true;
}
const _dir = new THREE.Vector3();

async function danceTurn(h, seconds, each) {
  const { m, rig, guest, ctx } = h;
  if (!h.seized && !await h.approach({ reach: 0.95 })) { h.result.fled = true; return false; }
  const a = guest.root.position.clone(), b = m.pos.clone();
  const centre = a.clone().lerp(b, 0.5);
  let turn = yawTo(centre, a); // direction from the middle to the guest
  // side on, and it goes round with them, so both faces stay in the picture
  h.cam = {
    pivot: (out) => out.copy(centre).setY(centre.y + 1.45),
    yaw: () => turn + Math.PI / 2, pitch: -0.08, dist: 4.2, fov: 48, free: 1.0, rate: 5,
  };
  const { apart = 0.48, claspOut = 0.5, claspY = 1.3 } = h.style; // how close, and where the joined hands are
  const spinner = m.id === 'pirate' || m.id === 'roxy';
  let twirl = 0;
  const out = new THREE.Vector3();
  h.attach((tr) => {
    fwdOf(turn, out);
    const sway = Math.sin(h.t * 3);
    tr.pos.copy(centre).addScaledVector(out, apart + 0.02).setY(centre.y + Math.abs(sway) * 0.02);
    tr.quat.setFromAxisAngle(UP, turn + Math.PI + twirl);
  }, 0.4);
  h.tick = (dt) => {
    turn += dt * (spinner ? 0.75 : 0.45);
    fwdOf(turn, out);
    m.pos.copy(centre).addScaledVector(out, -apart);
    m.yaw = turn;
    m.moving = 0.6;
    guest.locomote(0.9, dt);
    // one pair of hands out to the side, her other hand on your shoulder
    const side = fwdOf(turn + Math.PI / 2);
    const clasp = centre.clone().addScaledVector(side, claspOut).setY(centre.y + claspY);
    if (twirl === 0) {
      rig.L.to(clasp);
      guest.arm('R', clasp);
      rig.R.to(guest.point('shoulderL'));
    } else {
      // a turn under her arm
      const high = guest.point('headTop').setY(centre.y + 2.0);
      rig.L.to(high);
      guest.arm('R', high);
      rig.R.drop();
    }
  };
  let left = seconds, spun = false;
  await h.until(() => {
    left -= h.dt;
    if (each?.()) left = Math.min(left, 1.2); // what the dance was for is over
    if (spinner && !spun && left < seconds * 0.55) {
      spun = true;
      h.over(1.3, (k) => { twirl = k * Math.PI * 2; }).then(() => { twirl = 0; }, () => {});
    }
    return left <= 0;
  }, seconds + 5);
  h.tick = null;
  rig.rest();
  guest.arm('R', null);
  return true;
}

/** A scene from dates.json, played as beats: her line, your nod or shake, her answer. */
async function beats(h, scene, lines) {
  if (scene.arrive) await h.tell(lines[scene.arrive]);
  for (const beat of scene.beats || []) {
    await h.wait(0.5);
    const text = lines[beat.line];
    if (!text) continue;
    h.tell(text, { ask: true });
    h.ctx.together.caption.hold(9);
    const answer = await h.guard(h.ctx.together.gestures.answer(h.m, { timeout: 9 }));
    h.ctx.together.caption.clear();
    const c = beat.choices || [];
    // her answers stand as: yes (a tap, or you just kept looking), yes very much (a nod), no
    const pick = answer === 'love' ? c[Math.min(1, c.length - 1)] : YES.includes(answer) || answer === 'goon' ? c[0] : c[c.length - 1];
    if (YES.includes(answer)) h.ctx.heart.warm(h.m.id, 2);
    if (pick?.line) await h.tell(lines[pick.line]);
  }
  await h.wait(0.4);
  if (scene.close) await h.tell(lines[scene.close]);
}

function reward(h, type, scene) {
  const { ctx, m } = h;
  const key = `${m.id}_${type}`;
  const done = ctx.state.get('dates.done', []);
  if (done.includes(key)) { ctx.heart.warm(m.id, 2); return; }
  done.push(key);
  ctx.state.set('dates.done', done);
  ctx.heart.warm(m.id, type === ctx.together.dates.mascots[m.id].favourite ? 12 : 8);
  if (scene.keepsake) {
    const item = { id: `date_${key}`, name: scene.keepsake.name, icon: scene.keepsake.icon, desc: scene.keepsake.desc, kind: 'keepsake' };
    ctx.inventory.add(item);
    ctx.bus.emit('heart:keepsake', { id: m.id, item });
  }
  ctx.passport.stamp(`date_${key}`);
  ctx.audio?.sfx?.('win');
  h.result.keepsake = scene.keepsake?.name || null;
}

function stallFor(ctx, m, id) {
  const named = id && ctx.world.mark('STALL', id);
  if (named) return named;
  let best = null;
  for (const s of ctx.world.marks('STALL') || []) {
    const d = s.pos.distanceTo(m.home);
    if (!best || d < best.d) best = { s, d };
  }
  return best?.s || null;
}

/** Which evening she proposes next: her favourite first, then the ones not done yet. */
export function nextEvening(ctx, id) {
  const d = ctx.together.dates.mascots[id];
  if (!d) return null;
  const done = ctx.state.get('dates.done', []);
  const open = (t) => d.scenes[t] && !(RIDES[t] && (!ctx.world.mark('RIDE', RIDES[t]) || ctx.rides?.get(RIDES[t])?.broken));
  const order = [d.favourite, ...d.places.filter((t) => t !== d.favourite)].filter(open);
  return order.find((t) => !done.includes(`${id}_${t}`)) || null;
}

const selfie = {
  kind: 'selfie',
  warmth: 2,
  async run(h) { await selfieShot(h); await h.wait(0.6); },
};

const dance = {
  kind: 'dance',
  warmth: 3,
  async run(h) {
    h.say('dance');
    await danceTurn(h, 10);
    h.m.actor.play('curtsy');
    await h.wait(1.4);
  },
};

const evening = {
  kind: 'evening',
  asks: true,
  warmth: 0,
  can: (ctx, id, opts) => !!(opts?.type || nextEvening(ctx, id)),
  async run(h) {
    const { m, rig, guest, ctx } = h;
    const data = ctx.together.dates;
    const lines = data.lines;
    const type = h.opts.type || nextEvening(ctx, m.id);
    const scene = data.mascots[m.id]?.scenes[type];
    if (!scene) return;
    h.result.type = type;
    const player = ctx.player;
    const p = player.position;

    // she comes and takes your hand
    await h.until(() => ctx.mascots.walk(m, p, 2.6, h.dt, 1.0) || m.stuck > 1, 6);
    if (Math.hypot(p.x - m.pos.x, p.z - m.pos.z) > 4.5) { h.result.fled = true; return; }
    h.say('lead_start');
    const nook = ctx.together.nookOf(m.id);
    const ride = RIDES[type] && ctx.world.mark('RIDE', RIDES[type]);
    // a treat is shared at her stall (the nearest one to her post if the park has moved it)
    const stall = type === 'treat' ? stallFor(ctx, m, data.mascots[m.id].stall) : null;
    const goal = ride ? ride.pos.clone() : stall ? stall.pos.clone() : nook.stand(1.5);
    const path = await h.guard(ctx.together.way(p, goal));
    const letGo = handInHand(h);
    const walks = [1, 2, 3].map((i) => lines[`${m.id}_date_walk${i}`]).filter(Boolean);
    let said = 0, pulled = 0;
    await h.wait(0.8);
    await h.herAlong(path, () => {
      // pulling back on her hand three times ends it: it is an invitation, not a carry
      if (h.struggle.back - pulled >= 3) return 999;
      if (said < walks.length && h.t > 4 + said * 7 && !ctx.together.caption.busy) h.tell(walks[said++]);
      const gap = Math.hypot(p.x - m.pos.x, p.z - m.pos.z);
      return gap > 2.4 ? 0.5 : 1.9;
    }, 0, Math.max(0, path.length - (ride ? 2.5 : stall ? 1.8 : 0.2)));
    letGo();
    if (h.struggle.back - pulled >= 3) {
      await h.tell(lines[`${m.id}_date_letgo`]);
      h.result.fled = true;
      return;
    }

    if (ride) {
      // at the gate, hand in hand; then on
      m.yaw = yawTo(m.pos, p);
      await beats(h, scene, lines);
      reward(h, type, scene);
      setTimeout(() => ctx.rides?.board(RIDES[type], m.id), 50);
      return;
    }
    if (stall) {
      // side by side at the counter; she holds the treat between you
      m.yaw = yawTo(m.pos, p);
      h.tick = () => { rig.R.to(guest.point('chest').lerp(rig.point('chest'), 0.5)); };
      await beats(h, scene, lines);
      h.tick = null;
      rig.rest();
      ctx.bus.emit('food:eat', { id: 'shared', with: m.id });
    } else if (type === 'dance') {
      if (!await h.approach({ reach: 0.95 })) return;
      const talk = beats(h, scene, lines);
      let over = false;
      talk.then(() => { over = true; }, () => { over = true; });
      await danceTurn(h, 90, () => over);
      await talk;
    } else if (type === 'photo') {
      if (!await h.approach({ reach: 1.0 })) return;
      await beats(h, { arrive: scene.arrive, beats: scene.beats }, lines);
      await selfieShot(h);
      if (scene.close) await h.tell(lines[scene.close]);
    } else {
      // her bench: you on the right, her on the left with an arm along the back of it
      h.seize();
      const seatY = nook.pos.y + 0.6;
      const mine = nook.local(-0.42, 0, -0.56);
      const hers = nook.local(0.36, 0, -0.56);
      h.cam = {
        pivot: (out) => out.copy(nook.local(0, 0, -0.5)).setY(seatY + 0.6),
        yaw: nook.yaw + Math.PI - 0.3, pitch: 0.02, dist: 3.2, fov: 50, free: 0.9,
      };
      guest.play('sit', { fade: 0.4 });
      const sitY = seatY - guest.clipHips('sit');
      h.attach((tr) => { tr.pos.copy(mine).setY(sitY); tr.quat.setFromAxisAngle(UP, nook.yaw); }, 0.7);
      await h.herTo(nook.local(0.36, 0, 0.5).setY(nook.pos.y), 2, 0.15);
      await h.herTurn(nook.yaw, 0.35);
      m.actor.play('sit', { seconds: 1e6 });
      const from = m.pos.clone();
      await h.over(0.6, (k) => { m.pos.lerpVectors(from, hers, k); });
      await h.wait(0.25);
      m.pos.y = seatY + 0.08 - (rig.point('hips').y - m.pos.y);
      h.tick = () => { rig.R.to(guest.point('shoulderL')); m.root.rotation.z = -0.1; };
      await beats(h, scene, lines);
      h.tick = null;
      rig.rest();
      m.actor.play('idle');
      const out = nook.local(0.5, 0, 0.9).setY(nook.pos.y);
      const back = m.pos.clone();
      await h.over(0.6, (k) => { m.pos.lerpVectors(back, out, k); });
      guest.play('idle', { fade: 0.4 });
      h.stand(nook.local(-0.42, 0, 0.5).setY(nook.pos.y), nook.yaw, 0.6);
      await h.wait(0.9);
    }
    reward(h, type, scene);
    await h.wait(0.6);
  },
};

export default [selfie, dance, evening];
