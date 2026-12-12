// Rides: boarding sheet, ride session (camera, fades, passport stamp) and ambient motion. No text shows during
// a ride: the action is the one action (core/interact.js act() calls ctx.rides.action()), and stepping off is
// on the pause sheet (ctx.rides.stepOff()).
import * as THREE from 'three';
import { clamp, safe, cameraQuat, modelQuat, stamp, drawGlows } from '../rides/kit.js';
import { createCoaster } from '../rides/coaster.js';
import { createFerris } from '../rides/ferris.js';
import { createBoat } from '../rides/boat.js';
import { createCarousel } from '../rides/carousel.js';
import { createSwingShip } from '../rides/swingship.js';
import { createManor } from '../rides/manor.js';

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
  .nkr-fade{position:fixed;inset:0;background:#05020a;opacity:0;pointer-events:none;z-index:20}
  .nkr-flash{position:fixed;inset:0;background:#fff;opacity:0;pointer-events:none;z-index:21}`;
  document.head.appendChild(style);
  const make = (cls) => {
    const el = document.createElement('div');
    el.className = cls;
    host.appendChild(el);
    return el;
  };
  return { fade: make('nkr-fade'), flash: make('nkr-flash') };
}

// ---------------------------------------------------------------- session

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
    // spoken lines and titles are not shown; the rides still call these
    say() {},
    title() {},
    sfx: (name, opts) => safe('sfx', () => ctx.audio.sfx(name, opts)),
    view(pos, fwd, up, fovKick = 0) {
      s.out.pos.copy(pos);
      cameraQuat(fwd, up, s.out.quat);
      s.out.fov = fovKick;
      s.out.set = true;
    },
    /** How far through the ride (0..1): past 0.6 the stamp is earned even when stepping off. */
    /** True while a mascot rides along: the ride then calls seat() every step. */
    company: false,
    /** Her place this step. how: 'sit' (at = where her hips rest), 'stand' or 'walk' (at = her feet). */
    seat(how, at, fwd, up, speed = 0) { s.hers = { how, at, fwd, up, speed }; },
    hud(status, progress) {
      if (active) active.progress = clamp(progress, 0, 1);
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
  };
  return s;
}

// ---------------------------------------------------------------- whoever rides along

const _q = new THREE.Quaternion(), _v = new THREE.Vector3(), _w = new THREE.Vector3();
const hipsOf = new WeakMap();
function hips(m) {
  if (!hipsOf.has(m)) {
    let bone = m.actor.vrm?.humanoid?.getRawBoneNode('hips') || null;
    if (!bone) m.actor.root.traverse((o) => { if (!bone && o.isBone && /hips?$/i.test(o.name)) bone = o; });
    hipsOf.set(m, bone);
  }
  return hipsOf.get(m);
}

/**
 * Her seat for this frame. The mascots' update has just posed her upright; here she is put into the car as it
 * now stands, hips on the seat, so the two never drift apart however fast it goes.
 */
function seatCompany(a, dt) {
  const { m, session } = a, s = session.hers;
  if (!m || !s) return;
  if (m.state !== 'hold') ctx.mascots.takeForHold(m.id); // (the hold that brought her ends at about the same moment)
  if (!m.riding) {
    m.riding = true;
    const rig = m.phys?.rig; // off her physical legs at once: they would still draw her where she stood
    if (rig) rig.weight = rig.target = rig.upper = rig.upperTarget = 0;
  }
  m.moving = s.how === 'walk' ? Math.max(0.3, s.speed) : 0;
  if (s.how === 'sit' && m.actor.anim !== 'sit') m.actor.play('sit', { seconds: 1e6 });
  // she looks at you, then at the ride for a bit, and back
  a.glance += dt;
  m.holdLook = s.up.y > 0.8 && a.glance % 11 < 7 ? ctx.camera.position : null;
  const level = Math.hypot(s.fwd.x, s.fwd.z);
  if (level > 0.3) m.yaw = Math.atan2(s.fwd.x, s.fwd.z);
  modelQuat(s.fwd, s.up, _q);
  const bone = s.how === 'sit' && hips(m);
  if (bone) {
    m.root.worldToLocal(bone.getWorldPosition(_v)).multiply(m.root.scale);
    // out of view she is not posed, and her bones may be where her physical body last was
    if (Math.hypot(_v.x, _v.z) > 0.5 || _v.y < 0.1 || _v.y > 1.5) _v.set(0, 0.6, 0);
    _v.applyQuaternion(_q);
  } else _v.set(0, 0, 0);
  m.root.position.copy(s.at).sub(_v);
  m.root.quaternion.copy(_q);
  m.root.visible = true;
  if (a.halo) a.halo.visible = false; // her glow on the ground
}

/** Off again: on her feet beside you. */
function landCompany(a) {
  const { m } = a;
  if (!m) return;
  m.riding = false;
  m.moving = 0;
  m.holdLook = null;
  if (a.halo) a.halo.visible = true;
  const at = _v.copy(a.from);
  for (const turn of [0.7, -0.7, 1.4, -1.4, 2.4, -2.4]) {
    _w.set(a.from.x - Math.sin(a.yaw + turn) * 1.5, a.from.y, a.from.z - Math.cos(a.yaw + turn) * 1.5);
    const y = ctx.world.ground(_w.x, _w.z, a.from.y + 0.3);
    if (ctx.world.blocked?.(_w, 0.4) || Math.abs(y - a.from.y) > 0.4) continue;
    at.copy(_w).setY(y);
    break;
  }
  m.root.position.copy(at);
  m.yaw = Math.atan2(a.from.x - at.x, a.from.z - at.z);
  m.root.rotation.set(0, m.yaw, 0);
  m.actor.play('idle');
  ctx.mascots.afterHold(m.id);
  m.actor.play('cheer');
}

function startRide(ride, choice, who = ctx.mascots?.follower) {
  if (active) return;
  const cam = ctx.camera;
  const player = ctx.player;
  const session = makeSession(choice);
  const m = (who && ctx.mascots?.get(who)) || null; // she who brought you, or who walks with you, gets in too
  session.company = !!m;
  active = {
    ride, session, m, glance: 0, halo: m?.root.children.find((o) => o.isMesh && o.geometry?.type === 'PlaneGeometry') || null, progress: 0, lastAction: 0, look: { yaw: player.yaw, pitch: 0, idle: 0 },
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
  safe('music', () => ctx.audio.music('ride', { fade: 1.2 }));
  ctx.bus.emit('ride:start', { id: ride.id, with: m?.id || null });
  stepRide(0, time);
  if (active && session.hers) {
    // the first look is at her, in her seat; then the view drifts round to the front
    _v.copy(session.hers.at).sub(session.out.pos).applyQuaternion(_q.copy(session.out.quat).invert());
    player.yaw = active.look.yaw = active.yaw + clamp(Math.atan2(-_v.x, -_v.z) * 0.8, -1.1, 1.1);
    active.look.idle = 2.5;
  }
}

function endRide(completed) {
  if (!active) return;
  const a = active;
  active = null;
  const { ride, session } = a;
  safe('ride stop', () => ride.stop(session));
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
  safe('company', () => landCompany(a));
  safe('release', () => ctx.player.release(OWNER));
  safe('music', () => ctx.audio.music(null, { fade: 1.5 }));
  if (completed || a.progress > 0.6) stamp(ctx, ride.id, nameOf(ride.id));
  else safe('log', () => ctx.ui.log(`Left ${nameOf(ride.id)} early: no stamp`));
  ctx.bus.emit('ride:end', { id: ride.id, completed });
}

function stepRide(dt, t) {
  const a = active;
  const { session, ride } = a;
  let done = false;
  try {
    done = ride.step(dt, t, session);
    seatCompany(a, dt);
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
  if (done) endRide(true);
}

// ---------------------------------------------------------------- boarding

function offer(ride) {
  if (active || ctx.ui.isModalOpen?.()) return;
  const body = document.createElement('div');
  if (ride.ask) {
    const ask = document.createElement('p');
    ask.innerHTML = ride.ask;
    body.append(ask);
  }

  const actions = (ride.choices || [{ label: 'Step aboard', value: 'go' }]).map((c, i) => ({
    label: c.label,
    primary: i === 0,
    onClick: () => { startRide(ride, c.value); },
  }));
  actions.push({ label: 'Not now' });
  safe('modal', () => ctx.ui.modal({ title: nameOf(ride.id), body, actions, className: 'nk-ride' }));
}

// ---------------------------------------------------------------- module

export default {
  id: 'rides',

  async init(context) {
    drawGlows(context.scene);
    ctx = context;
    try {
      const res = await fetch('data/park.json');
      if (res.ok) info = (await res.json()).rides || {};
    } catch (e) {
      console.warn('[rides] park.json unavailable', e);
    }
    dom = buildDom();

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
      /** The ride's own action (the one action while riding). */
      action: doAction,
      /** Off the ride now; the stamp only if most of it is done. */
      stepOff: () => endRide(false),
      /** Straight onto a ride, no asking: mascot `who` dragged the guest here, and gets in with them. */
      board(id, who) {
        const ride = rides.find((r) => r.id === id);
        if (!ride || ride.broken || active) return false;
        startRide(ride, ride.choices?.[0]?.value ?? 'go', who);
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
    // the pause sheet stops the ride where it is
    if (active && !ctx.ui.isModalOpen()) stepRide(step, time);
  },
};
