// A crew: one VRM character with several bodies (people/vrmCast.js `count`) who keep to one land (`land`). They
// go about in twos and threes; each body is a wanderer (people/wanderer.js) that asks here who she walks with,
// whose turn it is to talk and who may crowd round the guest. They are one character: one set of lines, one
// memory of the guest, and one answer. A no to any of them is a no to all.
//
// A no is a shake, a step back from the ring or walking off from it; people/wanderer.js adds the ones given to a
// question, and holds/engine.js a shake while one of them has the guest.
//
// The file is fetched only when the guest comes near their land, and read once (people/vrmLoad.js).
import * as THREE from 'three';
import { bodiesOf } from './vrmCast.js';
import { createWanderer, roamOf } from './wanderer.js';
import { setSheen } from './vrmLoad.js';
import { flatDist, rand, webURL } from './util.js';
import { isTouch } from '../core/touch.js';

const FETCH = 45;       // metres from their land at which the file is fetched
const ROUND = 4;        // at most this many stand round the guest
const COME = 26;        // metres from which they come when others are with the guest
const RING = 2.3;       // metres from the guest
// where they stand, in radians from straight ahead of the guest: a half circle, so the way out behind is open
// and there is a gap of more than a metre between any two
const PLACES = [0.42, -0.42, 1.25, -1.25];
const BACK = 0.8;       // metres the guest steps back from them: a no
const HELP = 14;       // metres from which one of them joins in a hold (holds/modes/crew.js)
const NO_FOR = 75;      // seconds they all keep their hands to themselves after a no
const PHYSICAL = { desktop: 4, low: 2, touch: 1 }; // how many of them may have a physical body at once
// places beside and behind the one who leads: [left, ahead] metres
const BESIDE = [[0, 0], [1.4, -0.4], [-1.3, -0.9]];
const APART = 1.15;     // metres between any two of them

const frame = () => new Promise((r) => setTimeout(r, 16));

/** def: the cast entry; join(m): put a body on the mascots' list. */
export function createCrew(ctx, env, def, join) {
  const members = [];
  let state = 'away'; // away, coming, here
  let check = 0;
  let declined = 0;
  let pick = 0;
  let physical = new Set();
  let round = [];      // who is crowding round the guest, in the order of PLACES
  let facing = 0;      // the way the guest faced when the first of them came
  let roundFor = 0;
  const stood = new THREE.Vector3(); // where the guest stood when they came: the ring keeps to it, not to the guest
  let strayed = 0;
  let wasLow = null;
  let streets = null;  // people/roam.js

  const groups = [];
  for (let left = def.count; left > 0;) { const n = left === 2 || left === 4 ? 2 : Math.min(3, left); groups.push(n); left -= n; }

  const crew = {
    def, members,
    get state() { return state; },
    /** Distances of her levels of detail are multiplied by this (people/farbody.js). */
    lean: 1,
    get declined() { return declined; },
    set declined(v) { if (v > declined) crew.no(v); },

    /** One no, taken by all of them: they give the guest room and go on with their evening. */
    no(seconds = NO_FOR) {
      declined = Math.max(declined, seconds);
      round = [];
      for (const m of members) if (m.state !== 'hold') m.giveRoom?.(rand(0, 0.9));
    },

    /** The guest has asked for them after all. */
    welcome() { declined = 0; },

    physical: (m) => physical.has(m),
    /** Only one of them talks to the guest at a time. */
    mayTalk: (m) => declined <= 0 && (!crew.full || round.includes(m)) && !members.some((o) => o !== m && (o.state === 'talk' || o.state === 'hold')),

    /** Whom she walks with: the first of her group who is free to lead, or null when that is herself. */
    leader(m) {
      const lead = members.find((o) => o.group === m.group && o.state !== 'hold' && o.state !== 'held');
      return !lead || lead === m ? null : lead;
    },
    /** Her place beside the one who leads, drifting a little so that nobody marches. */
    beside(m, lead, out, t) {
      const [side, ahead] = BESIDE[m.nth % BESIDE.length];
      const s = side * (1 + 0.18 * Math.sin(t * 0.31 + m.nth * 2.1));
      const a = ahead + 0.35 * Math.sin(t * 0.23 + m.nth * 1.3);
      const sin = Math.sin(lead.yaw), cos = Math.cos(lead.yaw);
      out.set(lead.pos.x + cos * s + sin * a, lead.pos.y, lead.pos.z - sin * s + cos * a);
      // in a narrow place that is in a wall: then she follows behind the leader, in single file
      if (ctx.world.blocked?.(out, 0.45)) {
        const back = 1.3 + 0.75 * (m.nth % 3);
        out.set(lead.pos.x - sin * back, lead.pos.y, lead.pos.z - cos * back);
      }
      return out;
    },

    /** Single file, behind the leader (where the place beside her cannot be walked to). */
    behind(m, lead, out) {
      const back = 1.3 + 0.75 * (m.nth % 3), sin = Math.sin(lead.yaw), cos = Math.cos(lead.yaw);
      out.set(lead.pos.x - sin * back, lead.pos.y, lead.pos.z - cos * back);
      ctx.world.collide?.(out, 0.5);
      return out;
    },

    /** They do not walk through one another: which way to step aside, as a length in metres (0: nobody close). */
    apart(m, out) {
      out.set(0, 0, 0);
      for (const o of members) {
        // (the one who leads is not pushed by those who follow her; they give way to her)
        if (o === m || o.state === 'hold' || Math.abs(o.pos.y - m.pos.y) > 1.5 || crew.leader(o) === m) continue;
        const dx = m.pos.x - o.pos.x, dz = m.pos.z - o.pos.z, d = Math.hypot(dx, dz);
        if (d >= APART) continue;
        const k = (APART - d) / Math.max(d, 0.01);
        out.x += d > 0.01 ? dx * k : m.nth - o.nth;
        out.z += dz * k;
      }
      return out.length();
    },

    /** Her place round the guest, or null when there is none for her. */
    place(m, out) {
      const i = round.indexOf(m);
      if (i < 0) return null;
      const p = stood;
      const a = facing + PLACES[i];
      return out.set(p.x + Math.sin(a) * RING, p.y, p.z + Math.cos(a) * RING);
    },
    /** Who can join in when `m` takes the guest, nearest first. */
    helpers(m) {
      const p = ctx.player.position;
      return members.filter((o) => o !== m && !['hold', 'held', 'talk'].includes(o.state) && flatDist(o.pos, p) < HELP && Math.abs(o.pos.y - p.y) < 1.5)
        .sort((a, b) => flatDist(a.pos, p) - flatDist(b.pos, p));
    },
    /** A point down their own lanes, twenty to forty metres off, for a walk with the guest. */
    stroll(m) {
      const far = (streets?.street(def.land) || []).filter((n) => { const d = flatDist(n.p, m.pos); return !n.ride && d > 20 && d < 40; });
      return far.length ? far[Math.floor(Math.random() * far.length)].p.clone() : null;
    },
    /** Those standing with the guest. */
    get round() { return round; },
    /** They have the guest's attention: two or more stand round, or one is talking. */
    get engaged() { return round.length > 1 || members.some((m) => m.state === 'talk'); },
    get full() { return round.length >= ROUND; },

    /** Every frame, loaded or not. */
    update(dt) {
      if (state === 'away') {
        if ((check -= dt) > 0) return;
        check = 1;
        if (ctx.started && nearLand(ctx.player.position)) load();
        return;
      }
      if (!members.length) return;
      declined = Math.max(0, declined - dt);
      const low = isTouch() || ctx.post?.quality === 'low';
      crew.lean = low ? 0.6 : 1;
      if (low !== wasLow) { wasLow = low; setSheen(webURL(def.model), !low); }
      if ((pick -= dt) <= 0) {
        pick = 0.5;
        const p = ctx.player.position;
        const cap = isTouch() ? PHYSICAL.touch : low ? PHYSICAL.low : PHYSICAL.desktop;
        // the nearest; whoever has a body already keeps it unless somebody is clearly nearer
        const order = [...members].sort((a, b) => flatDist(a.pos, p) - (physical.has(a) ? 2 : 0) - flatDist(b.pos, p) + (physical.has(b) ? 2 : 0));
        physical = new Set(order.slice(0, cap));
        gather(p);
      }
      if (round.length) {
        roundFor += dt;
        // the guest is leaving them: that is an answer too
        const p = ctx.player.position;
        const off = !ctx.holds?.active && round.every((m) => flatDist(m.pos, p) > 4.6) && roundFor > 3;
        strayed = off ? strayed + dt : 0;
        if (strayed > 0.8) { strayed = 0; crew.no(NO_FOR); }
        else if (!ctx.holds?.active && round.length) {
          // a step back from them (the ring is a half circle ahead of `facing`) is a no, whoever asked
          const back = (stood.x - p.x) * Math.sin(facing) + (stood.z - p.z) * Math.cos(facing);
          if (back > BACK) crew.no(NO_FOR);
          else if (env.lingering() > 1.2) stood.copy(p);
        }
      }
    },
    load,
  };

  function nearLand(p) {
    if (ctx.world.zoneAt(p) === def.land) return true;
    const q = p.clone();
    for (let i = 0; i < 16; i++) {
      const a = (i / 16) * Math.PI * 2;
      for (const r of [FETCH * 0.5, FETCH]) {
        q.set(p.x + Math.sin(a) * r, p.y, p.z + Math.cos(a) * r);
        if (ctx.world.zoneAt(q) === def.land) return true;
      }
    }
    return false;
  }

  /** The others notice that one or two of them have the guest, and hurry over. */
  function gather(p) {
    round = round.filter((m) => m.state === 'gather' || m.state === 'talk');
    const free = !env.busy() && declined <= 0 && !env.riding();
    if (!free) { if (!ctx.holds?.active) round = []; return; }
    // (one who is already talking to the guest keeps her place)
    const near = members.filter((m) => flatDist(m.pos, p) < 6 && Math.abs(m.pos.y - p.y) < 2 && m.wants?.());
    if (!round.length) {
      if (near.length < 2 || env.lingering() < 0.6) return;
      facing = ctx.player.heading ?? ctx.player.yaw;
      roundFor = 0;
      stood.copy(p);
    } else if (roundFor > 45) { for (const m of round) m.giveRoom?.(rand(0, 1), true); round = []; return; }
    const come = members.filter((m) => !round.includes(m) && flatDist(m.pos, p) < COME && Math.abs(m.pos.y - p.y) < 3 && (m.wants?.() || m.state === 'talk'))
      .sort((a, b) => flatDist(a.pos, p) - flatDist(b.pos, p));
    while (round.length < ROUND && come.length) {
      const m = come.shift();
      round.push(m);
      if (m.state !== 'talk') m.comeRound?.(flatDist(m.pos, p) > 8);
    }
  }

  /** Where each group starts: spread over their lanes, and not under the guest's nose. */
  function starts(roam) {
    const p = ctx.player.position;
    const pool = roam.street(def.land).filter((n) => !n.ride);
    const open = pool.filter((n) => flatDist(n.p, p) > 24);
    const from = open.length > groups.length ? open : pool;
    const out = [];
    for (let g = 0; g < groups.length; g++) {
      let best = null, score = -1;
      for (const n of from) {
        const d = Math.min(60, ...out.map((o) => flatDist(o.p, n.p)), flatDist(n.p, p) + 8) + Math.random() * 6;
        if (d > score) { score = d; best = n; }
      }
      out.push(best);
    }
    return out;
  }

  async function load() {
    if (state !== 'away') return;
    state = 'coming';
    try {
      const roam = streets = await roamOf(ctx);
      const at = starts(roam);
      let g = 0, k = 0;
      for (const body of bodiesOf(def)) {
        const m = await createWanderer(ctx, env, body, { crew, group: g, start: at[g], aside: BESIDE[k] });
        members.push(m);
        join(m);
        if (++k >= groups[g]) { g++; k = 0; }
        await frame();
      }
      state = 'here';
    } catch (e) {
      console.warn(`[mascots] ${def.id} could not join tonight:`, e);
      state = members.length ? 'here' : 'gone';
    }
  }

  return crew;
}
