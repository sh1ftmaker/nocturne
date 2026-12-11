// The VRM mascots (people/vrmCast.js), who have no post. Each walks the whole park along the guests' lanes,
// stops to look at things, waves, poses, notices you, and has a short word if you stand with her or look
// at her: her lines are captions by her head and the guest answers with a nod, a shake or their feet.
// Built by modules/mascots.js (which keeps her in ctx.mascots.list()); her body is people/vrmActor.js,
// her routes people/roam.js, her words data/vrm/<persona>.json (Orla's greeting: data/wanderer.json), her
// holds people/vrmFit.js. No keepsakes, evenings or dialogue tree.
import * as THREE from 'three';
import { VrmActor } from './vrmActor.js';
import { createRoam } from './roam.js';
import { fitHolds } from './vrmFit.js';
import { pickCorner, pickRide } from './vrmPlaces.js';
import { clamp, dampAngle, flatDist, pick, rand, webURL, wrapAngle, yawTo } from './util.js';

const STROLL = 0.8;       // of the speed at which her walk clip does not skate: an unhurried stride
const NOTICE = 8;         // metres: she turns her head
const GREET = 9.5;        // metres: she may call out
// her face while she has the guest
const HOLD_MOOD = { hug: 'dreamy', carry: 'happy', drag: 'happy', place: 'smile', pin: 'smile', selfie: 'happy', dance: 'happy' };
const PAUSE_ACTS = ['look', 'look', 'wave', 'pose', 'giggle', 'curtsy', 'look', 'cheer', 'shy', 'dance', 'blowkiss', 'beckon'];

async function readJSON(path) {
  if (!path) return {};
  try {
    const r = await fetch(webURL(path), { cache: 'no-cache' });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return await r.json();
  } catch (e) {
    console.warn(`[mascots] ${path} unavailable, she will be quieter:`, e.message);
    return {};
  }
}

/**
 * env comes from modules/mascots.js: { walk, teleport, burst, busy, forward, blobShadow,
 * quiet(), hushFor(s), playerSpeed(), lingering(), riding() }.
 * Resolves to a mascot record (the same shape the other six have) or throws.
 */
export async function createWanderer(ctx, env, def) {
  const [words, own] = await Promise.all([readJSON(def.words), readJSON(def.data)]);
  const data = { ...words, ...own, lines: { ...words.lines, ...own.lines } };
  const id = def.id;
  const name = data.name || def.name;
  const short = data.short || def.short;
  const title = data.title || def.title;
  const color = data.color || def.color;
  const lines = data.lines || {};
  const barks = (data.barks || []).filter((k) => lines[k]);
  const greeting = data.greeting || null;

  const actor = new VrmActor(id, color, ctx);
  await actor.load(ctx.world, { url: webURL(def.model), motion: webURL(def.motion), armDrop: def.armDrop });

  // the lanes are joined up over a few frames (about 25 ms of work in all) before she steps out
  const roam = createRoam(ctx);
  while (!roam.step(3)) await new Promise((r) => setTimeout(r, 16));
  const root = actor.root;
  const glow = env.blobShadow(1.3, color);
  glow.position.y = 0.06;
  glow.material.blending = THREE.AdditiveBlending;
  glow.material.opacity = 0.16;
  root.add(glow);

  // ---- where she starts: on a lane of the land the guest arrives in, a short walk from the gate
  const spawn = ctx.world.mark?.('SPAWN', 'player')?.pos || ctx.player.position;
  let start = null;
  {
    let best = Infinity;
    for (const n of roam.nodes) {
      if (!n.main) continue;
      const d = flatDist(n.p, spawn);
      const s = Math.abs(d - (def.start ?? 22)) + (n.ride ? 50 : 0) + Math.random() * 4;
      if (s < best) { best = s; start = n; }
    }
  }
  const home = start ? start.p.clone() : spawn.clone();
  root.position.copy(home);
  const startYaw = yawTo(home, spawn);
  root.rotation.y = startYaw;
  ctx.scene.add(root);

  const m = {
    id, name, color, actor, root,
    cast: { name, short, title, age: data.age || def.age, color, courtAnim: 'curtsy', showAnim: [null, 'cheer'] },
    home, homeYaw: startYaw, yaw: startYaw, pos: root.position,
    target: home.clone(), stage: null,
    state: 'wait', timer: rand(1, 3), stuck: 0, moving: 0,
    barkCooldown: rand(2, 5), courtCooldown: 0, chatter: 30,
    lastBark: null, catching: false, holder: null, wasHeld: false, holdYaw: undefined, lag: 0,
    roam, wanderer: true, def,
    styles: fitHolds(actor.body, def), // the holds, at her size (holds/engine.js)
    get position() { return this.pos; },
  };

  // holds: what she says in them, where she takes the guest (holds/modes/carry.js, drag.js)
  if (ctx.together) ctx.together.lines[id] = { ...words.moments, ...ctx.together.lines[id] };
  let lastCorner = null;
  m.corner = () => { const c = pickCorner(ctx, m, def, lastCorner); lastCorner = c?.key || null; return c; };
  m.dragTo = () => pickRide(ctx, m, def);

  // ---------------------------------------------------------------- her words
  let talkToken = 0;
  function say(lineId, seconds) {
    const text = lines[lineId];
    if (!text) return Promise.resolve();
    const hold = seconds ?? clamp(text.length * 0.065, 2.8, 10);
    env.hushFor(hold + 2.5);
    ctx.together?.caption.say(() => actor.headPosition(new THREE.Vector3()), text, { seconds: hold, who: 'wanderer' });
    // her mouth moves, and whoever waits for her waits, for the time the words take to say (the recording's, if any)
    const spoken = Math.max(hold * 0.8, ctx.voices?.find(text, 'wanderer')?.seconds || 0);
    actor.speak(text, spoken);
    const token = ++talkToken;
    return new Promise((res) => setTimeout(res, spoken * 1000)).then(() => {
      if (token === talkToken) actor.hush();
    });
  }

  // ---------------------------------------------------------------- routes
  let path = [];        // nodes still ahead
  let dest = null;
  let walked = 0;       // metres since the last stop
  let nextStop = rand(16, 34);
  let recent = [];      // lands she was in last
  let failures = 0;
  let lookPoint = null; // what she turns to while paused
  const _p = new THREE.Vector3();
  const _f = new THREE.Vector3();

  function plan() {
    const from = roam.nearest(m.pos, { walkable: true, main: true });
    if (!from) return false;
    for (let tries = 0; tries < 5; tries++) {
      const to = roam.pick(from, recent);
      if (!to) break;
      const r = roam.route(from, to);
      if (r && r.length > 1) {
        path = r;
        dest = to;
        return true;
      }
      to.tried++;
    }
    return false;
  }

  function setState(state, timer = 0) {
    m.state = state;
    m.timer = timer;
    m.stuck = 0;
  }

  function pause(seconds, act) {
    setState('pause', seconds);
    const a = act || pick(PAUSE_ACTS);
    const node = roam.nearest(m.pos, { maxDy: 2, max: 6 });
    lookPoint = node?.sight || null;
    if (a !== 'look') {
      actor.play(a);
      if (a === 'dance') m.timer = Math.max(m.timer, 8);
    }
  }

  /** Off the lanes and nothing walkable near: step back onto the nearest lane (only when no one is looking). */
  function rescue() {
    const n = roam.nearest(m.pos, { maxDy: 6, max: 200, main: true }) || roam.nearest(m.pos, { maxDy: 40, max: 400, main: true });
    if (!n) return;
    env.teleport(m, n.p, m.yaw, actor.level > 0);
    actor.resetSprings();
    path = [];
    failures = 0;
    setState('pause', rand(1.5, 3));
  }

  // ---------------------------------------------------------------- the short greeting
  // Her greeting, then one thing she can be told with the body: a nod (or a step closer, a wave, a touch)
  // is "I like you", a shake or a step back is "just passing", standing there listening is "go on".
  const YES = ['yes', 'closer', 'touch', 'wave', 'offer', 'bow'];
  let talk = null; // { token }
  let aloof = 0;   // seconds during which a guest standing close does not stop her (she has said goodbye)
  const metKey = def.persona === 'darkness' ? 'wanderer.met' : `wanderer.met.${def.persona}`;
  function beginTalk() {
    if (!greeting || talk || m.state === 'held' || !ctx.together || ctx.talk?.active || ctx.holds?.active) return;
    const met = !!ctx.state?.get?.(metKey, false);
    const first = (met && lines[greeting.again]) ? greeting.again : greeting.first;
    talk = { token: {} };
    const mine = talk.token;
    const live = () => talk && talk.token === mine;
    setState('talk');
    path = [];
    actor.play('wave');
    actor.setMood('happy');
    ctx.state?.set?.(metKey, true);
    ctx.heart?.note(id, 'met');
    const replies = (greeting.replies || []).filter((r) => lines[r.line]);
    say(first).then(() => {
      if (!live()) return null;
      return ctx.together.gestures.answer(m, { timeout: 7 });
    }).then((answer) => {
      if (!live() || !answer) return null;
      if (answer === 'leave') { endTalk(true); return null; }
      const reply = YES.includes(answer) ? replies[0] : answer === 'no' || answer === 'back' ? replies[replies.length - 1] : replies[Math.min(1, replies.length - 1)];
      if (!reply) return null;
      if (reply.anim) actor.play(reply.anim);
      if (reply.mood) actor.flash(reply.mood, 3);
      ctx.heart?.warm(id, YES.includes(answer) ? 5 : answer === 'goon' ? 2 : 0);
      return say(reply.line).then(() => reply);
    }).then((reply) => {
      if (!live()) return null;
      const bye = reply && !reply.end ? pick((greeting.farewell || []).filter((k) => lines[k])) : null;
      if (!bye) return null;
      actor.play('curtsy');
      return say(bye);
    }).then(() => { if (live()) endTalk(false, true); });
  }
  /** walkedOff: the guest left; she takes it lightly. */
  function endTalk(walkedOff = false, spoken = false) {
    if (!talk) return;
    talk = null;
    ctx.together?.gestures.cancel();
    if (walkedOff) {
      actor.hush();
      actor.play('wave');
      // a parting word, unless the guest is already on a ride
      if (lines[greeting?.walkoff] && !env.riding()) say(greeting.walkoff);
    } else if (!spoken) actor.play('wave');
    actor.setMood('smile');
    m.barkCooldown = walkedOff ? 90 : 50;
    aloof = 30;
    setState('pause', walkedOff ? 2.6 : 3.2);
    lookPoint = null;
  }

  // a hold takes over from whatever she was saying
  ctx.bus?.on?.('hold:start', (e) => {
    if (e?.id !== id) return;
    talk = null;
    path = [];
    talkToken++;
    actor.hush();
    actor.setMood(HOLD_MOOD[e.kind] || 'smile');
  });
  ctx.bus?.on?.('hold:end', (e) => {
    if (e?.id !== id) return;
    aloof = 12; // she has had you to herself: a little room before she says hello again
    m.barkCooldown = Math.max(m.barkCooldown, 30);
  });
  // her mouth moves for the lines the holds say for her
  ctx.bus?.on?.('heart:line', (e) => { if (e?.id === id && e.text) actor.speak(e.text, clamp(e.text.length * 0.06, 0.9, 6)); });

  ctx.bus?.on?.('ride:start', (e) => {
    endTalk(true);
    // keep out of the way: if she is standing by the ride that is starting, she moves on
    const ride = e?.id && ctx.world.mark?.('RIDE', e.id);
    if (ride && flatDist(ride.pos, m.pos) < 9 && (m.state === 'pause' || m.state === 'notice')) setState('pause', 0.2);
  });

  // ---------------------------------------------------------------- brain (once a frame, from mascots.js)
  let stare = 0;
  let stareCooldown = 6;
  let startleCooldown = 0;
  let lastDist = 99;

  m.think = (dt) => {
    const p = ctx.player.position;
    // (a guest on another storey is not near; a slope underfoot does not count)
    const dist = Math.hypot(p.x - m.pos.x, p.z - m.pos.z) + Math.max(0, Math.abs(p.y - m.pos.y) - 1) * 2;
    const closing = (lastDist - dist) / Math.max(dt, 1e-3);
    lastDist = dist;
    const free = !env.busy() && !talk;
    const speed = env.playerSpeed();
    m.timer -= dt;
    m.barkCooldown -= dt;
    stareCooldown -= dt;
    startleCooldown -= dt;
    aloof -= dt;
    m.moving = 0;
    // a land the park is not drawing (core/world.js culling) does not draw her either
    actor.holder.visible = ctx.world.vis?.zoneVisible?.(ctx.world.zoneAt?.(m.pos)) !== false;

    const faceP = (rate = 4) => { m.yaw = dampAngle(m.yaw, yawTo(m.pos, p), rate, dt); };
    const roaming = m.state === 'travel' || m.state === 'pause' || m.state === 'wait' || m.state === 'notice';

    // ---- how she takes the guest in
    if (roaming && free) {
      // someone running up: a start, then a smile
      if (dist < 5.5 && speed > 6 && closing > 3 && startleCooldown <= 0) {
        startleCooldown = 14;
        actor.flash('surprised', 1.5);
        setState('notice', 3.5);
      }
      // a call-out as you pass
      if (dist < GREET && dist > 2 && m.barkCooldown <= 0 && env.quiet() && barks.length && actor.level > 0) {
        let line;
        do line = pick(barks); while (barks.length > 1 && line === m.lastBark);
        m.lastBark = line;
        m.barkCooldown = rand(32, 50);
        setState('notice', rand(5, 7));
        actor.play(pick(['wave', 'wave', 'beckon', 'giggle', 'blowkiss']));
        say(line);
        env.burst(m, 5);
        ctx.audio?.sfx?.('heart', { pos: m.pos, volume: 0.4 });
      }
      // lingering beside her: she stops for you
      if (m.state === 'travel' && dist < 3.4 && env.lingering() > 1.2 && aloof <= 0) setState('notice', 4);
      // standing with her, or looking at her for a second or two from close by: she says hello
      const gaze = ctx.together?.gestures.gaze;
      const looked = gaze && gaze.id === id ? gaze.seconds : 0;
      if (aloof <= 0 && !env.riding() && actor.level > 0 && !actor.speaking
        && ((dist < 3.2 && env.lingering() > 1.6) || (looked > 1.2 && dist < 6))) beginTalk();
      // being looked at, steadily, from close by: the shy beat
      env.forward(_f);
      const facing = dist > 0.3 ? ((m.pos.x - p.x) * _f.x + (m.pos.z - p.z) * _f.z) / Math.max(0.3, Math.hypot(m.pos.x - p.x, m.pos.z - p.z)) : 0;
      stare = dist < 5.5 && speed < 0.4 && facing > 0.94 ? stare + dt : 0;
      if (stare > 3.2 && stareCooldown <= 0 && !actor.shot && !actor.speaking) {
        stareCooldown = rand(22, 34);
        stare = 0;
        actor.play('shy');
        actor.flash('shy', 3.4);
        if (m.state === 'travel' && aloof <= 0) setState('notice', 4.5);
        else m.timer = Math.max(m.timer, 4);
      }
      actor.setMood(dist < 3.6 ? 'happy' : dist < NOTICE ? 'smile' : 'relaxed');
    }

    switch (m.state) {
      case 'wait': // the lanes are still being joined up
        if (dist < 12) faceP(3);
        if (roam.ready && m.timer <= 0) {
          if (plan()) setState('travel');
          else { failures++; m.timer = 3; if (failures > 2) rescue(); }
        } else if (m.timer <= 0 && !actor.shot) {
          actor.play(pick(['wave', 'pose', 'giggle']));
          m.timer = rand(5, 8);
        }
        break;

      case 'travel': {
        const next = path[0];
        if (!next) {
          recent = [dest?.zone, ...recent].filter(Boolean).slice(0, 2);
          pause(rand(5, 10));
          dest = null;
          break;
        }
        const speedNow = actor.walkSpeed * STROLL;
        const before = _p.copy(m.pos);
        if (env.walk(m, next.p, speedNow, dt, path.length > 1 ? 0.7 : 0.25)) path.shift();
        walked += flatDist(before, m.pos);
        if (m.stuck > 1.1) {
          // something in the way that the graph did not know about: try another way, then give in
          failures++;
          m.stuck = 0;
          if (failures > 2 || !plan()) rescue();
          break;
        }
        if (walked > nextStop && path.length > 2 && !path[0].ride) {
          walked = 0;
          nextStop = rand(18, 40);
          pause(rand(2.5, 5.5), Math.random() < 0.55 ? 'look' : undefined);
        }
        break;
      }

      case 'pause':
        if (dist < NOTICE && free) faceP(3.5);
        else if (lookPoint) m.yaw = dampAngle(m.yaw, yawTo(m.pos, lookPoint), 2.5, dt);
        if (m.timer <= 0 && !actor.shot && !actor.speaking) {
          failures = 0;
          if (path.length) setState('travel');
          else if (roam.ready && plan()) { walked = 0; setState('travel'); }
          else m.timer = 2;
        }
        break;

      case 'notice': // stopped because of the guest
        faceP(5);
        if ((m.timer <= 0 && !actor.shot && !actor.speaking && dist > 3.2) || dist > 13 || m.timer < -8) {
          if (m.timer < -8) aloof = 20; // she has stood with you long enough; the lanes are calling
          setState('pause', rand(0.6, 1.6));
        }
        break;

      case 'talk':
        faceP(6);
        if (dist > 7.5 || env.riding()) endTalk(true);
        break;

      case 'held':
        if (m.holdYaw !== undefined) m.yaw = dampAngle(m.yaw, m.holdYaw, 5, dt);
        path = [];
        break;

      default: // 'return', 'idle' and the like, set by the shared mascot API: carry on roaming from here
        path = [];
        setState('pause', Math.max(1.2, m.timer));
    }

    // she does not crowd a guest, and a guest cannot walk through her
    if (m.state !== 'held' && dist < 1.15 && dist > 0.01) {
      const d = Math.max(0.05, Math.hypot(m.pos.x - p.x, m.pos.z - p.z));
      const bx = ((m.pos.x - p.x) / d) * 1.1 * dt;
      const bz = ((m.pos.z - p.z) / d) * 1.1 * dt;
      if (ctx.world.walk) ctx.world.walk(m.pos, bx, bz, 0.45);
      else { m.pos.x += bx; m.pos.z += bz; ctx.world.collide?.(m.pos, 0.45); }
    }
    // "home" follows her, so the shared hold / release never snaps her back to a post
    if (m.state !== 'held') { m.home.copy(m.pos); m.homeYaw = m.yaw; }
    if (Math.abs(wrapAngle(m.yaw)) > 50) m.yaw = wrapAngle(m.yaw);
    return dist;
  };

  m.debug = { roam, data, plan: () => plan(), path: () => path, endTalk, beginTalk, say };
  return m;
}
