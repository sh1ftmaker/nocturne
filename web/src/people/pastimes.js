// What the mascots get up to with the park's guests when they have not got you: each has her own taste in it (TASTE), and
// goes back to it whenever she has been idle for a while, whether anybody is watching or not. You are still the favourite:
// walk up to her and she leaves them to it; while you only watch, she keeps an eye on you.
//
// A scene is a generator run on game time by update(): `const dt = yield` waits a frame. While it runs the mascot's state
// is 'play' and her own brain rests (modules/mascots.js); whatever else takes her (a hold, a talk, a show) ends it, and the
// `finally` blocks put everybody back. The guests in it (modules/guests.js) have a `task`: where to be, what to face, what to
// do there. Where she has a guest in her arms she has no physical body (m.play.hands, physics/bodies.js), nor have they.
import * as THREE from 'three';
import hugMode from '../holds/modes/hug.js';
import { EMBRACE, embrace } from '../holds/embrace.js';
import { clamp, dampAngle, flatDist, pick, rand, wrapAngle, yawTo } from './util.js';

const RANGE = 120;       // metres from the guest: nobody sees further
const FIRST = [1, 12], AGAIN = [9, 26]; // seconds between scenes
const CROWN = 1.78;      // a guest's height
const IDLE = new Set(['idle', 'stroll', 'pause', 'travel']); // (and on an errand when people/minds.js asks for one)

// how often she picks what
const TASTE = {
  knight: { hug: 3, swing: 3, stage: 2, photo: 2, dance: 1, chat: 2 },
  roxy: { dance: 4, stage: 3, tag: 2, conga: 2, swing: 1, boo: 1 },
  witch: { hex: 5, boo: 3, chat: 1, hug: 1, photo: 1 },
  pirate: { tag: 4, swing: 3, conga: 2, boo: 2, hug: 1 },
  princess: { stage: 5, photo: 3, dance: 1, hug: 1 },
  valkyrie: { conga: 4, swing: 2, photo: 1, chat: 2, stage: 1 },
  darkness: { hug: 4, chat: 3, photo: 1, dance: 1 },
  erza: { boo: 2, tag: 3, swing: 2, dance: 2, photo: 1 },
  plush: { dance: 3, tag: 3, conga: 3, swing: 2, boo: 2, hug: 2 },
  morwenna: { hex: 4, boo: 4, tag: 2, dance: 1 },
  sunniva: { chat: 3, hug: 3, photo: 2, conga: 1 },
  jezza: { stage: 3, tag: 3, dance: 2, boo: 2 },
  juno: { photo: 3, boo: 3, chat: 2, tag: 2 },
  wren: { chat: 4, dance: 2, hug: 2, conga: 1 },
  ottoline: { stage: 6, conga: 3, photo: 2 },
};
const tasteOf = (m) => TASTE[m.id.replace(/_.*/, '')] || { dance: 2, chat: 2, hug: 2, photo: 1, tag: 1 };
const NEEDS = { stage: 3, conga: 3, hex: 2 }; // guests; the rest are for two

const _v = new THREE.Vector3();

/** A guest of the crowd as her arms see the one they are round (holds/embrace.js, people/mascotRig.js): standing straight. */
const PARTS = {
  hips: [0, 0.95, 0], chest: [0, 1.27, 0], neck: [0, 1.48, 0], head: [0, 1.58, 0.02], headTop: [0, CROWN, 0],
  shoulderL: [0.18, 1.42, 0], shoulderR: [-0.18, 1.42, 0], elbowL: [0.23, 1.14, 0], elbowR: [-0.23, 1.14, 0],
  handL: [0.23, 0.9, 0.03], handR: [-0.23, 0.9, 0.03], kneeL: [0.1, 0.5, 0], kneeR: [-0.1, 0.5, 0], footL: [0.1, 0.08, 0], footR: [-0.1, 0.08, 0],
};
function figureOf(g) {
  const root = new THREE.Object3D();
  return {
    root, squash: { scale: new THREE.Vector3(1, 1, 1) },
    follow() { root.position.set(g.x + g.ox, g.y + (g.lift || 0), g.z + g.oz); root.rotation.y = g.yaw; },
    point(name, out = new THREE.Vector3()) {
      const p = PARTS[name] || PARTS.chest;
      return out.set(p[0], p[1], p[2]).multiplyScalar(g.scale).applyQuaternion(root.quaternion).add(root.position);
    },
  };
}

export function createPastimes(ctx, { walk, burst, busy, lingering, followed }) {
  const at = (g, out = new THREE.Vector3()) => out.set(g.x + g.ox, g.y, g.z + g.oz);
  const sfx = (name, m, volume) => ctx.audio?.sfx?.(name, { pos: m.pos, volume });

  // ---------------------------------------------------------------- the guests

  const free = (g, m) => !g.task && g.kind !== 'sit' && !g.phys?.down && Math.abs(g.y - m.pos.y) < 1
    && !(g.role === 'queue' && g.front);
  /** Up to n guests within r of her, nearest first. */
  function around(m, r, n) {
    return (ctx.guests?.list || []).filter((g) => free(g, m)).map((g) => [flatDist(at(g, _v), m.pos), g])
      .filter(([d, g]) => d < r).sort((a, b) => a[0] - b[0]).slice(0, n).map((x) => x[1]);
  }
  const take = (s, g) => { g.task = { clip: 'idle', face: s.m.pos }; s.with.push(g); return g; };
  const send = (g, x, z, speed = 1.5) => Object.assign(g.task, { x, z, speed });
  const act = (g, clip) => { if (g.task) g.task.clip = clip; };

  // ---------------------------------------------------------------- what scenes are made of

  function* wait(s, seconds, each) {
    for (let t = 0; t < seconds;) { const dt = yield; t += dt; each?.(dt, t); }
  }
  const face = (s, g, dt, rate = 5) => { s.m.yaw = dampAngle(s.m.yaw, yawTo(s.m.pos, at(g, _v)), rate, dt); };
  /** She goes to `stop` metres from a guest (or a point); false if she cannot get there. */
  function* go(s, to, speed, stop, seconds = 8) {
    const { m } = s, p = new THREE.Vector3();
    m.stuck = 0;
    for (let t = 0; t < seconds && m.stuck < 1.2;) {
      const dt = yield;
      t += dt;
      if (to.ox === undefined) p.copy(to); else at(to, p);
      if (walk(m, p, speed, dt, stop)) return true;
    }
    return false;
  }
  /** Somewhere a walker gets to from `from` in a straight line. */
  function reach(from, x, z) {
    const p = from.clone(), n = Math.max(1, Math.ceil(Math.hypot(x - from.x, z - from.z) / 0.4));
    for (let i = 0; i < n; i++) ctx.world.walk?.(p, (x - from.x) / n, (z - from.z) / n, 0.5);
    return Math.hypot(p.x - x, p.z - z) < 0.6 ? p : null;
  }

  /** Her arms round them; with `spin` she picks them up and turns round with them, with `to` she goes there with them. */
  function* hold(s, g, seconds, spin = 0, to = null) {
    const lifts = spin || to;
    const { m } = s, rig = ctx.holds?.rigOf?.(m);
    if (!rig?.ok) return;
    const style = { ...hugMode.styles.default, ...((!m.styles && hugMode.styles[m.id]) || {}), ...(m.styles?.hug || {}) };
    const arms = { ...EMBRACE, ...style.arms }, body = figureOf(g), was = rig.body;
    const way = m.yaw = yawTo(m.pos, at(g, _v));
    s.play.hands = true; // off the physical bodies, both
    g.task.held = true;
    act(g, 'idle');
    const from = flatDist(at(g, _v), m.pos);
    let gap = from, up = 0;
    try {
      yield* wait(s, 0.45, () => { at(g, _v); });
      if (!lifts) Object.assign(rig.want, { kneel: style.kneel, knees: style.knees || 0, bend: style.bend, lean: style.lean || 0, crouch: style.crouch || 0 });
      const raise = lifts ? 0.42 : style.lift || 0;
      yield* wait(s, seconds, (dt, t) => {
        const leaving = t > seconds - 0.6, k = 1 - Math.exp(-dt * 5);
        gap += ((leaving ? 0.95 : style.gap) - gap) * k;
        up += ((leaving ? 0 : raise) - up) * k;
        if (spin && t > 0.8 && !leaving) m.yaw += spin * dt * Math.min(1, t - 0.8); // round and round
        if (to && t > 0.9 && !leaving) { m.stuck = 0; walk(m, to, 2, dt, 0.4); }
        const x = m.pos.x + Math.sin(m.yaw) * gap, z = m.pos.z + Math.cos(m.yaw) * gap;
        g.ox = x - g.x; g.oz = z - g.z; g.lift = up;
        g.yaw = m.yaw + Math.PI;
        body.follow();
        if (leaving) rig.rest(); else { rig.body = body; embrace(rig, body, arms); }
        if (Math.floor(t / 1.6) !== Math.floor((t - dt) / 1.6)) burst(m, 3);
      });
      m.yaw = wrapAngle(m.yaw);
    } finally {
      rig.rest();
      rig.body = was;
      g.lift = 0;
      if (g.task) { g.task.held = false; send(g, g.x + g.ox, g.z + g.oz); }
      s.play.hands = false;
    }
    return way;
  }

  // ---------------------------------------------------------------- the scenes

  const scenes = {
    * dance(s) {
      const { m, g } = s;
      m.actor.play('beckon');
      if (!(yield* go(s, g, 1.4, 1.7))) return;
      act(g, 'dance');
      m.actor.play('dance', { seconds: 9 });
      yield* wait(s, rand(7, 10), (dt, t) => { face(s, g, dt); if (t > 2) cheering(s, 7, 1.5); });
      act(g, 'happy');
      m.actor.play(pick(['cheer', 'curtsy']));
      yield* wait(s, 2.4, (dt) => face(s, g, dt));
    },

    * chat(s) {
      const { m, g } = s;
      if (!(yield* go(s, g, 1.2, 1.6))) return;
      m.actor.play('wave');
      act(g, 'wave');
      yield* wait(s, 1.5, (dt) => face(s, g, dt));
      for (let i = 0; i < 3; i++) {
        act(g, pick(['talk', 'talk', 'nod']));
        if (i) m.actor.play(pick(['giggle', 'shy', 'curtsy', 'pose']));
        yield* wait(s, rand(2.5, 4), (dt) => face(s, g, dt));
      }
      act(g, 'laugh');
      m.actor.play('giggle');
      yield* wait(s, 2.6, (dt) => face(s, g, dt));
    },

    * photo(s) {
      const { m, g } = s;
      if (!(yield* go(s, g, 1.3, 2.4))) return;
      for (const pose of ['pose', pick(['blowkiss', 'curtsy']), pick(['pose', 'cheer'])]) {
        act(g, 'phone');
        m.actor.play(pose, { seconds: 2.2 });
        yield* wait(s, 2.4, (dt) => face(s, g, dt));
        sfx('camera', m, 0.35);
      }
      act(g, 'happy');
      m.actor.play('wave');
      yield* wait(s, 2, (dt) => face(s, g, dt));
    },

    * hug(s, spin = 0) {
      const { m, g } = s;
      m.actor.play(pick(['beckon', 'wave']));
      yield* wait(s, 0.9, (dt) => face(s, g, dt));
      if (!(yield* go(s, g, 1.7, 1.05))) return;
      m.actor.play('idle');
      yield* hold(s, g, spin ? 5.2 : rand(4.5, 7), spin);
      act(g, pick(['happy', 'laugh', 'cheer']));
      m.actor.play(pick(['giggle', 'blowkiss', 'wave']));
      yield* wait(s, 2.4, (dt) => face(s, g, dt));
    },

    * swing(s) { yield* scenes.hug(s, pick([-1, 1]) * rand(2.2, 3)); },

    * tag(s) {
      const { m, g } = s, middle = m.pos.clone();
      m.actor.play('beckon');
      act(g, 'laugh');
      yield* wait(s, 1.2, (dt) => face(s, g, dt));
      let next = 0, caught = false;
      for (let t = 0; t < 15 && !caught;) {
        const dt = yield;
        t += dt;
        at(g, _v);
        const d = flatDist(_v, m.pos);
        if ((next -= dt) <= 0) {
          // away from her, but back towards the middle when that has gone far enough
          next = rand(0.7, 1.2);
          const off = flatDist(_v, middle) > 7 ? yawTo(_v, middle) + rand(-0.5, 0.5) : yawTo(m.pos, _v) + rand(-0.9, 0.9);
          send(g, _v.x + Math.sin(off) * 4, _v.z + Math.cos(off) * 4, t < 6 ? 2.5 : 1.9); // and they tire
        }
        walk(m, _v, t < 2 ? 1.6 : 2.5, dt, 0.8);
        caught = t > 3 && d < 1.15;
      }
      send(g, g.x + g.ox, g.z + g.oz);
      if (caught) { burst(m, 5); yield* hold(s, g, 3.2, pick([-2.4, 2.4])); act(g, 'laugh'); m.actor.play('cheer'); } else { act(g, 'cheer'); m.actor.play('shy'); }
      yield* wait(s, 2.6, (dt) => face(s, g, dt));
    },

    * boo(s) {
      const { m, g } = s, behind = new THREE.Vector3();
      g.task.face = null; // they have not noticed
      g.task.yaw = g.yaw;
      act(g, pick(['phone', 'drink']));
      at(g, behind);
      behind.x -= Math.sin(g.yaw) * 1.2; behind.z -= Math.cos(g.yaw) * 1.2;
      if (!(yield* go(s, behind, 0.95, 0.35, 11))) return;
      yield* wait(s, 0.7, (dt) => face(s, g, dt, 8));
      m.actor.play('cheer');
      sfx('magic', m, 0.3);
      yield* wait(s, 0.35);
      const a = yawTo(m.pos, at(g, _v));
      act(g, 'cheer');
      send(g, _v.x + Math.sin(a) * 4.5, _v.z + Math.cos(a) * 4.5, 2.6);
      yield* wait(s, 1.9, (dt) => face(s, g, dt));
      g.task.face = m.pos;
      act(g, 'laugh');
      m.actor.play('giggle');
      yield* wait(s, 3, (dt) => face(s, g, dt));
    },

    * hex(s) {
      const { m } = s;
      m.actor.play('pose', { seconds: 1.8 });
      yield* wait(s, 1.1, (dt) => face(s, s.g, dt));
      sfx('magic', m, 0.45);
      burst(m, 12);
      for (const g of s.with) { act(g, 'dance'); g.task.face = null; g.task.yaw = g.yaw; }
      yield* wait(s, 2.2);
      for (let i = 0; i < 3; i++) {
        m.actor.play(pick(['giggle', 'dance', 'pose']));
        for (const g of s.with) g.task.yaw += rand(1.2, 2.4); // round they go
        yield* wait(s, rand(2.4, 3.4));
      }
      m.actor.play('bow');
      for (const g of s.with) { g.task.face = m.pos; act(g, pick(['laugh', 'nod', 'shift', 'happy'])); }
      yield* wait(s, 2.8);
    },

    * stage(s) {
      const { m } = s, n = s.with.length, middle = s.with.reduce((v, g) => v.add(at(g, _v)), new THREE.Vector3()).divideScalar(n);
      const way = yawTo(m.pos, middle);
      m.actor.play('beckon');
      s.with.forEach((g, i) => {
        const a = way + (i - (n - 1) / 2) * 0.42;
        send(g, m.pos.x + Math.sin(a) * 2.9, m.pos.z + Math.cos(a) * 2.9);
      });
      yield* wait(s, 3.2, (dt) => { m.yaw = dampAngle(m.yaw, way, 4, dt); });
      for (const bit of [pick(['pose', 'curtsy']), 'dance', pick(['blowkiss', 'pose']), 'bow']) {
        m.actor.play(bit, bit === 'dance' ? { seconds: 5 } : undefined);
        for (const g of s.with) act(g, pick(['clap', 'clap', 'cheer', 'phone', 'wave']));
        yield* wait(s, bit === 'dance' ? 5 : 2.6, (dt) => { m.yaw = dampAngle(m.yaw, way, 4, dt); });
      }
      for (const g of s.with) act(g, pick(['cheer', 'clap']));
      sfx('applause', m, 0.3);
      yield* wait(s, 2.5);
    },

    * conga(s) {
      const { m } = s, trail = [m.pos.clone()], centre = m.pos.clone();
      m.actor.play('beckon');
      const back = m.yaw + Math.PI;
      s.with.forEach((g, i) => send(g, m.pos.x + Math.sin(back) * 1.2 * (i + 1), m.pos.z + Math.cos(back) * 1.2 * (i + 1)));
      yield* wait(s, 2.4);
      const turn = pick([-1, 1]);
      let a = yawTo(centre, m.pos), spot = null, left = 0;
      for (let t = 0, tries = 0; t < 20 && tries < 12;) {
        const dt = yield;
        t += dt;
        if (!spot || (left -= dt) <= 0) {
          a += turn * 0.7;
          const r = rand(4.5, 7);
          spot = reach(m.pos, centre.x + Math.sin(a) * r, centre.z + Math.cos(a) * r);
          left = 6;
          if (!spot) { tries++; continue; }
        }
        if (walk(m, spot, 1.15, dt, 0.5) || m.stuck > 0.8) { m.stuck = 0; spot = null; }
        if (flatDist(trail[0], m.pos) > 0.3) trail.unshift(m.pos.clone());
        if (trail.length > 40) trail.pop();
        s.with.forEach((g, i) => { const p = trail[Math.min(trail.length - 1, (i + 1) * 4)]; if (trail.length > (i + 1) * 4) send(g, p.x, p.z, 1.9); });
      }
      m.actor.play('dance', { seconds: 6 });
      for (const g of s.with) act(g, 'dance');
      yield* wait(s, 6);
      for (const g of s.with) act(g, 'cheer');
      m.actor.play('cheer');
      yield* wait(s, 2.4);
    },
  };

  /** Have you seen them? A guest points her on (people/minds.js seek). */
  scenes.ask = function* ask(s) {
    const { m, g } = s;
    if (!(yield* go(s, g, 1.6, 1.6, 6))) return;
    m.actor.play('wave');
    yield* wait(s, 1.4, (dt) => face(s, g, dt));
    const p = ctx.player.position;
    g.task.face = null;
    g.task.yaw = Math.atan2(p.x - g.x - g.ox, p.z - g.z - g.oz); // that way
    act(g, 'wave');
    yield* wait(s, 1.7, (dt) => face(s, g, dt));
    g.task.face = m.pos;
    act(g, 'nod');
    m.actor.play('curtsy');
    yield* wait(s, 1.6, (dt) => face(s, g, dt));
  };

  /** Up with them and away, a dozen metres or so, and down again. */
  scenes.steal = function* steal(s) {
    const { m, g } = s;
    m.actor.play('giggle');
    yield* wait(s, 0.8, (dt) => face(s, g, dt));
    if (!(yield* go(s, g, 2.3, 1.05))) return;
    const first = yawTo(m.pos, at(g, _v));
    let to = null;
    for (let i = 0; i < 10 && !to; i++) { const a = first + rand(-1.4, 1.4), r = rand(8, 13); to = reach(m.pos, m.pos.x + Math.sin(a) * r, m.pos.z + Math.cos(a) * r); }
    sfx('whoosh', m, 0.3);
    yield* hold(s, g, 7.5, 0, to || m.pos.clone());
    act(g, pick(['laugh', 'cheer', 'happy']));
    m.actor.play(pick(['cheer', 'bow', 'blowkiss']));
    yield* wait(s, 2.4, (dt) => face(s, g, dt));
  };

  /** Those who happen to stand there clap along. */
  function cheering(s, r, seconds) {
    if (s.clapped) return;
    s.clapped = true;
    for (const g of around(s.m, r, 5)) if (g.kind !== 'walk') g.cheer = Math.max(g.cheer, seconds + rand(2, 5));
  }

  // ---------------------------------------------------------------- when, and with whom

  function choose(m) {
    const near = around(m, 9, 6);
    if (!near.length) return null;
    const list = Object.entries(tasteOf(m)).filter(([kind]) => near.length >= (NEEDS[kind] || 1) && kind !== m.lastPlay);
    let r = Math.random() * list.reduce((n, [, w]) => n + w, 0);
    const kind = list.find(([, w]) => (r -= w) <= 0)?.[0];
    return kind ? { kind, near } : null;
  }

  function begin(m, kind, near) {
    const s = { m, kind, with: [], g: null, play: { kind, hands: false, look: new THREE.Vector3() } };
    for (const g of near.slice(0, NEEDS[kind] ? 6 : 1)) take(s, g);
    s.g = s.with[0];
    s.run = scenes[kind](s);
    s.run.next();
    m.play = s.play;
    m.scene = s;
    m.lastPlay = kind;
    m.state = 'play';
    m.company = 0;
    m.stuck = 0;
    if (m.actor.shot) m.actor.play('idle');
  }

  /** The end of it, whatever the reason: she is herself again and the guests go back to what they were doing. */
  function stop(m) {
    const s = m.scene;
    if (!s) return;
    m.scene = m.play = null;
    m.playIn = rand(...AGAIN);
    try { s.run.return(); } catch (e) { console.warn('[pastimes]', e); }
    for (const g of s.with) ctx.guests.letGo(g);
    if (m.state === 'play') {
      m.state = m.wanderer ? 'idle' : 'return';
      m.timer = m.wanderer ? 1.5 : 0.8;
      m.stuck = 0;
    }
  }

  const able = (m) => (IDLE.has(m.state) || m.state === 'errand') && !m.riding && !followed(m) && !m.phys?.down;
  return {
    stop,
    begin: (m, kind) => { stop(m); const near = able(m) ? around(m, 14, 6) : []; if (near.length >= (NEEDS[kind] || 1)) begin(m, kind, near); return !!m.scene; },
    /** Something to her taste with whoever is near. */
    any: (m) => { stop(m); const c = able(m) ? choose(m) : null; if (c) begin(m, c.kind, c.near); return !!m.scene; },
    kinds: Object.keys(scenes),
    /** Her turn this frame: true while she is at it, and her brain has the frame off. */
    update(m, dt) {
      const p = ctx.player.position, dist = flatDist(p, m.pos);
      if (m.scene) {
        const s = m.scene;
        // you come first: walk up to her and she leaves them to it (being looked at does not stop her, or nobody could watch)
        const wanted = !busy() && Math.abs(p.y - m.pos.y) < 2.5
          && dist < 3.8 && lingering() > 1.1;
        if (m.state !== 'play' || wanted || dist > RANGE + 30) {
          const left = m.state === 'play' && wanted;
          stop(m);
          if (left) { m.state = 'idle'; m.timer = 3; m.courtCooldown = m.talkCooldown = 0; m.actor.play('wave'); }
          return false;
        }
        m.moving = 0;
        if (m.wanderer) m.actor.holder.visible = ctx.world.vis?.zoneVisible?.(ctx.world.zoneAt?.(m.pos)) !== false;
        if (!m.root.visible && m.actor.shot && (m.actor.shot.left -= dt) <= 0) m.actor.shot = null; // (nobody animates her)
        at(s.g, s.play.look).y += 1.6 * s.g.scale + (s.g.lift || 0);
        let done = true;
        try { done = s.run.next(dt).done; } catch (e) { console.warn(`[pastimes] ${s.kind}`, e); }
        if (done) { stop(m); return false; }
        return true;
      }
      m.playIn = (m.playIn ?? rand(...FIRST)) - dt;
      if (m.playIn > 0 || !IDLE.has(m.state) || m.actor.shot || m.riding || followed(m) || m.phys?.down) return false;
      m.playIn = rand(2, 5);
      if (dist > RANGE || (dist < 5 && !busy()) || (m.crew && (m.crew.engaged || m.crew.leader(m)))) return false;
      const c = choose(m);
      if (!c) return false;
      begin(m, c.kind, c.near);
      return true;
    },
  };
}
