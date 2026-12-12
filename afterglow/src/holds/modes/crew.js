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

// ---------------------------------------------------------------- keeping together
// With the guest between them they go as one, along a route that is known to be clear: nobody looks for her own
// way, so nobody is left hanging behind a lamp post with the guest's hand in hers.

/** Of a few places to go, the one with a proper way there that is not far: { goal, path }, or null. */
async function wayTo(h, from, next, { tries = 4, near = 60 } = {}) {
  const { ctx } = h;
  let best = null;
  for (let i = 0; i < tries; i++) {
    const goal = next();
    if (!goal) break;
    const path = await h.guard(ctx.together.way(from, goal.stand ? goal.stand(1.15) : goal));
    if (path.direct || path.length < 3) continue; // no way there on foot
    if (!best || path.length < best.path.length) best = { goal, path };
    if (path.length < near) break;
  }
  return best;
}

/** How far to a side (1 left, -1 right) of a point somebody can walk there: one of `steps`, or 0 for nowhere. */
function besides(ctx, p, yaw, side, steps) {
  for (const o of steps) {
    const x = p.x + Math.cos(yaw) * side * o, z = p.z - Math.sin(yaw) * side * o;
    if (ctx.world.hasFloor && !ctx.world.hasFloor(x, z)) continue;
    const y = ctx.world.ground(x, z, p.y + 0.3);
    if (Math.abs(y - p.y) < 0.4 && ctx.together.room(x, y, z, 0.3)) return o;
  }
  return 0;
}

/** Straight there at no more than `speed`: the places given out above are clear, and so is the way between them. */
function glide(ctx, who, to, speed, dt) {
  const dx = to.x - who.pos.x, dz = to.z - who.pos.z, d = Math.hypot(dx, dz);
  const k = d > 1e-4 ? Math.min(1, (speed * dt) / d) : 0;
  who.pos.x += dx * k; who.pos.z += dz * k;
  who.pos.y = ctx.world.ground(who.pos.x, who.pos.z, to.y + 0.4);
  who.stuck = 0;
  return d * (1 - k);
}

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
      slot(SNUG, _b);
      if (!ctx.together.room(_b.x, _b.y, _b.z, 0.2)) return; // a wall there: she looks on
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
    let there = h.opts.to ? { goal: h.opts.to } : await wayTo(h, m.pos, () => m.corner?.(), { near: 70 });
    if (!h.opts.to && !(there?.path.length < 110)) { // every corner is a long way round: somewhere down their own street will do
      const street = await wayTo(h, m.pos, () => { const p = m.crew.stroll(m); return p && { stand: () => p }; });
      if (street && !(there?.path.length < street.path.length)) there = street;
    }
    if (!there) { h.result.fled = true; return; }
    const nook = there.goal;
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
    const back2 = (d, out) => { // a point d metres back along the way they came
      out.copy(m.pos);
      for (let i = trail.length - 1; i >= 0 && d > 0; i--) {
        const n = out.distanceTo(trail[i]);
        if (n >= d) { out.lerp(trail[i], d / n); d = 0; } else { d -= n; out.copy(trail[i]); }
      }
      return out;
    };
    const beside = (f, i, dt) => {
      if (trail.length && h.lifted) {
        // at her side where there is room, else behind the two of them
        back2(0.75 - i * 0.4, _a);
        f.out = (f.out || 0) + (besides(ctx, _a, m.yaw, f.side, [1.45, 1.2]) - (f.out || 0)) * Math.min(1, dt * 4);
        const inside = f.out > 0.9;
        if (!inside) back2(APART + 0.95 + i * 0.85, _a);
        _a.x += Math.cos(m.yaw) * f.side * (inside ? f.out : 0); _a.z -= Math.sin(m.yaw) * f.side * (inside ? f.out : 0);
        const far = Math.hypot(f.o.pos.x - _a.x, f.o.pos.z - _a.z);
        const v = THREE.MathUtils.clamp(far * 3 + (m.moving || 0) * 0.9, 0.5, 6.5);
        const left = glide(ctx, f.o, _a, v, dt);
        f.o.moving = m.moving || (left > 0.15 ? v : 0);
        f.o.yaw = dampAngle(f.o.yaw, m.yaw, 6, dt);
        fists(f, i);
        return;
      }
      if (trail.length) rig.local(f.side * 1.45, 0, -0.55 + i * 0.5, _a);
      else _a.set(q0.x + lx0 * f.side * 1.6, f.o.pos.y, q0.z + lz0 * f.side * 1.6); // not in the way of the lift
      const gap = Math.hypot(f.o.pos.x - _a.x, f.o.pos.z - _a.z);
      if (gap > 0.25) ctx.mascots.walk(f.o, _a, THREE.MathUtils.clamp(gap * 2.2 + (m.moving || 0) * 0.7, 1, 5.5), dt, 0.1);
      if (gap < 0.6 || !m.moving) f.o.yaw = dampAngle(f.o.yaw, m.moving ? m.yaw : yawTo(f.o.pos, m.pos), 6, dt);
      fists(f, i);
    };
    const fists = (f, i) => {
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
    let yaw = yawTo(centre, m.pos);
    for (const turn of [0, 0.5, -0.5, 1, -1, 1.57, -1.57]) { // the way there is room for both of them
      const a = yaw + turn, x = Math.sin(a) * APART * 0.5, z = Math.cos(a) * APART * 0.5;
      if (ctx.together.room(centre.x + x, m.pos.y, centre.z + z, 0.3) && ctx.together.room(centre.x - x, m.pos.y, centre.z - z, 0.3)) { yaw = a; break; }
    }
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
      back2(APART, _a);
      while (trail.length > 48) trail.shift();
      back.pos.x = _a.x; back.pos.z = _a.z;
      back.pos.y = ctx.world.ground(_a.x, _a.z, _a.y + 0.4);
      back.yaw = dampAngle(back.yaw, yawTo(back.pos, m.pos), 9, dt);
      back.moving = m.moving;
    };
    for (const r of [rig, rigB]) { r.want.crouch = 0; r.want.bend = 0; }
    await h.wait(1.1);
    for (const f of friends) f.o.actor.flash?.('joy', 2);

    // off they go
    const path = await h.guard(ctx.together.way(m.pos, nook.stand(1.15)));
    if (!h.opts.to) path.length = Math.min(path.length, 75); // from some decks everything is a long way round: far enough is far enough
    h.lifted = true;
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
const WIDTHS = [BESIDE, 0.6, 0.48]; // and closer, where it is narrow
const FILE = 0.85;   // metres ahead of the guest and behind them, in single file
export const hands = {
  kind: 'hands',
  lets: true,
  warmth: 3,
  can: (ctx, id) => !!ctx.mascots.get(id)?.crew,
  styles: { default: { speed: 1.55 } },
  async run(h) {
    const { m, rig, guest, ctx } = h;
    const any = () => m.crew.stroll(m) || m.corner?.()?.stand(1.15);
    const player = ctx.player;
    const p = player.position;
    const got = await h.until(() => h.no || ctx.mascots.walk(m, p, 3, h.dt, 1.0) || m.stuck > 1, 7);
    if (h.no || (!got && Math.hypot(p.x - m.pos.x, p.z - m.pos.z) > 2)) { h.result.fled = true; return; }
    const mate = helpers(ctx, h.id)[0];
    const rig2 = mate ? h.also(mate) : null;
    // the guest is in the middle: the leader on their left, the other on their right. The three of them are places
    // on one route, `s` metres along it
    const way = h.opts.to ? { path: await h.guard(ctx.together.way(p, h.opts.to)) } : await wayTo(h, p, any);
    const path = way?.path;
    if (!path || path.direct) { h.result.fled = true; return; }
    h.say('hands_start');
    const line = { pos: p.clone(), yaw: player.heading, speed: 0 };
    const at = new THREE.Vector3(), dir = new THREE.Vector3(), ahead = new THREE.Vector3(), dir2 = new THREE.Vector3();
    let s = 0;
    // side: metres beside the guest; along: metres ahead on the route (single file, where there is no room beside them)
    const trio = [{ who: m, r: rig, side: 1, mine: 'R', yours: 'L' }];
    if (rig2) trio.push({ who: mate, r: rig2, side: -1, mine: 'L', yours: 'R' });
    for (const o of trio) Object.assign(o, { out: BESIDE, along: 0, with: false, held: false, file: false, roomy: 0, t: 0 });
    const place = (o, dt) => {
      const { who, side } = o;
      // beside the guest as wide as there is room here and a step further on, hand in hand all the same
      let room = besides(ctx, line.pos, line.yaw, side, WIDTHS);
      if (room && line.speed > 0.1) {
        path.at(Math.min(path.length, s + 0.9), ahead, dir2);
        ahead.y = ctx.world.ground(ahead.x, ahead.z, ahead.y + 0.5);
        room = Math.min(room, besides(ctx, ahead, Math.atan2(dir2.x, dir2.z), side, WIDTHS));
      }
      if (!room) { o.file = true; o.roomy = 0; } else if ((o.roomy += dt) > 0.5) o.file = false; // not in and out between two posts
      const file = o.file;
      const k = Math.min(1, dt * 5);
      o.out += ((file ? 0 : room) - o.out) * k;
      o.along += ((file ? side * FILE : 0.12) - o.along) * k;
      if (!file && Math.abs(o.along - 0.12) < 0.02) o.along = 0.12;
      const on = s + o.along;
      if (on > 0 && on < path.length) path.at(on, _a, dir2); else _a.copy(line.pos).addScaledVector(dir2.set(Math.sin(line.yaw), 0, Math.cos(line.yaw)), o.along);
      _a.x += Math.cos(line.yaw) * side * o.out; _a.z -= Math.sin(line.yaw) * side * o.out;
      _a.y = line.pos.y;
      const gap = Math.hypot(_a.x - who.pos.x, _a.z - who.pos.z);
      o.t += dt;
      if (!o.with) { // still coming
        if (gap > 0.3 && o.t < 2.2) ctx.mascots.walk(who, _a, THREE.MathUtils.clamp(gap * 3, 0.6, 4), dt, 0.02);
        else o.with = true;
      }
      if (o.with) {
        glide(ctx, who, _a, Math.max(2.5, gap * 6), dt);
        who.moving = line.speed > 0.1 ? line.speed : gap > 0.15 ? 1 : 0;
      }
      who.yaw = dampAngle(who.yaw, line.yaw, 8, dt);
      return gap;
    };
    const clasp = (o) => {
      // the joined hands hang between them and a little ahead, clear of her hair, and swing as they walk
      const { who, r, mine, yours } = o;
      const sin = Math.sin(line.yaw), cos = Math.cos(line.yaw);
      const swing = line.speed > 0.1 ? Math.sin(h.t * 4.6) * 0.1 : 0;
      if (player.legs?.held) { // limp between them, by the wrists
        _c.copy(line.pos).lerp(who.pos, 0.6);
        _c.y = who.pos.y + 1.12;
      } else {
        r.point(`shoulder${mine}`, _c).lerp(guest.point(`shoulder${yours}`, _b), 0.52);
        _c.y = guest.root.position.y + 1.0 + Math.abs(swing) * 0.4;
      }
      const lead = (o.out / BESIDE) * 0.2 + swing;
      _c.x += sin * lead; _c.z += cos * lead;
      r[mine].curl = 0.7;
      r[mine].grip = true;
      r[mine].to(_c);
      guest.arm(yours, _c);
    };
    player.autopilot = () => at.copy(line.pos);
    h.tick = (dt) => {
      for (const o of trio) {
        o.gap = place(o, dt);
        if (o.with && o.gap < 0.5) o.held = true;
        if (o.held) clasp(o); // and from then on always: where her hand is, the guest's is
      }
    };
    await h.until(() => trio.every((o) => o.held), 4);
    h.limp = trio.filter((o) => o.held).map((o) => (o.yours === 'L' ? 'left_hand' : 'right_hand'));
    if (!h.limp.length) { h.result.fled = true; return; }
    let said = 0;
    const len = Math.min(path.length, 45);
    await h.until(() => {
      if (h.no || h.struggle.back > 1) { h.no = h.result.no = true; return true; } // pulling back is a no here
      h.struggled();
      const lag = Math.hypot(p.x - line.pos.x, p.z - line.pos.z);
      line.speed += ((lag > 0.9 ? 0.2 : h.style.speed) - line.speed) * Math.min(1, h.dt * 3);
      s += line.speed * h.dt;
      path.at(Math.min(s, path.length), _b, dir);
      line.pos.set(_b.x, ctx.world.ground(_b.x, _b.z, _b.y + 0.5), _b.z);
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
