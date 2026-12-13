// What each mascot is up to. Nobody has a post any more: she starts the night in her own land and from then on always has
// something she wants (WISHES, her own mix): to find you, to make trouble among the guests, to see that all is well, to be
// admired, to call on a friend or settle something with a rival, or just to see the sights. She goes there along the lanes,
// does it, has a rest and thinks of the next thing; after a few of them she tries another land.
//
// A wish is a generator run on game time, a step a frame, while her state is 'errand'. Her ordinary brain (modules/mascots.js
// think, people/wanderer.js) stays in charge of how she takes you: whatever it makes of you (a call-out, a talk, a hold) is
// simply another state, and when that is over she goes on with what she was doing. The things she does with guests are the
// scenes of people/pastimes.js. She does not know where you are unless she sees you or a guest tells her.
//
// __nk.mascots.minds.tell() lists what everybody is doing; .wish(id, 'seek') gives one of them an idea.
import * as THREE from 'three';
import { roamOf } from './wanderer.js';
import { dampAngle, flatDist, pick, rand, yawTo } from './util.js';

// how often she wants what; `trouble` is what she does to guests when she is out for it (scenes of people/pastimes.js)
const WISHES = {
  knight: { patrol: 4, seek: 3, mingle: 2, call: 2, wander: 1 },
  roxy: { mingle: 5, call: 2, seek: 2, trouble: 1 },
  witch: { trouble: 4, seek: 2, call: 2, mingle: 1, wander: 1 },
  pirate: { trouble: 5, seek: 3, mingle: 1, wander: 1 },
  princess: { mingle: 5, call: 2, seek: 2, patrol: 1 },
  valkyrie: { patrol: 5, seek: 2, mingle: 2, call: 1 },
  darkness: { seek: 5, wander: 3, mingle: 1, call: 1 },
  erza: { trouble: 4, seek: 3, call: 1, patrol: 1 },
  plush: { trouble: 3, mingle: 3, seek: 3 },
  morwenna: { trouble: 6, call: 2, seek: 1, mingle: 1 },
  sunniva: { patrol: 2, seek: 4, mingle: 3, call: 2 },
  jezza: { call: 4, trouble: 3, seek: 3, mingle: 1 },
  juno: { seek: 6, wander: 2, patrol: 1, trouble: 1 },
  wren: { wander: 5, mingle: 3, call: 1, seek: 1 },
  ottoline: { patrol: 3, mingle: 4, call: 1, seek: 1 },
};
const TROUBLE = {
  roxy: ['tag', 'steal'], witch: ['hex', 'boo', 'hex'], pirate: ['steal', 'tag', 'steal'], erza: ['steal', 'boo', 'tag'],
  plush: ['tag', 'boo', 'steal'], morwenna: ['boo', 'hex', 'boo'], jezza: ['tag', 'steal'], juno: ['boo'],
};
// between these two it is a contest, not a visit
const RIVALS = ['roxy princess', 'witch morwenna', 'pirate sunniva', 'jezza erza', 'jezza valkyrie', 'jezza knight', 'ottoline princess'];
const LANDS = ['hub', 'court', 'hexwood', 'circuit', 'lagoon', 'revue'];
const MOVES = [2, 4];      // wishes in one land before she tries another
const REST = [3, 10];      // seconds between two wishes
const SEES = 15;           // metres she can make you out at
const NEAR = 120;          // metres from you beyond which nobody sees a scene: she does not play one
const FOUND_GAP = 30;      // seconds between two of them walking up to you
const SEEKERS = 4;         // as many as that look for you at a time
const READY = new Set(['errand', 'idle', 'stroll', 'pause', 'travel']);
const who = (m) => m.id.replace(/_.*/, '');
const born = (a, b) => RIVALS.some((r) => { const [x, y] = r.split(' '); return (x === who(a) && y === who(b)) || (y === who(a) && x === who(b)); });

export function createMinds(ctx, { walk, teleport, busy, followed, list, pastimes }) {
  let roam = null, clock = 0, planned = 0, lastFound = -99;
  const player = ctx.player;
  const _p = new THREE.Vector3(), _q = new THREE.Vector3();

  // ... and whoever lost you to somebody has a score to settle with her for the rest of the night
  const grudges = new Set();
  const rivals = (a, b) => born(a, b) || grudges.has(`${who(a)} ${who(b)}`) || grudges.has(`${who(b)} ${who(a)}`);
  ctx.bus.on('tug:end', ({ won, lost }) => { const [w, l] = [won, lost].map((id) => ctx.mascots.get(id)); if (w && l) grudges.add(`${who(l)} ${who(w)}`); });
  let envy = 1;

  const mindOf = (m) => (m.mind ||= { wish: null, run: null, aside: null, rest: rand(0, 6), land: null, left: 0, last: null, stepped: -9, again: false });
  const landOf = (m) => ctx.world.zoneAt(m.pos);
  const watched = (m) => flatDist(m.pos, player.position) < NEAR;

  // ---------------------------------------------------------------- senses

  function sees(m, far = SEES) {
    const p = player.position, d = flatDist(p, m.pos);
    if (d > far || Math.abs(p.y - m.pos.y) > 3 || ctx.rides?.active) return false;
    const n = Math.ceil(d / 0.8);
    for (let i = 1; i < n; i++) { _q.lerpVectors(m.pos, p, i / n).y += 0.9; if (ctx.world.blocked?.(_q, 0.1)) return false; }
    return true;
  }
  const spotOf = (g, out = new THREE.Vector3()) => out.set(g.x + g.ox, g.y, g.z + g.oz);

  // ---------------------------------------------------------------- what wishes are made of

  function* wait(seconds, each) { for (let t = 0; t < seconds;) { const dt = yield; t += dt; each?.(dt); } }
  const turnTo = (m, to, dt) => { m.yaw = dampAngle(m.yaw, yawTo(m.pos, to), 4, dt); };
  const act = (m, anim, opts) => { if (!m.actor.shot) m.actor.play(anim, opts); };

  /** By the lanes to a point, which may move. False when there is no way, or `until` said so (then 'seen'). */
  function* travel(m, to, { speed = 0, stop = 1.2, seconds = 120, until = null } = {}) {
    const mind = mindOf(m), pace = speed || Math.max(1, (m.actor.walkSpeed || 1.2) * 0.85), goal = new THREE.Vector3();
    let path = null, fails = 0, look = 0;
    for (let t = 0; t < seconds;) {
      const dt = yield;
      t += dt;
      if (until && (look -= dt) <= 0) { look = 0.4; if (until()) return 'seen'; }
      if (mind.again) { mind.again = false; path = null; } // (somebody else had her for a while)
      if (path && goal.distanceTo(to) > 6) path = null;
      if (flatDist(m.pos, to) <= stop + 0.1 && Math.abs(m.pos.y - to.y) < 1.5) return true;
      if (!path) {
        if (planned === clock) continue; // one of them a frame
        planned = clock;
        goal.copy(to);
        const a = roam.nearest(m.pos, { walkable: true, main: true, tries: 5 }) || roam.nearest(m.pos, { main: true, max: 12, maxDy: 2 });
        const b = roam.nearest(to, { main: true, maxDy: 2.5 });
        // (straight there when it is near and nothing is in the way)
        path = flatDist(m.pos, to) < 16 && roam.canWalk(m.pos, to) ? [] : (a && b && roam.route(a, b, m.def?.land)) || null;
        if (!path) { if (++fails > 2) return false; yield* wait(0.6); continue; }
        path = path.slice();
      }
      const next = path[0];
      if (walk(m, next ? next.p : to, pace, dt, next ? 0.7 : stop)) { if (!next) return true; path.shift(); }
      if (m.stuck > 1.1) {
        m.stuck = 0;
        path = null;
        if (++fails > 3) {
          // off the lanes somewhere: back onto them if nobody is looking
          const n = !m.root.visible && roam.nearest(m.pos, { maxDy: 6, max: 60, main: true });
          if (n) teleport(m, n.p, m.yaw, false);
          return false;
        }
      }
    }
    return false;
  }

  /** One of her scenes with the guests near by. While it runs she is in another state, so this is over when she is back. */
  function* play(m, kind) {
    if (!watched(m)) { yield* wait(rand(4, 8)); return false; } // (nobody would see it)
    const on = kind ? pastimes.begin(m, kind) : pastimes.any(m);
    yield;
    return on;
  }

  /** The busiest of a few places on the streets of a land. */
  function busiest(land, tries = 9) {
    const street = roam.street(land).filter((n) => !n.ride);
    let best = null, most = -1;
    for (let i = 0; i < tries && street.length; i++) {
      const n = pick(street);
      let k = Math.random();
      for (const g of ctx.guests?.list || []) if (!g.task && Math.abs(g.x - n.p.x) < 7 && Math.abs(g.z - n.p.z) < 7 && Math.abs(g.y - n.p.y) < 1.5) k++;
      if (k > most) { most = k; best = n; }
    }
    return best;
  }
  const somewhere = (m, land, far = 12) => {
    const all = roam.street(land).filter((n) => !n.ride && flatDist(n.p, m.pos) > far);
    const good = all.filter((n) => n.sight);
    return pick(good.length && Math.random() < 0.75 ? good : all) || null;
  };

  // ---------------------------------------------------------------- the wishes

  const wishes = {
    /** Where are you? She looks in likely places and asks people; when she sees you she comes over. */
    * seek(m, land) {
      let hint = null;
      for (let i = 0; i < 6; i++) {
        const at = hint || somewhere(m, land)?.p;
        hint = null;
        if (at) {
          const got = yield* travel(m, at.clone(), { speed: 1.7, until: () => sees(m) });
          if (got === 'seen') { if (yield* found(m)) return; }
        }
        yield* wait(rand(1.2, 2.2), (dt) => { m.yaw += dt * 1.1; }); // a look round
        // somebody will have seen you
        if (pastimes.begin(m, 'ask')) {
          yield;
          const p = player.position, theirs = ctx.world.zoneAt(p);
          if (m.def?.land && theirs !== m.def.land) return; // not in her land: so be it
          if (flatDist(p, m.pos) < 90) hint = roam.nearest(_p.set(p.x + rand(-9, 9), p.y, p.z + rand(-9, 9)), { main: true, maxDy: 3 })?.p || null;
          else { land = theirs; hint = somewhere(m, theirs)?.p || null; }
        }
      }
    },

    /** Out for trouble: from one lot of guests to the next. */
    * trouble(m, land) {
      const kinds = TROUBLE[who(m)] || ['tag'];
      for (let i = 0; i < 3; i++) {
        const n = busiest(land);
        if (!n || !(yield* travel(m, n.p, { speed: 2, stop: 2 }))) continue;
        if (!(yield* play(m, kinds[i % kinds.length]))) yield* wait(1.5);
        act(m, 'giggle');
        yield* wait(rand(1, 2.5));
      }
    },

    /** Among people, doing what she likes doing with them. */
    * mingle(m, land) {
      const n = busiest(land);
      if (!n || !(yield* travel(m, n.p, { stop: 2 }))) return;
      for (let i = 0, k = pick([1, 2, 2, 3]); i < k; i++) { yield* play(m); yield* wait(rand(1.5, 4)); }
    },

    /** The round: a few places, a good look at each, a salute for whoever is there. */
    * patrol(m, land) {
      for (let i = 0; i < 4; i++) {
        const n = somewhere(m, land, 14);
        if (!n || !(yield* travel(m, n.p))) continue;
        const from = m.yaw;
        let t = 0;
        yield* wait(rand(3.5, 6), (dt) => { t += dt; m.yaw = dampAngle(m.yaw, from + Math.sin(t * 0.9) * 1.1, 3, dt); });
        act(m, pick(['bow', 'wave', 'pose']));
        for (const g of ctx.guests?.list || []) if (!g.task && g.kind !== 'walk' && Math.abs(g.x - m.pos.x) < 5 && Math.abs(g.z - m.pos.z) < 5) g.cheer = Math.max(g.cheer, rand(1.5, 3));
        yield* wait(2.4);
      }
    },

    /** On her own, looking at things. */
    * wander(m, land) {
      for (let i = 0; i < 2; i++) {
        const n = somewhere(m, land, 16);
        if (!n || !(yield* travel(m, n.p, { speed: Math.max(0.9, (m.actor.walkSpeed || 1.2) * 0.75) }))) continue;
        if (Math.random() < 0.4) act(m, pick(['pose', 'dance', 'shy']));
        yield* wait(rand(6, 11), (dt) => { if (n.sight) turnTo(m, n.sight, dt); });
      }
    },

    /** Somebody else has you, and she has seen it. (Never one of her own ideas: see jealous().) */
    * claim(m) {
      const p = player.position;
      const got = yield* travel(m, p, { speed: 2.5, stop: 2.6, seconds: 14, until: () => !ctx.together.director.mayTug() });
      if (got !== true) return;
      const other = rivalFor(m);
      if (other && ctx.together.director.contest(other.id, m.id)) { yield; return; }
      yield* found(m);
    },

    /** To one of the others: a friend, or somebody who needs to be shown. */
    * call(m) {
      const free = list.filter((o) => o !== m && who(o) !== who(m) && READY.has(o.state) && !o.crew && !mindOf(o).aside && !followed(o) && flatDist(o.pos, m.pos) < 110);
      const other = pick(free.filter((o) => rivals(m, o) && Math.random() < 0.8)) || pick(free);
      if (!other) return;
      if (!(yield* travel(m, other.pos, { speed: 1.6, stop: 2.1, seconds: 90 }))) return;
      if (!READY.has(other.state) || mindOf(other).aside) return;
      const against = rivals(m, other);
      mindOf(other).aside = against ? contest(other, m, 1) : company(other, m, 1);
      other.state = 'errand';
      yield* (against ? contest(m, other, 0) : company(m, other, 0));
    },
  };

  /** The two of them glad to see each other; both run this. */
  function* company(m, o, second) {
    const look = (dt) => turnTo(m, o.pos, dt);
    yield* wait(second ? 0.5 : 0.1, look);
    act(m, 'wave');
    yield* wait(2.2, look);
    act(m, pick(['giggle', 'curtsy', 'cheer']));
    yield* wait(2.8, look);
    act(m, 'dance', { seconds: 6 });
    yield* wait(6.5, look);
    act(m, second ? 'giggle' : 'blowkiss');
    yield* wait(2.2, look);
  }
  /** Who does it better: in turns, and then one of them has to admit it. */
  function* contest(m, o, second) {
    const look = (dt) => turnTo(m, o.pos, dt);
    for (const [a, b] of [['pose', 'cheer'], ['dance', 'pose'], ['pose', 'dance']]) {
      yield* wait(second ? 2.6 : 0.2, look);
      act(m, second ? b : a, { seconds: 2.4 });
      yield* wait(second ? 2.6 : 5, look);
    }
    const won = (m.id < o.id) === (Math.floor(clock / 20) % 2 === 0);
    act(m, won ? 'cheer' : 'shy');
    for (const g of ctx.guests?.list || []) if (!g.task && g.kind !== 'walk' && Math.hypot(g.x - m.pos.x, g.z - m.pos.z) < 7) g.cheer = Math.max(g.cheer, rand(2, 4));
    yield* wait(3, look);
  }

  /** She has seen you. True if she went over; otherwise (you are taken, or somebody has just been) she waves from there. */
  function* found(m) {
    const p = player.position;
    if (!busy() && !(m.declined > 0) && clock - lastFound > FOUND_GAP && !(m.crew && m.crew.declined > 0)) {
      lastFound = clock;
      ctx.audio?.sfx?.('heart', { pos: m.pos, volume: 0.35 });
      m.courtCooldown = m.talkCooldown = 0;
      m.state = m.wanderer ? 'visit' : 'approach'; // her own brain has the manners for it
      m.timer = 11;
      m.stuck = 0;
      if (!m.wanderer) m.home.copy(m.pos);
      yield;
      return true;
    }
    act(m, 'wave');
    yield* wait(3, (dt) => turnTo(m, p, dt));
    return Math.random() < 0.6;
  }

  /** Who has you just now: the one you are talking to, or who has kept you company for a while. */
  const rivalFor = (m) => list.filter((o) => o !== m && who(o) !== who(m) && (o.state === 'talk' || (o.company || 0) > 3) && flatDist(o.pos, player.position) < 6)[0] || null;
  /** Once a second: does anybody mind? Her rivals do, most of the time; the others now and then. */
  function jealous() {
    if (!roam || !ctx.started || !ctx.together?.director.mayTug()) return;
    for (const m of list) {
      if (!READY.has(m.state) || m.declined > 0 || m.riding || followed(m) || m.crew?.leader(m) || m.mind?.wish === 'claim' || flatDist(m.pos, player.position) > 24) continue;
      const o = rivalFor(m);
      if (!o) return;
      if (Math.random() > (rivals(m, o) ? 0.12 : 0.03) || !sees(m, 24)) continue;
      pastimes.stop(m);
      wish(m, 'claim');
      m.state = 'errand';
      return;
    }
  }

  // ---------------------------------------------------------------- choosing

  function wish(m, kind = null) {
    const mind = mindOf(m);
    mind.land ||= m.def?.land || landOf(m);
    if (!mind.left) mind.left = Math.round(rand(...MOVES));
    const seeking = list.filter((o) => o.mind?.wish === 'seek').length;
    const all = Object.entries(WISHES[who(m)] || { wander: 2, mingle: 2, seek: 1 }).filter(([k]) => k !== mind.last && !(k === 'seek' && seeking >= SEEKERS));
    let r = Math.random() * all.reduce((n, [, w]) => n + w, 0);
    kind ||= all.find(([, w]) => (r -= w) <= 0)?.[0] || 'wander';
    Object.assign(mind, { wish: kind, last: kind === 'claim' ? mind.last : kind, run: wishes[kind](m, mind.land), until: clock + 200 });
    mind.run.next();
  }
  function done(m) {
    const mind = mindOf(m);
    mind.run = mind.wish = null;
    mind.rest = rand(...REST);
    if (--mind.left <= 0 && !m.def?.land) mind.land = pick(LANDS.filter((l) => l !== mind.land && roam.street(l).length));
  }
  function back(m) { // to her own brain, for a rest
    if (m.state !== 'errand') return;
    m.state = m.wanderer ? 'pause' : 'idle';
    m.timer = rand(2, 5);
    m.stuck = 0;
  }

  roamOf(ctx).then((r) => { roam = r; });

  return {
    /** Her brain has nothing better to do: has she? Then her state is 'errand'. */
    takes(m) {
      const mind = mindOf(m);
      if (!roam || !ctx.started || m.riding || followed(m) || m.crew?.leader(m) || (!mind.run && mind.rest > 0)) return false;
      if (!mind.run) wish(m);
      m.state = 'errand';
      m.stuck = 0;
      return true;
    },
    /** Her state is 'errand': a frame of it. */
    step(m, dt) {
      const mind = mindOf(m);
      if (clock - mind.stepped > 0.4) mind.again = true;
      mind.stepped = clock;
      const side = !!mind.aside, run = mind.aside || mind.run;
      if (!run || m.crew?.leader(m)) { back(m); return; }
      let over = true;
      try { over = run.next(dt).done; } catch (e) { console.warn(`[minds] ${m.id} ${mind.wish}`, e); }
      if (side) { if (over) { mind.aside = null; mind.again = true; back(m); } return; }
      if (over || clock > mind.until) { done(m); back(m); }
    },
    /** Once a frame for everybody, whatever they are doing. */
    update(dt) {
      clock += dt;
      if ((envy -= dt) <= 0) { envy = 1; jealous(); }
      for (const m of list) {
        const mind = mindOf(m);
        mind.rest -= dt;
        if (mind.aside && m.state !== 'errand') mind.aside = null; // (you came between them)
        // wherever she is, is where she belongs
        if (!m.wanderer && !['idle', 'stroll', 'approach', 'return', 'talk', 'held'].includes(m.state)) { m.home.copy(m.pos); m.homeYaw = m.yaw; }
      }
    },
    wish(id, kind) { const m = ctx.mascots.get(id); if (!m || !roam || !wishes[kind]) return false; pastimes.stop(m); wish(m, kind); if (READY.has(m.state) || m.state === 'return') m.state = 'errand'; return true; },
    rivals,
    tell: () => list.map((m) => `${m.id}: ${m.mind?.wish || 'resting'} (${m.state}${m.play ? ` ${m.play.kind}` : ''}) in ${landOf(m)}`),
    kinds: Object.keys(wishes),
  };
}
