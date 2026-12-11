// Rides: boarding modal, ride session (camera, HUD, exit key, passport stamp) and ambient motion.
import * as THREE from 'three';
import { clamp, safe, cameraQuat, stamp } from '../rides/kit.js';
import { createCoaster } from '../rides/coaster.js';
import { createFerris } from '../rides/ferris.js';
import { createBoat } from '../rides/boat.js';
import { createCarousel } from '../rides/carousel.js';
import { createSwingShip } from '../rides/swingship.js';
import { createManor } from '../rides/manor.js';
import { isTouch } from '../core/touch.js';

const OWNER = 'rides';
const NAMES = {
  coaster: 'Heartbreaker Express', ferris: 'The Violet Wheel', boat: 'Stolen Tide',
  carousel: 'Oath Carousel', swingship: 'The Crimson Excuse', manor: 'Manor of Maybe',
};
const FACTORIES = [createCoaster, createFerris, createBoat, createCarousel, createSwingShip, createManor];

let ctx = null;
let info = {};
const rides = [];
const spinners = [];
let active = null;
let dom = null;
let time = 0;

const nameOf = (id) => info[id]?.name || NAMES[id] || id;

// ---------------------------------------------------------------- DOM

function buildDom() {
  const host = ctx.ui?.root || document.body;
  const style = document.createElement('style');
  style.textContent = `
  .nkr-hud{position:fixed;left:50%;top:14px;transform:translateX(-50%);display:none;min-width:340px;padding:12px 18px;
    background:rgba(32,12,48,.78);border:1px solid #d9ad5c;border-radius:14px;color:#f8eadb;text-align:center;
    font:14px Cochin,Baskerville,Georgia,serif;z-index:30;backdrop-filter:blur(8px);pointer-events:auto}
  .nkr-hud b{display:block;font:19px Didot,Cochin,Georgia,serif;color:#ffd98a;letter-spacing:.06em}
  .nkr-bar{height:3px;margin:8px 0;background:rgba(255,255,255,.14);border-radius:2px;overflow:hidden}
  .nkr-bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,#ff4fb4,#ffcf5a)}
  .nkr-hud button{margin:0 4px;padding:4px 12px;background:transparent;border:1px solid #d9ad5c;border-radius:20px;
    color:#f8eadb;font:13px Cochin,Georgia,serif;cursor:pointer}
  .nkr-hud button:hover{background:#7a1c5c}
  .nkr-fade{position:fixed;inset:0;background:#05020a;opacity:0;pointer-events:none;z-index:20}
  .nkr-flash{position:fixed;inset:0;background:#fff;opacity:0;pointer-events:none;z-index:21}
  .nkr-title{position:fixed;left:0;right:0;top:17%;text-align:center;opacity:0;transition:opacity 1.1s;pointer-events:none;
    z-index:22;color:#ffe3a3;text-shadow:0 0 18px #ff4fb4,0 2px 6px #000;font:44px Didot,Cochin,Georgia,serif;letter-spacing:.08em}
  .nkr-title small{display:block;font:italic 18px Cochin,Georgia,serif;color:#f8eadb;letter-spacing:.04em}`;
  document.head.appendChild(style);
  const make = (cls) => {
    const el = document.createElement('div');
    el.className = cls;
    host.appendChild(el);
    return el;
  };
  const fade = make('nkr-fade');
  const flash = make('nkr-flash');
  const title = make('nkr-title');
  const hud = make('nkr-hud');
  hud.innerHTML = '<b></b><span></span><div class="nkr-bar"><i></i></div>'
    + `<button data-a="act"></button><button data-a="exit">${isTouch() ? 'Step off' : 'Step off the ride (X)'}</button>`;
  const els = {
    fade, flash, title, hud,
    name: hud.querySelector('b'), status: hud.querySelector('span'), bar: hud.querySelector('i'),
    act: hud.querySelector('[data-a="act"]'), exit: hud.querySelector('[data-a="exit"]'),
  };
  els.act.addEventListener('click', (e) => { e.stopPropagation(); doAction(); els.act.blur(); });
  els.exit.addEventListener('click', (e) => { e.stopPropagation(); endRide(false); });
  return els;
}

// ---------------------------------------------------------------- session

const actionLabel = () => {
  const l = active?.ride.action?.label;
  return typeof l === 'function' ? l() : l || 'Wave';
};

function doAction() {
  if (!active || ctx.ui?.isModalOpen?.()) return;
  const now = performance.now();
  if (now - active.lastAction < 450) return;
  active.lastAction = now;
  safe('ride action', () => active.ride.action?.use(active.session));
}

function makeSession(choice) {
  const s = {
    choice,
    out: { pos: new THREE.Vector3(), quat: new THREE.Quaternion(), fov: 0, set: false },
    say: (name, text, seconds = 4) => safe('subtitle', () => ctx.ui.subtitle(name, text, seconds)),
    sfx: (name, opts) => safe('sfx', () => ctx.audio.sfx(name, opts)),
    view(pos, fwd, up, fovKick = 0) {
      s.out.pos.copy(pos);
      cameraQuat(fwd, up, s.out.quat);
      s.out.fov = fovKick;
      s.out.set = true;
    },
    hud(status, progress) {
      if (dom.status.textContent !== status) dom.status.textContent = status;
      dom.bar.style.width = `${(clamp(progress, 0, 1) * 100).toFixed(1)}%`;
      if (active) active.progress = progress;
    },
    fade(a, instant) {
      dom.fade.style.transition = instant ? 'none' : 'opacity .12s linear';
      dom.fade.style.opacity = String(clamp(a, 0, 1));
    },
    flash(a) {
      dom.flash.style.transition = 'none';
      dom.flash.style.opacity = String(a);
      requestAnimationFrame(() => requestAnimationFrame(() => {
        dom.flash.style.transition = 'opacity .5s';
        dom.flash.style.opacity = '0';
      }));
    },
    title(text, sub, seconds) {
      dom.title.textContent = text;
      const small = document.createElement('small');
      small.textContent = sub || '';
      dom.title.appendChild(small);
      dom.title.style.opacity = '1';
      clearTimeout(s.titleTimer);
      s.titleTimer = setTimeout(() => { dom.title.style.opacity = '0'; }, seconds * 1000);
    },
  };
  return s;
}

function startRide(ride, choice) {
  if (active) return;
  const cam = ctx.camera;
  const player = ctx.player;
  const session = makeSession(choice);
  active = {
    ride, session, progress: 0, lastAction: 0, look: { yaw: player.yaw, pitch: 0, idle: 0 },
    from: player.position.clone(), yaw: player.yaw,
    fov: cam.fov, near: cam.near,
  };
  player.pitch = 0; // free look is measured from straight ahead
  try {
    player.lock(OWNER);
    cam.near = Math.min(cam.near, 0.08);
    ride.start(session);
  } catch (e) {
    console.warn('[rides] could not start', ride.id, e);
    endRide(false);
    return;
  }
  dom.hud.style.display = 'block';
  dom.name.textContent = nameOf(ride.id);
  dom.status.textContent = '';
  safe('music', () => ctx.audio.music('ride', { fade: 1.2 }));
  ctx.bus.emit('ride:start', { id: ride.id });
  stepRide(0, time);
}

function endRide(completed) {
  if (!active) return;
  const a = active;
  active = null;
  const { ride, session } = a;
  safe('ride stop', () => ride.stop(session));
  clearTimeout(session.titleTimer);
  dom.hud.style.display = 'none';
  dom.title.style.opacity = '0';
  // soft landing
  dom.fade.style.transition = 'none';
  dom.fade.style.opacity = '1';
  requestAnimationFrame(() => requestAnimationFrame(() => {
    dom.fade.style.transition = 'opacity .7s';
    dom.fade.style.opacity = '0';
  }));
  const cam = ctx.camera;
  cam.fov = a.fov;
  cam.near = a.near;
  cam.updateProjectionMatrix();
  safe('teleport', () => ctx.player.teleport(a.from, a.yaw));
  safe('release', () => ctx.player.release(OWNER));
  safe('music', () => ctx.audio.music(null, { fade: 1.5 }));
  if (completed || a.progress > 0.6) stamp(ctx, ride.id, nameOf(ride.id));
  else safe('toast', () => ctx.ui.toast('You got off early, so no stamp this time.'));
  ctx.bus.emit('ride:end', { id: ride.id, completed });
}

function stepRide(dt, t) {
  const a = active;
  const { session, ride } = a;
  let done = false;
  try {
    done = ride.step(dt, t, session);
  } catch (e) {
    console.warn('[rides] ride failed', ride.id, e);
    endRide(false);
    return;
  }
  if (!session.out.set) return;
  const look = a.look;
  const player = ctx.player;
  if (Math.abs(player.yaw - look.yaw) + Math.abs(player.pitch - look.pitch) > 1e-4) look.idle = 0;
  else look.idle += dt;
  let turn = Math.atan2(Math.sin(player.yaw - a.yaw), Math.cos(player.yaw - a.yaw));
  if (look.idle > 5) { // drift back to the front
    const k = Math.max(0, 1 - dt * 0.8);
    turn *= k;
    player.yaw = a.yaw + turn;
    player.pitch *= k;
  }
  look.yaw = player.yaw;
  look.pitch = player.pitch;
  const cam = ctx.camera;
  cam.position.copy(session.out.pos);
  cam.quaternion.copy(session.out.quat);
  cam.rotateY(turn);
  cam.rotateX(player.pitch);
  const fov = a.fov + session.out.fov;
  if (Math.abs(cam.fov - fov) > 0.05) {
    cam.fov += (fov - cam.fov) * Math.min(1, dt * 5);
    cam.updateProjectionMatrix();
  }
  const label = isTouch() ? actionLabel() : `${actionLabel()} (E)`;
  if (dom.act.textContent !== label) dom.act.textContent = label;
  if (done) endRide(true);
}

// ---------------------------------------------------------------- boarding

function offer(ride) {
  if (active || ctx.ui.isModalOpen?.()) return;
  const body = document.createElement('div');
  const blurb = document.createElement('p');
  blurb.textContent = info[ride.id]?.blurb || '';
  const ask = document.createElement('p');
  ask.innerHTML = ride.ask || '';
  const rules = document.createElement('p');
  rules.style.cssText = 'opacity:.7;font-size:.85em';
  rules.textContent = 'Press X to get off at any time. Move the mouse (or drag) to look around.';
  body.append(blurb, ask, rules);

  const actions = (ride.choices || [{ label: 'Step aboard', value: 'go' }]).map((c, i) => ({
    label: c.label,
    primary: i === 0,
    onClick: () => { startRide(ride, c.value); },
  }));
  actions.push({ label: 'Not now' });
  safe('modal', () => ctx.ui.modal({ title: nameOf(ride.id), body, actions, className: 'nk-ride' }));
}

function bindInput() {
  // The interact system sleeps while the player is locked, so E belongs to the ride.
  window.addEventListener('keydown', (e) => {
    if (!active || e.repeat || e.metaKey || e.ctrlKey) return;
    if (/INPUT|TEXTAREA/.test(e.target?.tagName || '')) return;
    if (e.code === 'KeyX' || (e.code === 'Escape' && !ctx.ui.isModalOpen?.())) endRide(false);
    else if (e.code === 'KeyE' || e.code === 'KeyF') doAction();
  });
}

// ---------------------------------------------------------------- module

export default {
  id: 'rides',

  async init(context) {
    ctx = context;
    try {
      const res = await fetch('data/park.json');
      if (res.ok) info = (await res.json()).rides || {};
    } catch (e) {
      console.warn('[rides] park.json unavailable', e);
    }
    dom = buildDom();
    bindInput();

    for (const make of FACTORIES) {
      const ride = safe(make.name, () => make(ctx), null);
      if (!ride) continue;
      rides.push(ride);
      safe('interact', () => ctx.interact.add({
        pos: ride.pos,
        radius: 4.5,
        label: () => `Board ${nameOf(ride.id)}`,
        onUse: () => offer(ride),
        enabled: () => !active,
      }));
    }

    ctx.rides = {
      get: (id) => rides.find((r) => r.id === id) || null,
      get active() { return !!active; },
      /** Straight onto a ride, no asking (a mascot dragged the guest here). */
      board(id) {
        const ride = rides.find((r) => r.id === id);
        if (!ride || ride.broken || active) return false;
        startRide(ride, ride.choices?.[0]?.value ?? 'go');
        return true;
      },
    };

    // generic spinning and swaying scenery
    for (const m of ctx.manifest || []) {
      if (m.kind !== 'DYN' || !/^(spin|sway)_/.test(m.id)) continue;
      const node = safe('node', () => ctx.world.node(`DYN__${m.id}`), null);
      if (!node) continue;
      node.traverse((o) => { o.matrixAutoUpdate = true; });
      spinners.push({
        node, spin: m.id.startsWith('spin_'), speed: Number(m.props?.speed) || 0.5,
        base: node.rotation.clone(), phase: spinners.length * 1.7,
      });
    }
  },

  update(dt, t) {
    if (!ctx) return;
    const step = Math.min(dt, 0.05);
    time = Number.isFinite(t) ? t : time + step;
    for (const s of spinners) {
      if (s.spin) s.node.rotation.y = s.base.y + s.speed * time;
      else s.node.rotation.z = s.base.z + Math.sin(time * 0.9 + s.phase) * 0.035;
    }
    for (const ride of rides) {
      if (ride.broken) continue;
      try { ride.ambient(step, time); } catch (e) { ride.broken = true; console.warn('[rides] ambient', ride.id, e); }
    }
    if (active) stepRide(step, time);
  },
};
