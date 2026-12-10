// The headline mascots: bodies, call-outs, strolling, courting and "walk with me".
// Publishes ctx.mascots for the dialogue, guests and show modules.
import * as THREE from 'three';
import { Actor } from '../people/actor.js';
import { CAST, MASCOT_IDS, loadDialogue } from '../people/data.js';
import { Hearts, clamp, dampAngle, flatDist, pick, rand, yawTo } from '../people/util.js';

let ctx = null;
let data = null;
let hearts = null;
const list = [];
const byId = new Map();
let follower = null;
let riding = false;
let quietUntil = 0; // one voice at a time
let now = 0;
let frame = 0;

const playerPrev = new THREE.Vector3();
let playerSpeed = 0;
let lingering = 0;

const _look = new THREE.Vector3();
const _fwd = new THREE.Vector3();
const _tgt = new THREE.Vector3();
const _v = new THREE.Vector3();

const busy = () => ctx.started === false || riding || !!ctx.dialogue?.active
  || !!ctx.ui?.isModalOpen?.() || !!ctx.player.isLocked?.() || !!ctx.dates?.active;

function forward(out) {
  const f = ctx.player.forward?.();
  if (f) out.set(f.x, 0, f.z);
  else ctx.camera.getWorldDirection(out).setY(0);
  return out.lengthSq() < 1e-6 ? out.set(0, 0, 1) : out.normalize();
}

// ---------------------------------------------------------------- decorations

function labelSprite(name, title, color) {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 128;
  const g = c.getContext('2d');
  g.textAlign = 'center';
  g.shadowColor = 'rgba(20,0,30,0.95)';
  g.shadowBlur = 12;
  g.fillStyle = '#fff3dc';
  g.font = '44px Didot, Cochin, Baskerville, Georgia, serif';
  g.fillText(name, 256, 58, 500);
  g.fillStyle = color;
  g.font = 'italic 30px Didot, Cochin, Baskerville, Georgia, serif';
  g.fillText(`♥ ${title} ♥`, 256, 102, 500);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false, toneMapped: false }));
  s.scale.set(1.7, 0.425, 1);
  return s;
}

let blobTex = null;
function blobShadow(radius, color) {
  if (!blobTex) {
    const c = document.createElement('canvas');
    c.width = c.height = 128;
    const g = c.getContext('2d');
    const grad = g.createRadialGradient(64, 64, 4, 64, 64, 64);
    grad.addColorStop(0, 'rgba(255,255,255,0.9)');
    grad.addColorStop(0.55, 'rgba(255,255,255,0.35)');
    grad.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = grad;
    g.fillRect(0, 0, 128, 128);
    blobTex = new THREE.CanvasTexture(c);
  }
  const m = new THREE.Mesh(
    new THREE.PlaneGeometry(radius * 2, radius * 2),
    new THREE.MeshBasicMaterial({ map: blobTex, color, transparent: true, opacity: 0.5, depthWrite: false }),
  );
  m.rotation.x = -Math.PI / 2;
  m.position.y = 0.065;
  m.renderOrder = 1;
  return m;
}

// ---------------------------------------------------------------- speech

function say(m, lineId, fallbackText) {
  const text = (lineId && data.lines[lineId]) || fallbackText;
  if (!text) return;
  const seconds = clamp(text.length * 0.065, 2.8, 9);
  quietUntil = now + seconds + 2.5;
  ctx.ui.subtitle?.(m.name, text, seconds);
  if (lineId) ctx.audio?.voice?.(lineId, { pos: m.actor.headPosition(new THREE.Vector3()) })?.catch?.(() => {});
}

function bark(m, anim) {
  const barks = data[m.id].barks || [];
  let line = null;
  if (barks.length) {
    do line = pick(barks); while (barks.length > 1 && line === m.lastBark);
    m.lastBark = line;
  }
  m.actor.play(anim || pick(['wave', 'beckon', 'wave', 'blowkiss', 'giggle']));
  say(m, line, m.cast.court);
  burst(m, 6);
  ctx.audio?.sfx?.('heart', { pos: m.pos, volume: 0.5 });
}

function burst(who, n = 8) {
  const m = typeof who === 'string' ? byId.get(who) : who;
  if (m && m.pos) {
    _v.copy(m.pos);
    _v.y += 2.55;
    hearts.burst(_v, n, 0.45);
  } else if (m && m.isVector3) {
    hearts.burst(m, n);
  }
}

// ---------------------------------------------------------------- movement

/** Walk towards target; returns true on arrival. */
function walk(m, target, speed, dt, stop = 0.15) {
  const dx = target.x - m.pos.x;
  const dz = target.z - m.pos.z;
  const len = Math.hypot(dx, dz);
  if (len <= stop) return true;
  const step = Math.min(len - stop + 0.02, speed * dt);
  const bx = m.pos.x;
  const bz = m.pos.z;
  // world.walk keeps her feet on the terrain, stairs and bridges (core/world.js)
  if (ctx.world.walk) ctx.world.walk(m.pos, (dx / len) * step, (dz / len) * step, 0.45);
  else {
    m.pos.x += (dx / len) * step;
    m.pos.z += (dz / len) * step;
    ctx.world.collide?.(m.pos, 0.45);
  }
  const moved = Math.hypot(m.pos.x - bx, m.pos.z - bz);
  m.stuck = moved < step * 0.35 ? m.stuck + dt : Math.max(0, m.stuck - dt);
  m.yaw = dampAngle(m.yaw, Math.atan2(dx, dz), 9, dt);
  m.moving = speed;
  return false;
}

function teleport(m, pos, yaw, sparkle = true) {
  if (sparkle && m.root.visible) burst(m, 10);
  m.pos.copy(pos);
  if (ctx.world.ground) m.pos.y = ctx.world.ground(pos.x, pos.z, pos.y);
  if (yaw !== undefined) m.yaw = yaw;
  m.stuck = 0;
  if (sparkle) burst(m, 10);
}

function setState(m, state, timer = 0) {
  m.state = state;
  m.timer = timer;
  m.stuck = 0;
}

function behindPlayer(out, side = 1.3, back = 1.2) {
  forward(_fwd);
  const p = ctx.player.position;
  out.set(p.x - _fwd.x * back - _fwd.z * side, p.y, p.z - _fwd.z * back + _fwd.x * side);
  ctx.world.collide?.(out, 0.45);
  return out;
}

// ---------------------------------------------------------------- brain

function think(m, dt) {
  const p = ctx.player.position;
  const dist = flatDist(p, m.pos);
  const level = ctx.affection?.get?.(m.id) || 0;
  m.timer -= dt;
  m.barkCooldown -= dt;
  m.courtCooldown -= dt;
  m.moving = 0;

  const free = !busy();
  const faceP = () => { m.yaw = dampAngle(m.yaw, yawTo(m.pos, p), 4, dt); };

  // call out when someone comes near
  if (free && (m.state === 'idle' || m.state === 'stroll') && dist < 12 && m.barkCooldown <= 0 && now > quietUntil) {
    setState(m, 'idle', rand(5, 8));
    bark(m);
    m.barkCooldown = rand(28, 45);
  }

  switch (m.state) {
    case 'idle': {
      if (dist < 12) faceP();
      else m.yaw = dampAngle(m.yaw, m.homeYaw, 2, dt);
      if (free && dist < 8.5 && dist > 3 && m.courtCooldown <= 0 && lingering > (level > 40 ? 1.2 : 2.8)) {
        setState(m, 'approach', 8);
        break;
      }
      if (m.timer <= 0 && !m.actor.shot) {
        const r = Math.random();
        if (r < 0.45) {
          const a = rand(0, Math.PI * 2);
          const d = rand(0.6, 2.2);
          m.target.set(m.home.x + Math.sin(a) * d, m.home.y, m.home.z + Math.cos(a) * d);
          ctx.world.collide?.(m.target, 0.5);
          setState(m, 'stroll', 6);
        } else {
          m.actor.play(pick(['dance', 'pose', 'curtsy', 'giggle', 'wave', 'cheer', 'shy']));
          m.timer = rand(5, 11);
        }
      }
      break;
    }
    case 'stroll':
      if ((dist < 6 && free) || walk(m, m.target, 0.85, dt) || m.timer <= 0 || m.stuck > 1) setState(m, 'idle', rand(3, 8));
      break;
    case 'approach': {
      // never chases: gives up as soon as the guest walks away
      if (!free || dist > 11 || m.timer <= 0 || m.stuck > 1 || flatDist(m.pos, m.home) > 8) {
        m.courtCooldown = 25;
        setState(m, 'return');
        break;
      }
      if (walk(m, p, 1.15, dt, 2.5)) {
        setState(m, 'court', 14);
        m.actor.play(m.cast.courtAnim);
        if (now > quietUntil - 1.5) {
          const barks = data[m.id].barks || [];
          say(m, barks.length ? pick(barks) : null, m.cast.court);
        }
        burst(m, 9);
        m.courtCooldown = level > 40 ? 45 : 80;
      }
      break;
    }
    case 'court':
      faceP();
      if (dist > 5.5 || m.timer <= 0) {
        m.actor.play(dist > 5.5 ? 'wave' : 'curtsy');
        setState(m, 'return', 1.8);
        m.courtCooldown = Math.max(m.courtCooldown, 60);
      } else if (!m.actor.shot && Math.random() < dt * 0.4) {
        m.actor.play(pick(['beckon', 'giggle', 'shy', 'pose']));
      }
      break;
    case 'return':
      if (m.timer > 0) { faceP(); break; }
      if (flatDist(m.pos, m.home) > 18 || m.stuck > 2.5) teleport(m, m.home, m.homeYaw);
      if (walk(m, m.home, 1.25, dt)) setState(m, 'idle', rand(2, 5));
      break;
    case 'follow': {
      if (riding) break;
      behindPlayer(_tgt, 1.35, 0.7);
      const gap = flatDist(m.pos, _tgt);
      if (dist > 22 || m.stuck > 2.5) {
        behindPlayer(_tgt, 1.0, 2.2);
        teleport(m, _tgt, yawTo(_tgt, p));
        break;
      }
      // hysteresis so she does not jitter around the spot beside you
      if (gap > 1.0) m.catching = true;
      if (gap < 0.35 || (playerSpeed < 0.2 && dist < 2.6 && dist > 1.2)) m.catching = false;
      if (m.catching) {
        walk(m, _tgt, clamp(gap * 1.6 + playerSpeed * 0.5, 1.1, 7), dt, 0.2);
      } else {
        faceP();
        if (free && playerSpeed < 0.2 && !m.actor.shot && Math.random() < dt * 0.09) {
          m.actor.play(pick(['pose', 'giggle', 'dance', 'shy', 'wave', 'blowkiss']));
        }
      }
      m.chatter -= dt;
      if (m.chatter <= 0 && free && now > quietUntil) {
        bark(m, m.catching ? 'wave' : null);
        m.chatter = rand(45, 80);
      }
      break;
    }
    case 'talk':
      if (m.stage && !walk(m, m.stage, 1.4, dt, 0.1) && m.stuck < 0.8) break;
      m.stage = null;
      faceP();
      break;
    case 'date': // modules/dates.js moves her
      m.moving = m.dateSpeed || 0;
      break;
    case 'held':
      if (m.holdYaw !== undefined) m.yaw = dampAngle(m.yaw, m.holdYaw, 5, dt);
      break;
    default:
      setState(m, 'idle', 2);
  }

  // personal space: she steps back rather than crowd a guest
  if (m.state !== 'talk' && m.state !== 'held' && m.state !== 'follow' && m.state !== 'date' && dist < 1.1 && dist > 0.01) {
    m.pos.x += ((m.pos.x - p.x) / dist) * 1.1 * dt;
    m.pos.z += ((m.pos.z - p.z) / dist) * 1.1 * dt;
    ctx.world.collide?.(m.pos, 0.45);
  }
  return dist;
}

// ---------------------------------------------------------------- API

const api = {
  ids: MASCOT_IDS,
  list: () => list,
  get: (id) => byId.get(id) || null,
  get follower() { return follower ? follower.id : null; },
  play(id, anim, opts) { byId.get(id)?.actor.play(anim, opts); },
  burst,
  headPosition(id, out) { return byId.get(id).actor.headPosition(out); },

  /** She comes to a comfortable talking distance and faces the guest. */
  beginTalk(id) {
    const m = byId.get(id);
    if (!m) return null;
    const p = ctx.player.position;
    const d = flatDist(p, m.pos);
    m.stage = null;
    if (d < 1.9 || d > 3.0) {
      _tgt.set(m.pos.x - p.x, 0, m.pos.z - p.z);
      if (_tgt.lengthSq() < 0.01) forward(_tgt);
      _tgt.normalize().multiplyScalar(2.4).add(p);
      _tgt.y = m.pos.y;
      ctx.world.collide?.(_tgt, 0.45);
      m.stage = _tgt.clone();
    }
    m.wasHeld = m.state === 'held';
    setState(m, 'talk');
    quietUntil = now + 4;
    return m;
  },

  endTalk(id, { declined = false } = {}) {
    const m = byId.get(id);
    if (!m) return;
    m.courtCooldown = declined ? 180 : 60;
    m.barkCooldown = declined ? 90 : 40;
    m.chatter = 40;
    m.actor.play(declined ? 'bow' : 'wave');
    setState(m, follower === m ? 'follow' : m.wasHeld ? 'held' : 'return', 2);
  },

  follow(id) {
    const m = byId.get(id);
    if (!m) return false;
    if (follower && follower !== m) api.unfollow();
    follower = m;
    m.chatter = 30;
    if (m.state !== 'talk') setState(m, 'follow');
    return true;
  },

  unfollow() {
    const m = follower;
    if (!m) return false;
    follower = null;
    if (m.state !== 'talk') setState(m, 'return', 1.5);
    return true;
  },

  /** Hand in hand: modules/dates.js takes her over until give(). */
  take(id) {
    const m = byId.get(id);
    if (!m) return null;
    m.stage = null;
    m.holder = null;
    m.wasHeld = false;
    setState(m, 'date');
    m.dateSpeed = 0;
    m.dateLook = null;
    return m;
  },

  give(id) {
    const m = byId.get(id);
    if (!m || m.state !== 'date') return;
    m.dateLook = null;
    m.courtCooldown = 90;
    m.barkCooldown = 40;
    m.chatter = 40;
    if (follower !== m && (flatDist(m.pos, m.home) > 14 || Math.abs(m.pos.y - m.home.y) > 0.3)) teleport(m, m.home, m.homeYaw);
    setState(m, follower === m ? 'follow' : 'return', 0.5);
  },

  /** For shows or photo set-ups: park a mascot somewhere until release(). */
  hold(id, owner, { pos, yaw, anim } = {}) {
    const m = byId.get(id);
    if (!m || m.state === 'talk' || m.state === 'date' || follower === m) return false;
    m.holder = owner;
    setState(m, 'held');
    if (pos) teleport(m, pos, yaw);
    m.holdYaw = yaw;
    if (anim) m.actor.play(anim, { seconds: 600 });
    return true;
  },

  release(id, owner) {
    const m = byId.get(id);
    if (!m || m.holder !== owner) return;
    m.holder = null;
    m.wasHeld = false;
    if (m.state !== 'held') return;
    m.actor.play('idle');
    if (flatDist(m.pos, m.home) > 6) teleport(m, m.home, m.homeYaw);
    setState(m, 'return');
  },
};

// ---------------------------------------------------------------- module

async function create(id) {
  const cast = CAST[id];
  const d = data[id];
  const mark = ctx.world.mark?.('MASCOT', id);
  const [bx, by, byaw] = cast.spot;
  const home = mark ? mark.pos.clone() : new THREE.Vector3(bx, 0, -by);
  const homeYaw = mark ? mark.yaw : byaw;
  home.y += 0.04; // soles on top of the zone paving
  const color = d.color || cast.color;

  const actor = new Actor(id, color);
  await actor.load(ctx.world);

  const root = actor.root;
  root.position.copy(home);
  root.rotation.y = homeYaw;
  const name = d.name || cast.name;
  const label = labelSprite(name, d.title || cast.title, color);
  label.position.y = 2.5;
  root.add(label);
  root.add(blobShadow(0.8, '#12001c'));
  const glow = blobShadow(1.5, color);
  glow.position.y = 0.06;
  glow.material.blending = THREE.AdditiveBlending;
  glow.material.opacity = 0.22;
  root.add(glow);
  ctx.scene.add(root);

  if (actor.poster) {
    const s = Math.sin(homeYaw);
    const c = Math.cos(homeYaw);
    actor.poster.position.set(home.x + c * 2.3 - s * 1.4, home.y, home.z - s * 2.3 - c * 1.4);
    actor.poster.rotation.y = homeYaw - 0.25;
    ctx.scene.add(actor.poster);
  }

  const m = {
    id, name, cast, color, actor, root, label,
    home, homeYaw, yaw: homeYaw, pos: root.position,
    target: home.clone(), stage: null,
    state: 'idle', timer: rand(1, 5), stuck: 0, moving: 0,
    barkCooldown: rand(1, 4), courtCooldown: rand(8, 20), chatter: 30,
    lastBark: null, catching: false, holder: null, wasHeld: false, holdYaw: undefined, lag: 0,
    get position() { return this.pos; },
  };

  ctx.interact?.add({
    pos: () => m.pos,
    radius: 3.5,
    label: () => (follower === m ? `A word with ${cast.short}` : `Meet ${m.name} tonight`),
    onUse: () => {
      if (ctx.dialogue) ctx.dialogue.open(id);
      else bark(m, cast.courtAnim);
    },
    enabled: () => {
      if (riding || ctx.dialogue?.active || ctx.dates?.active || m.state === 'date') return false;
      if (follower !== m) return true;
      // a companion must not hog the E key: look at her to talk
      forward(_fwd);
      const dx = m.pos.x - ctx.player.position.x;
      const dz = m.pos.z - ctx.player.position.z;
      return (dx * _fwd.x + dz * _fwd.z) / (Math.hypot(dx, dz) || 1) > 0.8;
    },
  });
  return m;
}

export default {
  id: 'mascots',

  async init(c) {
    ctx = c;
    data = await loadDialogue();
    hearts = new Hearts(ctx.scene);
    const made = await Promise.all(MASCOT_IDS.map((id) => create(id).catch((e) => {
      console.warn(`[mascots] could not create ${id}:`, e);
      return null;
    })));
    for (const m of made) {
      if (!m) continue;
      list.push(m);
      byId.set(m.id, m);
    }
    ctx.mascots = api;
    playerPrev.copy(ctx.player.position);

    // ---- hook: the roaming VRM mascot (people/wanderer.js). She loads in the background and joins the
    // list when she is ready; if her files are missing the park carries on without her.
    import('../people/wanderer.js')
      .then(({ createWanderer }) => createWanderer(ctx, {
        walk, teleport, burst, busy, forward, labelSprite, blobShadow,
        quiet: () => now > quietUntil,
        hushFor: (seconds) => { quietUntil = Math.max(quietUntil, now + seconds); },
        playerSpeed: () => playerSpeed,
        lingering: () => lingering,
        riding: () => riding,
      }))
      .then((m) => {
        list.push(m);
        byId.set(m.id, m);
      })
      .catch((e) => console.warn('[mascots] the wanderer could not join tonight:', e));

    ctx.bus.on('ride:start', () => {
      riding = true;
      if (follower) follower.root.visible = false;
    });
    ctx.bus.on('ride:end', () => {
      riding = false;
      if (follower) {
        // the player is set down on this same frame or the next; catch up then
        setTimeout(() => {
          if (!follower) return;
          behindPlayer(_tgt, 1.2, 1.8);
          teleport(follower, _tgt, yawTo(_tgt, ctx.player.position));
        }, 120);
      }
    });
    ctx.bus.on('affection:change', (e) => {
      if (e && e.delta > 0) {
        burst(e.id, Math.min(18, 4 + e.delta * 2));
        ctx.audio?.sfx?.('heart', { pos: byId.get(e.id)?.pos });
      }
    });
    ctx.bus.on('show:start', (e) => {
      for (const m of list) {
        const [show, anim] = m.cast.showAnim;
        if (e?.id === show && (m.state === 'idle' || m.state === 'stroll')) {
          m.actor.play(anim, { seconds: 20 });
          setState(m, 'idle', 20);
          m.courtCooldown = Math.max(m.courtCooldown, 20);
        }
      }
    });
  },

  update(dt) {
    if (!ctx || !hearts) return;
    dt = Math.min(dt, 0.1);
    now += dt;
    frame++;
    const p = ctx.player.position;
    const moved = Math.hypot(p.x - playerPrev.x, p.z - playerPrev.z);
    playerPrev.copy(p);
    if (dt > 0) playerSpeed += (Math.min(8, moved / dt) - playerSpeed) * Math.min(1, dt * 8);
    lingering = playerSpeed < 0.6 ? lingering + dt : 0;

    const talking = ctx.dialogue?.active || null;
    for (let i = 0; i < list.length; i++) {
      const m = list[i];
      const dist = m.think ? m.think(dt) : think(m, dt); // hook: the wanderer brings her own brain
      m.root.rotation.y = m.yaw;
      const camDist = flatDist(ctx.camera.position, m.pos);
      const visible = camDist < 150 && !(riding && follower === m && m.state !== 'date');
      m.root.visible = visible;
      m.label.visible = !talking && !ctx.dates?.active && camDist > 3 && camDist < 24 && follower !== m && m.state !== 'date';
      if (m.moving) m.actor.setBase('walk', m.moving);
      else if (m.actor.base === 'walk') m.actor.setBase('idle');
      if (!visible) continue;
      // far away mascots animate at a quarter rate
      m.lag += dt;
      if (camDist > 55 && (frame + i) % 4) continue;
      let look = null;
      if (talking === m.id) look = _look.copy(ctx.camera.position);
      else if (m.state === 'date') look = m.dateLook;
      else if (dist < 14 && !riding) look = _look.set(p.x, p.y + 1.65, p.z);
      m.actor.update(Math.min(m.lag, 0.12), look);
      m.lag = 0;
    }
    hearts.update(dt);
  },
};
