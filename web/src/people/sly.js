// One of a crew (people/crew.js: the Mimis of the Circuit) wants you to herself, and is sly about it. While you look the other
// way she creeps up on you from behind; look at her and she stands still and has never heard of you. Reach you, and you are hers:
// the next thing in her order (holds/director.js). Keep looking at her and she gives it up and simply comes over. A tap or a
// nod at her is an invitation, a shake sends all of them off.
//
// Her state is 'game' meanwhile, as in people/crewGames.js: her own brain rests and she has no physical body.
// To try it: ?sly in the address, or __nk.mascots.sly.start().
import * as THREE from 'three';
import { dampAngle, flatDist, pick, rand, yawTo } from './util.js';

const FIRST = [25, 50], AGAIN = [45, 110]; // seconds near them
const FROM = [7, 26];      // metres from you when she starts
const SEEN = Math.cos(0.62); // how near the middle of your view she has to be to feel it
const LONG = 75;           // seconds, then somebody else is more interesting
const GRAB = 1.35;
const ACTS = ['shy', 'pose', 'giggle', 'curtsy'];
const READY = new Set(['idle', 'pause', 'travel', 'along', 'notice', 'wait', 'play', 'errand']);
const _d = new THREE.Vector3(), _e = new THREE.Vector3(), _p = new THREE.Vector3();

export function createSly(ctx, { walk, busy, crews, followed }) {
  const { player, world } = ctx;
  let on = null;           // { m, t, seen, caught, speed, spoke }
  let cool = rand(...FIRST);
  let asked = new URLSearchParams(location.search).has('sly');

  /** Nothing in the way between your eyes and her. */
  function open(m) {
    const n = Math.ceil(flatDist(player.position, m.pos) / 0.7);
    for (let i = 1; i < n; i++) { _p.lerpVectors(player.position, m.pos, i / n).y += 1.3; if (world.blocked(_p, 0.1)) return false; }
    return true;
  }
  function watched(m) {
    ctx.camera.getWorldDirection(_d).setY(0).normalize();
    _e.subVectors(m.pos, player.position).setY(0).normalize(); // (from you, not from the camera: right behind you, with the camera
    // looking over your shoulder at the two of you, she has not been seen)
    return _d.dot(_e) > SEEN && open(m);
  }
  function say(m, key) {
    const text = pick(ctx.together.lines[m.id]?.[key] || []);
    if (!text || ctx.together.caption.busy || ctx.talk?.active) return;
    ctx.together.caption.say(() => m.actor.headPosition(new THREE.Vector3()), text, { who: m.id });
    m.actor.speak?.(text);
  }

  function end(state = 'pause', timer = rand(1, 3)) {
    const { m } = on;
    on = null;
    cool = rand(...AGAIN);
    if (m.state !== 'game') return;
    m.actor.play('idle');
    m.state = state;
    m.timer = timer;
    m.stuck = 0;
  }
  function take(m) {
    const { director } = ctx.together;
    const kind = director.invite(m.id);
    end('pause', 0.5);
    if (kind) director.run(kind, m.id, {}, true);
  }

  function start(who = null) {
    if (on || busy() || ctx.mascots.games?.on) return false;
    const p = player.position;
    const list = crews.filter((c) => c.state === 'here' && !(c.declined > 0)).flatMap((c) => c.members)
      .filter((m) => READY.has(m.state) && !m.riding && !followed(m) && !m.phys?.down && Math.abs(m.pos.y - p.y) < 1.5 && flatDist(m.pos, p) > FROM[0] && flatDist(m.pos, p) < FROM[1] && open(m));
    const m = who || list.find((o) => !watched(o)) || list[0];
    if (!m) return false;
    ctx.mascots.pastimes?.stop(m);
    m.quit?.();
    m.state = 'game';
    m.company = m.stuck = 0;
    on = { m, t: 0, seen: 0, caught: 0, still: 0, act: false };
    return true;
  }

  ctx.bus.on('guest:verb', ({ verb, id }) => {
    if (!on || on.m.id !== id) return;
    const { m } = on;
    if (verb === 'shake') { m.crew.no(); end(); } else if (flatDist(m.pos, player.position) < 4.5) take(m); else { say(m, 'noticed_looking'); end('visit', 10); }
  });

  return {
    start,
    has: (m) => !!on && on.m === m && m.state === 'game',
    get on() { return on?.m.id || null; },
    update(dt) {
      if (!on) {
        if (!ctx.started || !crews.some((c) => c.state === 'here')) { if (asked && crews[0]?.state === 'away') crews[0].load(); return; }
        if ((cool -= dt) > 0 && !asked) return;
        cool = 2;
        if (busy() || ctx.holds.quiet < 14 || ctx.talk?.active || ctx.mascots.hunt?.on || ctx.mascots.follower || ctx.photo?.active) return;
        if (start()) asked = false;
        return;
      }
      const { m } = on, p = player.position, d = flatDist(m.pos, p);
      on.t += dt;
      if (m.state !== 'game') { on = null; cool = rand(...AGAIN); return; } // a hold has her
      if (busy() || ctx.holds.active || ctx.mascots.games?.on || ctx.mascots.hunt?.on || on.t > LONG || d > 34 || m.stuck > 2.5) { end(); return; }
      const looking = watched(m);
      on.still = looking ? 0 : on.still + dt;
      if (looking) {
        on.seen += dt;
        m.yaw = dampAngle(m.yaw, yawTo(m.pos, p) + 1.9, 5, dt); // who, me?
        if (!on.act) {
          on.act = true;
          m.actor.play(pick(ACTS));
          if (d < 14 && on.caught++ % 2 === 0) say(m, 'caught');
        } else if (!m.actor.shot) m.actor.play('idle');
        if (on.seen > 6 && d < 12) { say(m, 'noticed_looking'); end('visit', 10); }
        return;
      }
      on.seen = Math.max(0, on.seen - dt * 0.5);
      if (on.still < 0.45) return; // is it safe?
      on.act = false;
      if (d < GRAB) { take(m); return; }
      // behind you, quicker the further off; on tiptoe at the end
      const back = player.heading ?? player.yaw;
      _p.set(p.x, p.y, p.z);
      if (d > 4) { _p.x -= Math.sin(back) * 1.2; _p.z -= Math.cos(back) * 1.2; }
      walk(m, _p, d > 8 ? 3 : d > 3.5 ? 2 : 1.5, dt, GRAB * 0.8);
    },
  };
}
