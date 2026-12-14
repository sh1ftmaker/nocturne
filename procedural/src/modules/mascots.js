// The headline mascots: bodies, call-outs, strolling, courting and "walk with me".
// Publishes ctx.mascots for the dialogue, guests and show modules.
import * as THREE from 'three';
import { Actor } from '../people/actor.js';
import { CAST, MASCOT_IDS, loadDialogue } from '../people/data.js';
import { VRM_CAST, postOf } from '../people/vrmCast.js';
import { VrmActor } from '../people/vrmActor.js';
import { compileShaders } from '../people/vrmLoad.js';
import { createFeel } from '../people/vrmFeel.js';
import { fitHolds } from '../people/vrmFit.js';
import { CARE, PHONE, SAFE } from '../core/phone.js';
import { createCrew } from '../people/crew.js';
import { RIDE_OF } from '../holds/director.js';
import { Hearts, clamp, dampAngle, flatDist, pick, rand, webURL, yawTo } from '../people/util.js';
import { farBody } from '../people/farbody.js';
import { createPastimes } from '../people/pastimes.js';
import { createHunt } from '../people/hunt.js';
import { createGames } from '../people/crewGames.js';
import { createMinds } from '../people/minds.js';
import { createSly } from '../people/sly.js';
import { pickCorner, pickRide } from '../people/vrmPlaces.js';

const PHONE_ROAMERS = 99;

let ctx = null;
let data = null;
let hearts = null;
let hunt = null;     // people/hunt.js: one night in seven they all come looking for you
let games = null;    // people/crewGames.js: hide and seek, and a dance, with all seven of a crew
let sly = null;      // people/sly.js: one of the crew creeps up on you
let minds = null;    // people/minds.js: what each of them is up to
let pastimes = null; // people/pastimes.js: what they do with the other guests
const list = [];
const byId = new Map();
const crews = []; // people/crew.js: several bodies of one VRM character
let follower = null;
let riding = false;
let quietUntil = 0; // one speaker at a time
let now = 0;
let frame = 0;

const playerPrev = new THREE.Vector3();
let playerSpeed = 0;
let lingering = 0;

const _look = new THREE.Vector3();
const _fwd = new THREE.Vector3();
const _tgt = new THREE.Vector3();
const _v = new THREE.Vector3();

const busy = () => ctx.started === false || riding || !!ctx.talk?.active || !!ctx.holds?.active
  || !!ctx.ui?.isModalOpen?.() || !!ctx.player.isLocked?.();

function forward(out) {
  const f = ctx.player.forward?.();
  if (f) out.set(f.x, 0, f.z);
  else ctx.camera.getWorldDirection(out).setY(0);
  return out.lengthSq() < 1e-6 ? out.set(0, 0, 1) : out.normalize();
}

// ---------------------------------------------------------------- decorations

const GLOW = 0.07; // the pool of her colour on the ground: a hint of it, or she looks lit by herself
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
  ctx.together?.caption.say(() => m.actor.headPosition(_v.clone()), text, { who: m.id });
}

function bark(m, anim) {
  const barks = data[m.id].barks || [];
  let line = null;
  if (barks.length) {
    do line = pick(barks); while (barks.length > 1 && line === m.lastBark);
    m.lastBark = line;
  }
  m.actor.play(anim || pick(['wave', 'beckon', 'wave', 'blowkiss', 'giggle']));
  say(m, line);
}

/** She caught you looking at her from across the way. */
function noticed(m) {
  m.actor.play(pick(['wave', 'beckon']));
  say(m, null, ctx.talk?.moment(m.id, 'noticed_looking'));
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
  const via = ctx.nav?.steer(m, target); // round the corner first
  if (via) { walk(m, via, speed, dt, 0.02); return false; }
  // hook: a physical body (physics/bodies.js) is steered there instead of moved
  if (m.phys?.steer(dx / len, dz / len, len, speed, dt)) {
    m.yaw = dampAngle(m.yaw, Math.atan2(dx, dz), 9, dt);
    m.moving = speed;
    return len <= Math.max(stop, 0.4);
  }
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
  m.timer -= dt;
  m.barkCooldown -= dt;
  m.courtCooldown -= dt;
  m.talkCooldown -= dt;
  m.moving = 0;
  if (!m.root.visible && m.actor.shot && (m.actor.shot.left -= dt) <= 0) m.actor.shot = null; // (nobody animates her: it would never end)

  // (a crew standing round the guest, or talking to them, has them to itself for as long as that lasts)
  const free = !busy() && (m.state === 'follow' || !crews.some((c) => c.engaged));
  const faceP = () => { m.yaw = dampAngle(m.yaw, yawTo(m.pos, p), 4, dt); };
  const gaze = ctx.together?.gestures.gaze;
  const looked = gaze && gaze.id === m.id ? gaze.seconds : 0;

  // engagement is by body: stand near her, or look at her for a second or two, and she is talking to you
  if (free && ctx.talk && Math.abs(p.y - m.pos.y) < 2.5 && (m.state === 'idle' || m.state === 'stroll' || m.state === 'errand' || m.state === 'return' || m.state === 'follow')) {
    const close = m.state === 'follow' ? looked > 1.6 && playerSpeed < 0.3 : (dist < 3.3 && lingering > 0.8) || (looked > 1.1 && dist < 6);
    if (m.talkCooldown <= 0 && close && ctx.talk.begin(m.id)) return dist;
    if (m.state !== 'follow' && looked > 1.4 && dist >= 6 && dist < 16 && m.courtCooldown <= 0 && now > quietUntil - 2) {
      noticed(m);
      m.courtCooldown = 30;
      m.barkCooldown = Math.max(m.barkCooldown, 12);
      setState(m, 'approach', 9);
    }
  }

  // call out when someone comes near
  if (free && (m.state === 'idle' || m.state === 'stroll' || m.state === 'errand') && dist < 12 && m.barkCooldown <= 0 && now > quietUntil) {
    setState(m, 'idle', rand(5, 8));
    bark(m);
    m.barkCooldown = rand(28, 45);
  }

  switch (m.state) {
    case 'idle': {
      if (dist < 12) faceP();
      else m.yaw = dampAngle(m.yaw, m.homeYaw, 2, dt);
      if (free && dist < 8.5 && dist > 3 && m.courtCooldown <= 0 && lingering > (ctx.heart?.tier(m.id) > 1 ? 1.2 : 2.8)) {
        setState(m, 'approach', 8);
        break;
      }
      if (m.timer <= 0 && !m.actor.shot) {
        if (!(free && dist < 5 && lingering > 0.5) && minds.takes(m)) break; // off she goes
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
    case 'errand': // what she is out for
      minds.step(m, dt);
      break;
    case 'approach': {
      // she comes over, but gives up as soon as the guest is plainly going somewhere else
      if (!free || dist > 17 || m.timer <= 0 || m.stuck > 1 || flatDist(m.pos, m.home) > 14) {
        m.courtCooldown = 25;
        setState(m, 'return');
        break;
      }
      if (walk(m, p, 1.7, dt, 2.6)) {
        m.courtCooldown = 45;
        if (!ctx.talk?.begin(m.id, 'approach')) setState(m, 'return', 1.5);
      }
      break;
    }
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
    case 'held':
      if (m.holdYaw !== undefined) m.yaw = dampAngle(m.yaw, m.holdYaw, 5, dt);
      break;
    case 'hold': // holds/engine.js moves her
      break;
    default:
      setState(m, 'idle', 2);
  }

  // personal space: she steps back rather than crowd a guest
  if (m.state !== 'talk' && m.state !== 'held' && m.state !== 'follow' && m.state !== 'hold' && dist < 1.1 && dist > 0.01) {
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
  crews,
  get: (id) => byId.get(id) || null,
  get follower() { return follower ? follower.id : null; },
  play(id, anim, opts) { byId.get(id)?.actor.play(anim, opts); },
  burst,
  walk,
  headPosition(id, out) { return byId.get(id).actor.headPosition(out); },

  /** holds/engine.js takes her over until afterHold(). */
  takeForHold(id) {
    const m = byId.get(id);
    if (!m || m.state === 'hold') return false;
    pastimes?.stop(m);
    m.holder = null;
    m.stage = null;
    m.quit?.(); // (a roamer: whatever she was saying)
    m.actor.play('idle');
    setState(m, 'hold');
    return true;
  },

  afterHold(id) {
    const m = byId.get(id);
    if (!m || m.state !== 'hold') return;
    m.courtCooldown = 40;
    m.barkCooldown = 30;
    m.talkCooldown = 3;
    m.chatter = 40;
    setState(m, follower === m ? 'follow' : ctx.talk?.active === id ? 'talk' : 'return', 4);
  },

  /** She comes to a comfortable talking distance and faces the guest. */
  beginTalk(id) {
    const m = byId.get(id);
    if (!m) return null;
    pastimes?.stop(m);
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
    m.courtCooldown = declined ? 60 : 40;
    m.barkCooldown = declined ? 45 : 30;
    m.talkCooldown = declined ? 9 : 14;
    m.chatter = 40;
    // when the guest walks off she goes back to her post, and a companion stops following
    if (declined && follower === m) follower = null;
    setState(m, follower === m ? 'follow' : m.wasHeld ? 'held' : 'return', declined ? 3.5 : 2);
  },

  follow(id) {
    const m = byId.get(id);
    if (!m) return false;
    if (follower && follower !== m) api.unfollow();
    pastimes?.stop(m);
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

  /** For shows or photo set-ups: park a mascot somewhere until release(). */
  hold(id, owner, { pos, yaw, anim } = {}) {
    const m = byId.get(id);
    if (!m || m.state === 'talk' || m.state === 'hold' || follower === m) return false;
    pastimes?.stop(m);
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

/** her: a VRM mascot who has taken over this post (people/vrmCast.js); null is the clip mascot it was made for. */
async function create(id, her = null) {
  const cast = CAST[id];
  const d = data[id];
  const mark = ctx.world.mark?.('MASCOT', id);
  const [bx, by, byaw] = cast.spot;
  const home = mark ? mark.pos.clone() : new THREE.Vector3(bx, 0, -by);
  const homeYaw = mark ? mark.yaw : byaw;
  home.y += 0.04; // soles on top of the zone paving
  const color = d.color || cast.color;

  const actor = her ? new VrmActor(id, color, ctx) : new Actor(id, color);
  await (her ? actor.load(ctx.world, { url: webURL(her.model), motion: webURL(her.motion), armDrop: her.armDrop, fine: her.fine, crown: her.crown, cloth: her.cloth }) : actor.load(ctx.world));
  if (her) await compileShaders(ctx, actor.root);

  const root = actor.root;
  root.position.copy(home);
  root.rotation.y = homeYaw;
  const name = d.name || cast.name;
  const glow = blobShadow(1.5, color);
  glow.position.y = 0.06;
  glow.material.blending = THREE.AdditiveBlending;
  glow.material.opacity = GLOW;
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
    id, name, cast, color, actor, root,
    home, homeYaw, yaw: homeYaw, pos: root.position,
    target: home.clone(), stage: null,
    state: 'idle', timer: rand(1, 5), stuck: 0, moving: 0,
    barkCooldown: rand(1, 4), courtCooldown: rand(8, 20), talkCooldown: 0, chatter: 30,
    lastBark: null, catching: false, holder: null, wasHeld: false, holdYaw: undefined, lag: 0,
    get position() { return this.pos; },
  };
  // she takes the guest to her own corner and her own ride while they are near, else to somewhere that is
  let corner = null;
  const own = (kind, name) => { const at = ctx.world.mark?.(kind, name); return !!at && flatDist(at.pos, m.pos) < 70; };
  const ways = { takes: ['view', 'nook'], rides: null, land: null, ...her };
  m.corner = () => { if (own('MASCOT', id)) return null; const c = pickCorner(ctx, m, ways, corner); corner = c?.key || null; return c; };
  m.dragTo = () => (RIDE_OF[id] ? own('RIDE', RIDE_OF[id]) : own('MASCOT', id)) ? null : pickRide(ctx, m, ways);
  if (her) {
    m.def = her;
    m.styles = her.shape === 'clip' ? null : fitHolds(actor.body, her);
    if (m.styles) for (const [kind, way] of Object.entries(her.ways)) m.styles[kind] = { ...m.styles[kind], ...way };
    m.feel = createFeel(ctx, m, her).update;
    ctx.bus.on('heart:line', (e) => { if (e?.id === id && e.text) actor.speak(e.text, clamp(e.text.length * 0.06, 0.9, 6)); });
  }
  return m;
}

// A mascot is some 50,000 triangles. She is not drawn where she would stand a dozen pixels tall (95 m at the
// walking lens, further through a longer one; height counts), nor, from 25 m on, behind a house row or a wall
// (the OCCLUDER marks, core/world.js vis.behind).
function worthDrawing(m) {
  const vis = ctx.world.vis;
  const d = ctx.camera.position.distanceTo(m.pos);
  if (d > 95 * Math.max(1, vis.lod?.scale || 1)) return false;
  return !(d > 25 && vis.behind?.(m.pos, 1.7, 3.4));
}

export default {
  id: 'mascots',

  async init(c) {
    ctx = c;
    data = await loadDialogue();
    hearts = new Hearts(ctx.scene);
    const made = await Promise.all(MASCOT_IDS.filter((id) => !postOf(id)).map((id) => create(id).catch((e) => {
      console.warn(`[mascots] could not create ${id}:`, e);
      return null;
    })));
    for (const m of made) {
      if (!m) continue;
      list.push(m);
      byId.set(m.id, m);
    }
    ctx.mascots = api;
    pastimes = api.pastimes = createPastimes(ctx, { walk, burst, busy, lingering: () => lingering, followed: (m) => follower === m });
    minds = api.minds = createMinds(ctx, { walk, teleport, busy, list, pastimes, followed: (m) => follower === m });
    hunt = api.hunt = createHunt(ctx, { walk, busy, burst, list, riding: () => riding, followed: (m) => follower === m });
    sly = api.sly = createSly(ctx, { walk, busy, crews, followed: (m) => follower === m });
    games = api.games = createGames(ctx, { walk, teleport, busy, burst, crews, followed: (m) => follower === m });
    ctx.bus.on('park:ready', () => { if (hunt.asked) setTimeout(() => hunt.start(), 20000); });
    playerPrev.copy(ctx.player.position);

    // ---- hook: the roaming VRM mascot (people/wanderer.js). She loads in the background and joins the
    // list when she is ready; if her files are missing the park carries on without her.
    // (people/vrmCast.js, each loaded one after the other)
    const wanderEnv = {
      minds,
      walk, teleport, burst, busy, forward, blobShadow, glow: GLOW, beside: behindPlayer,
      quiet: () => now > quietUntil,
      hushFor: (seconds) => { quietUntil = Math.max(quietUntil, now + seconds); },
      playerSpeed: () => playerSpeed,
      lingering: () => lingering,
      riding: () => riding,
    };
    const ask = new URLSearchParams(location.search);
    api.ready = import('../people/wanderer.js').then(async ({ createWanderer }) => {
      // first those with a post: the dialogue, the shows and the quests count on somebody being there
      for (const id of MASCOT_IDS) {
        const her = postOf(id);
        if (!her) continue;
        const m = await create(id, her).catch((e) => {
          console.warn(`[mascots] ${her.name} could not take the ${id}'s place tonight:`, e);
          return create(id).catch(() => null); // the old body, under the new name
        });
        if (m) { list.push(m); byId.set(id, m); }
      }
      // (a phone has room for a few: somebody else each visit)
      let roaming = VRM_CAST.filter((d) => !d.count && !SAFE);
      if (PHONE && roaming.length > PHONE_ROAMERS) {
        const want = ask.get('cast') || '';
        roaming = roaming.map((d) => [want.includes(d.id) ? -1 : Math.random(), d]).sort((a, b) => a[0] - b[0]).slice(0, PHONE_ROAMERS).map((x) => x[1]);
      }
      for (const def of roaming) {
        try {
          const m = await createWanderer(ctx, wanderEnv, def);
          list.push(m);
          byId.set(m.id, m);
        } catch (e) {
          console.warn(`[mascots] ${def.id} could not join tonight:`, e);
        }
      }
    });

    // a crew waits until the guest is near its land (?hold=kind:<one of them> or ?cast=<id> fetches it at once)
    for (const def of VRM_CAST.filter((d) => d.count)) {
      const crew = createCrew(ctx, wanderEnv, def, (m) => { list.push(m); byId.set(m.id, m); });
      crews.push(crew);
      if (ask.get('cast') === def.id || (ask.get('hold') || '').includes(`:${def.id}_`)) ctx.bus.on('park:ready', () => crew.load());
    }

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
    ctx.bus.on('heart:warmth', (e) => {
      if (e && e.delta >= 3) burst(e.id, Math.min(12, 2 + e.delta));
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
    ctx.together?.update(dt);
    const p = ctx.player.position;
    const moved = Math.hypot(p.x - playerPrev.x, p.z - playerPrev.z);
    playerPrev.copy(p);
    if (dt > 0) playerSpeed += (Math.min(8, moved / dt) - playerSpeed) * Math.min(1, dt * 8);
    lingering = playerSpeed < 0.6 ? lingering + dt : 0;

    for (const crew of crews) crew.update(dt);
    hunt.update(dt);
    games.update(dt);
    sly.update(dt);
    minds.update(dt);
    let nearest = null, nearestDist = 5.5;
    for (let i = 0; i < list.length; i++) {
      const m = list[i];
      // hook: the wanderer brings her own brain; a mascot in a hold is moved by the hold
      const dist = m.state === 'hold' || hunt.runs(m, dt) || sly.has(m) || games.runs(m, dt) || pastimes.update(m, dt) ? flatDist(p, m.pos) : m.think ? m.think(dt) : think(m, dt);
      m.feel?.(dt, dist); // her face (a VRM: people/vrmFeel.js)
      // hook: a physical body faces where its pelvis does. Not in a hold: that places the guest by her heading, and every
      // knock to her pelvis would swing them round her
      if (m.riding) m.root.rotation.set(0, m.yaw, 0); // posed upright; modules/rides.js then sits her in the car
      else m.root.rotation.y = m.phys?.on && !m.phys.pending && m.state !== 'hold' && m.state !== 'held' ? m.phys.yaw : m.yaw;
      const camDist = flatDist(ctx.camera.position, m.pos);
      const visible = camDist < 150 && worthDrawing(m) && (!(riding && follower === m) || !!m.riding);
      m.root.visible = visible;
      farBody(m.root, camDist, ctx.world.vis.lod?.scale, m.crew ? m.crew.lean : ctx.world.vis.lod?.preset === 'low' ? 0.4 : 0); // from 45 m on a lighter copy
      if (visible && dist < nearestDist && Math.abs(m.pos.y - p.y) < 3) { nearest = m; nearestDist = dist; }
      if (m.moving) m.actor.setBase('walk', m.moving);
      else if (m.actor.base === 'walk') m.actor.setBase('idle');
      if (!visible) continue;
      // far away mascots animate at a quarter rate
      m.lag += dt;
      if (camDist > 55 && (frame + i) % 4) continue;
      if (m.crew && camDist > 16 && (frame + i) % (camDist > 32 ? 3 : 2)) continue;
      let look = null;
      if (m.state === 'hold') look = m.holdLook;
      else if (m.play && (dist > 14 || riding || m.play.hands || (now + i * 2) % 7 > 2)) look = m.play.look; // (an eye on you)
      else if (dist < 14 && !riding) look = _look.set(p.x, p.y + 1.65, p.z);
      m.actor.update(Math.min(m.lag, 0.12), look);
      m.lag = 0;
    }
    // the guest's camera makes room for whoever is close
    ctx.player.focus = nearest ? nearest.pos : null;
    hearts.update(dt);
  },
};
