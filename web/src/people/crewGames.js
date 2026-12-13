// What a whole crew (people/crew.js: the seven of the Circuit) gets up to with you, all of them at once:
//
// hide    Hide and Seek. They run up, tell you to close your eyes, and scatter. They are bad at it: hair sticks out, one is a
//         statue, one stands among the guests, and they peep when you are not looking. Walk up to one and she is found, and
//         comes along behind you with the others. All of them, and you get a hug from everybody; after LONG they come out.
// steps   Seven-Step. One starts to dance, the rest fall in beside her one by one, then the guests round about, and there is
//         a gap in the middle the size of you. Walk into it (or nod at any of them) and you dance with them.
//
// Nothing is announced and nothing is written about it; a shake of the head ends either. While one is on, the mascot's state
// is 'game' and her own brain rests (modules/mascots.js), as in people/hunt.js; she has no physical body (physics/bodies.js).
// To try it: ?game=hide or ?game=steps in the address, or __nk.mascots.games.start('hide') once the crew is there.
import * as THREE from 'three';
import { roamOf } from './wanderer.js';
import { clamp, dampAngle, flatDist, pick, rand, wrapAngle, yawTo } from './util.js';

const FIRST = [45, 100], AGAIN = [210, 360]; // seconds in their land, before the first one and between two
const ENOUGH = 5;          // of them free, or it waits
const NEAR = 15;           // metres from the guest, one of them, when it starts
const FAR = 85;            // metres from where it started: the guest has gone

const COUNT = 5;           // seconds with your eyes closed
const LONG = 150;          // seconds to find them all
const SPOTS = [9, 40];     // metres from where you counted
const FOUND = 2.3;         // metres
const HINT = 20;           // seconds without finding one, after which the nearest cannot keep quiet
const GAP = 1.05;          // metres between those who follow you

const BEATS = 4, MOVES = ['dance', 'dance', 'dance', 'cheer', 'pose', 'blowkiss', 'bow']; // a move each, and round again
const ROUNDS = 3;
// where they stand, [left, ahead] in metres; you are at [0, 0]. And the row, for the round where they go one after another
const PLACES = [[0.95, 1.55, 0], [-0.95, 1.55, 0], [1.9, 0, 1], [-1.9, 0, 1], [0.95, -1.55, 2], [-0.95, -1.55, 2], [0, -2.9, 3]];
const CROWD = 10;
const STAGE = 34;          // metres from the guest

const smooth = (k) => { k = clamp(k, 0, 1); return k * k * (3 - 2 * k); };
/** Where the move at this beat has taken everybody: { i, name, side, turn, u }. */
function moveAt(beat) {
  const i = Math.floor(beat / BEATS) % MOVES.length, u = (beat % BEATS) / BEATS, half = (smooth(u * 2) + smooth(u * 2 - 1)) / 2; // two steps to a move
  const side = i === 1 ? half : i === 2 ? 1 - 2 * half : i === 3 ? half - 1 : 0;
  return { i, name: MOVES[i], side: side * 1.1, turn: i === 4 ? smooth(u * 1.2) * Math.PI * 2 : 0 };
}

const READY = new Set(['errand', 'idle', 'pause', 'travel', 'along', 'notice', 'gather', 'wait', 'play', 'visit', 'beside', 'leave']);

const _p = new THREE.Vector3(), _q = new THREE.Vector3(), _f = new THREE.Vector3();

export function createGames(ctx, { walk, teleport, busy, burst, crews, followed }) {
  let on = null;             // { kind, crew, who, t, phase, ... }
  let cool = rand(...FIRST);
  let last = pick(['hide', 'steps']);
  let roam = null;
  let asked = new URLSearchParams(location.search).get('game');
  const sfx = (name, o) => ctx.audio?.sfx?.(name, o);
  const { player, world } = ctx;
  const floor = (x, z, y) => world.ground(x, z, y + 0.4);

  const dark = document.createElement('div'); // your eyelids
  Object.assign(dark.style, { position: 'fixed', inset: '0', background: '#07030a', opacity: '0', transition: 'opacity .45s', pointerEvents: 'none', zIndex: '1' });
  ctx.ui.root.prepend(dark);

  // ---------------------------------------------------------------- common

  const able = (m) => READY.has(m.state) && !m.riding && !followed(m) && !m.phys?.down;
  function say(m, ids) {
    if (!m || ctx.together.caption.busy) return;
    const lines = ctx.together.lines[m.id] || {};
    const text = pick(lines[ids] || []);
    if (!text) return;
    ctx.together.caption.say(() => m.actor.headPosition(new THREE.Vector3()), text, { who: m.id });
    m.actor.speak?.(text);
  }
  const nearest = (list) => list.slice().sort((a, b) => flatDist(a.pos, player.position) - flatDist(b.pos, player.position))[0];

  /** To a point: straight when it is near and open, else by the lanes. True on arrival. */
  function go(m, to, speed, dt, stop = 0.25) {
    const g = m.game;
    if (g.path?.length) {
      if (walk(m, g.path[0].p, speed, dt, 0.7) || m.stuck > 1) { m.stuck = 0; g.path.shift(); }
      if (flatDist(m.pos, to) < 5 && roam.canWalk(m.pos, to)) g.path = null;
      return false;
    }
    if ((flatDist(m.pos, to) > 13 || m.stuck > 0.6) && roam?.ready && on.t > (g.re || 0)) {
      g.re = on.t + 2;
      m.stuck = 0;
      const a = roam.nearest(m.pos, { walkable: true, main: true, tries: 4 }) || roam.nearest(m.pos, { main: true, max: 12, maxDy: 2 }), b = roam.nearest(to, { main: true, maxDy: 3 });
      g.path = (a && b && a !== b && roam.route(a, b)) || null;
      if (g.path) return false;
    }
    return walk(m, to, speed, dt, stop);
  }

  function enlist(m) {
    ctx.mascots.pastimes?.stop(m);
    m.quit?.();
    if (m.actor.shot) m.actor.play('idle');
    m.state = 'game';
    m.company = m.stuck = 0;
    m.game = {};
  }
  function dismiss(m, timer = rand(1, 3)) {
    if (!m.game) return;
    const was = m.state === 'game';
    m.game = null;
    ctx.holds?.rigOf?.(m)?.rest();
    if (!was) return;
    m.actor.play('idle');
    m.state = 'pause';
    m.timer = timer;
    m.stuck = 0;
    m.barkCooldown = Math.max(m.barkCooldown || 0, 25);
  }

  function start(kind, crew = crews.find((c) => c.state === 'here')) {
    if (on || !crew || !roam?.ready) return false;
    const who = crew.members.filter(able);
    if (who.length < ENOUGH) return false;
    const run = { hide, steps }[kind];
    const at = kind === 'steps' && stage();
    if (!run || (kind === 'steps' && (!at || flatDist(at.centre, player.position) > STAGE))) return false;
    last = kind;
    cool = rand(...AGAIN);
    on = { kind, crew, who, t: 0, from: player.position.clone(), guests: [] };
    for (const m of who) enlist(m);
    // whoever is a long way off, and out of your sight, comes round the next corner instead
    const p = player.position, near = roam.street(crew.def.land).filter((n) => { const d = flatDist(n.p, p); return d > 13 && d < 22 && Math.abs(n.p.y - p.y) < 3; });
    for (const m of who) {
      if (flatDist(m.pos, p) < 24 || (m.root.visible && clear(p, m.pos))) continue;
      const hid = near.filter((n) => !clear(p, n.p)), n = pick(hid.length ? hid : near);
      if (n) teleport(m, _p.copy(n.p).add(_q.set(rand(-0.8, 0.8), 0, rand(-0.8, 0.8))), yawTo(n.p, p), false);
    }
    on.run = run();
    return true;
  }

  function end(no = false) {
    if (!on) return;
    const was = on;
    on = null;
    dark.style.opacity = '0';
    if (was.pilot && player.autopilot === was.pilot) player.autopilot = null;
    try { was.run.return(); } catch (e) { console.warn('[games]', e); }
    for (const g of was.guests) ctx.guests.letGo(g);
    for (const m of was.who) dismiss(m);
    if (no) was.crew.no();
  }

  function* wait(seconds, each) { for (let t = 0; t < seconds;) { const dt = yield; t += dt; if (each?.(dt, t)) return; } }
  const gone = () => flatDist(player.position, on.from) > FAR;

  // ---------------------------------------------------------------- hide and seek

  function clear(a, b) {
    const n = Math.ceil(flatDist(a, b) / 0.6);
    for (let i = 1; i < n; i++) { _q.lerpVectors(a, b, i / n).y += 0.9; if (world.blocked(_q, 0.1)) return false; }
    return true;
  }
  /** Places to hide near the lanes, worked out a little at a time: something close by to be behind. */
  function* places(out, from) {
    const nodes = roam.street(on.crew.def.land).filter((n) => !n.ride && flatDist(n.p, from) > SPOTS[0] && flatDist(n.p, from) < SPOTS[1]).sort(() => Math.random() - 0.5);
    for (const n of nodes) {
      let t0 = performance.now();
      for (let k = 0, a = rand(0, 6.28); k < 7; k++, a += 0.9) {
        if (performance.now() - t0 > 1.5) { yield; t0 = performance.now(); }
        const r = rand(1.8, 4.2), p = new THREE.Vector3(n.p.x + Math.sin(a) * r, n.p.y, n.p.z + Math.cos(a) * r);
        p.y = floor(p.x, p.z, n.p.y);
        if (Math.abs(p.y - n.p.y) > 0.5 || world.inWater?.(p.x, p.z, p.y) || world.blocked(p, 0.42) || out.some((o) => flatDist(o.p, p) < 4)) continue;
        let cover = 0, x = 0, z = 0;
        for (let i = 0; i < 8; i++) {
          const b = i * Math.PI / 4;
          _f.set(p.x + Math.sin(b) * 0.95, p.y + 0.5, p.z + Math.cos(b) * 0.95);
          if (world.blocked(_f, 0.15)) { cover++; x += Math.sin(b); z += Math.cos(b); }
        }
        if (!cover || cover > 5 || !roam.canWalk(n.p, p)) continue;
        // (best with the thing between her and you)
        const to = yawTo(p, from), behind = Math.cos(wrapAngle(Math.atan2(x, z) - to));
        out.push({ p, cover, yaw: to, score: behind * 2 + (clear(p, from) ? 0 : 1.5) + (cover > 1 ? 1 : 0) + Math.random() });
      }
      if (out.length > 60) break;
    }
  }
  /** Beside a knot of guests, as if she were one of them. */
  function amongGuests(from) {
    const list = (ctx.guests?.list || []).filter((g) => g.kind !== 'walk' && g.kind !== 'sit' && !g.task && Math.abs(g.y - from.y) < 4);
    for (const g of list.sort(() => Math.random() - 0.5)) {
      _p.set(g.x + g.ox, g.y, g.z + g.oz);
      const d = flatDist(_p, from);
      if (d < SPOTS[0] || d > SPOTS[1] || world.zoneAt(_p) !== on.crew.def.land) continue;
      const a = g.yaw + pick([-1, 1]) * 1.3, p = new THREE.Vector3(_p.x + Math.sin(a) * 0.95, g.y, _p.z + Math.cos(a) * 0.95);
      p.y = floor(p.x, p.z, g.y);
      const n = roam.nearest(p, { main: true, max: 8, maxDy: 1 });
      if (n && !world.blocked(p, 0.4) && roam.canWalk(n.p, p)) return { p, yaw: g.yaw, how: 'guest' };
    }
    return null;
  }

  function* hide() {
    const { who, crew } = on, from = player.position.clone();
    // ---- here they come
    const ring = who.map((m, i) => [m, player.heading + (i - (who.length - 1) / 2) * 0.42]);
    const spots = [], look = places(spots, from);
    let looking = true;
    const seekSpots = () => { if (looking) looking = !look.next().done; };
    yield* wait(13, (dt, t) => {
      seekSpots();
      let here = 0;
      ring.forEach(([m, a], i) => {
        const r = 2.5 + (i % 2) * 0.7;
        _p.set(player.position.x + Math.sin(a) * r, player.position.y, player.position.z + Math.cos(a) * r);
        if (m.game.here) { here++; m.yaw = dampAngle(m.yaw, yawTo(m.pos, player.position), 6, dt); return; }
        if (go(m, _p, 4.4, dt, 0.4) || (m.stuck > 0.5 && flatDist(m.pos, player.position) < 5)) { m.game.here = true; m.actor.play(pick(['cheer', 'wave', 'giggle'])); }
      });
      return t > 2 && here >= Math.min(5, who.length);
    });
    const caller = nearest(who);
    if (flatDist(caller.pos, player.position) > 5) return;
    caller.actor.play('beckon');
    ctx.together.caption.clear();
    say(caller, 'hide_start');
    let answer = null;
    ctx.together.gestures.answer(caller, { timeout: 4 }).then((a) => { answer = a; });
    yield* wait(5, (dt) => { seekSpots(); for (const m of who) m.yaw = dampAngle(m.yaw, yawTo(m.pos, player.position), 6, dt); return !!answer; });
    if (answer === 'no') { on.no = true; return; }
    if (answer === 'leave') return;

    // ---- eyes closed
    const at = player.position.clone();
    on.pilot = player.autopilot = () => at;
    sfx('cheer', { pos: at, volume: 0.35 });
    for (const m of who) { const a = yawTo(at, m.pos) + rand(-0.6, 0.6); m.game.run = new THREE.Vector3(m.pos.x + Math.sin(a) * 9, m.pos.y, m.pos.z + Math.cos(a) * 9); }
    const scatter = (dt) => { seekSpots(); for (const m of who) walk(m, m.game.run, 4.6, dt, 0.5); };
    yield* wait(0.9, scatter);
    dark.style.opacity = '1';
    yield* wait(0.6, scatter);
    while (looking && spots.length < 30) { seekSpots(); yield; }
    look.return();
    // who goes where: the best places, apart from one another
    const guest = amongGuests(from), taken = guest ? [guest] : [];
    for (const s of spots.sort((a, b) => b.score - a.score)) if (taken.length < who.length && taken.every((o) => flatDist(o.p, s.p) > 7)) taken.push(s);
    for (const s of spots) if (taken.length < who.length && !taken.includes(s)) taken.push(s);
    const hiders = [];
    who.forEach((m, i) => {
      const s = taken[i];
      if (!s || m.state !== 'game') return;
      const h = m.game = { hid: true, how: s.how || (i === 1 ? 'statue' : i === 2 ? 'shy' : 'crouch'), yaw: s.yaw, peek: 0, home: s.p };
      teleport(m, s.p, s.yaw, false);
      m.actor.resetSprings?.();
      if (h.how === 'statue') m.actor.play('pose', { seconds: 999 });
      else if (h.how === 'shy') m.actor.play('shy', { seconds: 999 });
      else m.actor.play('idle');
      hiders.push(m);
    });
    for (let i = 0; i < COUNT; i++) { sfx('click', { volume: 0.5 }); yield* wait(1, (dt) => { for (const m of hiders) hiding(m, dt); }); if (i === 2) sfx('heart', { volume: 0.25 }); }
    dark.style.opacity = '0';
    if (player.autopilot === on.pilot) player.autopilot = null;
    on.pilot = null;

    // ---- coming, ready or not
    on.seek = { hiders, found: [], trail: [player.position.clone()], since: 0 };
    const S = on.seek;
    for (let t = 0; t < LONG && S.found.length < hiders.length;) {
      const dt = yield;
      t += dt;
      S.since += dt;
      if (gone()) return;
      const p = player.position;
      if (flatDist(S.trail[0], p) > 0.3) { S.trail.unshift(p.clone()); if (S.trail.length > 60) S.trail.pop(); }
      for (const m of hiders) if (m.state === 'game') (S.found.includes(m) ? along : hiding)(m, dt);
      const left = hiders.filter((m) => m.state === 'game' && !S.found.includes(m));
      if (!left.length) break;
      if (ctx.holds.active) continue;
      for (const m of left) {
        const d = flatDist(m.pos, p);
        if (Math.abs(m.pos.y - p.y) > 1.8 || d > 9) continue;
        const gaze = ctx.together.gestures.gaze;
        if (d < FOUND || m.game.tapped || (d < 6 && gaze?.id === m.id && gaze.seconds > 0.6 && clear(m.pos, p))) find(m, left.length);
      }
      if (S.since > HINT) {
        // she cannot keep quiet
        S.since = HINT - 11;
        const m = nearest(left);
        if (m) { burst(m, 8); sfx('heart', { pos: m.pos, volume: 0.6 }); if (flatDist(m.pos, p) < 45) say(m, 'hide_hint'); }
      }
    }
    // ---- everybody out
    const all = hiders.filter((m) => m.state === 'game'), won = S.found.length >= hiders.length;
    for (const m of all) { ctx.holds.rigOf?.(m)?.rest(); m.game.path = null; m.actor.play('cheer'); }
    sfx(won ? 'win' : 'cheer', { volume: 0.5 });
    yield* wait(won ? 1.6 : 7, (dt) => {
      let here = 0;
      for (const m of all) {
        if (flatDist(m.pos, player.position) < 3.4) { here++; m.yaw = dampAngle(m.yaw, yawTo(m.pos, player.position), 6, dt); } else go(m, player.position, 4.2, dt, 2.6);
      }
      return !won && here >= 4;
    });
    if (ctx.holds.active || gone()) return;
    say(nearest(all), won ? 'hide_won' : 'hide_lost');
    if (won) {
      ctx.wallet.earn(70);
      ctx.inventory.add({ id: 'seven_ribbon', name: 'Seven Pink Ribbons', icon: '🎀', desc: 'One from each of them. You looked behind every bin in the Circuit.', kind: 'souvenir' });
    }
    ctx.heart?.warm(all[0]?.id, won ? 6 : 3);
    yield* wait(2.2, (dt) => { for (const m of all) m.yaw = dampAngle(m.yaw, yawTo(m.pos, player.position), 6, dt); });
    on.hug = nearest(all)?.id;
  }

  function find(m, left) {
    const S = on.seek;
    S.found.push(m);
    S.since = 0;
    ctx.holds.rigOf?.(m)?.rest();
    m.game = { wait: 1.3 };
    m.actor.play(pick(['cheer', 'giggle', 'cheer']));
    m.actor.flash?.('joy', 2);
    burst(m, 12);
    sfx('heart', { pos: m.pos, volume: 0.7 });
    if (left > 1) { ctx.together.caption.clear(); say(m, 'hide_found'); }
    ctx.bus.emit('games:found', { id: m.id, left: left - 1 });
  }

  /** In her place: down behind it while you look her way, up for a peep when you do not. */
  function hiding(m, dt) {
    const g = m.game, p = player.position;
    m.moving = 0;
    if (g.how === 'statue') { if (m.actor.current && on.t > (g.still ||= on.t + 0.9)) m.actor.current.paused = true; return; }
    if (g.how === 'guest') { m.yaw = dampAngle(m.yaw, g.yaw, 4, dt); return; }
    player.forward(_f);
    const d = flatDist(m.pos, p), looked = d < 22 && ((m.pos.x - p.x) * _f.x + (m.pos.z - p.z) * _f.z) / Math.max(d, 0.1) > 0.8;
    g.peek += ((looked ? 0 : 1) - g.peek) * (1 - Math.exp(-dt * (looked ? 9 : 1.6)));
    m.yaw = dampAngle(m.yaw, yawTo(m.pos, p), 3, dt);
    if (g.how === 'shy') return;
    const rig = ctx.holds.rigOf?.(m);
    if (rig?.ok) Object.assign(rig.want, { crouch: 0.42 - 0.3 * g.peek, bend: 0.4 - 0.25 * g.peek });
  }

  /** Found: in a line behind you. */
  function along(m, dt) {
    const S = on.seek, i = S.found.indexOf(m), g = m.game, p = player.position;
    m.moving = 0;
    if (g.wait > 0) { g.wait -= dt; m.yaw = dampAngle(m.yaw, yawTo(m.pos, p), 7, dt); return; }
    const at = S.trail[Math.min(S.trail.length - 1, Math.round((i + 1) * GAP / 0.3))];
    const d = flatDist(m.pos, at);
    if (d > 20 && !m.root.visible) { teleport(m, at, yawTo(at, p), false); return; }
    if (d > 0.5 || g.walks) {
      g.walks = !go(m, at, clamp(d * 1.6, 1, player.speed > 3.5 ? 8 : 4.6), dt, 0.25);
      return;
    }
    m.yaw = dampAngle(m.yaw, yawTo(m.pos, p), 5, dt);
    if ((g.act = (g.act ?? rand(1, 5)) - dt) <= 0 && !m.actor.shot) { g.act = rand(4, 9); m.actor.play(pick(['giggle', 'cheer', 'wave', 'shy'])); }
  }

  // ---------------------------------------------------------------- seven-step

  // Where there is room for all of them, and for a step to either side: looked for once, a lane's point a frame. (The
  // Circuit has a plaza or two like that; its streets are too narrow.)
  const NEEDS = [...PLACES.map(([x, z]) => [x, z]), [0, 0]].flatMap(([x, z]) => [[x, z], [x - 1.1, z], [x + 1.1, z]]);
  let floors = null;
  let survey = null;
  function* look(land) {
    const found = [], c = new THREE.Vector3();
    for (const n of roam.street(land).filter((n) => !n.ride)) {
      search: for (const off of [0, 2.2, 4]) for (let t = 0; t < 8; t++) {
        const yaw = t * Math.PI / 4;
        c.set(n.p.x + Math.sin(yaw) * off, n.p.y, n.p.z + Math.cos(yaw) * off);
        if (NEEDS.every(([x, z]) => { spot(c, yaw, x, z, _p); return Math.abs(_p.y - n.p.y) < 0.25 && !world.blocked(_p, 0.3) && !world.inWater?.(_p.x, _p.z, _p.y); })) {
          found.push({ centre: c.clone().setY(floor(c.x, c.z, n.p.y)), yaw });
          break search;
        }
      }
      yield;
    }
    floors = found;
  }
  const stage = () => (floors || []).slice().sort((a, b) => flatDist(a.centre, player.position) - flatDist(b.centre, player.position))[0] || null;
  function spot(c, yaw, x, z, out) {
    out.set(c.x + Math.cos(yaw) * x + Math.sin(yaw) * z, c.y, c.z - Math.sin(yaw) * x + Math.cos(yaw) * z);
    out.y = floor(out.x, out.z, c.y);
    return out;
  }

  function* steps() {
    const { who } = on;
    const at = stage();
    const D = on.dance = { ...at, beat: 0, bpm: 104, joined: false, until: ROUNDS * BEATS * MOVES.length, in: 0, guests: 0 };
    const leader = nearest(who);
    const order = [leader, ...who.filter((m) => m !== leader).sort((a, b) => flatDist(a.pos, at.centre) - flatDist(b.pos, at.centre))];
    order.forEach((m, i) => { m.game.place = PLACES[i]; m.game.from = i * 3; });
    yield* wait(9, (dt) => go(leader, spot(at.centre, at.yaw, PLACES[0][0], PLACES[0][1], _p), 3, dt, 0.2));
    say(leader, 'steps_start');
    let invited = 0;
    while (D.beat < D.until) {
      const dt = yield;
      if (gone() || (ctx.holds.active && !D.joined)) return;
      // on the beat of the music, if there is any
      D.beat += dt * D.bpm / 60;
      const music = ctx.audio?.beat?.();
      if (music) { D.bpm = music.bpm > 150 ? music.bpm / 2 : music.bpm; let off = (music.at - D.beat) % 1; if (off > 0.5) off -= 1; if (off < -0.5) off += 1; D.beat += clamp(off, -0.25 * dt, 0.25 * dt); }
      const round = Math.floor(D.beat / (BEATS * MOVES.length)), first = round * BEATS * MOVES.length;
      let there = 0;
      for (const m of order) {
        const g = m.game;
        if (!g?.place) continue;
        m.moving = 0;
        const [x, z, row] = g.place;
        if (!g.in) {
          if (D.beat < g.from) { m.yaw = dampAngle(m.yaw, yawTo(m.pos, D.centre), 4, dt); continue; }
          spot(D.centre, D.yaw, x, z, _p);
          g.in = go(m, _p, 4, dt, 0.2) || (m.stuck > 0.5 && flatDist(m.pos, _p) < 1) || (m.away = (m.away || 0) + dt) > 12;
          if (!g.in) continue;
          m.away = 0;
          g.off = flatDist(m.pos, _p) < 3 ? 1 : 0;
        }
        there++;
        // the second time round they go one row after another
        const beat = round % 2 ? Math.max(first, D.beat - row * 0.5) : D.beat, now = moveAt(beat);
        const key = now.name === 'dance' ? `${round}d` : `${round}${now.i}`;
        if (g.key !== key || !m.actor.shot) {
          const began = now.name === 'dance' ? first : Math.floor(beat / BEATS) * BEATS;
          g.key = key;
          m.actor.play(now.name, { seconds: ((now.name === 'dance' ? 3 * BEATS : BEATS) - (beat - began) + 1) * 60 / D.bpm });
          const a = m.actor.current;
          if (a) a.time = ((beat - began) * 60 / D.bpm) % a.getClip().duration; // everybody in step
        }
        spot(D.centre, D.yaw, x + now.side, z, _p);
        if (m.holdLook) m.holdLook = null;
        m.pos.lerp(_p, 1 - Math.exp(-dt * 9));
        m.yaw = dampAngle(m.yaw, D.yaw + now.turn, 14, dt);
      }
      D.in = there;
      if (there >= order.length && !D.full) { D.full = D.beat; for (const m of order) burst(m, 4); }
      // the guests round about, one by one
      if (D.beat > 12 + D.guests * 2.5 && D.guests < CROWD) { D.guests++; fallIn(D); }
      // and you
      const d = flatDist(player.position, D.centre);
      if (!D.joined && D.full && !ctx.holds.active) {
        if ((invited -= dt) <= 0 && d < 22) { invited = 13; say(nearest(order), 'steps_join'); }
        if ((d < 1.5 && Math.abs(player.position.y - D.centre.y) < 1) || D.asked) {
          D.joined = true;
          D.until = Math.max(D.until, (round + 2) * BEATS * MOVES.length);
          ctx.holds.start('sevenstep', leader.id, { dance: D, others: order.slice(1).map((m) => m.id) }).catch?.(() => {});
        }
      }
      if (D.left) return;
    }
    D.done = true;
    for (const m of order) m.actor.play('cheer');
    for (const g of on.guests) if (g.task) g.task.clip = 'clap';
    sfx('applause', { pos: D.centre, volume: 0.5 });
    yield* wait(2.4);
  }

  function fallIn(D) {
    const i = on.guests.length;
    // round the back and the sides of them
    const a = D.yaw + Math.PI + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * 0.38, r = 5 + (i % 3) * 0.8;
    const x = D.centre.x + Math.sin(a) * r, z = D.centre.z + Math.cos(a) * r, y = floor(x, z, D.centre.y);
    _p.set(x, y, z);
    if (Math.abs(y - D.centre.y) > 0.4 || world.blocked(_p, 0.3)) return;
    let best = null, near = 26;
    for (const g of ctx.guests?.list || []) {
      if (g.task || g.kind === 'sit' || g.phys?.down || Math.abs(g.y - y) > 1) continue;
      const d = Math.hypot(g.x + g.ox - x, g.z + g.oz - z);
      if (d < near) { near = d; best = g; }
    }
    if (!best) return;
    best.task = { x, z, speed: 2.2, yaw: D.yaw, clip: 'dance' };
    on.guests.push(best);
  }

  // ---------------------------------------------------------------- the guest's word

  ctx.bus.on('guest:verb', ({ verb, id }) => {
    if (!on || ctx.holds.active) return;
    const m = on.who.find((x) => x.id === id);
    if (!m) return;
    if (verb === 'shake') { if (!ctx.together.gestures.waiting) end(true); return; }
    if (on.dance?.full) on.dance.asked = true;
    else if (m.game?.hid) m.game.tapped = true;
  });
  ctx.bus.on('ride:start', () => end());

  return {
    start, stop: () => end(),
    get on() { return on?.kind || null; },
    get now() { return on; },
    get floors() { return floors; },
    /** Her frame: true while a game has her. (What she does in it is in the game's own generator: update().) */
    runs(m, dt) {
      if (m.state !== 'game') return false;
      if (!on) { m.game ||= {}; dismiss(m); return false; }
      m.actor.holder.visible = world.vis?.zoneVisible?.(world.zoneAt?.(m.pos)) !== false;
      if (!m.root.visible && m.actor.shot && (m.actor.shot.left -= dt) <= 0) m.actor.shot = null;
      return true;
    },
    /** Once a frame, before they all think. */
    update(dt) {
      if (on) {
        if (ctx.ui.isModalOpen?.()) return;
        on.t += dt;
        if (ctx.mascots.hunt?.on || on.who.filter((m) => m.state === 'game' || m.state === 'hold').length < 3) { end(); return; }
        let done = true;
        try { done = on.run.next(dt).done; } catch (e) { console.warn(`[games] ${on.kind}`, e); }
        if (done && on) {
          const { hug, no } = on;
          end(no);
          if (hug) ctx.together.director.run('grouphug', hug, {}, true);
        }
        return;
      }
      if (!ctx.started) return;
      const crew = crews.find((c) => c.state === 'here' && c.members.length >= ENOUGH);
      if (!crew) { if (asked && crews[0]?.state === 'away') crews[0].load(); return; }
      if (!roam) { roamOf(ctx).then((r) => { roam = r; }); return; }
      if (crew.members.length < crew.def.count || busy()) return;
      if (!floors) { survey ||= look(crew.def.land); survey.next(); }
      if (asked) { if (start(asked, crew)) asked = null; return; }
      if (world.zoneAt(player.position) !== crew.def.land) return;
      if ((cool -= dt) > 0) return;
      cool = 2;
      if (crew.declined > 0 || ctx.holds.quiet < 20 || ctx.mascots.hunt?.on || ctx.photo?.active || ctx.mascots.follower) return;
      if (!crew.members.some((m) => able(m) && flatDist(m.pos, player.position) < NEAR && Math.abs(m.pos.y - player.position.y) < 2)) return;
      const next = last === 'hide' ? 'steps' : 'hide';
      if (!start(next, crew) && next === 'steps' && floors) start('hide', crew);
    },
  };
}

// ---------------------------------------------------------------- you in the middle of them
// (holds/engine.js: it has your body and the camera; where everybody goes is still steps() above)
export const sevenstep = {
  kind: 'sevenstep',
  warmth: 4,
  can: () => false, // only from the dance itself
  async run(h) {
    const D = h.opts.dance, { guest, ctx } = h;
    if (!D) return;
    for (const id of h.opts.others) { const o = ctx.mascots.get(id); if (o?.state === 'game') h.also(o); }
    h.seize();
    h.cam = { pivot: (out) => out.copy(D.centre).setY(D.centre.y + 1.25), yaw: D.yaw + Math.PI, pitch: -0.2, dist: 6.4, fov: 52, free: 1.4 };
    const q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    const at = () => { const round = Math.floor(D.beat / 28); return moveAt(round % 2 ? Math.max(round * 28, D.beat - 0.5) : D.beat); };
    h.attach((tr) => {
      const now = at();
      tr.pos.set(D.centre.x + Math.cos(D.yaw) * now.side, D.centre.y, D.centre.z - Math.sin(D.yaw) * now.side);
      tr.pos.y = ctx.world.ground(tr.pos.x, tr.pos.z, D.centre.y + 0.4);
      tr.quat.copy(q.setFromAxisAngle(up, D.yaw + now.turn));
    }, 0.6);
    let key = null;
    h.tick = () => {
      const { i } = at();
      if (i === key) return;
      key = i;
      // your own version of it
      if (i < 3) guest.play('dance', { fade: 0.3 });
      else if (i === 3) guest.play('cheer', { fade: 0.2 });
      else if (i === 5) { guest.play('idle', { fade: 0.2 }); guest.emote('wave'); } else if (i === 6) { guest.play('idle', { fade: 0.2 }); guest.emote('bow'); }
    };
    // (walking off: you have danced enough)
    await h.until(() => D.done || h.struggle.total >= 5, 80);
    h.tick = null;
    guest.play('idle');
    if (!D.done) { D.left = true; h.result.fled = true; return; }
    guest.play('cheer');
    h.say('steps_end');
    await h.wait(2);
    if (ctx.holds.mode('grouphug')) h.next = { kind: 'grouphug', id: h.id };
  },
};
