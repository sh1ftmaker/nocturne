// Physical characters in the park: which mascots, crowd guests and the guest's own body are simulated by the
// trained controllers (physics.js), how the game's own logic steers them, and the hand-back to the clips.
// Loaded by main.js as a module that updates before the mascots and the crowd; publishes ctx.physics.
//
// Mascots (the six and the wanderer) inside MASCOT_RANGE of the guest are physical while they stand or walk
// (the brain states in WALK_STATES, at most MASCOT_MAX m/s): modules/mascots.js walk() hands the direction and
// speed to steer() instead of moving her, and her position follows the pelvis, checked against world.walk so
// she cannot go through walls or off ledges. Gestures, conversation, holds, rides, fast following and steps
// (the controllers learned on flat ground) hand her back to the clips over FADE seconds.
//
// Crowd: the nearest lane walkers (CROWD_MAX, fewer on touch screens) within CROWD_RANGE swap their instance
// for a CPU-skinned figure of the same type (people/guestBody.js, pooled) on a physical body that follows the
// point the crowd logic walks along the lane.
//
// The guest's body: core/player.js keeps the position, camera and controls. While the guest stands or moves
// slower than PLAYER_MAX and nothing holds them, the body is a physical guest that walks after the player's
// position; knocked over, the guest's feet stay with the body until it is up again.
//
// Bumps: walking into a physical mascot or guest pushes their torso, harder the faster the guest closes in.
//
// ?physics=0 turns all of it off, ?physics=1 on (the default). Nothing is fetched before the park is entered.
import * as THREE from 'three';
import { OFF_DOWN, OFF_UP, OFF_VEL, STRIDE } from './physics.js';
import { rigActor, rigGuest, rigVrm } from './retarget.js';
import { createGuestBody } from '../people/guestBody.js';
import { isTouch } from '../core/touch.js';

const FADE = 0.3;              // seconds between clips and physics
const MASCOT_RANGE = 35;       // metres from the guest
const MASCOT_MAX = 2.2;        // m/s: faster walks go back to the clips
const CROWD_RANGE = 20;
const CROWD_MAX = 2.3;
const PLAYER_MAX = 2.3;
const PLAYER_DRIFT = 0.8;      // metres between the body and the guest's position before the body lets go,
const PLAYER_LAG = 1.3;        // ... and while the guest walks (and a second after): the body starts slower
const SETTLE = 0.5;            // seconds a character must stay eligible before it becomes physical again
const STEP = 0.06;             // metres of ground change in one frame that count as a step
const LEVEL = 0.1;             // metres of ground change within REACH that count as not flat
const REACH = 0.7;
const WALK_STATES = new Set(['idle', 'stroll', 'approach', 'return', 'follow', 'travel', 'pause', 'wait', 'notice']);
const RADIUS = 0.45;           // walker radius for world.walk (as modules/mascots.js)

const _p = new THREE.Vector3();
const _q = new THREE.Vector3();

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const flat = (ax, az, bx, bz) => Math.hypot(ax - bx, az - bz);

let ctx = null;
let phys = null;
let loading = false;
let enabled = true;
let maxBodies = 16;
let crowdMax = 8;
let alive = 0;
let state = null;
let selectTimer = 0;
const mascots = new Map();     // mascot record -> character
const crowd = new Map();       // crowd guest -> character
const pool = new Map();        // figure type -> spare crowd bodies
const building = new Set();    // figure types with a body being built
let player = null;
const playerPrev = new THREE.Vector3();
let playerVel = { x: 0, z: 0 };
let piloting = null;           // the autopilot function set while the guest's body is down

// ---------------------------------------------------------------- one physical character

function character(kind, extra) {
  return {
    kind, id: 0, rig: null, buf: new Float32Array(STRIDE), have: false, on: false, pending: false,
    px: 0, pz: 0, yaw: 0, speed: 0, down: false, ground: 0, sentGround: NaN, sentSpeed: -1, sentYaw: 0,
    ok: 0, slow: 0, kick: 0, bump: 0, wantSpeed: 0, wantYaw: null, moved: 0, last: new THREE.Vector3(),
    ...extra,
  };
}

function spawn(c, pos, yaw) {
  if (alive >= maxBodies) return false;
  c.id = phys.spawn(c.kind, { pos: [pos.x, pos.y, pos.z], yaw });
  alive++;
  c.have = false;
  c.ground = c.sentGround = pos.y;
  c.sentSpeed = -1;
  c.slow = c.kick = 0;
  c.px = pos.x; c.pz = pos.z; c.yaw = yaw;
  return true;
}

function drop(c) {
  if (!c.id) return;
  phys.despawn(c.id);
  alive--;
  c.id = 0;
  c.have = false;
}

function reset(c, pos, yaw) {
  phys.reset(c.id, [pos.x, pos.y, pos.z], yaw);
  c.ground = c.sentGround = pos.y;
  c.sentSpeed = -1;
  c.have = false; // wait for a step that has it there
  c.px = pos.x; c.pz = pos.z; c.yaw = yaw;
}

/** Copy this frame's row; false while the body has no row yet. */
function read(c) {
  const r = c.id ? state.row(c.id) : -1;
  if (r < 0) return false;
  const o = r * STRIDE;
  const d = state.data;
  for (let i = 0; i < STRIDE; i++) c.buf[i] = d[o + i];
  const b = c.buf;
  c.px = b[0]; c.pz = b[2];
  c.down = b[OFF_DOWN] > 0 || b[OFF_UP] > 0;
  // pelvis heading (its +X); kept when the pelvis points up or down
  _p.set(1, 0, 0).applyQuaternion(_quat.fromArray(b, 3));
  if (_p.x * _p.x + _p.z * _p.z > 0.09) c.yaw = Math.atan2(_p.x, _p.z);
  c.speed = Math.hypot(b[OFF_VEL], b[OFF_VEL + 2]);
  c.have = true;
  return true;
}
const _quat = new THREE.Quaternion();

function command(c, speed, yaw, dt) {
  // about one in seven guests started from standing keeps a slow shuffle or does not start: a short hurry fixes it
  if (speed > 0.6 && !c.down && c.speed < 0.45) c.slow += dt; else c.slow = 0;
  if (c.slow > 1.2) { c.kick = 0.35; c.slow = 0; }
  if (c.kick > 0) { c.kick -= dt; speed = 2.5; }
  if (Math.abs(speed - c.sentSpeed) < 0.04 && Math.abs(wrap(yaw - c.sentYaw)) < 0.03) return;
  phys.command(c.id, { speed, yaw });
  c.sentSpeed = speed;
  c.sentYaw = yaw;
}

function setGround(c, h) {
  c.ground = h;
  if (Math.abs(h - c.sentGround) < 0.01) return;
  phys.setGround(c.id, h);
  c.sentGround = h;
}

/**
 * Where the pelvis went, as a walker would get there from c.last (walls, ledges, water): moves `out` there.
 * Returns how far the pelvis is from it.
 */
function walkable(c, out) {
  out.copy(c.last);
  const w = ctx.world;
  if (w.walk) w.walk(out, c.px - out.x, c.pz - out.z, RADIUS);
  else { out.x = c.px; out.z = c.pz; }
  return flat(out.x, out.z, c.px, c.pz);
}

/** Flat ground (no steps or banks) around x, z at height y. */
function level(x, z, y) {
  const g = ctx.world.ground;
  if (!g) return true;
  for (let i = 0; i < 4; i++) {
    const a = i * Math.PI / 2;
    if (Math.abs(g(x + Math.sin(a) * REACH, z + Math.cos(a) * REACH, y) - y) > LEVEL) return false;
  }
  return true;
}

/** Ground ahead along yaw is level with y. */
function levelAhead(x, z, y, yaw) {
  const g = ctx.world.ground;
  return !g || Math.abs(g(x + Math.sin(yaw) * REACH, z + Math.cos(yaw) * REACH, y) - y) <= LEVEL;
}

/** Correct a body that went where a walker cannot: a nudge back, or false when it is too far off. */
function keepOut(c, safe) {
  const err = walkable(c, safe);
  if (err > 0.6) return false;
  if (err > 0.04) {
    phys.teleport(c.id, [safe.x, safe.y, safe.z], c.yaw);
    c.px = safe.x; c.pz = safe.z;
  }
  return true;
}

// ---------------------------------------------------------------- mascots

function mascotRig(m, c) {
  if (c.rig || c.never) return c.rig;
  try {
    const a = m.actor;
    if (a.vrm) c.rig = rigVrm(a, 'mascot');
    else if (a.holder && !a.standin) c.rig = rigActor(a, 'mascot');
    else throw new Error('no skeleton');
    const rig = c.rig;
    // first, so the hold layers (holds/engine.js) go on top
    a.layers.unshift({ restore: () => rig.restore(), apply: (dt) => rig.apply(dt) });
    rig.set(c.buf, 0, OFF_DOWN);
  } catch (e) {
    c.never = true;
    console.warn(`[physics] ${m.id} stays on her clips:`, e.message);
  }
  return c.rig;
}

function mascotFor(m) {
  let c = mascots.get(m);
  if (!c) {
    c = character('mascot', { m, fast: 0 });
    // called by modules/mascots.js walk(): true when the body takes the step
    c.steer = (ux, uz, len, speed, dt) => {
      if (!c.on) return false;
      if (speed > MASCOT_MAX) { c.fast = 0.8; return false; }
      if (c.pending) { m.stuck = 0; return true; }
      // round whatever is in the way, as world.walk would slide her
      _q.copy(m.pos);
      let yaw = Math.atan2(ux, uz);
      if (ctx.world.walk) {
        ctx.world.walk(_q, ux * 0.6, uz * 0.6, RADIUS);
        if (flat(_q.x, _q.z, m.pos.x, m.pos.z) > 0.2) yaw = Math.atan2(_q.x - m.pos.x, _q.z - m.pos.z);
      }
      c.wantSpeed = Math.min(speed, 0.45 + len * 1.2);
      c.wantYaw = yaw;
      if (c.down) m.stuck = 0;
      else m.stuck = c.moved < speed * dt * 0.35 ? m.stuck + dt : Math.max(0, m.stuck - dt);
      return true;
    };
    m.phys = c;
    mascots.set(m, c);
  }
  return c;
}

// c.why: the last reason she was on her clips (console debugging)
function mascotEligible(m, c, p) {
  if (c.never || !ctx.started) return !(c.why = 'never');
  if (c.fast > 0) return !(c.why = 'fast');
  const range = c.on ? MASCOT_RANGE + 3 : MASCOT_RANGE;
  if (flat(p.x, p.z, m.pos.x, m.pos.z) > range || Math.abs(p.y - m.pos.y) > 6) return !(c.why = 'far');
  if (!WALK_STATES.has(m.state) || m.actor.shot || m.actor.anim === 'sit') return !(c.why = 'busy');
  if (ctx.rides?.active || !m.root.visible) return !(c.why = 'hidden');
  if (!m.actor.vrm && !m.actor.holder) return !(c.why = 'unloaded');
  if (!c.on && !level(m.pos.x, m.pos.z, m.pos.y)) return !(c.why = 'not level');
  return true;
}

function stopMascot(m, c) {
  c.on = false;
  c.pending = false;
  c.ok = 0;
  c.rig?.fadeTo(0, FADE);
  if (c.have) m.yaw = c.yaw;
}

function updateMascot(m, dt, p) {
  const c = mascotFor(m);
  c.fast -= dt;
  c.bump -= dt;
  const want = mascotEligible(m, c, p);
  c.ok = want ? c.ok + dt : 0;
  if (c.id) read(c);

  if (!c.on) {
    if (c.id) {
      // a body left behind (she walks on her clips, a hold took her): let it go; standing still, it waits for her
      const holdLike = m.state === 'hold' || m.state === 'held' || m.state === 'talk';
      if (holdLike || !c.have || flat(c.px, c.pz, m.pos.x, m.pos.z) > 0.5 || flat(p.x, p.z, m.pos.x, m.pos.z) > MASCOT_RANGE + 8) drop(c);
      else { command(c, 0, m.yaw, dt); setGround(c, m.pos.y); }
    }
    if (want && c.ok > SETTLE && mascotRig(m, c)) {
      if (!c.id) { if (!spawn(c, m.pos, m.yaw)) return; } else if (!c.have || flat(c.px, c.pz, m.pos.x, m.pos.z) > 0.3) reset(c, m.pos, m.yaw);
      c.on = true;
      c.pending = true;
      c.last.copy(m.pos);
    }
    return;
  }
  if (!want) { stopMascot(m, c); return; }
  if (!c.have) { c.pending = true; return; }

  if (c.pending) {
    // the body is there once a step puts it where she stands
    if (flat(c.px, c.pz, m.pos.x, m.pos.z) > 0.5) { command(c, 0, m.yaw, dt); return; }
    c.pending = false;
    c.last.copy(m.pos);
    c.rig.fadeTo(1, FADE);
  }
  // something else moved her (teleport, rescue): the body starts again there
  if (flat(m.pos.x, m.pos.z, c.last.x, c.last.z) > 0.5) {
    reset(c, m.pos, m.yaw);
    c.rig.weight = 0;
    c.rig.fadeTo(0, 0);
    c.pending = true;
    c.last.copy(m.pos);
    return;
  }
  // her position follows the pelvis, where a walker could be
  if (!keepOut(c, _p)) { m.pos.copy(_p); c.why = 'wall'; stopMascot(m, c); return; }
  c.moved = flat(_p.x, _p.z, c.last.x, c.last.z);
  if (Math.abs(_p.y - c.last.y) > STEP) { c.why = 'step'; stopMascot(m, c); return; }
  m.pos.copy(_p);
  c.last.copy(_p);
  setGround(c, _p.y);
  if (c.rig) c.rig.ground = c.ground;

  // steering asked for by last frame's walk(), else stand and face the way the brain wants
  if (c.wantYaw !== null) {
    if (!levelAhead(m.pos.x, m.pos.z, m.pos.y, c.wantYaw)) { c.why = 'step ahead'; stopMascot(m, c); return; }
    command(c, c.wantSpeed, c.wantYaw, dt);
  } else command(c, 0, m.yaw, dt);
  c.wantYaw = null;
  c.wantSpeed = 0;
}

// ---------------------------------------------------------------- crowd

function bodyFor(type) {
  const spare = pool.get(type);
  if (spare === null) return null; // this figure could not be built
  if (spare?.length) return spare.pop();
  if (!building.has(type)) {
    building.add(type);
    const root = new THREE.Group();
    root.name = 'physics_guest';
    createGuestBody(ctx.world, root, { type, paint: false }).then((body) => {
      const material = body.mesh.material;
      material.defines = {};
      material.roughness = 0.82;
      material.emissive.set('#140c1e');
      material.needsUpdate = true;
      body.update(0);
      const rig = rigGuest(body, 'guest178');
      root.visible = false;
      ctx.scene.add(root);
      if (!pool.has(type)) pool.set(type, []);
      pool.get(type).push({ type, root, body, rig });
    }).catch((e) => {
      console.warn('[physics] no crowd body:', e.message);
      pool.set(type, null);
    }).finally(() => building.delete(type));
  }
  return null;
}

function release(g, c) {
  drop(c);
  if (c.fig) {
    c.fig.root.visible = false;
    c.fig.rig.weight = 0;
    c.fig.rig.fadeTo(0, 0);
    pool.get(c.fig.type)?.push(c.fig);
    c.fig = null;
  }
  g.phys = null;
  crowd.delete(g);
}

function selectCrowd(p) {
  const list = ctx.guests?.list;
  if (!list) return;
  const near = [];
  for (const g of list) {
    if (g.kind !== 'walk') continue;
    const d = flat(g.x + g.ox, g.z + g.oz, p.x, p.z);
    const keep = crowd.has(g) ? CROWD_RANGE + 3 : CROWD_RANGE;
    if (d < keep && Math.abs(g.y - p.y) < 1.5) near.push([d, g]);
  }
  near.sort((a, b) => a[0] - b[0]);
  const chosen = new Set(near.slice(0, crowdMax).map((n) => n[1]));
  for (const [g, c] of crowd) if (!chosen.has(g) && !c.leaving) { c.leaving = true; c.fig?.rig.fadeTo(0, FADE); }
  for (const g of chosen) {
    if (crowd.has(g) || ctx.rides?.active) continue;
    if (alive >= maxBodies - (player?.id ? 0 : 1)) break; // one kept for the guest's own body
    _p.set(g.x + g.ox, g.y, g.z + g.oz);
    if (!level(_p.x, _p.z, _p.y)) continue;
    const fig = bodyFor(g.type);
    if (!fig) continue;
    const c = character('guest', { g, fig, leaving: false });
    if (!spawn(c, _p, g.yaw)) { pool.get(fig.type)?.push(fig); continue; }
    c.on = true;
    c.pending = true;
    c.last.copy(_p);
    fig.rig.set(c.buf, 0, OFF_DOWN);
    fig.body.mesh.material.color.copy(g.tint);
    fig.rig.weight = 0;
    fig.rig.fadeTo(0, 0);
    crowd.set(g, c);
  }
}

function updateGuest(g, c, dt) {
  c.bump -= dt;
  read(c);
  const fig = c.fig;
  const tx = g.x + g.ox, tz = g.z + g.oz;
  if (c.leaving) {
    // fade back to the clip, then to the instance
    if (fig.rig.weight <= 0) { release(g, c); return; }
    fig.root.position.x += (tx - fig.root.position.x) * Math.min(1, dt * 4);
    fig.root.position.z += (tz - fig.root.position.z) * Math.min(1, dt * 4);
    fig.body.locomote(g.kind === 'walk' && g.pause <= 0 ? g.speed : 0, dt);
    fig.body.update(dt);
    fig.rig.apply(dt);
    return;
  }
  if (!c.have) return;
  if (c.pending) {
    c.pending = false;
    g.phys = c;
    fig.root.position.set(c.px, g.y, c.pz);
    fig.root.rotation.y = c.yaw;
    fig.root.visible = true;
    fig.rig.fadeTo(1, FADE);
    c.last.set(c.px, g.y, c.pz);
  }
  const leave = () => { c.leaving = true; fig.rig.fadeTo(0, FADE); };
  if (!keepOut(c, _p) || Math.abs(_p.y - c.last.y) > STEP) { leave(); return; }
  c.moved = flat(_p.x, _p.z, c.last.x, c.last.z);
  c.last.copy(_p);
  setGround(c, _p.y);
  fig.rig.ground = c.ground;

  // the crowd logic walks the lane point; the body follows it
  const dx = tx - c.px, dz = tz - c.pz;
  const dist = Math.hypot(dx, dz);
  if (c.down) {
    g.pause = Math.max(g.pause, 0.4); // the lane waits for them to get up
    command(c, 0, c.yaw, dt);
  } else if (dist > 2.5) {
    leave();
    return;
  } else {
    const lane = g.pause > 0 ? 0 : g.speed;
    const fx = Math.sin(g.yaw), fz = Math.cos(g.yaw);
    if (lane > 0.1) {
      const along = dx * fx + dz * fz;
      const speed = Math.max(0, Math.min(CROWD_MAX, lane + along * 1.2));
      const yaw = Math.atan2(dx + fx * 0.8, dz + fz * 0.8);
      if (!levelAhead(c.px, c.pz, _p.y, yaw)) { leave(); return; }
      command(c, speed, yaw, dt);
    } else if (dist > 0.4) command(c, Math.min(1, dist), Math.atan2(dx, dz), dt);
    else command(c, 0, g.yaw, dt);
  }
  fig.root.position.set(c.px, c.ground, c.pz);
  fig.root.rotation.y = c.yaw;
  fig.body.locomote(c.speed, dt);
  fig.body.update(dt);
  fig.rig.apply(dt);
}

// ---------------------------------------------------------------- the guest's own body

function updatePlayer(dt) {
  const pl = ctx.player;
  const body = pl.body;
  if (!body) return;
  if (!player) {
    player = character('guest', { rig: null });
    try {
      player.rig = rigGuest(body, 'guest178');
      player.rig.set(player.buf, 0, OFF_DOWN);
    } catch (e) {
      player.never = true;
      console.warn('[physics] the guest keeps the clips:', e.message);
    }
  }
  const c = player;
  if (c.never) return;
  const locked = pl.isLocked() || !!ctx.holds?.active || !!ctx.rides?.active || !!ctx.photo?.active;
  if (locked) {
    // holds pose the body themselves: no fade
    if (c.on || c.id) { c.on = false; c.pending = false; drop(c); }
    c.rig.weight = 0;
    c.rig.fadeTo(0, 0);
    c.ok = 0;
    freeFeet();
    return;
  }
  const p = pl.position;
  // the body starts again only while the guest stands still (it starts from standing)
  const want = ctx.started && pl.speed < (c.on ? PLAYER_MAX + 0.1 : 0.5) && (c.on || level(p.x, p.z, p.y));
  c.ok = want ? c.ok + dt : 0;
  c.slack = pl.speed > 0.3 ? 1 : (c.slack || 0) - dt;
  if (c.id) read(c);

  const drift = c.slack > 0 ? PLAYER_LAG : PLAYER_DRIFT;
  if (c.on && !c.down && (!want || (c.have && !c.pending && flat(c.px, c.pz, p.x, p.z) > drift))) {
    c.on = false;
    c.pending = false;
    c.ok = 0;
    c.rig.fadeTo(0, FADE);
  }
  if (!c.on) {
    if (c.id && (!c.have || flat(c.px, c.pz, p.x, p.z) > 0.3)) drop(c);
    if (want && c.ok > SETTLE) {
      if (!c.id) { if (!spawn(c, p, pl.heading)) return; } else reset(c, p, pl.heading);
      c.on = true;
      c.pending = true;
    }
    if (c.rig.weight > 0) c.rig.apply(dt);
    freeFeet();
    return;
  }
  if (!c.have) return;
  if (c.pending) {
    if (flat(c.px, c.pz, p.x, p.z) > 0.5) return;
    c.pending = false;
    c.rig.fadeTo(1, FADE);
  }
  const g = ctx.world.ground ? ctx.world.ground(c.px, c.pz, p.y) : p.y;
  setGround(c, g);
  c.rig.ground = c.ground;
  const dx = p.x - c.px, dz = p.z - c.pz;
  const dist = Math.hypot(dx, dz);
  if (c.down) {
    command(c, 0, c.yaw, dt);
    // knocked over: the guest gets up where the body fell
    if (!pl.autopilot) {
      piloting = () => _feet.set(c.px, c.ground, c.pz);
      pl.autopilot = piloting;
    }
  } else {
    freeFeet();
    // after a point a little ahead of the guest, at the guest's speed plus what closes the gap
    const lx = dx + playerVel.x * 0.4, lz = dz + playerVel.z * 0.4;
    const speed = dist < 0.12 && pl.speed < 0.2 ? 0 : Math.min(PLAYER_MAX, pl.speed + dist * 2.5);
    command(c, speed, Math.hypot(lx, lz) > 0.25 ? Math.atan2(lx, lz) : pl.heading, dt);
  }
  c.rig.apply(dt);
}
const _feet = new THREE.Vector3();

function freeFeet() {
  if (piloting && ctx.player.autopilot === piloting) ctx.player.autopilot = null;
  piloting = null;
}

// ---------------------------------------------------------------- bumps

function bumps(dt) {
  const p = ctx.player.position;
  if (dt > 0) {
    playerVel.x = (p.x - playerPrev.x) / dt;
    playerVel.z = (p.z - playerPrev.z) / dt;
  }
  playerPrev.copy(p);
  if (ctx.player.isLocked()) return;
  const hit = (c, scale) => {
    if (!c.on || c.pending || !c.have || c.bump > 0 || !c.id) return;
    const dx = c.px - p.x, dz = c.pz - p.z;
    const d = Math.hypot(dx, dz);
    if (d > 0.8 || d < 1e-3) return;
    const closing = (playerVel.x * dx + playerVel.z * dz) / d;
    if (closing < 0.8) return;
    // a brisk walk-in makes a guest stumble, a run-in can knock them over (impulse at the torso, N s)
    const j = 9 * Math.pow(closing, 1.9) * scale;
    phys.impulse(c.id, 'torso', [(dx / d) * j, 0, (dz / d) * j]);
    c.bump = 0.6;
  };
  for (const c of mascots.values()) hit(c, 0.5);
  for (const c of crowd.values()) if (!c.leaving) hit(c, 1);
}

// ---------------------------------------------------------------- loading

async function start() {
  if (loading || phys) return;
  loading = true;
  const touch = isTouch();
  maxBodies = touch ? 11 : 16;
  crowdMax = touch ? 3 : 8;
  try {
    const { createPhysics } = await import('./physics.js');
    phys = await createPhysics({ maxBodies });
    ctx.physics.ready = true;
  } catch (e) {
    console.warn('[physics] characters stay on their clips:', e?.message || e);
    enabled = false;
  }
}

export default {
  id: 'physics',

  init(c) {
    ctx = c;
    const flag = new URLSearchParams(location.search).get('physics');
    enabled = flag !== '0';
    ctx.physics = {
      ready: false,
      get enabled() { return enabled; },
      get bodies() { return alive; },
      get stats() { return phys?.stats || null; },
      list: () => ({
        mascots: [...mascots.values()].filter((x) => x.on).map((x) => x.m.id),
        crowd: crowd.size,
        player: !!player?.on,
      }),
      debug: { mascots, crowd, get player() { return player; } }, // console debugging
    };
    if (!enabled) return;
    ctx.bus.on('park:ready', () => { start(); });
  },

  update(dt) {
    if (!phys || !enabled) return;
    // the physics clock stops while the game is paused or the tab is hidden
    if (ctx.pause?.active || document.hidden) return;
    state = phys.frame(performance.now());
    const p = ctx.player.position;
    const list = ctx.mascots?.list?.() || [];
    for (let i = 0; i < list.length; i++) updateMascot(list[i], dt, p);
    if ((selectTimer -= dt) <= 0) { selectTimer = 0.5; selectCrowd(p); }
    for (const [g, c] of crowd) updateGuest(g, c, dt);
    updatePlayer(dt);
    bumps(dt);
  },
};
