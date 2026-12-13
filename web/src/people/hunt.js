// The Hunt: one night in seven (ODDS), at no particular hour, the bells toll, the lights go down and every mascot in the
// park stops what she is doing and comes looking for you. Nobody announces it and nothing is written about it. Stay free for
// LASTS seconds and there is a prize; whoever catches you keeps you for a while (one of her holds), and that is the end of it.
//
// Nobody cheats: each of them knows only what she sees (a cone ahead of her, walls in the way), hears (somebody running) or
// has been told by another within earshot. Those who know where you are share the work: two come straight for you, the next cuts you
// off, the rest come round the sides. Having lost you they look where they last saw you, then round about. Standing still
// among other guests hides you until somebody is close. Whoever walks with you (the companion) is on your side.
//
// The mascot's state is 'hunt' and her own brain rests (modules/mascots.js), as in people/pastimes.js.
// To try it: ?hunt in the address (it starts a little after you come in), or __nk.mascots.hunt.start().
import * as THREE from 'three';
import { roamOf } from './wanderer.js';
import { clamp, dampAngle, flatDist, pick, rand, wrapAngle, yawTo } from './util.js';

const ODDS = 1 / 7;
const HOURS = [150, 470];  // seconds of the night it may start at: 8:30 PM to 1:50 AM
const LASTS = 75;
const TOLL = 5;            // seconds they stand and stare before anybody moves
const DIM = 0.42;          // of the light gone
const SIGHT = 18, HEAR = 7, HIDDEN = 3; // metres: seen, heard running, noticed among others
const CONE = 0.95;         // radians either side of where she looks
const TELL = 15;           // metres she can be heard by the others
const MEMORY = 6;          // seconds
const CAUGHT = 1.15;
const PACK = 4;            // as many as that run after you at a time; the rest walk
const FAST = 2.35, TIRED = 1.4, LOOKING = 1.5; // m/s; the guest's own legs run at about 2.85
const NO_BODY = 2.3;       // times that where the guest has no physical body (a small phone) and runs at 7.8
const KEEPS = ['groupcarry', 'carry', 'drag', 'hug', 'wrap'];
const PRIZE = 150;

// what she says when she sees you: recordings there are (assets/audio/voice/index.json), by their ids
const SPOTTED = {
  knight: ['moment_knight_come_back_1'], roxy: ['moment_roxy_walked_off_2'], witch: ['moment_witch_special_again_1'],
  pirate: ['pirate_bark_4', 'moment_pirate_come_back_1'], princess: ['moment_princess_walked_off_0'], valkyrie: ['moment_valkyrie_noticed_looking_1'],
  darkness: ['vrm_orla_m_letgo_0'], erza: ['vrm_erza_m_hugstart_1'], plush: ['vrm_plush_m_hugstart_0'], morwenna: ['vrm_morwenna_m_noticedlooking_0'],
  sunniva: ['vrm_sunniva_m_carrymid_1', 'vrm_sunniva_t_barks_4'], jezza: ['vrm_jezza_l_jezzabark4', 'vrm_jezza_m_dragmid_0'], juno: ['vrm_juno_m_hugstart_0'],
  wren: ['vrm_wren_m_dragheels_0'], ottoline: ['vrm_ottoline_l_ottolinebark1'],
};

const _p = new THREE.Vector3(), _q = new THREE.Vector3();

export function createHunt(ctx, { walk, busy, riding, followed, list, burst }) {
  let on = null;        // { t, vel, last, spoke }
  let plan = null;      // seconds into tonight it starts, or null
  let night = 0;
  let calm = 0;
  let dark = 0;
  let roam = null;
  let routes = 0;       // searches left this frame
  const asked = new URLSearchParams(location.search).has('hunt');
  const sfx = (name, o) => ctx.audio?.sfx?.(name, o);

  function newNight() {
    night = ctx.clock.night;
    plan = Math.random() < ODDS ? rand(...HOURS) : null;
  }

  // ---------------------------------------------------------------- what she knows

  const CROWD = 2.3;
  function amongOthers(p) {
    if (ctx.player.speed > 0.6) return false;
    let n = 0;
    for (const g of ctx.guests?.list || []) if (Math.abs(g.x + g.ox - p.x) < CROWD && Math.abs(g.z + g.oz - p.z) < CROWD && Math.abs(g.y - p.y) < 1 && ++n >= 3) return true;
    return false;
  }
  function clear(a, b) {
    const d = flatDist(a, b), n = Math.ceil(d / 0.7);
    for (let i = 1; i < n; i++) { _q.lerpVectors(a, b, i / n).y += 0.9; if (ctx.world.blocked?.(_q, 0.1)) return false; } // (over a bench or a hedge)
    return true;
  }
  function senses(m, h, p) {
    if (riding()) return false;
    const d = flatDist(p, m.pos);
    if (Math.abs(p.y - m.pos.y) > 4 || d > SIGHT) return false;
    if (d < 2.5) return true;
    if (on.among && d > HIDDEN && !h.sees) return false; // (not from somebody who saw you slip in among them)
    const ahead = Math.abs(wrapAngle(yawTo(m.pos, p) - m.yaw)) < CONE;
    if (!ahead && !(d < HEAR && ctx.player.speed > 1.8)) return false;
    return clear(m.pos, p);
  }
  function learn(h, p, told) {
    h.known = (h.known || new THREE.Vector3()).copy(p);
    h.at = on.t + (told ? -1.5 : 0);
    h.path = null;
  }

  // ---------------------------------------------------------------- getting there

  function wayTo(m, h, to) {
    if (routes <= 0 || !roam?.ready) return false;
    routes--;
    const a = roam.nearest(m.pos, { walkable: true, main: true, tries: 5 }) || roam.nearest(m.pos, { main: true, max: 12, maxDy: 2 });
    const b = roam.nearest(to, { main: true, maxDy: 3 });
    h.path = (a && b && roam.route(a, b)) || null;
    h.goal = (h.goal || new THREE.Vector3()).copy(to);
    h.re = rand(1.4, 2.2);
    return !!h.path;
  }
  /** Straight there when it is near and open, else by the lanes. True on arrival. */
  function head(m, h, to, speed, dt, stop = 0.5) {
    h.re = (h.re ?? 0) - dt;
    if (h.path?.length) {
      if (h.re <= 0 && h.goal.distanceTo(to) > 5) h.path = null; // the place has moved on
      else {
        if (walk(m, h.path[0].p, speed, dt, 0.8)) h.path.shift();
        if (m.stuck > 1) { m.stuck = 0; h.path.shift(); }
        if (flatDist(m.pos, to) < 7 && Math.abs(m.pos.y - to.y) < 1 && (h.look2 = (h.look2 || 0) - dt) <= 0) { h.look2 = 0.5; if (clear(m.pos, to)) h.path = null; }
        return false;
      }
    }
    if (flatDist(m.pos, to) > 14 || m.stuck > 0.7 || Math.abs(m.pos.y - to.y) > 1.5) {
      if (h.re <= 0 || m.stuck > 0.7) { if (wayTo(m, h, to)) { m.stuck = 0; return false; } h.re = 0.5; }
    }
    return walk(m, to, speed, dt, stop);
  }

  /** Somewhere to look: round a point, on foot. */
  function somewhere(round, r) {
    const near = (roam?.nodes || []).filter((n) => n.main && !n.ride && Math.abs(n.p.y - round.y) < 6 && flatDist(n.p, round) < r);
    return near.length ? pick(near).p : null;
  }

  // ---------------------------------------------------------------- one of them, one frame

  function hunt(m, dt) {
    const h = m.hunt, p = ctx.player.position;
    m.moving = 0;
    if (m.wanderer) m.actor.holder.visible = ctx.world.vis?.zoneVisible?.(ctx.world.zoneAt?.(m.pos)) !== false;
    if (on.t < TOLL + h.head) { m.yaw = dampAngle(m.yaw, yawTo(m.pos, p), 3, dt); return; } // they all turn, and look
    if ((h.sense -= dt) <= 0) {
      h.sense = rand(0.2, 0.3);
      const saw = h.sees;
      h.sees = senses(m, h, p);
      if (h.sees) {
        learn(h, p);
        h.told = (h.told || 0) - 0.25;
        if (h.told <= 0) { // the others hear about it
          h.told = 1.2;
          for (const o of list) if (o !== m && o.hunt && !o.hunt.sees && flatDist(o.pos, m.pos) < TELL) learn(o.hunt, p, true);
        }
        if (!saw) spotted(m, h);
      }
    }
    const since = h.known ? on.t - h.at : Infinity;
    if (h.sees || since < MEMORY) {
      h.tire = h.sees ? h.tire + dt : Math.max(0, h.tire - dt * 2);
      if (h.tire > 11) h.tire = 0;
      const speed = (h.rank >= PACK ? LOOKING : h.tire > 7 ? TIRED : FAST) * (ctx.player.legs ? 1 : NO_BODY); // she has to get her breath back now and then
      _p.copy(h.known);
      const d = flatDist(m.pos, _p);
      if (h.sees && d > 3.5) {
        const lead = h.rank < 2 ? 0.3 : 1.6;
        _p.addScaledVector(on.vel, lead);
        if (h.rank > 2) { const a = yawTo(_p, m.pos) + (h.rank % 2 ? 1 : -1) * 0.9; _p.x += Math.sin(a) * 3; _p.z += Math.cos(a) * 3; }
      }
      if (head(m, h, _p, speed, dt, h.sees ? 0.9 : 0.8) && !h.sees) h.at = -99; // not here any more: look round about
      return;
    }
    // looking: near where you were last, else wherever she thinks you might be (the park is big, and you are somewhere)
    if (h.pause > 0) { h.pause -= dt; m.yaw += h.turn * dt; return; }
    if (!h.spot) { const round = h.known && since < 40 ? h.known : _p.set(p.x + rand(-40, 40), p.y, p.z + rand(-40, 40)); h.spot = somewhere(round, h.known ? 16 : 20)?.clone() || null; h.path = null; h.till = 14; if (!h.spot) { h.pause = 1; return; } }
    if (head(m, h, h.spot, LOOKING, dt) || (h.till -= dt) <= 0) { h.spot = null; h.pause = rand(0.8, 2); h.turn = pick([-1, 1]) * rand(0.9, 1.6); }
  }

  function spotted(m, h) {
    if (on.t - h.cried < 12) return;
    h.cried = on.t;
    sfx('whoosh', { pos: m.pos, volume: 0.35 });
    if (on.t - on.spoke < 5 || ctx.together.caption.busy) return;
    const line = ctx.voices?.text?.(pick(SPOTTED[m.id.replace(/_.*/, '')] || []));
    if (!line) return;
    on.spoke = on.t;
    ctx.together.caption.say(() => m.actor.headPosition(new THREE.Vector3()), line, { who: m.id });
    m.actor.speak?.(line);
  }

  // ---------------------------------------------------------------- the whole of it

  const joins = (m) => !m.hunt && !followed(m) && !m.riding && !['hold', 'held', 'talk'].includes(m.state);
  function enlist(m) {
    ctx.mascots.pastimes?.stop(m);
    if (m.actor.shot) m.actor.play('idle');
    m.state = 'hunt';
    m.company = 0;
    // whoever is next to you lets you have a start
    m.hunt = { sees: false, sense: rand(0, 0.3), known: null, at: -99, path: null, tire: 0, cried: -99, pause: 0, rank: 9, head: clamp((15 - flatDist(m.pos, ctx.player.position)) * 0.35, 0, 4.5) + rand(0, 0.8) };
  }
  function dismiss(m) {
    const was = m.state === 'hunt';
    m.hunt = null;
    if (!was) return;
    m.stuck = 0;
    if (m.wanderer) { m.state = 'idle'; m.timer = rand(2, 4); } else { m.state = 'return'; m.timer = 3; m.away = true; }
    m.courtCooldown = m.talkCooldown = m.barkCooldown = 12;
  }

  function start() {
    if (on || !list.length) return false;
    plan = null;
    on = { t: 0, vel: new THREE.Vector3(), last: ctx.player.position.clone(), spoke: -99, among: false, tolls: 0 };
    roamOf(ctx).then((r) => { roam = r; });
    ctx.together.director.next = 9999;
    for (const m of list) if (joins(m)) enlist(m);
    ctx.audio?.music?.('none', { fade: 1.5 });
    ctx.bus.emit('hunt:start', {});
    return true;
  }

  function over(how, by = null) {
    on = null;
    const p = ctx.player.position;
    for (const m of list) {
      const near = m.hunt && m.state === 'hunt' && flatDist(m.pos, p) < 30;
      dismiss(m);
      if (near) m.actor.play(how === 'free' ? pick(['bow', 'curtsy', 'cheer']) : pick(['cheer', 'giggle', 'shy']));
    }
    const her = by && ctx.mascots.get(by);
    if (her && !her.wanderer) her.away = true;
    ctx.together.director.next = rand(45, 70);
    ctx.audio?.music?.(null, { fade: 3 });
    if (how === 'free') {
      sfx('bell', { volume: 0.6 });
      sfx('win');
      ctx.wallet.earn(PRIZE);
      ctx.inventory.add({ id: 'hunt_lantern', name: 'Lantern of the Uncaught', icon: '🏮', desc: 'Every mascot in the park went looking for you, and not one of them caught you.', kind: 'souvenir' });
      ctx.ui.log(`Not caught: the Lantern of the Uncaught and ${PRIZE} Glimmers.`);
      for (const m of list) if (flatDist(m.pos, p) < 20) burst(m, 6);
    } else if (how === 'caught') sfx('cheer', { volume: 0.5 });
    ctx.bus.emit('hunt:end', { how, by });
  }

  async function grab(m) {
    on.grabbing = true;
    ctx.together.director.forgive(m.id); // (a no from before the hunt does not save anybody)
    for (const kind of KEEPS) {
      if (!on) break;
      if (await Promise.race([ctx.together.director.run(kind, m.id, {}, true).then((r) => !!r), new Promise((r) => setTimeout(r, 60, 'on'))])) break;
    }
    if (on) { on.grabbing = false; on.miss = on.t + 0.6; }
  }

  ctx.bus.on('hold:start', ({ id }) => { if (on) over('caught', id); });

  return {
    start,
    get on() { return !!on; },
    get left() { return on ? Math.max(0, TOLL + LASTS - on.t) : 0; },
    /** Her frame: true while the hunt has her. */
    runs(m, dt) {
      if (on && joins(m)) enlist(m);
      if (!m.hunt) {
        // a mascot with a post who has run half across the park walks back to it, unless nobody sees her go
        if (m.away && !m.wanderer) return home(m, dt);
        return false;
      }
      if (m.state !== 'hunt') { m.hunt = null; return false; }
      if (on && !ctx.ui.isModalOpen?.()) hunt(m, dt); else m.moving = 0;
      return true;
    },
    /** Once a frame, before they all think. */
    update(dt) {
      dark += ((on ? DIM : 0) - dark) * (1 - Math.exp(-dt * 0.9));
      if (ctx.post) ctx.post.dim = dark < 0.004 ? 0 : dark;
      if (!on) {
        if (ctx.clock.night !== night) newNight();
        if (!ctx.started) return;
        // not in the middle of something
        calm = busy() || ctx.photo?.active ? 0 : calm + dt;
        if (plan !== null && ctx.clock.t > plan && calm > 3 && list.length > 4) { if (ctx.clock.t < HOURS[1] + 60) start(); else plan = null; }
        return;
      }
      if (ctx.ui.isModalOpen?.()) return;
      on.t += dt;
      routes = 1;
      const p = ctx.player.position;
      if (dt > 0) { _p.copy(p).sub(on.last).divideScalar(dt).setY(0); if (_p.length() < 9) on.vel.lerp(_p, 1 - Math.exp(-dt * 4)); on.last.copy(p); }
      // the bells
      if (on.tolls < 3 && on.t > on.tolls * 1.5) { on.tolls++; sfx('bell', { volume: 0.75 }); }
      if (on.t > TOLL && !on.go) { on.go = true; sfx('horn', { volume: 0.8 }); ctx.audio?.music?.('hunt', { fade: 0.4 }); }
      if ((on.count = (on.count || 0) - dt) <= 0) {
        on.count = 0.3;
        on.among = amongOthers(p);
        // who does what: by how near they are, of those who know
        list.filter((m) => m.hunt && on.t - m.hunt.at < 3).sort((a, b) => flatDist(a.pos, p) - flatDist(b.pos, p)).forEach((m, i) => { m.hunt.rank = i; });
      }
      if (on.t > TOLL + LASTS) { over('free'); return; }
      if (on.t < TOLL || on.grabbing || on.t < (on.miss || 0) || busy()) return;
      for (const m of list) {
        if (m.hunt && m.state === 'hunt' && on.t > TOLL + m.hunt.head && !m.phys?.down && flatDist(m.pos, p) < CAUGHT && Math.abs(m.pos.y - p.y) < 1.3) { grab(m); break; }
      }
    },
    /** For tonight: when it starts, or null. */
    get plan() { return plan; },
    set plan(t) { plan = t; },
    asked,
  };

  function home(m, dt) {
    const d = flatDist(m.pos, m.home), seen = flatDist(m.pos, ctx.player.position) < 45 && m.root.visible;
    if (m.state !== 'return' || d < 16 || !seen) { m.away = false; m.way = null; return false; }
    m.moving = 0;
    if ((m.timer -= dt) > 0) return true;
    const h = (m.way ||= {});
    routes = 1;
    head(m, h, m.home, 1.5, dt);
    return true;
  }
}
