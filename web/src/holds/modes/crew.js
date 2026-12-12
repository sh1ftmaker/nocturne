// Holds that take several of a crew (people/crew.js) at once: a hug with the others closing in from behind, a
// carry-off over the heads of two with the rest running alongside, and a walk hand in hand with one on each
// side. The one the hold was started on leads; h.also() brings in the others. A no ends any of them for all
// (h.no, holds/engine.js).
import * as THREE from 'three';
import { LEGS, carriedQuat } from '../engine.js';
import { dampAngle, wrapAngle, yawTo } from '../../people/util.js';
import hug from './hug.js';

const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _e = new THREE.Vector3(), _l = new THREE.Vector3();
const _q = new THREE.Quaternion();
const helpers = (ctx, id) => { const m = ctx.mascots.get(id); return m?.crew ? m.crew.helpers(m) : []; };

// ---------------------------------------------------------------- group hug
// where the others stand, in radians round the guest from the one who hugs (she is at 0), and how far from them:
// at the guest's sides, so behind the guest stays open, for the camera and as the way out (their hair hides
// everything from any other side). They turn their faces that way by OUT.
const CLOSE = [1.65, -1.65];
const SNUG = 0.52;
const OUT = 0.8;

/** One of the others: runs up, presses in, an arm round the one in front and the other round whoever is beside her. */
function joiner(h, o, rig, angle) {
  const { m, guest, ctx } = h;
  let t = 0, stage = 'come', k = 0;
  const from = new THREE.Vector3();
  let yaw0 = 0;
  const sin = Math.sin, cos = Math.cos;
  const slot = (r, out) => {
    const a = m.yaw + Math.PI + angle; // from the guest towards the hugger is yaw + PI
    guest.point('hips', out);
    return out.set(out.x + sin(a) * r, m.pos.y, out.z + cos(a) * r);
  };
  return (dt) => {
    t += dt;
    if (h.phase === 'out') {
      if (stage !== 'out') { stage = 'out'; rig.rest(); from.copy(o.pos); k = 0; if (!h.no) o.actor.play('cheer'); }
      k = Math.min(1, k + dt / 0.7);
      slot(1.5, _a);
      _b.lerpVectors(from, _a, k * k * (3 - 2 * k));
      ctx.world.walk?.(o.pos, _b.x - o.pos.x, _b.z - o.pos.z, 0.4);
      return;
    }
    if (stage === 'come') {
      // round to her side first, not through the two of them
      slot(1.5, _a);
      ctx.mascots.walk(o, _a, 3.4, dt, 0.25);
      if (h.seized && (Math.hypot(o.pos.x - _a.x, o.pos.z - _a.z) < 0.45 || t > 5)) { stage = 'in'; from.copy(o.pos); yaw0 = o.yaw; }
      return;
    }
    k = Math.min(1, k + dt / 0.7);
    const s = k * k * (3 - 2 * k);
    slot(SNUG, _a);
    const side = angle > 0 ? 1 : -1; // at the hugger's right (1) or left
    const in0 = yawTo(_a, guest.point('hips', _b)) - side * OUT;
    o.pos.lerpVectors(from, _a, s);
    o.yaw = yaw0 + wrapAngle(in0 - yaw0) * s;
    if (k < 0.5) return;
    rig.want.bend = 0.12;
    // one arm round the hugger's shoulders, the other across the guest's back
    const near = side > 0 ? 'L' : 'R', off = side > 0 ? 'R' : 'L';
    const up = o.actor.body;
    const reach = (arm, x, z, y) => {
      _c.set(x, y, z);
      guest.point('hips', _b);
      // the elbow goes out round them
      _e.copy(rig.point(`shoulder${arm === rig.R ? 'R' : 'L'}`, _l)).lerp(_c, 0.5);
      _e.x += (_e.x - _b.x) * 0.55;
      _e.z += (_e.z - _b.z) * 0.55;
      _e.y = y - 0.1;
      _l.copy(_c).sub(_e).normalize();
      arm.wrap(_c, _e, _l);
    };
    const hx = sin(m.yaw), hz = cos(m.yaw);
    reach(rig[near], m.pos.x - hx * 0.08 + hz * -side * up.half * 0.9, m.pos.z - hz * 0.08 + hx * side * up.half * 0.9, m.pos.y + up.shoulder - 0.1);
    guest.point('back', _c);
    reach(rig[off], _c.x + (o.pos.x - _c.x) * 0.12, _c.z + (o.pos.z - _c.z) * 0.12, _c.y + (side > 0 ? 0.12 : -0.16));
  };
}

export const grouphug = {
  ...hug,
  kind: 'grouphug',
  limp: true,
  warmth: 4,
  can: (ctx, id) => helpers(ctx, id).length > 0,
  async run(h) {
    h.style = { ...h.style, ...h.ctx.holds.mode('hug').styles.default, ...h.m.styles?.hug, seconds: 13, max: 20, fleece: 0.08, side: 0.45, aside: 0.19 };
    const join = [];
    h.crowd = (dt) => { for (const f of join) f(dt); };
    helpers(h.ctx, h.id).slice(0, CLOSE.length).forEach((o, i) => { const rig = h.also(o); if (rig) join.push(joiner(h, o, rig, CLOSE[i])); });
    h.opts.view = { back: 1.7, up: 0.05, pitch: -0.1, ...h.opts.view };
    h.lines = { hug_start: 'grouphug_start', hug_mid: 'grouphug_mid' };
    await hug.run(h);
  },
};

// ---------------------------------------------------------------- group carry
// over their heads, face up, feet first: one ahead under the knees, one behind under the shoulders
const APART = 1.12;

export const groupcarry = {
  kind: 'groupcarry',
  limp: true,
  lets: true,
  warmth: 5,
  can: (ctx, id) => helpers(ctx, id).length > 0,
  styles: { default: { speed: 2.8 } },
  async run(h) {
    const { m, rig, guest, ctx } = h;
    const nook = h.opts.to || m.corner?.();
    if (!nook) return;
    const all = helpers(ctx, h.id);
    const back = all[0];
    const rigB = back && h.also(back);
    if (!rigB) { h.result.fled = true; return; }
    const friends = all.slice(1, 3).map((o) => ({ o, rig: h.also(o) })).filter((x) => x.rig);
    const b = m.actor.body;
    // each of the two who run alongside has the side she is already on
    const q0 = ctx.player.position, lx0 = Math.cos(yawTo(q0, m.pos)), lz0 = -Math.sin(yawTo(q0, m.pos));
    const across = (f) => (f.o.pos.x - q0.x) * lx0 + (f.o.pos.z - q0.z) * lz0;
    if (friends[1]) { const first = across(friends[0]) >= across(friends[1]) ? 1 : -1; friends[0].side = first; friends[1].side = -first; }
    else if (friends[0]) friends[0].side = across(friends[0]) >= 0 ? 1 : -1;
    const trail = [];
    let lifted = 0, down = false;

    // those who run alongside, fists in the air
    const beside = (f, i, dt) => {
      if (trail.length) rig.local(f.side * 1.45, 0, -0.55 + i * 0.5, _a);
      else _a.set(q0.x + lx0 * f.side * 1.6, f.o.pos.y, q0.z + lz0 * f.side * 1.6); // not in the way of the lift
      const gap = Math.hypot(f.o.pos.x - _a.x, f.o.pos.z - _a.z);
      if (gap > 0.25) ctx.mascots.walk(f.o, _a, THREE.MathUtils.clamp(gap * 2.2 + (m.moving || 0) * 0.7, 1, 5.5), dt, 0.1);
      if (gap < 0.6 || !m.moving) f.o.yaw = dampAngle(f.o.yaw, m.moving ? m.yaw : yawTo(f.o.pos, m.pos), 6, dt);
      const beat = Math.sin(h.t * 7 + i * 1.7);
      for (const [arm, s] of [[f.rig.L, 1], [f.rig.R, -1]]) {
        f.rig.local(s * 0.34, b.shoulder + b.arm * 0.86 + beat * s * 0.1, 0.16, _a);
        arm.curl = 0.85;
        arm.to(_a);
      }
    };
    h.crowd = (dt) => {
      friends.forEach((f, i) => beside(f, i, dt));
      if (!trail.length) { // coming: to the guest's other side
        guest.point('hips', _b);
        _a.copy(ctx.player.position).multiplyScalar(2).sub(m.pos).sub(ctx.player.position).setY(0).normalize().multiplyScalar(0.95).add(ctx.player.position);
        if (ctx.mascots.walk(back, _a, 3.6, dt, 0.15) || h.seized) back.yaw = dampAngle(back.yaw, yawTo(back.pos, ctx.player.position), 8, dt);
      }
    };

    if (!await h.approach({ reach: 0.95, speed: 3.6 })) { h.result.fled = true; return; }
    h.cam = {
      pivot: (out) => guest.point('hips', out).lerp(m.pos, 0.25),
      yaw: () => m.yaw + Math.PI + 0.75, pitch: -0.1, dist: 5.4, fov: 56, free: 1.6,
    };
    h.say('groupcarry_start');
    await h.until(() => Math.hypot(back.pos.x - ctx.player.position.x, back.pos.z - ctx.player.position.z) < 1.25 || back.stuck > 1, 3);

    const refused = async () => { // a no before the lift: hands off, and nobody goes anywhere
      for (const r of [rig, rigB, ...friends.map((f) => f.rig)]) r.rest();
      guest.setPose(null, null, 0.3);
      h.crowd = null;
      h.say('let_go');
      await h.wait(0.8);
    };
    if (h.no) { await refused(); return; }

    // one at each end, both facing the way they will go
    const centre = guest.root.position.clone();
    const yaw = yawTo(centre, m.pos);
    const ahead = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
    const fromM = m.pos.clone(), fromB = back.pos.clone(), yM = m.yaw, yB = back.yaw;
    const toM = centre.clone().addScaledVector(ahead, APART * 0.5).setY(m.pos.y), toB = centre.clone().addScaledVector(ahead, -APART * 0.5).setY(back.pos.y);
    trail.push(toB.clone(), toM.clone());
    for (const r of [rig, rigB]) { r.want.crouch = 0.35; r.want.bend = 0.25; }
    guest.setPose('armsUp');
    await h.over(0.6, (k) => {
      m.pos.lerpVectors(fromM, toM, k); m.yaw = yM + wrapAngle(yaw - yM) * k;
      back.pos.lerpVectors(fromB, toB, k); back.yaw = yB + wrapAngle(yaw - yB) * k;
    });

    if (h.no) { await refused(); return; }

    // up: the palms under the body are what carries it, as high as the arms go
    const palms = b.shoulder + b.arm * 1.04;
    guest.setPose('surf', null, 0.6);
    h.limp = ['pelvis', 'torso', 'right_shin', 'left_shin'];
    h.attach((tr) => {
      const sway = m.moving ? Math.sin(h.t * 6.2) * 0.035 : Math.sin(h.t * 1.8) * 0.01;
      tr.pos.copy(m.pos).lerp(back.pos, 0.5);
      tr.pos.y += palms + 0.13 + sway - (rig.drop + rigB.drop) * 0.5;
      const along = yawTo(back.pos, m.pos);
      carriedQuat([0, 0.06 + sway * 0.8, -1], [sway * 1.5, 1, 0.06], along, tr.quat);
      tr.byHips = true;
    }, 0.9);
    const hold = (r, who, L, R, toHips) => {
      for (const [arm, s] of [[r.L, 1], [r.R, -1]]) {
        // the side of the guest that is on this side of her
        guest.point(L, _a); guest.point(R, _b);
        const lx = Math.cos(who.yaw), lz = -Math.sin(who.yaw);
        const leftOne = (_a.x - _b.x) * lx + (_a.z - _b.z) * lz > 0;
        const p = (s > 0) === leftOne ? _a : _b;
        guest.point('hips', _c);
        p.lerp(_c, toHips).y -= 0.12;
        p.x += lx * s * 0.05; p.z += lz * s * 0.05;
        arm.curl = 0.12;
        _e.set(lx * s * 0.9 + Math.sin(who.yaw) * 0.35, -0.5, lz * s * 0.9 + Math.cos(who.yaw) * 0.35);
        arm.to(p, _e.clone());
      }
    };
    h.tick = (dt) => {
      lifted = Math.min(1, lifted + dt / 0.9);
      hold(rig, m, 'kneeL', 'kneeR', 0.2);
      hold(rigB, back, 'shoulderL', 'shoulderR', 0.12);
      // the one behind follows in the steps of the one ahead
      if (down) return;
      if (trail[trail.length - 1].distanceTo(m.pos) > 0.12) trail.push(m.pos.clone());
      let left = APART;
      _a.copy(m.pos);
      for (let i = trail.length - 1; i >= 0 && left > 0; i--) {
        const d = _a.distanceTo(trail[i]);
        if (d >= left) { _a.lerp(trail[i], left / d); left = 0; } else { left -= d; _a.copy(trail[i]); }
      }
      while (trail.length > 40) trail.shift();
      back.pos.x = _a.x; back.pos.z = _a.z;
      back.pos.y = ctx.world.ground(_a.x, _a.z, _a.y + 0.4);
      back.yaw = dampAngle(back.yaw, yawTo(back.pos, m.pos), 9, dt);
      back.moving = m.moving;
    };
    for (const r of [rig, rigB]) { r.want.crouch = 0; r.want.bend = 0; }
    await h.wait(1.1);
    for (const f of friends) f.o.actor.flash?.('joy', 2);

    // off they go
    const path = ctx.together.route(m.pos, nook.stand(1.15));
    const speed = Math.min(LEGS, Math.max(h.style.speed, path.length / 24));
    let said = 0, gone = 0, eased = 0;
    await h.herAlong(path, () => {
      eased = Math.min(1, eased + h.dt / 0.8); // not off like a shot with somebody overhead
      gone += speed * eased * h.dt;
      if (said < 3 && gone > path.length * [0.15, 0.45, 0.75][said] && !ctx.together.caption.busy) {
        const who = [back, friends[0]?.o || m, friends[1]?.o || back][said++];
        h.say('groupcarry_mid', { who });
      }
      h.struggled();
      return speed * eased;
    });

    // down between the two of them, on the side there is room
    down = true;
    for (const r of [rig, rigB]) { r.want.crouch = 0.3; r.want.bend = 0.2; }
    await h.wait(0.4);
    const mid = m.pos.clone().lerp(back.pos, 0.5);
    const side = m.yaw + Math.PI / 2;
    let spot = null;
    for (const s of [1, -1]) {
      _a.set(mid.x + Math.sin(side) * s * 0.95, mid.y, mid.z + Math.cos(side) * s * 0.95);
      if (!ctx.world.blocked?.(_a, 0.35) && Math.abs(ctx.world.ground(_a.x, _a.z, mid.y + 0.3) - mid.y) < 0.5) { spot = _a.clone(); break; }
    }
    // whoever was running on that side makes room
    h.tick = null;
    rig.rest(); rigB.rest();
    guest.setPose(null, null, 0.6);
    spot ||= mid;
    h.stand(spot, yawTo(spot, mid) , 0.7);
    h.say(h.no ? 'let_go' : 'groupcarry_down');
    h.crowd = null;
    for (const f of friends) { f.rig.rest(); if (f.o.pos.distanceTo(spot) < 1) ctx.world.walk?.(f.o.pos, (f.o.pos.x - mid.x) * 0.6, (f.o.pos.z - mid.z) * 0.6, 0.4); }
    await h.wait(0.5);
    for (const o of [m, ...h.others]) { o.yaw = yawTo(o.pos, spot); if (!h.no) o.actor.play(o === m ? 'cheer' : ['cheer', 'giggle', 'wave'][o.nth % 3]); }
    await h.wait(1.4);
    if (!h.no) h.result.at = 'nook';
  },
};

// ---------------------------------------------------------------- hand in hand
const BESIDE = 0.74; // metres from the guest's middle to hers
export const hands = {
  kind: 'hands',
  lets: true,
  warmth: 3,
  can: (ctx, id) => !!ctx.mascots.get(id)?.crew,
  styles: { default: { speed: 1.55 } },
  async run(h) {
    const { m, rig, guest, ctx } = h;
    const goal = h.opts.to || m.crew.stroll(m) || m.corner?.()?.stand(1.15);
    if (!goal) return;
    const player = ctx.player;
    const p = player.position;
    const got = await h.until(() => h.no || ctx.mascots.walk(m, p, 3, h.dt, 1.0) || m.stuck > 1, 7);
    if (h.no || (!got && Math.hypot(p.x - m.pos.x, p.z - m.pos.z) > 2)) { h.result.fled = true; return; }
    const mate = helpers(ctx, h.id)[0];
    const rig2 = mate ? h.also(mate) : null;
    h.say('hands_start');
    // the guest walks in the middle on their own legs: the leader on their left, the other on their right
    const path = ctx.together.route(p, goal);
    const line = { pos: p.clone(), yaw: player.heading };
    const at = new THREE.Vector3();
    const place = (who, s, dt) => {
      const sin = Math.sin(line.yaw), cos = Math.cos(line.yaw);
      _a.set(line.pos.x + cos * s * BESIDE + sin * 0.12, who.pos.y, line.pos.z - sin * s * BESIDE + cos * 0.12);
      const gap = Math.hypot(_a.x - who.pos.x, _a.z - who.pos.z);
      if (gap > 0.04) ctx.mascots.walk(who, _a, THREE.MathUtils.clamp(gap * 3 + line.speed, 0.4, 4), dt, 0.02);
      who.yaw = dampAngle(who.yaw, line.yaw, 8, dt);
      who.moving = line.speed > 0.1 ? line.speed : gap > 0.15 ? 1 : 0;
      return gap;
    };
    const clasp = (r, side, mine, yours, who) => {
      // the joined hands hang between them and a little ahead, clear of her hair, and swing as they walk
      const sin = Math.sin(line.yaw), cos = Math.cos(line.yaw);
      r.point(`shoulder${mine}`, _c).lerp(guest.point(`shoulder${yours}`, _b), 0.52);
      const swing = line.speed > 0.1 ? Math.sin(h.t * 4.6) * 0.1 : 0;
      _c.x += sin * (0.2 + swing); _c.z += cos * (0.2 + swing);
      _c.y = guest.root.position.y + 1.0 + Math.abs(swing) * 0.4;
      if (player.legs?.held) { // limp between them, by the wrists
        const cos1 = Math.cos(line.yaw), sin1 = Math.sin(line.yaw), s1 = yours === 'L' ? 1 : -1;
        _c.set(line.pos.x + cos1 * s1 * BESIDE * 0.6 + sin1 * (0.2 + swing), who.pos.y + 1.12, line.pos.z - sin1 * s1 * BESIDE * 0.6 + cos1 * (0.2 + swing));
      }
      r[mine].curl = 0.7;
      r[mine].grip = true;
      r[mine].to(_c);
      guest.arm(yours, _c);
      return who;
    };
    line.speed = 0;
    player.autopilot = () => at.copy(line.pos);
    let near = 9, near2 = 9;
    h.tick = (dt) => {
      near = place(m, 1, dt);
      if (mate) near2 = place(mate, -1, dt);
      if (near < 0.35) clasp(rig, 1, 'R', 'L', m);
      if (mate && near2 < 0.35) clasp(rig2, -1, 'L', 'R', mate);
    };
    await h.until(() => near < 0.2 && (!mate || near2 < 0.2), 3.5);
    h.limp = mate ? ['left_hand', 'right_hand'] : ['left_hand'];
    let s = 0, said = 0;
    const dir = new THREE.Vector3();
    const len = Math.min(path.length, 45);
    await h.until(() => {
      if (h.no || h.struggle.back > 1) { h.no = h.result.no = true; return true; } // pulling back is a no here
      h.struggled();
      const lag = Math.hypot(p.x - line.pos.x, p.z - line.pos.z);
      line.speed += ((lag > 0.9 ? 0.2 : h.style.speed) - line.speed) * Math.min(1, h.dt * 3);
      s += line.speed * h.dt;
      if (path.direct) {
        const end = path.points[path.points.length - 1];
        const d = Math.hypot(end.x - line.pos.x, end.z - line.pos.z);
        dir.set((end.x - line.pos.x) / (d || 1), 0, (end.z - line.pos.z) / (d || 1));
        ctx.world.walk?.(line.pos, dir.x * line.speed * h.dt, dir.z * line.speed * h.dt, 0.5);
        if (d < 0.5) return true;
      } else { path.at(Math.min(s, path.length), _b, dir); line.pos.set(_b.x, ctx.world.ground(_b.x, _b.z, _b.y + 0.5), _b.z); }
      if (dir.lengthSq() > 1e-6) line.yaw = dampAngle(line.yaw, Math.atan2(dir.x, dir.z), 4, h.dt);
      if (said < 2 && s > len * [0.3, 0.7][said] && !ctx.together.caption.busy) h.say('hands_mid', { who: said++ && mate ? mate : m });
      return s >= len;
    }, 45);
    line.speed = 0;
    h.limp = null;
    h.say(h.no ? 'let_go' : 'hands_end');
    h.tick = null;
    player.autopilot = null;
    rig.rest(); rig2?.rest();
    guest.arm('L', null); guest.arm('R', null);
    for (const o of [m, ...h.others]) { o.moving = 0; if (!h.no) o.actor.play(o === m ? 'giggle' : 'wave'); }
    await h.wait(1.2);
  },
};

export default [grouphug, groupcarry, hands];
