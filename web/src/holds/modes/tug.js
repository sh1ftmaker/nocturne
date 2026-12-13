// Tug of war: two of them want you and neither lets go. Each has an arm; whoever else is about takes hold behind one or the
// other (a crew behind its own) and heaves; people come to watch. You go back and forth between them and can lean one way with
// the movement keys. Whoever gets you over the line keeps you, and hugs you to prove it; the other does not forget it
// (people/minds.js). Who starts it: holds/director.js contest(), people/minds.js `claim`. A shake of the head ends it.
import * as THREE from 'three';
import { pick, rand, yawTo } from '../../people/util.js';

const UP = new THREE.Vector3(0, 1, 0), ROLL = new THREE.Vector3(0, 0, 1);
const ARM = 1.15;      // metres from the guest to the two who have hold of them
const BEHIND = 0.95;   // and from each to the next behind
const TEAM = 2;        // at most this many behind each
const HELP = 12;       // metres from which they come
const SWAY = 1.1;      // metres the whole rope goes either way, where there is room
const CROWD = 9;
const READY = new Set(['errand', 'idle', 'stroll', 'return', 'pause', 'travel', 'along', 'notice', 'gather', 'wait', 'play']);

// for those who have no lines of their own for it (tug_mine, tug_win, tug_lose): recordings there are, by their ids
const SAYS = {
  erza: { mine: ['carrystart_0', 'hugwriggle_0', 'hugmid_1', 'carrywriggle_1'], win: ['carrydown_1', 'pinmid_0'], lose: ['letgo_0', 'l_erzareplyc'] },
  orla: { mine: ['pinstart_0', 'dragheels_0', 'dragmid_1', 'carrywriggle_0'], win: ['hugmid_0', 'carrymid_2'], lose: ['letgo_0', 'letgo_1'] },
  jezza: { mine: ['carrywriggle_0', 'dragmid_0', 'carrymid_2', 'hugstart_1'], win: ['hugend_0', 'pinmid_0', 'carrystart_1'], lose: ['letgo_0', 'letgo_1'] },
  juno: { mine: ['dragheels_0', 'hugwriggle_0', 'dragmid_0'], win: ['pinmid_0', 'placeend_0'], lose: ['letgo_0', 'letgo_1'] },
  wren: { mine: ['hugmid_1', 'carrymid_1', 'dragheels_0'], win: ['pinend_0', 'hugend_1'], lose: ['letgo_0', 'letgo_1'] },
  ottoline: { mine: ['carrystart_1', 'dragheels_0', 'pinwriggle_0', 'hugwriggle_0'], win: ['placeend_0', 'pinmid_0'], lose: ['letgo_0', 'letgo_1'] },
  plush: { mine: ['dragmid_0', 'hugwriggle_0', 'grouphugmid_1', 'groupcarrymid_2'], win: ['groupcarrymid_3', 'groupcarrydown_1'], lose: ['letgo_0', 'letgo_1'] },
};
const nameOf = (m) => { const n = m.id.replace(/_.*/, ''); return n === 'darkness' ? 'orla' : n; };
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

/** May she be in one just now? (not while somebody else has her) */
export const freeToTug = (ctx, m) => READY.has(m.state) && !m.riding && !m.phys?.down && !(m.declined > 0) && ctx.mascots.follower !== m.id;

export default {
  kind: 'tug',
  limp: true,
  warmth: 3,
  can: (ctx, id, opts) => !!(opts?.other ? ctx.mascots.get(opts.other) : true),

  async run(h) {
    const { m, rig, guest, ctx } = h;
    const { world } = ctx;
    const o = ctx.mascots.get(h.opts.other) || ctx.mascots.list()
      .filter((x) => x !== m && nameOf(x) !== nameOf(m) && freeToTug(ctx, x)).sort((a, b) => flat(a.pos, m.pos) - flat(b.pos, m.pos))[0];
    if (!o) return;
    const said = new Map();
    const speak = (who, what) => {
      if (ctx.together.lines[who.id]?.[`tug_${what}`]?.length) return h.say(`tug_${what}`, { who });
      const ids = SAYS[nameOf(who)]?.[what] || [], last = said.get(who);
      const id = pick(ids.filter((x) => x !== last)) || ids[0];
      said.set(who, id);
      const text = id && ctx.voices?.text(`vrm_${nameOf(who)}_${id.startsWith('l_') ? id : `m_${id}`}`);
      return text ? h.tell(text, { who }) : Promise.resolve();
    };
    if (!await h.approach({ reach: 1.05 })) { h.result.fled = true; return; }
    const rig2 = h.also(o);
    if (!rig2) { h.result.fled = true; return; }
    const centre = guest.root.position.clone();
    const floor = (x, z) => world.ground(x, z, centre.y + 0.4);

    // the line they pull along: the way she came, or the nearest to it with room for everybody
    const p = new THREE.Vector3();
    const room = (a) => {
      for (let r = 0.6; r < 5; r += 0.4) {
        p.set(centre.x + Math.sin(a) * r, centre.y, centre.z + Math.cos(a) * r);
        p.y = floor(p.x, p.z);
        if (Math.abs(p.y - centre.y) > 0.35 || world.blocked(p, 0.35) || world.inWater?.(p.x, p.z, p.y)) return r - 0.4;
      }
      return 5;
    };
    const first = yawTo(centre, m.pos);
    let way = first, long = -1;
    for (let i = 0; i < 8; i++) {
      const a = first + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * 0.39, r = Math.min(room(a), room(a + Math.PI));
      if (r > long + 0.5) { long = r; way = a; }
    }
    const yaw = way - Math.PI / 2; // the guest faces square to the rope; the first one has their left side
    const line = new THREE.Vector3(Math.sin(way), 0, Math.cos(way)); // towards her
    const sway = THREE.MathUtils.clamp(long - ARM - 0.3, 0.25, SWAY);
    const team = Math.min(TEAM, Math.max(0, Math.floor((long - ARM - sway) / BEHIND + 0.15)));

    // whoever is about takes a side: a crew its own, a rival the other, the rest the shorter one
    const sides = [{ lead: m, rig, all: [{ who: m, rig }] }, { lead: o, rig: rig2, all: [{ who: o, rig: rig2 }] }];
    const minds = ctx.mascots.minds;
    const about = ctx.mascots.list().filter((x) => x !== m && x !== o && freeToTug(ctx, x) && x.state !== 'play' && flat(x.pos, centre) < HELP && Math.abs(x.pos.y - centre.y) < 1.5)
      .sort((a, b) => flat(a.pos, centre) - flat(b.pos, centre));
    for (const x of about) {
      const likes = (s) => (nameOf(x) === nameOf(s.lead) ? 9 : minds?.rivals(x, s.lead) ? -3 : 0) - s.all.length;
      const s = likes(sides[0]) >= likes(sides[1]) ? sides[0] : sides[1];
      if (s.all.length > team) continue;
      const r = h.also(x);
      if (r) s.all.push({ who: x, rig: r });
    }

    h.cam = {
      pivot: (out) => out.copy(centre).setY(centre.y + 1.35),
      yaw: yaw + Math.PI, pitch: -0.12, dist: 5.2 + 0.7 * Math.max(sides[0].all.length, sides[1].all.length), fov: 54, free: 0.9,
    };
    speak(m, 'mine');
    guest.setPose('pulled');

    // everybody to their places; the other one arrives at a run
    const places = [];
    sides.forEach((s, k) => s.all.forEach((t, i) => {
      t.sign = k ? -1 : 1;
      t.out = ARM + BEHIND * i;
      t.at = centre.clone().addScaledVector(line, t.sign * t.out);
      t.at.y = floor(t.at.x, t.at.z);
      t.in = false;
      places.push(t);
    }));
    if (flat(o.pos, centre) > 14) { o.pos.copy(centre).addScaledVector(line, -Math.min(9, long)); o.pos.y = floor(o.pos.x, o.pos.z); }
    h.tick = (dt) => {
      for (const t of places) {
        if (!t.in) { t.in = ctx.mascots.walk(t.who, t.at, t.who === m ? 2 : 4.5, dt, 0.2) || t.who.stuck > 0.8; continue; }
        t.who.moving = 0;
        t.who.pos.lerp(t.at, 1 - Math.exp(-dt * 8));
        t.who.yaw = yawTo(t.who.pos, centre);
      }
    };
    await h.until(() => places.slice().every((t) => t.in), 5);

    // people stop to watch
    const watching = [];
    const spots = (g) => p.set(g.x + g.ox, g.y, g.z + g.oz);
    for (const g of (ctx.guests?.list || []).filter((g) => !g.task && g.kind !== 'sit' && !g.phys?.down && Math.abs(g.y - centre.y) < 1 && flat(spots(g), centre) < 15)
      .sort((a, b) => flat(spots(a), centre) - flat(p.clone().copy(spots(b)), centre)).slice(0, CROWD)) {
      // on the far side of the rope, clear of the camera and of those who pull
      const i = watching.length, a = yaw + Math.PI + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * 0.3, r = 3.3 + (i % 3) * 0.6;
      const x = centre.x + Math.sin(a) * r, z = centre.z + Math.cos(a) * r, y = floor(x, z);
      p.set(x, y, z);
      if (Math.abs(y - centre.y) > 0.4 || world.blocked(p, 0.3)) continue;
      g.task = { x, z, speed: 2, face: centre, clip: 'idle' };
      watching.push(g);
    }
    const crowd = (clips) => { for (const g of watching) if (g.task) g.task.clip = pick(clips); };

    try {
      let x = 0; // -1 the other one has you, +1 she has
      let pulling = 1, pullT = 0, says = 0, moveT = 0, was = 0, murmur = 0;
      const beat = rand(0.8, 0.95);
      const lean = new THREE.Quaternion(), push = new THREE.Vector3(), mid = centre.clone(), a = new THREE.Vector3(), b = new THREE.Vector3();
      const warmth = (who) => ctx.heart.warmth(who.id) || 0;
      const bias = (warmth(m) - warmth(o)) * 0.002 + (sides[0].all.length - sides[1].all.length) * 0.05;
      let luck = rand(-0.12, 0.12);
      h.attach((tr) => {
        tr.pos.copy(mid).setY(floor(mid.x, mid.z));
        tr.quat.setFromAxisAngle(UP, yaw).multiply(lean.setFromAxisAngle(ROLL, -x * 0.32));
      }, 0.3);
      h.limp = ['left_hand', 'right_hand'];
      const from = h.t;
      h.tick = (dt) => {
        const t = h.t - from;
        pullT += dt;
        if (pullT > beat) { pullT = 0; pulling = -pulling; if (pulling > 0) luck = rand(-0.22, 0.22); if (pulling > 0) ctx.audio?.sfx?.('whoosh', { pos: centre, volume: 0.2 }); }
        const heave = Math.sin(Math.min(1, pullT / 0.35) * Math.PI) * 1.5;
        const mine = h.push(push).dot(line);
        // (after a while they tire of it, and whoever is ahead pulls away)
        x = THREE.MathUtils.clamp(x + (pulling * heave * 0.5 + mine * 0.42 + bias + luck + (t > 11 ? Math.sign(x || 1) * 0.3 : 0)) * dt, -1.05, 1.05);
        const shift = x * sway, speed = Math.abs(shift - was) / Math.max(dt, 1e-3);
        was = shift;
        mid.copy(centre).addScaledVector(line, shift);
        moveT = speed > 0.25 ? 0.25 : Math.max(0, moveT - dt);
        // each has an arm and leans back on it; those behind have hold of whoever is in front
        guest.arm('L', rig.point('handR', a).lerp(rig.point('handL', b), 0.5));
        guest.arm('R', rig2.point('handR', a).lerp(rig2.point('handL', b), 0.5));
        for (const s of sides) {
          s.all.forEach((q, i) => {
            const ours = pulling === q.sign ? heave : 0;
            q.who.pos.copy(centre).addScaledVector(line, shift + q.sign * (q.out + ours * 0.07));
            q.who.pos.y = floor(q.who.pos.x, q.who.pos.z);
            q.who.yaw = way + (q.sign > 0 ? Math.PI : 0);
            q.who.moving = moveT > 0 ? 0.6 : 0;
            q.rig.want.bend = -0.12 - 0.14 * ours;
            if (!i) { guest.point(q.sign > 0 ? 'handL' : 'handR', a); q.rig.R.to(a); q.rig.L.to(a); return; }
            const front = s.all[i - 1].rig;
            front.point('hips', a).addScaledVector(UP, 0.12);
            const cx = Math.cos(q.who.yaw) * 0.17, cz = -Math.sin(q.who.yaw) * 0.17;
            q.rig.L.to(b.set(a.x + cx, a.y, a.z + cz));
            q.rig.R.to(b.set(a.x - cx, a.y, a.z - cz));
          });
        }
        h.squash(1 + 0.04 * Math.abs(heave), 1 - 0.012 * heave, 1);
        if (!ctx.together.caption.busy && t > 1.2 + says * 2.4 && says < 6) { says++; speak(says % 2 ? o : m, 'mine'); }
        if ((murmur -= dt) <= 0) { murmur = rand(1.4, 2.4); crowd(['cheer', 'clap', 'clap', 'laugh', 'phone', 'cheer']); }
      };
      await h.until(() => Math.abs(x) >= 1, 18);

      const [won, lost] = x >= 0 ? sides : [sides[1], sides[0]];
      h.tick = null;
      h.limp = ['pelvis', 'torso'];
      for (const q of lost.all) { q.rig.rest(); q.who.moving = 0; q.who.actor.play(q.who === lost.lead ? 'shy' : pick(['shy', 'giggle'])); }
      for (const q of won.all) { q.who.moving = 0; if (q.who !== won.lead) { q.rig.rest(); q.who.actor.play('cheer'); } }
      guest.arm(won.lead === m ? 'R' : 'L', null);
      h.squash(1, 1, 1);
      crowd(['cheer', 'clap', 'cheer']);
      ctx.audio?.sfx?.('cheer', { pos: centre, volume: 0.45 });
      await speak(lost.lead, 'lose');
      await speak(won.lead, 'win');
      h.result.winner = won.lead.id;
      ctx.heart.warm(won.lead.id, 2);
      ctx.bus.emit('tug:end', { won: won.lead.id, lost: lost.lead.id });
      h.next = { kind: won.lead.crew && won.all.length > 1 && ctx.holds.mode('grouphug') ? 'grouphug' : 'hug', id: won.lead.id };
    } finally {
      for (const g of watching) ctx.guests.letGo(g);
    }
  },
};
