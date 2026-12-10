// The seventh mascot: a VRM avatar who has no post. She walks the whole park along the guests' lanes,
// stops to look at things, waves, poses, notices you, and has a short word if you press E.
// Built by modules/mascots.js (which keeps her in ctx.mascots.list()); her body is people/vrmActor.js,
// her routes people/roam.js, her words data/wanderer.json (written by Grok, voiced by tools/make_voices.mjs).
// Deliberately small: no affection, keepsakes, dates or dialogue tree.
import * as THREE from 'three';
import { VrmActor, voiceEnvelope } from './vrmActor.js';
import { createRoam } from './roam.js';
import { WANDERER } from './data.js';
import { clamp, dampAngle, flatDist, pick, rand, webURL, wrapAngle, yawTo } from './util.js';

const STROLL = 0.8;       // of the speed at which her walk clip does not skate: an unhurried stride
const NOTICE = 8;         // metres: she turns her head
const GREET = 9.5;        // metres: she may call out
const PAUSE_ACTS = ['look', 'look', 'wave', 'pose', 'giggle', 'curtsy', 'look', 'cheer', 'shy', 'dance', 'blowkiss', 'beckon'];

const CSS = `
.nk-wander{position:absolute;left:50%;bottom:calc(6% + 142px);transform:translate(-50%,12px);display:flex;flex-direction:column;gap:8px;
  align-items:stretch;width:min(560px,88vw);padding:14px 18px;opacity:0;visibility:hidden;transition:opacity .25s,transform .25s,visibility .25s}
.nk-wander.on{opacity:1;visibility:visible;transform:translate(-50%,0)}
.nk-wander .nk-btn{text-align:left;font-size:17px;line-height:1.3;padding:8px 16px}
.nk-wander .nk-btn b{color:var(--gold,#e6b455);font-weight:400;margin-right:9px}
`;

async function loadData() {
  try {
    const r = await fetch(webURL(WANDERER.data), { cache: 'no-cache' });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return await r.json();
  } catch (e) {
    console.warn('[mascots] wanderer.json unavailable, she will be quiet:', e.message);
    return {};
  }
}

/**
 * env comes from modules/mascots.js: { walk, teleport, burst, busy, forward, labelSprite, blobShadow,
 * quiet(), hushFor(s), playerSpeed(), lingering(), riding() }.
 * Resolves to a mascot record (the same shape the other six have) or throws.
 */
export async function createWanderer(ctx, env) {
  const data = await loadData();
  const id = WANDERER.id;
  const name = data.name || WANDERER.name;
  const short = data.short || WANDERER.short;
  const title = data.title || WANDERER.title;
  const color = data.color || WANDERER.color;
  const lines = data.lines || {};
  const barks = (data.barks || []).filter((k) => lines[k]);
  const greeting = data.greeting || null;

  const actor = new VrmActor(id, color, ctx);
  await actor.load(ctx.world, { url: webURL(WANDERER.model), motion: webURL(WANDERER.motion), armDrop: WANDERER.armDrop });

  // the lanes are joined up over a few frames (about 25 ms of work in all) before she steps out
  const roam = createRoam(ctx);
  while (!roam.step(3)) await new Promise((r) => setTimeout(r, 16));
  const root = actor.root;
  const label = env.labelSprite(name, title, color);
  label.position.y = 2.72;
  root.add(label);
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
      const s = Math.abs(d - 22) + (n.ride ? 50 : 0) + Math.random() * 4;
      if (s < best) { best = s; start = n; }
    }
  }
  const home = start ? start.p.clone() : spawn.clone();
  root.position.copy(home);
  const startYaw = yawTo(home, spawn);
  root.rotation.y = startYaw;
  ctx.scene.add(root);

  const m = {
    id, name, color, actor, root, label,
    cast: { name, short, title, age: data.age || WANDERER.age, color, courtAnim: 'curtsy', showAnim: [null, 'cheer'] },
    home, homeYaw: startYaw, yaw: startYaw, pos: root.position,
    target: home.clone(), stage: null,
    state: 'wait', timer: rand(1, 3), stuck: 0, moving: 0,
    barkCooldown: rand(2, 5), courtCooldown: 0, chatter: 30,
    lastBark: null, catching: false, holder: null, wasHeld: false, holdYaw: undefined, lag: 0,
    roam, wanderer: true,
    get position() { return this.pos; },
  };

  // ---------------------------------------------------------------- her voice
  let talkToken = 0;
  const _mouth = new THREE.Vector3();
  function say(lineId, seconds) {
    const text = lines[lineId];
    if (!text) return Promise.resolve();
    const hold = seconds ?? clamp(text.length * 0.065, 2.8, 10);
    env.hushFor(hold + 2.5);
    ctx.ui.subtitle?.(name, text, hold);
    actor.speak(lineId, text);
    const token = ++talkToken;
    const began = performance.now();
    const voiced = ctx.audio?.voice?.(lineId, { pos: () => actor.headPosition(_mouth) });
    // (never wait on a recording for longer than the line could possibly take)
    const limit = new Promise((res) => setTimeout(res, hold * 1000 + 2500));
    return Promise.race([Promise.resolve(voiced).catch(() => {}), limit]).then(() => {
      if (token !== talkToken) return undefined;
      // a real recording has just ended: close her mouth. No recording (or no sound): the mouth keeps the
      // time the words would take, and so does whoever waits for her to finish.
      if (performance.now() - began > 700) { actor.hush(); return undefined; }
      return new Promise((res) => setTimeout(res, Math.max(0, hold * 1000 * 0.8 - (performance.now() - began))));
    });
  }
  // have the loudness curves ready before she first opens her mouth
  for (const k of barks.slice(0, 3)) voiceEnvelope(k);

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

  // ---------------------------------------------------------------- the short greeting (E)
  const ui = { el: null, buttons: [], open: false, handlers: [] };
  function buildUI() {
    if (ui.el || !ctx.ui?.panel) return;
    if (!document.getElementById('nk-wander-css')) {
      const st = document.createElement('style');
      st.id = 'nk-wander-css';
      st.textContent = CSS;
      document.head.append(st);
    }
    ui.el = ctx.ui.panel('wanderer', 'nk-wander nk-glass');
    window.addEventListener('keydown', (e) => {
      if (!ui.open) return;
      const digit = /^(?:Digit|Numpad)([1-9])$/.exec(e.code);
      if (digit && !e.repeat && ui.handlers[Number(digit[1]) - 1]) {
        e.preventDefault();
        e.stopImmediatePropagation();
        ui.handlers[Number(digit[1]) - 1]();
      } else if (e.code === 'Escape') {
        e.preventDefault();
        e.stopImmediatePropagation();
        endTalk(true);
      }
    }, true);
  }
  function showChoices(list) {
    buildUI();
    if (!ui.el) return;
    ui.el.textContent = '';
    ui.handlers = [];
    list.forEach((c, i) => {
      const b = document.createElement('button');
      b.className = 'nk-btn';
      const n = document.createElement('b');
      n.textContent = String(i + 1);
      b.append(n, c.text);
      const fn = () => { ctx.audio?.sfx?.('click', { volume: 0.6 }); c.onPick(); };
      b.addEventListener('click', fn);
      ui.handlers.push(fn);
      ui.el.append(b);
    });
    ui.el.classList.add('on');
    ui.open = true;
    ctx.ui.freeMouse?.();
  }
  function hideChoices() {
    if (!ui.el) return;
    ui.el.classList.remove('on');
    ui.open = false;
    ui.handlers = [];
  }

  let talk = null; // { step, token }
  function beginTalk() {
    if (!greeting || talk || m.state === 'held' || m.state === 'date') return;
    const met = !!ctx.state?.get?.('wanderer.met', false);
    const first = (met && lines[greeting.again]) ? greeting.again : greeting.first;
    talk = { token: {}, wasLocked: !!document.pointerLockElement };
    const mine = talk.token;
    setState('talk');
    path = [];
    actor.play('wave');
    actor.setMood('happy');
    env.burst(m, 6);
    ctx.audio?.sfx?.('heart', { pos: m.pos, volume: 0.5 });
    ctx.state?.set?.('wanderer.met', true);
    say(first);
    // the replies appear once she has started speaking
    setTimeout(() => {
      if (!talk || talk.token !== mine) return;
      showChoices((greeting.replies || []).filter((r) => r.text && lines[r.line]).map((r) => ({
        text: r.text,
        onPick: () => answer(r),
      })));
    }, 900);
  }
  function answer(reply) {
    if (!talk) return;
    const mine = talk.token;
    hideChoices();
    if (reply.anim) actor.play(reply.anim);
    if (reply.mood) actor.flash(reply.mood, 3);
    if (!reply.end) env.burst(m, 5);
    say(reply.line).then(() => {
      if (!talk || talk.token !== mine) return;
      if (reply.end) { endTalk(false, true); return; }
      const bye = pick((greeting.farewell || []).filter((k) => lines[k]));
      setTimeout(() => {
        if (!talk || talk.token !== mine) return;
        if (bye) {
          actor.play('curtsy');
          say(bye).then(() => { if (talk && talk.token === mine) endTalk(false, true); });
        } else endTalk(false, true);
      }, 350);
    });
  }
  /** walkedOff: the guest left or pressed Esc; she takes it lightly. */
  function endTalk(walkedOff = false, spoken = false) {
    if (!talk) return;
    const wasLocked = talk.wasLocked;
    talk = null;
    hideChoices();
    if (walkedOff) {
      ctx.audio?.stopVoice?.();
      actor.hush();
      ctx.ui.subtitle?.('', '');
      actor.play('wave');
      // a parting word, unless the guest is already on a ride
      if (lines[greeting?.walkoff] && !env.riding()) say(greeting.walkoff);
    } else if (!spoken) actor.play('wave');
    actor.setMood('smile');
    m.barkCooldown = walkedOff ? 90 : 50;
    aloof = 30;
    if (wasLocked && !ctx.ui.isModalOpen?.()) ctx.ui.captureMouse?.();
    setState('pause', walkedOff ? 2.6 : 3.2);
    lookPoint = null;
  }

  ctx.interact?.add({
    pos: () => m.pos,
    radius: 3.6,
    label: () => greeting?.prompt || name,
    onUse: () => beginTalk(),
    enabled: () => !!greeting && !talk && !env.riding() && !ctx.dialogue?.active && !ctx.dates?.active
      && m.state !== 'held' && m.state !== 'date' && root.visible,
  });

  ctx.bus?.on?.('ride:start', (e) => {
    endTalk(true);
    // keep out of the way: if she is standing by the ride that is starting, she moves on
    const ride = e?.id && ctx.world.mark?.('RIDE', e.id);
    if (ride && flatDist(ride.pos, m.pos) < 9 && (m.state === 'pause' || m.state === 'notice')) setState('pause', 0.2);
  });

  // ---------------------------------------------------------------- brain (once a frame, from mascots.js)
  let aloof = 0;         // seconds during which a guest standing close does not stop her (she has said goodbye)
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

      case 'date':
        m.moving = m.dateSpeed || 0;
        path = [];
        break;

      default: // 'return', 'idle' and the like, set by the shared mascot API: carry on roaming from here
        path = [];
        setState('pause', Math.max(1.2, m.timer));
    }

    // she does not crowd a guest, and a guest cannot walk through her
    if (m.state !== 'held' && m.state !== 'date' && dist < 1.15 && dist > 0.01) {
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
